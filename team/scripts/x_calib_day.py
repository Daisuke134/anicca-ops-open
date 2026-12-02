#!/usr/bin/env python3
"""x_calib_day.py — build a day's raw posts JSON and score it, raw vs calibrated.

One command for the daily @diceai0 pre-sim calibration (T1201-2132-PRESIM-BIAS-SHIFT):
  1. read the day's post IDs from marketing/POST-LOG.csv (both row shapes)
  2. read live views/likes from the public fxtwitter status projection (no X bearer needed)
  3. write files/eval/presim/raw-<MMDD>-posts.json
  4. optionally run x_presim.calib_report with the preregistered log-offset, writing
     files/eval/presim/calib-<MMDD>.json with `raw` and `calibrated` blocks.

No secret, no login, no human step: POST-LOG.csv is in the repo and fxtwitter is public.

Usage
  x_calib_day.py --date 2026-12-02
  x_calib_day.py --date 2026-12-02 --calibrated --calib-from files/eval/presim/calib-1201.json \
                 --report-out files/eval/presim/calib-1202.json
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_presim

JST = datetime.timezone(datetime.timedelta(hours=9))
COMPACT_TS = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d[x\d] JST$')
LEGACY_TS = re.compile(r'^(\d{4}-\d{2}-\d{2})$')
STATUS_ID = re.compile(r'/status/(\d+)')
TWEET_ID = re.compile(r'^\d{15,20}$')
FXTW = 'https://api.fxtwitter.com/status/{id}'


def _is_diceai0(account):
    return (account or '').lstrip('@') == 'diceai0'


def post_ids_for_day(post_log, day):
    """Ordered unique numeric post IDs for @diceai0 X posts stamped on `day` (JST).

    Understands both POST-LOG.csv row shapes:
      compact `YYYY-MM-DD HH:Mx JST,<kind>,<copy>,<lang>,<id>,...`
      legacy  `YYYY-MM-DD,<HH:MM|x>,<account>,...,https://x.com/<acct>/status/<id>,...`
    """
    ids = []
    try:
        with open(post_log, newline='', encoding='utf-8', errors='replace') as fh:
            rows = list(__import__('csv').reader(fh))
    except OSError:
        return ids
    for row in rows:
        if not row:
            continue
        head = row[0].strip()
        m = COMPACT_TS.match(head)
        if m:
            if m.group(1) != day:
                continue
            # The copy column can contain a comma ("$2,188"), so a fixed index is unsafe.
            # The tweet id is the one bare 15-20 digit field after the timestamp.
            for cell in row[1:]:
                if TWEET_ID.match(cell.strip()):
                    ids.append(cell.strip())
                    break
            continue
        m = LEGACY_TS.match(head)
        if m and m.group(1) == day and len(row) >= 3:
            # legacy rows: `YYYY-MM-DD,HH:MM,<account>,...` (older: `YYYY-MM-DD,HH:MM,x,<account>,...`)
            if not any(_is_diceai0(cell) for cell in row[1:5]):
                continue
            for cell in row[1:]:
                sid = STATUS_ID.search(cell or '')
                if sid:
                    ids.append(sid.group(1))
                    break
    seen = set(); out = []
    for i in ids:
        if i not in seen:
            seen.add(i); out.append(i)
    return out


def parse_status(payload, fallback_id=''):
    """Normalise one fxtwitter response body into a raw post dict."""
    tw = payload.get('tweet', payload) if isinstance(payload, dict) else {}
    return dict(id=str(tw.get('id', fallback_id)),
                text=tw.get('text', '') or '',
                created_at=tw.get('created_at', '') or '',
                created_ts=tw.get('created_timestamp'),
                lang=tw.get('lang', '') or '',
                views=tw.get('views', 0),
                likes=tw.get('likes', 0),
                replies=tw.get('replies', 0),
                retweets=tw.get('retweets', 0),
                quotes=tw.get('quotes', 0),
                bookmarks=tw.get('bookmarks', 0))


def fetch_status(post_id, opener=urllib.request.urlopen, timeout=20):
    req = urllib.request.Request(FXTW.format(id=post_id), headers={'User-Agent': 'anicca-presim/1.0'})
    with opener(req, timeout=timeout) as resp:
        return parse_status(json.loads(resp.read().decode('utf-8')), fallback_id=str(post_id))


def _created_dt(s):
    """Created time from created_timestamp (epoch) or created_at (ISO or RFC 2822)."""
    ts = s.get('created_ts')
    try:
        if ts not in (None, ''):
            return datetime.datetime.fromtimestamp(float(ts), datetime.timezone.utc)
    except (TypeError, ValueError, OSError):
        pass
    raw = str(s.get('created_at') or '').strip()
    if not raw:
        return None
    try:
        dt = datetime.datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except ValueError:
        try:
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def _age_hours(s, now):
    dt = _created_dt(s)
    return None if dt is None else round((now - dt).total_seconds() / 3600, 3)


def build_posts(statuses, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    posts = []
    for s in statuses:
        if not s or s.get('views') in (None, ''):
            continue
        p = dict(s)
        p['age'] = _age_hours(s, now)
        posts.append(p)
    return posts


def main(argv=None):
    ap = argparse.ArgumentParser(description='score a day of @diceai0 posts, raw vs calibrated')
    ap.add_argument('--date', required=True, help='JST day, YYYY-MM-DD')
    ap.add_argument('--marketing-dir', default=os.path.join(x_presim.ROOT, 'marketing'))
    ap.add_argument('--post-log', help='override POST-LOG.csv path')
    ap.add_argument('--out', help='raw posts JSON (default files/eval/presim/raw-<MMDD>-posts.json)')
    ap.add_argument('--min-age-h', type=float, default=3.0)
    ap.add_argument('--calibrated', action='store_true')
    ap.add_argument('--calib-from', help='calib JSON to fit the offset')
    ap.add_argument('--offset', type=float)
    ap.add_argument('--report-out', help='calib JSON to write (enables calib_report)')
    ap.add_argument('--no-fetch', action='store_true', help='only list the day\'s post IDs')
    a = ap.parse_args(argv)

    day = a.date
    mmdd = day[5:7] + day[8:10]
    post_log = a.post_log or os.path.join(a.marketing_dir, 'POST-LOG.csv')
    out = a.out or os.path.join(x_presim.ROOT, 'files/eval/presim', f'raw-{mmdd}-posts.json')

    ids = post_ids_for_day(post_log, day)
    if a.no_fetch:
        print(json.dumps(dict(date=day, n=len(ids), ids=ids)))
        return 0

    statuses = []
    for pid in ids:
        try:
            statuses.append(fetch_status(pid))
        except Exception as e:  # network/parse: report and skip, never fabricate
            print(f'[x_calib_day] skip {pid}: {type(e).__name__}', file=sys.stderr)
    posts = build_posts(statuses)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(dict(fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       date=day, posts=posts), fh, ensure_ascii=False, indent=1)
    print(f'wrote {out} ({len(posts)} posts of {len(ids)} ids)')

    if a.report_out:
        off = None
        if a.offset is not None:
            off = float(a.offset)
        elif a.calibrated:
            src = a.calib_from or x_presim.DEFAULT_CALIB
            rows = x_presim.load_calib_rows(src)
            if not rows:
                sys.exit(f'x_calib_day: no calib rows in {src}')
            off = x_presim.log_offset(rows)
        rep = x_presim.calib_report(out, out_path=a.report_out, min_age_h=a.min_age_h, offset=off)
        keys = ('n', 'mae_log', 'ece') + (('raw', 'calibrated') if off is not None else ())
        print(json.dumps({k: rep[k] for k in keys}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
