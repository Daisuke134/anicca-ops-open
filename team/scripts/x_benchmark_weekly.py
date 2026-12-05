#!/usr/bin/env python3
"""Weekly X reach benchmark: median impressions/post for 2 owned + 3 peer accounts.

Impressions source: FxTwitter public API (no login, no paid key) — the same
`views` field that X API calls `impression_count`. Reads are per-post
(`/status/<id>`) for owned accounts (URLs come from marketing/POST-LOG.csv) and
per-profile (`/2/profile/<handle>/statuses`) for peers.

These counts are cumulative-since-post, so a median over a fixed trailing
window is a cohort comparison, not an hourly-normalised one. Peers also get
more lifetime on older posts; we flag that in the output.

Usage:
  python3 team/scripts/x_benchmark_weekly.py --days 7 [--json OUT] [--md OUT]

Never prints secrets. Writes only aggregate medians + per-post samples.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FX = "https://api.fxtwitter.com"
UA = {"User-Agent": "anicca-agent/1.0 (+weekly-x-benchmark)"}
OWNED = ["diceai0", "selawmqt"]
PEERS = ["levelsio", "tibo_maker", "tdinh_me"]
PAGINATION_FLOOR = None


def fetch(path, attempts=4):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(FX + path, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.load(r), None
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 404:
                time.sleep(1.5 * (i + 1))
                continue
            return None, last
        except Exception as e:  # noqa: BLE001
            last = type(e).__name__
            time.sleep(1.5 * (i + 1))
    return None, last


def parse_ts(s):
    # FxTwitter: "Fri Dec 04 11:37:57 +0000 2026"
    try:
        return datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y")
    except Exception:  # noqa: BLE001
        return None


def in_window(dt, start, end):
    return dt is not None and start <= dt <= end


def owned_urls(handle):
    """Return [(id, url)] for one owned account from POST-LOG.csv."""
    out = []
    path = os.path.join(REPO, "marketing", "POST-LOG.csv")
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) < 4:
                continue
            for cell in row:
                m = re.search(r"x\.com/" + re.escape(handle) + r"/status/(\d+)", cell)
                if m:
                    out.append((m.group(1), f"https://x.com/{handle}/status/{m.group(1)}"))
    # dedupe preserving order
    seen, uniq = set(), []
    for tid, url in out:
        if tid not in seen:
            seen.add(tid)
            uniq.append((tid, url))
    return uniq


def read_post(handle, tid):
    d, err = fetch(f"/{handle}/status/{tid}")
    if not d:
        return None, err
    st = d.get("tweet") or d.get("status") or {}
    return st, None


def read_profile_statuses(handle, max_pages=6):
    """Page backwards with cursor_bottom until older than the window or pages run out."""
    items, err = [], None
    cursor = None
    for _ in range(max_pages):
        path = f"/2/profile/{handle}/statuses"
        if cursor:
            path += "?cursor_bottom=" + urllib.parse.quote(cursor)
        d, err = fetch(path)
        if not d:
            break
        res = d.get("results", [])
        if not res:
            break
        items.extend(r.get("status", r) for r in res)
        cursor = (d.get("cursor") or {}).get("bottom")
        if not cursor:
            break
        oldest = min((parse_ts(r.get("status", r).get("created_at", ""))
                      for r in res if parse_ts(r.get("status", r).get("created_at", ""))),
                     default=None)
        if oldest and oldest < PAGINATION_FLOOR:
            break
    return items, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--asof", default=None, help="ISO time in JST; default now")
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()

    if args.asof:
        end = datetime.fromisoformat(args.asof).replace(tzinfo=JST)
    else:
        end = datetime.now(JST)
    start = end - timedelta(days=args.days)
    global PAGINATION_FLOOR
    PAGINATION_FLOOR = start

    report = {"window_start_jst": start.isoformat(), "window_end_jst": end.isoformat(),
              "accounts": {}}

    # Owned accounts: per-post reads from logged URLs (parallel, reply-flagged)
    for h in OWNED:
        urls = owned_urls(h)

        def one(item):
            tid, url = item
            st, err = read_post(h, tid)
            return tid, url, st, err

        views_all, views_orig, used, errs = [], [], [], []
        with ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(one, urls))
        for tid, url, st, err in results:
            if not st:
                errs.append(f"{tid}:{err}")
                continue
            dt = parse_ts(st.get("created_at", ""))
            if not in_window(dt, start, end):
                continue
            v = st.get("views")
            if not isinstance(v, int):
                continue
            is_reply = bool(st.get("replying_to") or st.get("replying_to_status"))
            views_all.append(v)
            if not is_reply:
                views_orig.append(v)
            used.append({"id": tid, "created_at": st.get("created_at"),
                         "views": v, "likes": st.get("likes"), "reply": is_reply,
                         "url": st.get("url", url)})
        med = statistics.median(views_all) if views_all else None
        med_o = statistics.median(views_orig) if views_orig else None
        report["accounts"][h] = {
            "owned": True, "n": len(views_all), "median_views": med,
            "n_originals": len(views_orig), "median_views_originals": med_o,
            "posts_in_log_total": len(urls), "read_errors": errs[:5],
            "read_error_count": len(errs), "sample": used}

    # Peers: profile statuses endpoint
    for h in PEERS:
        items, err = read_profile_statuses(h)
        views_all, views_orig, used = [], [], []
        for st in items:
            dt = parse_ts(st.get("created_at", ""))
            if not in_window(dt, start, end):
                continue
            author = ((st.get("author") or {}).get("screen_name") or "").lower()
            if author and author != h.lower():
                continue  # skip retweeted other-author posts
            v = st.get("views")
            if not isinstance(v, int):
                continue
            is_reply = bool(st.get("replying_to") or st.get("replying_to_status"))
            views_all.append(v)
            if not is_reply:
                views_orig.append(v)
            used.append({"id": str(st.get("id", "")).split("/")[-1],
                         "created_at": st.get("created_at"), "views": v,
                         "likes": st.get("likes"), "reply": is_reply,
                         "url": st.get("url")})
        med = statistics.median(views_all) if views_all else None
        med_o = statistics.median(views_orig) if views_orig else None
        report["accounts"][h] = {
            "owned": False, "n": len(views_all), "median_views": med,
            "n_originals": len(views_orig), "median_views_originals": med_o,
            "statuses_returned": len(items), "read_error": err,
            "sample": used}

    if args.json:
        with open(args.json, "w") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "sample"}
                      for k, v in report["accounts"].items()},
                     ensure_ascii=False, indent=2))
    if args.md:
        lines = [f"# raw weekly X benchmark {start.date()} .. {end.date()} JST", ""]
        for h, d in report["accounts"].items():
            lines.append(f"## @{h} n={d['n']} median={d['median_views']}")
            for p in d["sample"]:
                lines.append(f"- {p['created_at']} views={p['views']} likes={p['likes']} {p.get('url','')}")
            lines.append("")
        with open(args.md, "w") as f:
            f.write("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
