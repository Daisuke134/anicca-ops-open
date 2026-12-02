#!/usr/bin/env python3
"""Exit 1 if any of the next 2 JST days has fewer than 2 queued YouTube items.

Reads team/distribution/direct-queue.json and counts items with
status == "queued" and a YouTube platform, grouped by their JST due date.
The window is the current JST day and the following JST day.
"""
import argparse, datetime as dt, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
QUEUE = os.path.join(ROOT, "team/distribution/direct-queue.json")
JST = dt.timezone(dt.timedelta(hours=9))
YT_PLATFORMS = {"youtube", "yt"}
MIN_PER_DAY = 2
DAYS_AHEAD = 2
DATE_FMT = "%Y-%m-%d %H:%M"


def due_day(item):
    """JST calendar date an item is due, or None if unparseable."""
    try:
        return dt.datetime.strptime(item["due_jst"], DATE_FMT).date()
    except Exception:
        return None


def queued_yt_counts(items, now):
    """Map each of the next DAYS_AHEAD JST days to its queued yt item count."""
    today = now.astimezone(JST).date()
    days = [today + dt.timedelta(days=n) for n in range(1, DAYS_AHEAD + 1)]
    counts = {d: 0 for d in days}
    for it in items:
        if it.get("status") != "queued" or it.get("platform") not in YT_PLATFORMS:
            continue
        d = due_day(it)
        if d in counts:
            counts[d] += 1
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--queue", default=QUEUE, help="path to direct-queue.json")
    ap.add_argument("--now", help="override 'now' as ISO datetime (for tests)")
    args = ap.parse_args(argv)
    try:
        with open(args.queue) as fh:
            items = json.load(fh).get("items", [])
    except Exception as e:
        print(f"check_queue_volume: cannot read queue {args.queue}: {e}", file=sys.stderr)
        return 1
    now = dt.datetime.fromisoformat(args.now) if args.now else dt.datetime.now(JST)
    counts = queued_yt_counts(items, now)
    bad = False
    for d in sorted(counts):
        ok = counts[d] >= MIN_PER_DAY
        bad |= not ok
        print(f"{d.isoformat()}: {counts[d]} queued yt items ({'OK' if ok else 'LOW'})")
    if bad:
        print(f"FAIL: need >= {MIN_PER_DAY} queued yt items per day", file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
