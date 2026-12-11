#!/usr/bin/env python3
"""Deterministic LinkedIn presence poster for @daisuke-narita.

Why this exists (T1211-0000-SNSRECOVERY-DAISUKENARIT): the account is judged by the SNS
watchdog as PRESENCE:72 (>=1 PUBLISHED post/72h, on-demand rail). It has no per-slot
scheduler, so for three incidents in a row the only recovery was a manual `postiz_post.py`
handoff to 参謀, and nobody ran it inside 72h. The watchdog then re-fired the same task.
This script removes the manual hop: the already-installed box cron
(`5 11,13,15,17,19 ... tiktok_daily.py --claim --push --poster grok-sanbo`) calls it, so the
presence post lands without a human or an unexecuted handoff. The post-gate is unchanged
(owner + POST-CLAIM + holds + hard safety + duplicate checks all still run inside
postiz_post.py); this script only decides whether a post is owed and records the evidence.

  python3 team/scripts/linkedin_presence.py --poster grok-sanbo [--dry-run] [--push]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import tiktok_post as tp  # key/req/resolve helpers, same as postiz_post.py

QUEUE = os.path.join(ROOT, "team", "distribution", "linkedin", "linkedin-queue.json")
ACCOUNT = "@daisuke-narita"
PLATFORM = "linkedin"
POSTIZ_POST = os.path.join(HERE, "postiz_post.py")
POST_LOG = os.path.join(ROOT, "marketing", "POST-LOG.csv")
ACTIVITY = os.path.join(ROOT, "team", "ACTIVITY.md")
JST = dt.timezone(dt.timedelta(hours=9))

# Keep in sync with sns_posting_watchdog.PRESENCE_PROFILES["daisuke-narita"] (the test pins it).
SLA_H = 24  # RULE MEDIA-REQUIRED-SOCIAL + 成田さん t5044u 2026-12-11: LinkedIn on a daily loop (was 72h presence)
# Winner-sourced reference URL from team/distribution/POSTING-SCHEDULE.md (CADENCE-FROM-WINNERS).
DEFAULT_SOURCE_URL = (
    "https://www.linkedin.com/posts/marclouvion_you-can-now-see-hourly-revenue-in-trustmrr-"
    "activity-7392542110601842688-cwjF"
)


def now_jst() -> dt.datetime:
    return dt.datetime.now(JST)


def parse_dt(value):
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def latest_published(posts, iid):
    best = None
    for p in posts or []:
        if (p.get("integration") or {}).get("id") != iid:
            continue
        if str(p.get("state", "")).upper() != "PUBLISHED":
            continue
        t = parse_dt(p.get("publishDate"))
        if t and (best is None or t > best):
            best = t
    return best


def needs_post(posts, iid, now, sla_h=SLA_H):
    """(owed, latest_published_dt, age_h). No post in the read window = owed."""
    latest = latest_published(posts, iid)
    if latest is None:
        return True, None, None
    age_h = (now - latest).total_seconds() / 3600.0
    return age_h >= sla_h, latest, age_h


def next_item(items):
    """The next unused draft that carries media. posted_at is enough even when Postiz returned no public URL.

    RULE MEDIA-REQUIRED-SOCIAL: a draft with no media[] (video preferred, else image) is never posted.
    """
    for it in items:
        if it.get("posted_url") or it.get("posted_at"):
            continue
        if not it.get("media"):
            continue
        return it
    return None


def record_posted(item, url, at_iso, postiz_id=""):
    item["posted_url"] = url if (url or "").startswith("https://www.linkedin.com/") else None
    item["posted_at"] = at_iso
    if postiz_id:
        item["postiz_post_id"] = postiz_id
    return item


def fetch_posts(key, days=5):
    end = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)
    start = end - dt.timedelta(days=days)
    q = ("startDate=" + start.strftime("%Y-%m-%dT%H:%M:%SZ")
         + "&endDate=" + end.strftime("%Y-%m-%dT%H:%M:%SZ"))
    data = tp.req("GET", "/posts?" + q, key)
    if isinstance(data, dict):
        return data.get("posts") or []
    return data or []


def normalise(text):
    return " ".join((text or "").split())


def readback(key, iid, caption, deadline_s=90, interval_s=10):
    """Return the PUBLISHED post dict whose caption matches, polling Postiz (never trust the CLI)."""
    target = normalise(caption)
    end = time.time() + deadline_s
    while True:
        for p in fetch_posts(key, days=1):
            if (p.get("integration") or {}).get("id") != iid:
                continue
            if str(p.get("state", "")).upper() != "PUBLISHED":
                continue
            if normalise(p.get("content")) == target:
                return p
        if time.time() >= end:
            return None
        time.sleep(interval_s)


def append_post_log(item, url, stamp):
    fields = ["date_jst", "platform", "account", "post_url", "topic", "calendar_hook",
              "impr_24h", "impr_72h", "likes", "reposts", "replies", "follows",
              "median_30", "score", "verdict"]
    row = {f: "" for f in fields}
    row.update({
        "date_jst": stamp,
        "platform": PLATFORM,
        "account": "Daisuke Narita",
        "post_url": url,
        "topic": item["id"],
        "calendar_hook": "automated presence (tiktok_daily cron)",
        "verdict": "published via team/scripts/linkedin_presence.py; metrics TODO",
    })
    need_header = not os.path.isfile(POST_LOG) or os.path.getsize(POST_LOG) == 0
    with open(POST_LOG, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        if need_header:
            w.writeheader()
        w.writerow(row)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--poster", default="grok-sanbo")
    a.add_argument("--push", action="store_true", help="commit + push queue/ACTIVITY/POST-LOG")
    a.add_argument("--force", action="store_true", help="post even if a post is inside the SLA")
    args = a.parse_args()

    queue = json.load(open(QUEUE, encoding="utf-8"))
    items = queue.get("items") or []
    key = tp.postiz_key()
    owner, iid = tp.resolve(PLATFORM, ACCOUNT)
    if owner != args.poster:
        print(f"BLOCKED: {PLATFORM}:{ACCOUNT} owned by {owner}, not {args.poster}")
        return 2

    if not args.force:
        owed, latest, age_h = needs_post(fetch_posts(key), iid, dt.datetime.now(dt.timezone.utc))
        if not owed:
            print(f"SKIP linkedin:{ACCOUNT}: last post {age_h:.2f}h ago < {SLA_H}h SLA")
            return 0
        print(f"OWED linkedin:{ACCOUNT}: age={('never' if age_h is None else f'{age_h:.2f}h')} >= {SLA_H}h")

    item = next_item(items)
    if item is None:
        print(f"BLOCKED: no unpublished draft WITH media[] (video/image) in {QUEUE} — add stock; text-only is forbidden (RULE MEDIA-REQUIRED-SOCIAL)")
        return 2

    cap = os.path.join(ROOT, "work-tmp", f"li-cap-{item['id']}.txt")
    os.makedirs(os.path.dirname(cap), exist_ok=True)
    open(cap, "w", encoding="utf-8").write(item["body"].strip() + "\n")

    cmd = [sys.executable, POSTIZ_POST, "--platform", PLATFORM, "--account", ACCOUNT,
           "--caption-file", cap, "--source-url", item.get("source_url") or DEFAULT_SOURCE_URL,
           "--poster", args.poster, "--media", *[os.path.join(ROOT, m) for m in item["media"]]]
    if args.dry_run:
        cmd.append("--dry-run")
    print("RUN", item["id"])
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(res.stdout)
    sys.stderr.write(res.stderr)
    if res.returncode != 0:
        print(f"FAILED {item['id']} rc={res.returncode}")
        return 2
    if args.dry_run:
        return 0

    post = readback(key, iid, item["body"])
    if not post:
        print(f"BLOCKED {item['id']}: post submitted but no PUBLISHED post read back within SLA; "
              "queue left unmarked so the next API read decides (no blind retry)")
        return 4
    url = post.get("releaseURL") or ""
    postiz_id = post.get("id") or ""
    stamp = now_jst().strftime("%Y-%m-%d %H:%M")
    record_posted(item, url, now_jst().isoformat(), postiz_id)
    with open(QUEUE, "w", encoding="utf-8") as fh:
        json.dump(queue, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    append_post_log(item, url, stamp)
    with open(ACTIVITY, "a", encoding="utf-8") as fh:
        fh.write(f"- {stamp} JST | @{args.poster} | POSTED | linkedin:{queue['account']} — {item['id']}"
                 f"（Postiz `{postiz_id}`）。{url or 'URL not returned by Postiz; recorded posted_at'} "
                 f"。loop: team/scripts/linkedin_presence.py | {url}\n")
    print(f"POSTED {item['id']} postiz={postiz_id} url={url or '(none)'}")

    if args.push:
        import tiktok_daily as td
        if not td.push(f"{args.poster}: LinkedIn presence post {item['id']}"):
            print("BLOCKED: evidence push failed — the post is live but posted_at is not on main, "
                  "so the next API read still prevents a duplicate")
            return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
