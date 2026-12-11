#!/usr/bin/env python3
"""Post one @selawmqt X post through the Postiz public API, headless (no browser).

Why (T1210-0717-CC-PRO, 2026-12-10): `x-selawmqt-posting` (team/LOOPS.md #13) sat in
team/benchmark/recurring-jobs.csv as `interface=browser`, yet @selawmqt is the one X account
that already has a live Postiz integration (`cmt4l2jld031tqp0y8qtyo983`, identifier `x`,
disabled=false). Nothing in the repo could post an `x` channel through Postiz:
`postiz_post.py` only accepts youtube/linkedin/tiktok/instagram, and `tiktok_post.py` builds
tiktok settings. So the job fell back to the box browser. This script closes that gap with the
documented X settings schema (https://docs.postiz.com/public-api/providers/x):

    {"__type": "x", "who_can_reply_post": "everyone", "community": "",
     "made_with_ai": false, "paid_partnership": false}

It reuses the tested helpers in tiktok_post.py (secret store key, post-gate-owners resolve,
disabled/error-storm guards, guard_postiz) and never prints secrets.

@diceai0 stays browser-only on purpose (x_post_exact.py CDP path): it has no Postiz integration
id and its exact-text contract is a different job. This script is for @selawmqt only.

Usage
  # offline plan (0 HTTP): prints the exact payload, no key read
  python3 team/scripts/postiz_x_post.py --caption-file /tmp/post.txt \
      --source-url https://x.com/<winner>/status/<id> --dry-run

  # read-only health of the integration (no post)
  python3 team/scripts/postiz_x_post.py --verify-integration

  # live (gate first: owner + POST-CLAIM + holds + X dedup/ct lint), then POST /posts
  python3 team/scripts/postiz_x_post.py --caption-file F --source-url U

Exit codes: 0 ok; 2 post-gate refused; 3 blocked (owner/disabled/empty); 4 integration not enabled.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tiktok_post as tp  # noqa: E402  (postiz_key, resolve, req, disabled/storm guards)

API = tp.API  # https://api.postiz.com/public/v1
LEDGER = os.path.join(ROOT, "team", "metrics", "postiz-x-posts.jsonl")
JST = dt.timezone(dt.timedelta(hours=9))
ACCOUNT = "@selawmqt"
WHO_CAN_REPLY = ("everyone", "following", "mentionedUsers", "subscribers", "verified")


def build_x_payload(iid: str, content: str, *, schedule: str = "", who_can_reply: str = "everyone", medias=None) -> dict:
    """Pure, offline. The exact Postiz /posts body for an X text post (docs schema)."""
    if not (content or "").strip():
        raise ValueError("empty content")
    if who_can_reply not in WHO_CAN_REPLY:
        raise ValueError(f"who_can_reply must be one of {WHO_CAN_REPLY}")
    # `date` is required by the Postiz schema even for type=now (400 without it)
    date = schedule or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    settings = {"__type": "x", "who_can_reply_post": who_can_reply, "community": "",
                "made_with_ai": False, "paid_partnership": False}
    return {"type": "schedule" if schedule else "now", "date": date, "shortLink": False, "tags": [],
            "posts": [{"integration": {"id": iid},
                       "value": [{"content": content.strip(), "image": list(medias or [])}],
                       "settings": settings}]}


def recent_ledger_duplicate(account: str, content: str, days: int = 7) -> str | None:
    """Refuse the same caption logged for this account in the last N days (same rule as tiktok_post)."""
    if not os.path.exists(LEDGER):
        return None
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    want = re.sub(r"\s+", " ", content.strip())
    with open(LEDGER, encoding="utf-8") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except Exception:
                continue
            if row.get("account") != account:
                continue
            try:
                at = dt.datetime.fromisoformat(row.get("at", ""))
            except Exception:
                continue
            if at >= cutoff and re.sub(r"\s+", " ", str(row.get("caption", "")).strip()) == want:
                return row.get("at", "?")
    return None


def verify_integration(account: str, iid: str) -> int:
    """Read-only GET /integrations: prove the channel is X and enabled. Prints non-secret fields only."""
    key = tp.postiz_key()
    data = tp.req("GET", "/integrations", key)
    handle = account.lstrip("@").lower()
    match = None
    for i in data:
        if i.get("id") == iid or str(i.get("profile", "")).lower() == handle:
            match = i
            break
    out = {"found": bool(match)}
    if match:
        out.update({"id": match.get("id"), "name": match.get("name"),
                    "identifier": match.get("identifier"), "disabled": match.get("disabled"),
                    "profile": match.get("profile")})
    print("RESULT " + json.dumps(out, ensure_ascii=False))
    if not match or match.get("disabled"):
        return 4
    return 0


def main() -> int:
    a = argparse.ArgumentParser(description="Post one X post through Postiz (headless, @selawmqt).")
    a.add_argument("--account", default=ACCOUNT)
    a.add_argument("--caption-file")
    a.add_argument("--text")
    a.add_argument("--source-url", default="")
    a.add_argument("--poster", default="x-operator")
    a.add_argument("--schedule", default="", help="ISO8601 in the future; empty = post now")
    a.add_argument("--who-can-reply", default="everyone", choices=WHO_CAN_REPLY)
    a.add_argument("--media", nargs="*", default=[], help="video (preferred) or image file(s); REQUIRED: RULE MEDIA-REQUIRED-SOCIAL forbids text-only posts")
    a.add_argument("--allow-duplicate", action="store_true")
    a.add_argument("--refresh-integrations", action="store_true")
    a.add_argument("--verify-integration", action="store_true", help="read-only channel health, no post")
    a.add_argument("--dry-run", action="store_true", help="print the payload; 0 HTTP writes")
    a.add_argument("--json", action="store_true")
    args = a.parse_args()

    account = args.account if args.account.startswith("@") else "@" + args.account
    owner, iid = tp.resolve("x", account)

    if args.verify_integration:
        return verify_integration(account, iid)

    if args.caption_file:
        content = open(args.caption_file, encoding="utf-8").read().strip()
    else:
        content = (args.text or "").strip()
    if not content:
        raise SystemExit("BLOCKED: empty caption (--caption-file or --text)")
    if not re.match(r"^https?://", args.source_url or ""):
        raise SystemExit("BLOCKED: --source-url must be the cited winner/original URL (post-gate requires it)")

    if owner != args.poster:
        raise SystemExit(f"BLOCKED: x:{account} is owned by {owner}, not {args.poster}")
    if not args.allow_duplicate:
        dup = recent_ledger_duplicate(account, content)
        if dup:
            raise SystemExit(f"BLOCKED: duplicate caption already logged for {account} within 7d ({dup}); pass --allow-duplicate to override")

    if not args.media:
        raise SystemExit("BLOCKED: RULE MEDIA-REQUIRED-SOCIAL: --media (video preferred, else image) is required; text-only X posts are forbidden")
    medias = []
    if not args.dry_run:
        mkey = tp.postiz_key()
        for m in args.media:
            tp.prepare_media(m, photo=False)
            up = tp.upload(mkey, m, photo=not m.lower().endswith((".mp4", ".mov")))
            medias.append({"id": up.get("id"), "path": up.get("path")})
    else:
        medias = [{"id": "dry-run", "path": m} for m in args.media]
    payload = build_x_payload(iid, content, schedule=args.schedule, who_can_reply=args.who_can_reply, medias=medias)
    receipt = {"at": dt.datetime.now(JST).isoformat(), "poster": args.poster, "account": account,
               "integration": iid, "source_url": args.source_url, "caption": content}

    if args.dry_run:
        print(json.dumps({**receipt, "dry_run": True, "payload": payload}, ensure_ascii=False, indent=1))
        return 0

    key = tp.postiz_key()
    if tp.disabled_in_postiz(key, iid, refresh=args.refresh_integrations):
        raise SystemExit(f"BLOCKED: x:{account} ({iid}) is disabled in Postiz; re-enable the channel first")
    if not os.environ.get("POSTIZ_ERROR_STORM_OVERRIDE"):
        storm = tp.recent_error_storm(key, iid)
        if storm:
            raise SystemExit(f"BLOCKED: x:{account} ({iid}) has {storm} consecutive ERROR posts in 24h and 0 success "
                             "(likely disabled/expired token); fix + reconnect first")

    # gate #1: CLI pre-check (owner + POST-CLAIM + holds + X dedup/ct lint), without burning the intent lock
    gate_cmd = [sys.executable, tp.GATE, "--poster", args.poster, "--platform", "x",
                "--account", account, "--action", "schedule" if args.schedule else "create",
                "--source-url", args.source_url, "--text-file", args.caption_file or _write_tmp(content)]
    env = dict(os.environ)
    env["POST_GATE_INTENTS"] = os.path.join(ROOT, "work-tmp", f"post-gate-intents-x-{os.getpid()}.jsonl")
    print("gate:", " ".join(gate_cmd[-6:]))
    if subprocess.run(gate_cmd, cwd=ROOT, env=env).returncode != 0:
        return 2

    # gate #2: library guard, immediately before the provider call
    os.environ["ANICCA_POSTER"] = args.poster
    os.environ["ANICCA_SOURCE_URL"] = args.source_url
    import post_gate  # noqa: E402

    body = json.dumps(payload).encode()
    post_gate.guard_postiz("POST", API + "/posts", body)
    try:
        created = tp.req("POST", "/posts", key, body, {"Content-Type": "application/json"})
    except OSError as exc:
        created = tp._readback_published(key, iid, content)
        if not created:
            raise SystemExit(f"BLOCKED: POST /posts failed ({type(exc).__name__}: {exc}) and no matching "
                             "PUBLISHED post was found on read-back; not retrying to avoid a duplicate")

    receipt["postiz"] = created
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(receipt, ensure_ascii=False) + "\n")
    post_id = created[0].get("postId") if isinstance(created, list) and created else created
    print("POSTED_OR_SCHEDULED " + json.dumps({"id": post_id, "integration": iid, "ledger": LEDGER},
                                              ensure_ascii=False))
    return 0


def _write_tmp(content: str) -> str:
    path = os.path.join(ROOT, "work-tmp", f"postiz-x-body-{os.getpid()}.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


if __name__ == "__main__":
    sys.exit(main())
