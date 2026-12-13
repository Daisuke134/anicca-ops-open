#!/usr/bin/env python3
"""Automated readback for the clone-experiment posts (T1213-1545-CLONE-READBACK-BENCH).

Copies the OpenAI evaluation best practice "automate + log every run, same metric"
(https://developers.openai.com/api/docs/guides/evaluation-best-practices): instead of a human
reading the clone Postiz post ids by hand, this one command reads the same metric every run and
logs it to team/metrics/clone-readback.json as {id, channel, age_h, views, likes, read_at}.

Selection (deterministic, offline):
  * post ids come from team/metrics/postiz-posts.jsonl (the authoritative publish ledger; only the
    `postId` fields, so integration ids are never mistaken for post ids);
  * an id is a clone post when its full id, or its 9-char truncated prefix, appears in a
    team/metrics/*CLONE*.md file (the 12/12 re-clones are written there as `cmxjt3zfg 232, cmxjt46hb 306`);
  * channel + scheduled publish time are resolved from the same ledger.

Live mode GETs Postiz GET /public/v1/analytics/post/{id} with the ONE secret key
(~/dev/shm/anicca-secrets/postiz by default, same path the tracking/post_readback.py uses; the key
is never printed). `--dry` does the selection with 0 network so the acceptance check runs offline.

usage: python3 team/scripts/clone_readback.py [--dry]
"""
import datetime
import glob
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
METRICS_DIR = os.environ.get("OPEN_METRICS_DIR", os.path.join(ROOT, "team", "metrics"))
LEDGER = os.path.join(METRICS_DIR, "postiz-posts.jsonl")
CLONE_GLOB = os.path.join(METRICS_DIR, "*CLONE*.md")
OUT = os.path.join(METRICS_DIR, "clone-readback.json")
SECRETS = os.environ.get("OPEN_SECRETS_DIR", "/dev/shm/anicca-secrets")
API = "https://api.postiz.com/public/v1/analytics/post/"
JST = datetime.timezone(datetime.timedelta(hours=9))
# a truncated reference such as `cmxjt3zfg` is the first 9 chars of the full cuid
PREFIX_LEN = 9


def load_ledger(path=LEDGER):
    """postId -> {platform, account, schedule}. Only dict-shaped `postiz[]` entries with a
    postId are taken, so a Postiz integration id can never masquerade as a post id."""
    out = {}
    try:
        fh = open(path, encoding="utf-8")
    except FileNotFoundError:
        return out
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            for p in obj.get("postiz", []) or []:
                if isinstance(p, dict) and p.get("postId"):
                    out[p["postId"]] = {
                        "platform": obj.get("platform") or "",
                        "account": obj.get("account") or "",
                        "schedule": obj.get("schedule") or obj.get("at") or "",
                    }
    return out


def _appears(pid, text):
    """True when the full id, or its truncated 9-char prefix, stands on its own in the text.
    Word boundaries keep an integration id (not a ledger post id) and a longer cuid from matching."""
    if re.search(r"(?<![A-Za-z0-9])" + re.escape(pid) + r"(?![A-Za-z0-9])", text):
        return True
    prefix = pid[:PREFIX_LEN]
    if len(pid) > len(prefix):
        return bool(re.search(r"(?<![A-Za-z0-9])" + re.escape(prefix) + r"(?![A-Za-z0-9])", text))
    return False


def parse_clone_ids(ledger, text):
    """The clone-experiment post ids: ledger postIds referenced (full or truncated) in the CLONE notes."""
    return sorted({pid for pid in ledger if _appears(pid, text)})


def load_clone_text(globpat=CLONE_GLOB):
    text = ""
    for f in sorted(glob.glob(globpat)):
        try:
            with open(f, encoding="utf-8") as fh:
                text += fh.read() + "\n"
        except OSError:
            continue
    return text


def postiz_key():
    key = os.environ.get("POSTIZ_API_KEY", "").strip()
    if key:
        return key
    for name in ("postiz", "postiz-main", "postiz.key"):
        try:
            with open(os.path.join(SECRETS, name), encoding="utf-8") as fh:
                parts = fh.read().split()
                if parts:
                    return parts[0]
        except OSError:
            continue
    return ""


def parse_analytics(payload):
    """Postiz analytics is [{label, data:[{date,total}]}]. Lifetime value = last point's total.
    views prefers the `views` label, falls back to `impressions`."""
    views = likes = None
    for row in payload or []:
        if not isinstance(row, dict):
            continue
        label = str(row.get("label", "")).lower()
        total = None
        points = row.get("data") or []
        if points:
            try:
                total = int(float(points[-1].get("total")))
            except (TypeError, ValueError):
                total = None
        if label in ("views", "impressions") and views is None:
            views = total
        elif label == "likes" and likes is None:
            likes = total
    return {"views": views, "likes": likes}


def fetch_analytics(pid, key):
    req = urllib.request.Request(API + pid, headers={"Authorization": key, "User-Agent": "anicca-metrics"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return parse_analytics(json.load(resp))


def age_hours(schedule, now):
    if not schedule:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(schedule).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return round((now - dt.astimezone(JST)).total_seconds() / 3600, 1)


def build_records(ids, ledger, analytics_fn, now):
    read_at = now.strftime("%Y-%m-%d %H:%M JST")
    records = []
    for pid in ids:
        meta = ledger.get(pid, {})
        channel = (" ".join(x for x in (meta.get("platform"), meta.get("account")) if x)).strip() or "unknown"
        rec = {
            "id": pid,
            "channel": channel,
            "age_h": age_hours(meta.get("schedule"), now),
            "views": None,
            "likes": None,
            "read_at": read_at,
        }
        try:
            a = analytics_fn(pid)
            rec["views"] = a.get("views")
            rec["likes"] = a.get("likes")
        except Exception as exc:  # one bad post must not sink the run
            rec["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
        records.append(rec)
    return records


def main(argv):
    dry = "--dry" in argv or "--dry-run" in argv
    now = datetime.datetime.now(JST)
    ledger = load_ledger()
    ids = parse_clone_ids(ledger, load_clone_text())

    if dry:
        by_platform = {}
        for pid in ids:
            p = ledger[pid].get("platform") or "?"
            by_platform[p] = by_platform.get(p, 0) + 1
        print(f"DRY ids={len(ids)} by_platform={by_platform} (no network, nothing written)")
        for pid in ids:
            m = ledger[pid]
            print(f"  {pid} {m.get('platform')} {m.get('account')} sched={m.get('schedule')}")
        return 0

    key = postiz_key()
    if not key:
        print("RESULT error=no_postiz_key (set POSTIZ_API_KEY or the postiz secret)", file=sys.stderr)
        return 2

    records = build_records(ids, ledger, lambda pid: fetch_analytics(pid, key), now)
    doc = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": "team/metrics/*CLONE*.md + team/metrics/postiz-posts.jsonl",
        "metric": "views,likes per clone post (Postiz /public/v1/analytics/post/{id})",
        "count": len(records),
        "posts": records,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    read_ok = sum(1 for r in records if "error" not in r)
    with_views = sum(1 for r in records if r.get("views") is not None)
    print(f"RESULT ids_read={read_ok}/{len(records)} with_views={with_views} out={OUT}")
    for r in records:
        print(f"  {r['id']} {r['channel']} age_h={r['age_h']} views={r['views']} likes={r['likes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
