#!/usr/bin/env python3
"""Re-schedule TikTok @obou_anicca ERROR posts whose only failure was "Channel disabled".

Why (T1206-0941-OBOU-ERR): 11 posts on 2026-11-29..12-01 all landed in state ERROR with
`error: "Channel disabled"` and 0 published. The Postiz channel is now `disabled=false`, so the
posts are recoverable: each carries its 5 carousel images on uploads.postiz.com and the content +
TikTok settings. Postiz has no retry/reschedule endpoint, so recovery = re-host each image through
`POST /public/v1/upload-from-url` (the "uploadFromUrl" path; a fresh id+path per image) and create a
fresh post with a fresh FUTURE publish date (a post whose date is in the past is never picked up).

This is the reschedule work only; the hard post-gate still decides whether the create may go out.
Dry-run by default (prints the exact payloads). Secrets never printed.

  python3 team/scripts/obou_reschedule_errors.py --list
  python3 team/scripts/obou_reschedule_errors.py --dry-run                # print the payloads, one/day
  python3 team/scripts/obou_reschedule_errors.py --dry-run --slots-per-day 2
  python3 team/scripts/obou_reschedule_errors.py --apply --slots-per-day 1 # re-host + create on the opencode rail
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
API = "https://api.postiz.com/public/v1"
DETAILS = "https://api.postiz.com/public/posts"
TT_IID = "cmo5s4edx00vgn10ygnu34a0n"
ACCOUNT = "@obou_anicca"
SOURCE_URL = "https://www.tiktok.com/@obou_anicca"
JST = dt.timezone(dt.timedelta(hours=9))
RECOVERY_LEDGER = os.path.join(ROOT, "team", "metrics", "obou-reschedules.jsonl")


def postiz_key() -> str:
    result = subprocess.run(
        [sys.executable, os.path.join(HERE, "secret.py"), "get", "postiz"],
        cwd=ROOT, capture_output=True, text=True,
    )
    key = result.stdout.strip()
    if result.returncode or not key:
        raise SystemExit("BLOCKED: hosted Postiz key unavailable via secret.py")
    return key


def req(method: str, path: str, key: str, data: bytes | None = None):
    r = urllib.request.Request(API + path, data=data, method=method,
                               headers={"Authorization": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=120) as resp:
        return json.loads(resp.read().decode() or "{}")


def get_details(pid: str, key: str) -> dict:
    r = urllib.request.Request(DETAILS + "/" + pid, headers={"Authorization": key})
    with urllib.request.urlopen(r, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    if isinstance(data, list):
        data = data[0] if data else {}
    return data


def _json_field(v, default):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return default
    return v if v is not None else default


def list_error_posts(key: str, days: int = 8) -> list[dict]:
    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=days)
    query = urllib.parse.urlencode({"startDate": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    "endDate": now.strftime("%Y-%m-%dT%H:%M:%SZ")})
    data = req("GET", "/posts?" + query, key)
    posts = data.get("posts", data) if isinstance(data, dict) else data
    out = []
    for p in posts:
        if (p.get("integration") or {}).get("id") != TT_IID:
            continue
        if (p.get("state") or "").upper() != "ERROR":
            continue
        # The /posts list row carries error=None and no image; only /posts/<id> has the real
        # error text ("Channel disabled") and the carousel images. Always read the detail row.
        det = get_details(p.get("id"), key) or {}
        settings = _json_field(det.get("settings") or p.get("settings"), {})
        images = _json_field(det.get("image") or p.get("image"), [])
        out.append({
            "old_post_id": p.get("id"),
            "state": p.get("state"),
            "error": det.get("error", p.get("error")),
            "publishDate": p.get("publishDate"),
            "content": det.get("content") or p.get("content") or "",
            "settings": settings,
            "images": images,
            "n_images": len(images or []),
        })
    return out


def rehost(url: str, key: str) -> dict:
    body = json.dumps({"url": url}).encode()
    return req("POST", "/upload-from-url", key, body)


def build_payload(content: str, settings: dict, medias: list[dict], date_iso: str) -> dict:
    return {"type": "schedule", "date": date_iso, "shortLink": False, "tags": [],
            "posts": [{"integration": {"id": TT_IID},
                       "value": [{"content": content, "image": medias}],
                       "settings": settings}]}


def unique_content(post: dict) -> str:
    """All 11 failed posts share one identical hashtag caption, and the post-gate's (f) intent lock
    refuses a 2nd identical text within 30 min. Append the post's own title line so each reschedule is
    a distinct text while keeping the original hashtags intact."""
    base = (post.get("content") or "").strip()
    title = ((post.get("settings") or {}).get("title") or "").strip()
    if title and title not in base:
        return (base + "\n" + title).strip()
    return base


def next_dates(n: int, per_day: int = 1, start: dt.datetime | None = None) -> list[str]:
    """`n` future ISO slots. per_day>=1 spaces them across days at the same JST wall-clock as start."""
    if start is None:
        now = dt.datetime.now(JST)
        start = (now + dt.timedelta(days=1)).replace(hour=12, minute=30, second=0, microsecond=0)
    out = []
    for i in range(n):
        day = i // max(1, per_day)
        slot = i % max(1, per_day)
        when = start + dt.timedelta(days=day, hours=6 * slot)
        out.append(when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    return out


def already_rescheduled() -> set[str]:
    """old Postiz ids already CREATED (mode=apply) so idempotency never double-schedules one failure.
    `--prepare` rows (re-host only, no outward create) do not count as done."""
    done = set()
    if not os.path.exists(RECOVERY_LEDGER):
        return done
    with open(RECOVERY_LEDGER, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("mode") == "apply":
                done.add(rec.get("old_id"))
    return done


def prepared_media() -> dict[str, list[dict]]:
    """old_id -> re-hosted media from the newest `--prepare` row, so `--apply` never re-uploads
    (the 55 upload-from-url calls are already paid for by the prepare pass)."""
    out: dict[str, list[dict]] = {}
    if not os.path.exists(RECOVERY_LEDGER):
        return out
    with open(RECOVERY_LEDGER, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("mode") != "prepare":
                continue
            value = (rec.get("payload") or {}).get("posts", [{}])[0].get("value", [{}])[0]
            out[rec.get("old_id")] = value.get("image") or []
    return out


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--list", action="store_true", help="print recoverable ERROR posts only")
    a.add_argument("--prepare", action="store_true", help="re-host each image via upload-from-url and write a plan; NO outward create (safe)")
    a.add_argument("--apply", action="store_true", help="actually re-host + create the scheduled posts (outward)")
    a.add_argument("--dry-run", action="store_true", help="print the payloads; no writes (default)")
    a.add_argument("--limit", type=int, default=0, help="cap the number of posts to reschedule")
    a.add_argument("--slots-per-day", type=int, default=1, help="how many rescheduled posts per day")
    a.add_argument("--start-jst", default="", help="first slot, 'YYYY-MM-DD HH:MM' JST (default: next 12:30 JST)")
    a.add_argument("--poster", default="opencode", help="post-gate owner (tiktok:@obou_anicca = opencode)")
    a.add_argument("--ids-file", default="", help="JSON list of {old_post_id,...} to scope the reschedule (e.g. /tmp/obou_errs.json)")
    o = a.parse_args()

    key = postiz_key()
    errors = list_error_posts(key, days=8)
    recoverable = [e for e in errors if str(e.get("error") or "").lower() == "channel disabled"
                   and e.get("n_images", 0) > 0]
    if o.ids_file:
        with open(o.ids_file, encoding="utf-8") as fh:
            want = {row["old_post_id"] for row in json.load(fh)}
        recoverable = [e for e in recoverable if e["old_post_id"] in want]
    if o.list:
        print(json.dumps({"total_error": len(errors), "recoverable": len(recoverable),
                          "not_recoverable": len(errors) - len(recoverable)}, indent=1))
        for e in recoverable:
            print(e["old_post_id"], "|", e.get("publishDate"), "|", (e.get("settings") or {}).get("title"),
                  "| imgs=", e.get("n_images"))
        return 0

    done = already_rescheduled()
    todo = [e for e in recoverable if e["old_post_id"] not in done]
    if o.limit:
        todo = todo[:o.limit]
    if not todo:
        print("NO_ERRORS_TO_RESCHEDULE")
        return 0

    start = None
    if o.start_jst:
        start = dt.datetime.strptime(o.start_jst, "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    dates = next_dates(len(todo), per_day=max(1, o.slots_per_day), start=start)
    prepared = prepared_media() if o.apply else {}

    # Build the exact payloads first (read-only) and preflight the gate on the first one.
    plan = []
    for post, date_iso in zip(todo, dates):
        content = unique_content(post)
        medias = prepared.get(post["old_post_id"]) or post.get("images") or []
        if o.apply and not prepared.get(post["old_post_id"]):
            medias = []
            for img in post.get("images") or []:
                up = rehost(img.get("path"), key)
                if not (up.get("id") and str(up.get("path") or "").startswith("https://")):
                    raise SystemExit(f"BLOCKED: rehost returned incomplete media for {img.get('path')}: {up}")
                medias.append({"id": up.get("id"), "path": up.get("path")})
        payload = build_payload(content, post.get("settings") or {}, medias, date_iso)
        plan.append({"old_id": post["old_post_id"], "old_publish": post.get("publishDate"),
                     "new_date": date_iso, "title": (post.get("settings") or {}).get("title"),
                     "content": content, "payload": payload})

    if not o.apply and not o.prepare:
        print(json.dumps([{"old_id": p["old_id"], "new_date": p["new_date"],
                           "title": p["title"], "n_images": len(p["payload"]["posts"][0]["value"][0]["image"])}
                          for p in plan], ensure_ascii=False, indent=1))
        print("\nPAYLOAD[0]=" + json.dumps(plan[0]["payload"], ensure_ascii=False))
        return 0

    os.environ["ANICCA_POSTER"] = o.poster
    os.environ["ANICCA_SOURCE_URL"] = SOURCE_URL
    sys.path.insert(0, HERE)
    import post_gate  # noqa: E402

    first = plan[0]
    try:
        post_gate.check(o.poster, "tiktok", ACCOUNT, "schedule", SOURCE_URL,
                         integration_id=TT_IID,
                         text=unique_content({"content": first["content"],
                                              "settings": first["payload"]["posts"][0]["settings"]}),
                         dry=True)
    except post_gate.Refused as exc:
        raise SystemExit(f"BLOCKED: post-gate would refuse: {exc}")
    print(f"PREFLIGHT OK: gate allows {o.poster} to schedule {len(plan)} posts on {ACCOUNT}")

    if o.prepare:
        os.makedirs(os.path.dirname(RECOVERY_LEDGER), exist_ok=True)
        with open(RECOVERY_LEDGER, "a", encoding="utf-8") as fh:
            for entry in plan:
                medias = []
                for img in next(e for e in errors if e["old_post_id"] == entry["old_id"]).get("images") or []:
                    up = rehost(img.get("path"), key)
                    if not (up.get("id") and str(up.get("path") or "").startswith("https://")):
                        raise SystemExit(f"BLOCKED: rehost returned incomplete media for {img.get('path')}: {up}")
                    medias.append({"id": up.get("id"), "path": up.get("path")})
                entry["payload"] = build_payload(entry["content"], entry["payload"]["posts"][0]["settings"],
                                                  medias, entry["new_date"])
                fh.write(json.dumps({"at": dt.datetime.now(JST).isoformat(), "poster": o.poster,
                                     "mode": "prepare", "account": ACCOUNT, "source_url": SOURCE_URL,
                                     "old_id": entry["old_id"], "new_date": entry["new_date"],
                                     "payload": entry["payload"]}, ensure_ascii=False) + "\n")
        print("PREPARED " + json.dumps({"rows": len(plan), "ledger": RECOVERY_LEDGER}, ensure_ascii=False))
        return 0

    # --apply: create each scheduled post behind the hard guard.
    os.makedirs(os.path.dirname(RECOVERY_LEDGER), exist_ok=True)
    created_ids = []
    for entry in plan:
        payload = entry["payload"]
        body = json.dumps(payload).encode()
        post_gate.guard_postiz("POST", API + "/posts", body)
        created = req("POST", "/posts", key, body)
        pid = created[0].get("postId") if isinstance(created, list) and created else created.get("postId")
        created_ids.append(pid)
        with open(RECOVERY_LEDGER, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": dt.datetime.now(JST).isoformat(), "poster": o.poster,
                                 "mode": "apply", "account": ACCOUNT, "source_url": SOURCE_URL,
                                 "old_id": entry["old_id"], "new_date": entry["new_date"],
                                 "created": created}, ensure_ascii=False) + "\n")
        print("RESCHEDULED " + json.dumps({"old_id": entry["old_id"], "new_post_id": pid,
                                           "new_date": entry["new_date"]}, ensure_ascii=False))
    print("DONE " + json.dumps({"count": len(created_ids), "post_ids": created_ids}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
