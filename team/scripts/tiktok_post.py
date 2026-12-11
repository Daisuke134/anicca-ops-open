#!/usr/bin/env python3
"""Post one TikTok via the hosted Postiz API, behind the hard post-gate.

Owner: opencode (team/ACCOUNT-OWNERS.md, 2026-11-27 t4384u). Muse is no longer the TikTok poster.
Every call must carry a cited winner source URL (成田さん 2026-11-11).

Flow (fails closed):
  1. resolve the integration id from the ```post-gate-owners``` block in team/ACCOUNT-OWNERS.md
     (tiktok | @handle | owner | integration_id) and refuse if the owner is not --poster
  2. run team/scripts/post-gate.py  (owner + winner source + open POST-CLAIM in team/CLAIMS.md + holds)
  3. upload the media to /public/v1/upload
  4. create the post at /public/v1/posts through post_gate.guard_postiz (second gate, same rules)
  5. append a receipt to team/metrics/tiktok-posts.jsonl

Examples:
  python3 team/scripts/tiktok_post.py --account @aniccaaffirmation \
      --media assets/demo-videos/anicca-demo-living-home-2026-11-19.mp4 \
      --caption-file work-tmp/caption.txt \
      --source-url https://www.instagram.com/reel/DKAZBgAIw24/ \
      --title "Affirmations that change on their own, all day"
  # schedule instead of publish now:
  ... --schedule 2026-11-28T03:30:00.000Z
  # verify everything without publishing:
  ... --dry-run

Never prints secrets. Reads the hosted Postiz key through secret.py.
"""
from __future__ import annotations

import argparse
import io
import time
import datetime as dt
import json
import os
import re
import subprocess
import sys
import uuid
import urllib.error
import urllib.parse
import urllib.request

MAX_PHOTO_BYTES = 20 * 1024 * 1024  # TikTok Content Posting API photo limit (20 MB)
DEFAULT_CACHE_TTL = 300  # 5 min: 10-channel Team plan can evict channels quickly

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
API = "https://api.postiz.com/public/v1"
OWNERS = os.path.join(ROOT, "docs", "company-state", "ACCOUNT-OWNERS.md")
if not os.path.exists(OWNERS):  # moved by #1365 (PR #1441); old path for stale checkouts
    OWNERS = os.path.join(ROOT, "team", "ACCOUNT-OWNERS.md")
GATE = os.path.join(HERE, "post-gate.py")
LEDGER = os.path.join(ROOT, "team", "metrics", "tiktok-posts.jsonl")
JST = dt.timezone(dt.timedelta(hours=9))


def postiz_key() -> str:
    result = subprocess.run(
        [sys.executable, os.path.join(HERE, "secret.py"), "get", "postiz"],
        cwd=ROOT, capture_output=True, text=True,
    )
    key = result.stdout.strip()
    if result.returncode or not key:
        raise SystemExit("BLOCKED: hosted Postiz key unavailable via secret.py")
    return key


def owners_block() -> list[list[str]]:
    text = open(OWNERS, encoding="utf-8").read()
    m = re.search(r"```post-gate-owners\n(.*?)```", text, re.S)
    if not m:
        raise SystemExit("BLOCKED: post-gate-owners block not found in team/ACCOUNT-OWNERS.md")
    rows = []
    for line in m.group(1).splitlines():
        # strip inline comments the same way post_gate.load_owners does: an owner/integration id
        # with a trailing `# ...` note (e.g. `| cmt4l2jd... # sole publisher since ...`) must parse
        # to the bare id, not the id plus prose (T1210-0717-CC-PRO: @selawmqt was unreachable).
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        rows.append([c.strip() for c in line.split("|")])
    return rows


def resolve(platform: str, account: str) -> tuple[str, str]:
    """Return (owner, integration_id) for platform:@handle, most specific row wins."""
    best = None
    for row in owners_block():
        if len(row) < 3 or row[0] != platform:
            continue
        if row[1] in ("*", account):
            best = row
    if not best:
        raise SystemExit(f"BLOCKED: {platform}:{account} is not in the post-gate-owners block")
    owner = best[2]
    iid = best[3] if len(best) > 3 else ""
    if not iid:
        raise SystemExit(f"BLOCKED: no integration id for {platform}:{account}")
    return owner, iid


def req(method: str, path: str, key: str, data: bytes | None = None, headers: dict | None = None):
    r = urllib.request.Request(API + path, data=data, method=method,
                               headers={"Authorization": key, **(headers or {})})
    with urllib.request.urlopen(r, timeout=300) as resp:
        return json.loads(resp.read().decode() or "{}")


def _readback_published(key: str, iid: str, caption: str, *, hours: int = 2):
    """Uncertain-submit read-back (T1209-1300-SNSRECOVERY-ANICCASLIDES). After a POST /posts
    error (client read timeout / connection reset) the server may already have created the post.
    Return a Postiz-shaped [{"postId": ...}] if a PUBLISHED post for this integration with this
    exact caption exists recently, else None. Callers must NOT blind-retry on None (that would
    post the same creative twice); the 2026-12-09 15:05 run created strong5 but reported FAILED,
    which left it unrecorded and would have been re-posted on the next retry slot."""
    now = dt.datetime.now(dt.timezone.utc)
    q = urllib.parse.urlencode({
        "startDate": (now - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endDate": (now + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    try:
        data = req("GET", "/posts?" + q, key)
    except Exception:
        return None
    posts = data.get("posts") if isinstance(data, dict) else (data if isinstance(data, list) else [])
    norm = re.sub(r"\s+", " ", (caption or "").strip())
    for p in posts or []:
        if not isinstance(p, dict):
            continue
        if (p.get("integration") or {}).get("id") != iid:
            continue
        if str(p.get("state", "")).upper() != "PUBLISHED":
            continue
        if re.sub(r"\s+", " ", (p.get("content") or "").strip()) != norm:
            continue
        return [{"postId": p.get("id"), "integration": iid, "releaseId": p.get("releaseId")}]
    return None


def prepare_media(path: str, *, photo: bool = False) -> tuple[str, str, bytes]:
    """Validate and normalize local media for Postiz / TikTok Content Posting API.

    TikTok photo posts (PULL_FROM_URL) only support JPEG and WebP (max 20 MB);
    uploading raw PNG bytes (or labeling PNG as image/jpeg) triggers
    'Failed to pull photo from URL, please check the URL'. Convert any non-JPEG/WebP
    photo (e.g. PNG/RGBA) in-memory to true RGB JPEG before uploading.
    """
    if not path or not os.path.isfile(path):
        raise SystemExit(f"BLOCKED: media file not found: {path}")
    with open(path, "rb") as fh:
        blob = fh.read()
    if not blob:
        raise SystemExit(f"BLOCKED: media file is empty (0 bytes): {path}")

    ext = (os.path.splitext(path)[1] or "").lower()
    if not photo and ext in (".mp4", ".mov"):
        ctype = "video/mp4" if ext == ".mp4" else "video/quicktime"
        return f"upload{ext}", ctype, blob

    is_image_ext = ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff")
    if photo or is_image_ext:
        try:
            from PIL import Image  # noqa: PLC0415
            with Image.open(io.BytesIO(blob)) as im:
                fmt = (im.format or "").upper()
                if fmt == "JPEG":
                    out_ext, ctype, out_bytes = ".jpg", "image/jpeg", blob
                elif fmt == "WEBP":
                    out_ext, ctype, out_bytes = ".webp", "image/webp", blob
                else:
                    buf = io.BytesIO()
                    rgb = im.convert("RGB") if im.mode != "RGB" else im
                    rgb.save(buf, format="JPEG", quality=92, optimize=True)
                    out_ext, ctype, out_bytes = ".jpg", "image/jpeg", buf.getvalue()
        except Exception as exc:
            raise SystemExit(f"BLOCKED: invalid photo media {path}: {exc}") from exc
        if len(out_bytes) > MAX_PHOTO_BYTES:
            raise SystemExit(f"BLOCKED: photo {path} exceeds TikTok 20 MB limit ({len(out_bytes)} bytes)")
        return f"upload{out_ext}", ctype, out_bytes

    if not ext:
        ext = ".mp4"
    return f"upload{ext}", "application/octet-stream", blob


def upload(key: str, path: str, *, photo: bool = False, attempts: int = 3, backoff: float = 5.0) -> dict:
    filename, ctype, blob = prepare_media(path, photo=photo)
    bnd = uuid.uuid4().hex
    body = (f"--{bnd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n").encode() + blob + f"\r\n--{bnd}--\r\n".encode()
    # 2026-12-09 T1209-1215-SNSRECOVERY-ANICCASLIDES: Postiz /upload over a shared network can hang
    # past the 300 s socket timeout (a real transient: the other 9 accounts in the same 11:05 run
    # uploaded fine). The upload is idempotent (it only stores media; the post is created later), so a
    # bounded retry turns a one-off hang into a success instead of a MISSING slot for the whole day.
    last = None
    for attempt in range(attempts):
        try:
            up = req("POST", "/upload", key, body, {"Content-Type": f"multipart/form-data; boundary={bnd}"})
            break
        except (TimeoutError, ConnectionError, urllib.error.URLError) as exc:
            last = exc
            if attempt + 1 < attempts:
                time.sleep(backoff)
    else:
        raise SystemExit(f"BLOCKED: Postiz /upload failed after {attempts} attempts for {path}: {last}")
    if not isinstance(up, dict) or not up.get("id") or not str(up.get("path") or "").startswith("https://"):
        raise SystemExit(f"BLOCKED: Postiz /upload returned incomplete media payload for {path}: {up}")
    return up


def disabled_in_postiz(key: str, iid: str, *, refresh: bool = False) -> bool:
    """2026-11-29 参謀 (t4411u): 10 of the 7-day TikTok 'empty error' failures were posts sent to @obou_anicca
    after Postiz disabled that channel (11/25). Refuse disabled channels. Integrations list is cached briefly
    in work-tmp/ (default 300s via POSTIZ_CACHE_TTL) because the team shares a 30 req/h Postiz limit."""
    cache = os.path.join(ROOT, "work-tmp", "postiz-integrations-cache.json")
    ttl = int(os.environ.get("POSTIZ_CACHE_TTL", str(DEFAULT_CACHE_TTL)))
    data = None
    if not refresh:
        try:
            if time.time() - os.path.getmtime(cache) < ttl:
                data = json.load(open(cache))
        except Exception:
            data = None
    if data is None:
        data = req("GET", "/integrations", key)
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        json.dump([{"id": i.get("id"), "profile": i.get("profile"), "disabled": i.get("disabled")} for i in data],
                  open(cache, "w"))
    return any(i.get("id") == iid and i.get("disabled") for i in data)


def recent_ledger_duplicate(account: str, caption: str, *, days: int = 7, ledger_path: str = LEDGER) -> str | None:
    """Return prior Postiz postId if exact (account, caption) was logged within `days` in tiktok-posts.jsonl."""
    if not os.path.isfile(ledger_path):
        return None
    norm = re.sub(r"\s+", " ", (caption or "").strip())
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("account") != account:
                continue
            if re.sub(r"\s+", " ", (rec.get("caption") or "").strip()) != norm:
                continue
            try:
                when = dt.datetime.fromisoformat(rec.get("at", "")).astimezone(dt.timezone.utc)
            except Exception:
                continue
            if when >= cutoff:
                pz = rec.get("postiz")
                if isinstance(pz, list) and pz and isinstance(pz[0], dict):
                    return str(pz[0].get("postId") or "logged")
                return "logged"
    return None


def recent_error_storm(key: str, iid: str, *, n: int = 3, window_h: int = 24) -> int:
    """Count the posts to `iid` in the last `window_h` hours when they are ALL in state ERROR and there
    are at least `n` of them; else 0.

    2026-12-05 T1203-0940-OBOU-TIKTOK-ERR: a channel disabled in Postiz keeps returning an empty error
    (`error: null`), and every scheduled post to it lands in ERROR without publishing. A loop that keeps
    firing 3-5/day produced 16+ error rows and 0 successes over a week. Before a poster adds another row,
    this reads one Postiz /posts window and refuses when the account is in a live error storm. Because the
    window is short (24h) and only counts >= n, a channel that is fixed / re-enabled recovers on the next
    attempt (old errors fall outside the window, or a PUBLISHED row breaks the all-ERROR streak). Override
    with POSTIZ_ERROR_STORM_OVERRIDE=1 after a confirmed fix."""
    import urllib.parse  # noqa: PLC0415
    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(hours=window_h)
    query = urllib.parse.urlencode({"startDate": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    "endDate": now.strftime("%Y-%m-%dT%H:%M:%SZ")})
    data = req("GET", "/posts?" + query, key)
    posts = data.get("posts", data) if isinstance(data, dict) else data
    mine = [p for p in posts if (p.get("integration") or {}).get("id") == iid]
    if len(mine) < n:
        return 0
    return len(mine) if all((p.get("state") or "") == "ERROR" for p in mine) else 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--account", required=True, help="@handle of the TikTok account")
    a.add_argument("--media", required=True, nargs="+", help="video (.mp4) or 1+ image paths")
    a.add_argument("--caption-file", required=True)
    a.add_argument("--source-url", required=True, help="cited winner original (https://...)")
    a.add_argument("--title", default="", help="TikTok title field (optional)")
    a.add_argument("--poster", default="opencode")
    a.add_argument("--schedule", default="", help="ISO datetime; omit to publish now")
    a.add_argument("--cover-ms", type=int, default=0, help="cover frame at N ms into the video")
    a.add_argument("--photo", action="store_true", help="photo/carousel post (sets autoAddMusic=yes)")
    a.add_argument("--allow-duplicate", action="store_true", help="bypass 7-day local ledger exact-caption dedup")
    a.add_argument("--refresh-integrations", action="store_true", help="bypass Postiz integrations cache")
    a.add_argument("--dry-run", action="store_true")
    args = a.parse_args()

    platform = "tiktok"
    account = args.account if args.account.startswith("@") else "@" + args.account
    caption = open(args.caption_file, encoding="utf-8").read().strip()
    if not caption:
        raise SystemExit("BLOCKED: empty caption")
    if not re.match(r"^https?://", args.source_url or ""):
        raise SystemExit("BLOCKED: --source-url must be the cited winner original URL")
    if not args.allow_duplicate:
        dup = recent_ledger_duplicate(account, caption)
        if dup:
            raise SystemExit(f"BLOCKED: duplicate caption already logged for {account} within 7d ({dup}); pass --allow-duplicate to override")
    for path in args.media:
        prepare_media(path, photo=args.photo)  # fail closed on missing/corrupt/oversize media even in --dry-run

    owner, iid = resolve(platform, account)
    if owner != args.poster:
        raise SystemExit(f"BLOCKED: {platform}:{account} is owned by {owner}, not {args.poster}")
    if not args.dry_run and disabled_in_postiz(postiz_key(), iid, refresh=args.refresh_integrations):
        raise SystemExit(f"BLOCKED: {platform}:{account} ({iid}) is disabled in Postiz; re-enable the channel first (posts to it fail with an empty error)")
    # circuit breaker: stop re-firing into a channel whose last N posts in 24h are ALL errors (T1203-0940)
    if not args.dry_run and not os.environ.get("POSTIZ_ERROR_STORM_OVERRIDE"):
        storm = recent_error_storm(postiz_key(), iid)
        if storm:
            raise SystemExit(f"BLOCKED: {platform}:{account} ({iid}) has {storm} consecutive ERROR posts in the last 24h "
                             "and 0 success — a live error storm (likely disabled/expired token). Fix + reconnect first; "
                             "set POSTIZ_ERROR_STORM_OVERRIDE=1 only after a confirmed fix")

    # gate #1: CLI (reads claims/holds from GitHub main)
    gate_cmd = [sys.executable, GATE, "--poster", args.poster, "--platform", platform,
                "--account", account, "--action", "schedule" if args.schedule else "create",
                "--source-url", args.source_url, "--text-file", args.caption_file]
    print("gate:", " ".join(gate_cmd[-6:]))
    env = dict(os.environ)
    # The CLI gate is a pre-check: it must not burn the (f) 30-minute intent lock, or the real
    # guard_postiz call right after refuses the same text (2026-11-28 参謀: every post refused).
    # The lock is recorded once, by guard_postiz, immediately before the provider call.
    env["POST_GATE_INTENTS"] = os.path.join(ROOT, "work-tmp", f"post-gate-intents-precheck-{os.getpid()}.jsonl")
    if subprocess.run(gate_cmd, cwd=ROOT, env=env).returncode != 0:
        return 2

    settings = {"__type": "tiktok", "privacy_level": "PUBLIC_TO_EVERYONE", "duet": False,
                "stitch": False, "comment": True, "autoAddMusic": "yes" if args.photo else "no",
                "brand_content_toggle": False, "brand_organic_toggle": False,
                "content_posting_method": "DIRECT_POST"}
    if args.title:
        settings["title"] = args.title

    receipt = {"at": dt.datetime.now(JST).isoformat(), "poster": args.poster,
               "account": account, "integration": iid, "media": args.media,
               "source_url": args.source_url, "caption": caption}
    if args.dry_run:
        print(json.dumps({**receipt, "dry_run": True}, ensure_ascii=False, indent=1))
        return 0

    key = postiz_key()
    medias = []
    for path in args.media:
        up = upload(key, path, photo=args.photo)
        media = {"id": up.get("id"), "path": up.get("path")}
        if path.lower().endswith((".mp4", ".mov")) and args.cover_ms:
            media["thumbnailTimestamp"] = args.cover_ms
        medias.append(media)
    value = {"content": caption, "image": medias}
    # `date` is required by the Postiz schema even for type=now (400 without it)
    date = args.schedule or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    payload = {"type": "schedule" if args.schedule else "now", "date": date,
               "shortLink": False, "tags": [],
               "posts": [{"integration": {"id": iid}, "value": [value], "settings": settings}]}

    # gate #2: library guard, right before the provider call
    os.environ["ANICCA_POSTER"] = args.poster
    os.environ["ANICCA_SOURCE_URL"] = args.source_url
    sys.path.insert(0, HERE)
    import post_gate  # noqa: E402

    body = json.dumps(payload).encode()
    post_gate.guard_postiz("POST", API + "/posts", body)
    try:
        created = req("POST", "/posts", key, body, {"Content-Type": "application/json"})
    except OSError as exc:
        # The server may have created the post before the client read failed (uncertain submit).
        # Read it back and treat a caption match as success; never blind-retry (would duplicate).
        created = _readback_published(key, iid, caption)
        if not created:
            raise SystemExit(f"BLOCKED: POST /posts failed ({type(exc).__name__}: {exc}) and no matching "
                             f"PUBLISHED post was found on read-back; not retrying to avoid a duplicate")

    receipt.update({"uploads": [m["id"] for m in medias], "postiz": created})
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(receipt, ensure_ascii=False) + "\n")
    print("POSTED_OR_SCHEDULED " + json.dumps({"id": (created or [{}])[0].get("postId") if isinstance(created, list) else created,
                                              "integration": iid, "ledger": LEDGER}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
