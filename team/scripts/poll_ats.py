#!/usr/bin/env python3
"""Poll the free ATS feeds the gig-scout actually watches, and measure job-age.

Why this exists (T1201-0935-BP-GIGS-MISS, registry row 14): the applications ledger
records only *when we bid* — 0 of 235 bid rows carry a job-post time — so "median
job-age at bid" was UNKNOWN. The Lever and Greenhouse board APIs are public, keyless,
free and deterministic, and they DO carry the real posting time (Lever `createdAt`
epoch-ms, Greenhouse `first_published` ISO-8601). Polling them on the 5-minute loop
we already run turns job-age into a measured number on the first pass.

Feed: team/client-work/ats-feed.jsonl — append-only, one line per (board,id), written
the first time we see a posting, so a `git merge=union` never drops a row and
`first_seen` is the true detection time. No secrets, no login, no browser.

Usage:
    python3 team/scripts/poll_ats.py poll            # fetch boards, append new rows
    python3 team/scripts/poll_ats.py stats [--json]  # median job-age from the feed
    python3 team/scripts/poll_ats.py poll --stats

Exit codes: 0 ok, 1 every board failed (feed untouched).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FEED_REL = "team/client-work/ats-feed.jsonl"

# Every poll appends one line here, so the *detection cadence* (the interval between
# scans) is measurable — `first_seen` alone only records inserts, so re-polling the
# same postings added no evidence and the 2.5-min half-interval stayed an estimate.
# Default is a host-local log (like /var/tmp/anicca-health) so a 5-min poll does not
# churn main; override with --ticks or ATS_TICKS.
TICKS_PATH = Path(os.environ.get("ATS_TICKS", "/var/tmp/anicca-ats/ticks.jsonl"))

# Only the boards our scout and applications.csv actually touch. Add a board only
# with a real company slug that returns 200 *and* gig-domain titles; never a guess.
# Broadening attempted 2026-12-02 (T1201-GIGS-R3-MISS) and deliberately not applied:
# appen is 200 and fresher (n=17, median 8.3 d, 11.8 % <=7 d) but 0 titles match
# trainer|annotation|evaluation|freelance|rater, and scaleai/labelbox/turing/invisible/
# prolific are 200 but full-time careers; mercor/micro1/meridial/alignerr/outlier/
# welo/opentrain/oneforma 404 on both APIs. A fresher career board would make a
# gig-age median look better while measuring the wrong population.
BOARDS = [
    {"board": "weloglobal", "kind": "lever"},
    {"board": "agency", "kind": "greenhouse"},
]

LEVER_URL = "https://api.lever.co/v0/postings/{board}?mode=json"
GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"
TIMEOUT_S = 25


def _get_json(url: str) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "anicca-gig-scout/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read().decode("utf-8"))


def _iso(epoch_s: float) -> str:
    return datetime.fromtimestamp(epoch_s, tz=timezone.utc).isoformat()


def parse_lever(board: str, payload: list) -> list[dict]:
    out = []
    for j in payload or []:
        ts = j.get("createdAt")
        if not ts:
            continue
        out.append(
            {
                "board": board,
                "source": "lever",
                "id": str(j.get("id") or j.get("hostedUrl") or j.get("text")),
                "title": j.get("text"),
                "location": (j.get("categories") or {}).get("location"),
                "created_at": _iso(ts / 1000.0),
                "url": j.get("hostedUrl"),
            }
        )
    return out


def parse_greenhouse(board: str, payload: dict) -> list[dict]:
    out = []
    for j in (payload or {}).get("jobs", []):
        ts = j.get("first_published") or j.get("updated_at")
        if not ts:
            continue
        out.append(
            {
                "board": board,
                "source": "greenhouse",
                "id": str(j.get("id")),
                "title": j.get("title"),
                "location": (j.get("location") or {}).get("name"),
                "created_at": ts,
                "url": j.get("absolute_url"),
            }
        )
    return out


def fetch_board(board: str, kind: str) -> list[dict]:
    if kind == "lever":
        return parse_lever(board, _get_json(LEVER_URL.format(board=board)))
    if kind == "greenhouse":
        return parse_greenhouse(board, _get_json(GREENHOUSE_URL.format(board=board)))
    raise ValueError(f"unknown board kind {kind!r}")


def load_feed(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _parse_iso(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def record_tick(path: Path, row: dict) -> None:
    """Append one line per poll so the scan interval is measurable, not estimated."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_ticks(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def tick_stats(path: Path) -> dict:
    """Measured detection cadence from the per-poll tick log."""
    stamps = sorted(t for t in (r.get("ts_epoch") for r in load_ticks(path))
                    if isinstance(t, (int, float)))
    gaps_min = [(b - a) / 60.0 for a, b in zip(stamps, stamps[1:])]
    return {
        "ticks": len(stamps),
        "gaps_min": [round(g, 1) for g in gaps_min],
        "median_gap_min": round(statistics.median(gaps_min), 1) if gaps_min else None,
        "max_gap_min": round(max(gaps_min), 1) if gaps_min else None,
        "half_interval_min": round(statistics.median(gaps_min) / 2.0, 2) if gaps_min else None,
        "first": _iso(stamps[0]) if stamps else None,
        "last": _iso(stamps[-1]) if stamps else None,
    }


def poll(feed: Path, ticks: Path | None = None) -> dict:
    existing = load_feed(feed)
    seen = {(r.get("board"), r.get("id")) for r in existing}
    now = time.time()
    fetched_at = _iso(now)
    new_rows, per_board, failed = [], {}, []
    for b in BOARDS:
        try:
            postings = fetch_board(b["board"], b["kind"])
        except Exception as e:  # network / shape — never crash the tick
            failed.append({"board": b["board"], "error": f"{type(e).__name__}: {e}"[:160]})
            continue
        added = 0
        for p in postings:
            key = (p["board"], p["id"])
            if key in seen:
                continue
            seen.add(key)
            p["first_seen"] = fetched_at
            new_rows.append(p)
            added += 1
        per_board[b["board"]] = {"returned": len(postings), "new": added}
    if new_rows:
        feed.parent.mkdir(parents=True, exist_ok=True)
        with feed.open("a", encoding="utf-8") as fh:
            for r in new_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    result = {
        "fetched_at": fetched_at,
        "boards": per_board,
        "new_rows": len(new_rows),
        "failed": failed,
        "feed_total": len(existing) + len(new_rows),
    }
    if ticks is not None and per_board:  # a tick that reached ≥1 board is real evidence
        record_tick(ticks, {"ts_epoch": now, "ts": fetched_at,
                            "new_rows": len(new_rows), "boards_ok": len(per_board),
                            "boards_failed": len(failed)})
        result["tick_recorded"] = str(ticks)
    return result


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def summarize(rows: list[dict], now: float | None = None) -> dict:
    """Job-age = first_seen - created_at (days), i.e. how old a posting already was
    the first time our scan saw it. Also reports the fresh-posting share so a
    median over a stale long-tail open pool is not mistaken for new-job latency."""
    now = now or time.time()
    ages, fresh_24h, fresh_7d = [], 0, 0
    by_board: dict[str, list[float]] = {}
    for r in rows:
        try:
            created = _parse_iso(r["created_at"])
            seen = _parse_iso(r["first_seen"])
        except Exception:
            continue
        age_h = (seen - created) / 3600.0
        if age_h < 0:
            continue
        ages.append(age_h)
        by_board.setdefault(r.get("board", "?"), []).append(age_h)
        if now - created <= 86400:
            fresh_24h += 1
        if now - created <= 7 * 86400:
            fresh_7d += 1
    ages.sort()
    n = len(ages)
    out = {
        "n": n,
        "median_age_hours": round(statistics.median(ages), 2) if n else None,
        "mean_age_hours": round(statistics.fmean(ages), 2) if n else None,
        "p25_hours": round(_quantile(ages, 0.25), 2) if n else None,
        "p75_hours": round(_quantile(ages, 0.75), 2) if n else None,
        "fresh_posted_within_24h": fresh_24h,
        "fresh_posted_within_7d": fresh_7d,
        "pct_posted_within_7d": round(100.0 * fresh_7d / n, 1) if n else None,
        "by_board_median_hours": {
            b: round(statistics.median(v), 2) for b, v in sorted(by_board.items()) if v
        },
    }
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Poll free ATS feeds and measure job-age")
    ap.add_argument("cmd", choices=["poll", "stats", "ticks"])
    ap.add_argument("--feed", default=FEED_REL)
    ap.add_argument("--ticks", default=str(TICKS_PATH), help="per-poll tick log (default host-local)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--stats", action="store_true", help="with poll: print stats after")
    a = ap.parse_args(argv)
    feed = Path(a.feed)
    ticks = Path(a.ticks)

    if a.cmd == "poll":
        res = poll(feed, ticks=ticks)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["new_rows"] and res["failed"] and not res["boards"]:
            return 1
        if a.stats:
            print(json.dumps(summarize(load_feed(feed)), ensure_ascii=False, indent=2))
        return 0

    if a.cmd == "ticks":
        t = tick_stats(ticks)
        if a.json:
            print(json.dumps(t, ensure_ascii=False, indent=2))
        else:
            print(f"ticks={t['ticks']}  median gap={t['median_gap_min']} min  "
                  f"max={t['max_gap_min']} min  half-interval={t['half_interval_min']} min")
            print(f"gaps min: {t['gaps_min']}")
        return 0

    s = summarize(load_feed(feed))
    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print(f"n={s['n']}  median job-age at first scan = {s['median_age_hours']} h "
              f"(p25 {s['p25_hours']} / p75 {s['p75_hours']})")
        print(f"posted within 24h: {s['fresh_posted_within_24h']}  "
              f"within 7d: {s['fresh_posted_within_7d']} ({s['pct_posted_within_7d']}%)")
        print(f"by board median h: {s['by_board_median_hours']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
