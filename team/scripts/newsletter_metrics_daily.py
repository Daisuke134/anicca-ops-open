#!/usr/bin/env python3
"""newsletter_metrics_daily.py - daily STRATEGY M8 report line.

The count itself is recorded by metrics/collect_all.py (distribution.newsletter_subscribers
+ newsletter_prev + newsletter_delta). This script reads that freshly-written snapshot,
prints the M8 line, and with --activity appends one SHARE line to team/ACTIVITY.md so
subscriber growth is tracked automatically by the daily metrics run.

If collect_all.py could not read the source, the reason is in the snapshot "gaps".
Usage: newsletter_metrics_daily.py [--activity] [--team /workspace/team]
Exit 0 when a count was recorded, 1 otherwise (never estimates).
"""
import argparse
import datetime as dt
import json
import os
import sys

JST = dt.timezone(dt.timedelta(hours=9))
COUNT_URL = 'https://aniccaai.com/.netlify/functions/lm-newsletter-signup?action=count'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--team', default=os.environ.get('TEAM_DIR', '/workspace/team'))
    ap.add_argument('--activity', action='store_true', help='append a SHARE line to team/ACTIVITY.md')
    args = ap.parse_args(argv)

    latest_path = os.path.join(args.team, 'metrics', 'snapshots', 'latest.json')
    try:
        with open(latest_path) as f:
            latest = json.load(f)
    except Exception as e:
        print(f'M8 newsletter subscribers: no snapshot ({type(e).__name__}: {e})')
        return 1

    dist = latest.get('distribution') or {}
    count = dist.get('newsletter_subscribers')
    if count is None:
        why = next((g.get('why') for g in latest.get('gaps', []) if 'Newsletter subscribers' in g.get('item', '')), 'not recorded')
        print(f'M8 newsletter subscribers: unreadable in snapshot ({why})')
        return 1

    prev = dist.get('newsletter_prev')
    d = dist.get('newsletter_delta')
    arrow = 'none' if d is None else (f'+{d}' if d >= 0 else str(d))
    line = (f'M8 newsletter subscribers = {count} '
            f'(prev {prev}, change {arrow}) {COUNT_URL}')
    print(line)

    if args.activity:
        now = dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M JST')
        with open(os.path.join(args.team, 'ACTIVITY.md'), 'a') as f:
            f.write(f'- {now} | @metrics | SHARE | {line}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
