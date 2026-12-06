#!/usr/bin/env python3
"""x_metrics_collector.py — restore + run the X-METRICS.csv collector.

Why this exists (T1207-0230-XMETRICS-RESTART):
  team/marketing/X-METRICS.csv stopped at 2026-12-01 because the x-operator
  "x-metrics-reader" loop (which used the `x` connector get_users_posts /
  getUsersPosts readback) stopped appending, yet the canonical impression
  snapshots (team/metrics/x/diceai0-originals-7d-*.json) kept being written.
  This tool rebuilds the CSV from the data that is actually measurable — no
  X bearer is on the box, so it reads the same public sources the team already
  trusts:

    * canonical snapshot files  team/metrics/x/diceai0-originals-7d-*.json
      (X API public_metrics originals, the getUsersPosts readback) — used for
      historical days the loop missed;
    * FxTwitter public API (no login, no paid key): /<handle> for followers,
      /2/profile/<handle>/statuses for the recent timeline. `views` == X
      impression_count, exactly the field x_calib_day.py / x_benchmark_weekly.py
      already use.

Rules:
  * Honest numbers only, as measured this run. A day/source we cannot read is
    reported as a gap (stderr + return), never filled with a guess.
  * Idempotent: re-running appends nothing that is already present (dedupe on
    account+post_id for post rows, account+date for profile rows).
  * Never prints secrets (there are none here).

CSV schema (unchanged from the existing file):
  date_jst,account,post_id,url,posted_at_jst,age_h,pillar,lang,format,
  impressions,likes,replies,reposts,quotes,bookmarks,followers

Usage examples
  # daily: append today's profile + most-recent-timeline originals for both
  python3 team/scripts/x_metrics_collector.py --live --days 1

  # backfill the missed window from snapshots + a bounded live timeline read
  python3 team/scripts/x_metrics_collector.py --backfill-from 2026-12-02 \
      --backfill-to 2026-12-07 --snapshots team/metrics/x --live
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV_PATH = os.path.join(ROOT, 'team', 'marketing', 'X-METRICS.csv')
SNAP_DIR = os.path.join(ROOT, 'team', 'metrics', 'x')
JST = dt.timezone(dt.timedelta(hours=9))
UTC = dt.timezone.utc
TW_EPOCH_MS = 1288834974657
FX = 'https://api.fxtwitter.com'
UA = {'User-Agent': 'anicca-xmetrics-reader/1.0 (+T1207-0230-XMETRICS-RESTART)'}
FIELDS = ['date_jst', 'account', 'post_id', 'url', 'posted_at_jst', 'age_h',
          'pillar', 'lang', 'format', 'impressions', 'likes', 'replies',
          'reposts', 'quotes', 'bookmarks', 'followers']

# Measured X followers per account per JST day, from team/metrics/accounts-snapshot-*.json
# (taken_at 09:3x JST) and team/metrics/x-followers.csv. 2026-12-07 is a live read.
KNOWN_FOLLOWERS = {
    ('diceai0', '2026-12-02'): 1887,
    ('diceai0', '2026-12-03'): 1908,
    ('diceai0', '2026-12-04'): 1911,
    ('diceai0', '2026-12-05'): 1943,
    ('diceai0', '2026-12-06'): 2004,
    ('selawmqt', '2026-12-02'): 12,
    ('selawmqt', '2026-12-03'): 12,
    ('selawmqt', '2026-12-04'): 12,
    ('selawmqt', '2026-12-05'): 12,
    ('selawmqt', '2026-12-06'): 12,
}


# ---------------------------------------------------------------- helpers
def jst_day(created_at_utc):
    """JST YYYY-MM-DD for a created_at (datetime aware UTC or ISO/RFC string)."""
    d = _parse_dt(created_at_utc)
    return None if d is None else d.astimezone(JST).strftime('%Y-%m-%d')


def _parse_dt(value):
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    raw = str(value or '').strip()
    if not raw:
        return None
    try:
        d = dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
        return d if d.tzinfo else d.replace(tzinfo=UTC)
    except ValueError:
        pass
    try:  # "Fri Dec 04 16:30:10 +0000 2026"
        return dt.datetime.strptime(raw, '%a %b %d %H:%M:%S %z %Y')
    except ValueError:
        return None


def _epoch(value):
    d = _parse_dt(value)
    return None if d is None else d.timestamp()


def snowflake_ts(pid):
    try:
        return dt.datetime.fromtimestamp(((int(pid) >> 22) + TW_EPOCH_MS) / 1000, tz=UTC)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- snapshot source
def _normalise_snapshot_record(rec, read_at_epoch):
    """Return a normalised post dict from either snapshot schema, or None."""
    pid = str(rec.get('id') or '').strip()
    if not pid:
        return None
    created = rec.get('created_at') or ''
    pm = rec.get('pm') or {}
    imp = rec.get('impressions')
    likes = rec.get('likes')
    if pm:
        imp = pm.get('impression_count', imp)
        likes = pm.get('like_count', likes)
        replies = pm.get('reply_count')
        reposts = pm.get('retweet_count')
        quotes = pm.get('quote_count')
        bookmarks = pm.get('bookmark_count')
    else:
        replies = rec.get('replies')
        reposts = rec.get('reposts')
        quotes = rec.get('quotes')
        bookmarks = rec.get('bookmarks')
    return dict(
        id=pid, created_at=created, impressions=_int(imp), likes=_int(likes),
        replies=_int(replies), reposts=_int(reposts), quotes=_int(quotes),
        bookmarks=_int(bookmarks), lang=(rec.get('lang') or 'unknown'),
        read_epoch=read_at_epoch,
        reply_to=(rec.get('replying_to') is not None),
        text=rec.get('text') or '',
    )


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def read_snapshots(snap_dir, since_day, until_day):
    """Union the canonical originals snapshots -> dict id -> best (max impressions)."""
    by_id = {}
    files = sorted(glob.glob(os.path.join(snap_dir, 'diceai0-originals-7d-*.json')))
    for path in files:
        try:
            read_epoch = os.path.getmtime(path)
        except OSError:
            continue
        try:
            data = json.load(open(path, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        records = data.get('posts', []) if isinstance(data, dict) else data
        for rec in records:
            norm = _normalise_snapshot_record(rec, read_epoch)
            if not norm:
                continue
            day = jst_day(norm['created_at']) or jst_day(snowflake_ts(norm['id']))
            if not day or day < since_day or day > until_day:
                continue
            norm['date_jst'] = day
            prev = by_id.get(norm['id'])
            # keep the snapshot that has measured the post longest (max impressions)
            if prev is None or (norm['impressions'] or 0) >= (prev['impressions'] or 0):
                by_id[norm['id']] = norm
    return by_id


# ---------------------------------------------------------------- fxtwitter live source
def _fetch(path, attempts=4, timeout=25):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(FX + path, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r), None
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code in (404, 429, 500, 502, 503):
                time.sleep(1.5 * (i + 1))
                continue
            return None, last
        except Exception as e:  # noqa: BLE001 - SSL/EOF/reset are all transient here
            last = type(e).__name__
            time.sleep(1.5 * (i + 1))
    return None, last


def read_followers(handle):
    d, err = _fetch('/' + handle)
    if not d:
        return None, err
    u = d.get('user') or {}
    f = u.get('followers')
    return (_int(f), None) if f is not None else (None, 'no followers field')


def read_post_id(handle, pid, now_epoch):
    """Read one post via the public status projection (used for days too deep to page)."""
    d, err = _fetch(f'/{handle}/status/{pid}')
    if not d:
        return None, err
    s = d.get('tweet') or d.get('status') or d
    if not s.get('id'):
        return None, 'no tweet'
    return dict(
        id=str(s.get('id')), created_at=s.get('created_at'),
        impressions=_int(s.get('views')), likes=_int(s.get('likes')),
        replies=_int(s.get('replies')), reposts=_int(s.get('retweets')),
        quotes=_int(s.get('quotes')), bookmarks=_int(s.get('bookmarks')),
        lang=(s.get('lang') or 'unknown'), read_epoch=now_epoch,
        reply_to=(s.get('replying_to') is not None),
        retweeted_by=(s.get('reposted_by') is not None), text=s.get('text') or '',
    ), None


def post_ids_from_post_log(post_log, days):
    """Ordered unique @diceai0 numeric post ids stamped on any of `days` (JST)."""
    import csv as _csv
    import re as _re
    ids, seen = [], set()
    try:
        rows = list(_csv.reader(open(post_log, encoding='utf-8', errors='replace')))
    except OSError:
        return ids
    for row in rows:
        if not row:
            continue
        head = (row[0] or '').strip()
        if not any(head.startswith(d) for d in days):
            continue
        for cell in row[1:]:
            m = _re.search(r'x\.com/diceai0/status/(\d+)', cell or '')
            pid = m.group(1) if m else ((cell or '').strip() if _re.match(r'^\d{15,20}$', (cell or '').strip()) else None)
            if pid and pid not in seen:
                seen.add(pid)
                ids.append(pid)
            if pid:
                break
    return ids


def read_timeline(handle, since_epoch, max_pages, now_epoch):
    out, err, cursor, pages, errs = [], None, None, 0, 0
    while pages < max_pages:
        path = f'/2/profile/{handle}/statuses'
        if cursor:
            # FxTwitter pages with `cursor=`; `cursor_bottom=` returns the SAME page (measured:
            # 900 reads → 20 unique). This was the silent truncation bug.
            path += '?cursor=' + urllib.parse.quote(cursor)
        d, e = _fetch(path)
        if not d:
            err = e
            errs += 1
            if errs >= 3:
                break
            continue
        errs = 0
        res = d.get('results') or []
        if not res:
            break
        pages += 1
        oldest = None
        for r in res:
            s = r.get('status', r)
            ce = _epoch(s.get('created_at'))
            if ce is None:
                continue
            if oldest is None or ce < oldest:
                oldest = ce
            if ce < since_epoch:
                continue
            pid = str(s.get('id') or '')
            if not pid:
                continue
            out.append(dict(
                id=pid, created_at=s.get('created_at'), impressions=_int(s.get('views')),
                likes=_int(s.get('likes')), replies=_int(s.get('replies')),
                reposts=_int(s.get('retweets')), quotes=_int(s.get('quotes')),
                bookmarks=_int(s.get('bookmarks')), lang=(s.get('lang') or 'unknown'),
                read_epoch=now_epoch, reply_to=(s.get('replying_to') is not None),
                retweeted_by=(s.get('reposted_by') is not None), text=s.get('text') or '',
            ))
        cursor = (d.get('cursor') or {}).get('bottom')
        if not cursor or (oldest is not None and oldest < since_epoch):
            break
        time.sleep(0.4)
    return out, err


# ---------------------------------------------------------------- row building
def _format(post):
    if post.get('retweeted_by'):
        return 'retweet'
    return 'reply' if post.get('reply_to') else 'original'


def build_post_row(post, followers):
    day = post.get('date_jst') or jst_day(post.get('created_at')) or jst_day(snowflake_ts(post['id']))
    created = _parse_dt(post.get('created_at')) or snowflake_ts(post['id'])
    read_epoch = post.get('read_epoch')
    age_h = ''
    if read_epoch is not None and created is not None:
        age_h = f'{max(0.0, (read_epoch - created.timestamp()) / 3600.0):.1f}'
    posted_at = created.astimezone(JST).strftime('%Y-%m-%d %H:%M') if created else ''
    fmt = _format(post)
    # A retweet is someone else's post: its views/likes are the ORIGINAL author's
    # reach, not @diceai0's. Log it with zeroed metrics (the historical convention:
    # rows `...,retweet,0,0,0,<orig reposts>,0,0,...`) so diceai0's reach is never inflated.
    if fmt == 'retweet':
        imp = likes = replies = reposts = quotes = bookmarks = None
    else:
        imp, likes, replies = post.get('impressions'), post.get('likes'), post.get('replies')
        reposts, quotes, bookmarks = post.get('reposts'), post.get('quotes'), post.get('bookmarks')
    return dict(
        date_jst=day, account=post['account'], post_id=post['id'],
        url=f"https://x.com/{post['account']}/status/{post['id']}",
        posted_at_jst=posted_at, age_h=age_h, pillar='unknown',
        lang=post.get('lang') or 'unknown', format=fmt,
        impressions=_s(imp), likes=_s(likes),
        replies=_s(replies), reposts=_s(reposts),
        quotes=_s(quotes), bookmarks=_s(bookmarks),
        followers=_s(followers),
    )


def build_profile_row(account, day, followers):
    return dict(date_jst=day, account=account, post_id='',
                url=f'https://x.com/{account}', posted_at_jst='', age_h='',
                pillar='', lang='', format='profile', impressions='', likes='',
                replies='', reposts='', quotes='', bookmarks='',
                followers=_s(followers))


def _s(v):
    return '' if v is None else str(v)


# ---------------------------------------------------------------- CSV io
def load_existing(path):
    have_post, have_profile_day = set(), set()
    if not os.path.exists(path):
        return have_post, have_profile_day
    with open(path, newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            acct = (r.get('account') or '').strip()
            pid = (r.get('post_id') or '').strip()
            if pid:
                have_post.add((acct, pid))
            if (r.get('format') or '') == 'profile':
                have_profile_day.add((acct, (r.get('date_jst') or '').strip()))
    return have_post, have_profile_day


def append_rows(path, rows):
    exists = os.path.exists(path)
    with open(path, 'a', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if not exists or os.path.getsize(path) == 0:
            w.writeheader()
        for r in rows:
            w.writerow(r)


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description='restore/run the X-METRICS.csv collector')
    ap.add_argument('--csv', default=CSV_PATH)
    ap.add_argument('--accounts', nargs='+', default=['diceai0', 'selawmqt'])
    ap.add_argument('--snapshots', default=None, help='dir of diceai0-originals-7d-*.json')
    ap.add_argument('--backfill-from', default=None, help='JST YYYY-MM-DD')
    ap.add_argument('--backfill-to', default=None, help='JST YYYY-MM-DD')
    ap.add_argument('--live', action='store_true', help='read current fxtwitter timeline + followers')
    ap.add_argument('--days', type=int, default=1, help='live window in days back from now')
    ap.add_argument('--live-since', default=None,
                    help='JST YYYY-MM-DD; start the live paging at this day 00:00 instead of --days')
    ap.add_argument('--max-pages', type=int, default=60)
    ap.add_argument('--per-day-cap', type=int, default=100,
                    help='keep at most N newest originals/day (matches the ~100/day log convention)')
    ap.add_argument('--read-ids', nargs='*', default=None,
                    help='read these specific post ids via the public status projection')
    ap.add_argument('--ids-from-post-log', default=None,
                    help='also read @diceai0 ids from POST-LOG.csv rows stamped in the window')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)

    now = dt.datetime.now(UTC)
    now_epoch = now.timestamp()
    today_jst = now.astimezone(JST).strftime('%Y-%m-%d')
    since_day = a.backfill_from or today_jst
    until_day = a.backfill_to or today_jst

    have_post, have_profile_day = load_existing(a.csv)
    followers_today = {}
    posts = {}  # id -> post (dedupe)

    # 1) historical originals from canonical snapshots
    if a.snapshots:
        snap = read_snapshots(a.snapshots, since_day, until_day)
        for pid, p in snap.items():
            p['account'] = 'diceai0'
            posts[pid] = p
        print(f'[collector] snapshots: {len(snap)} originals in {since_day}..{until_day}', file=sys.stderr)

    # 2) live fxtwitter read for the recent window
    if a.live:
        if a.live_since:
            live_since = dt.datetime.strptime(a.live_since, '%Y-%m-%d').replace(tzinfo=JST).timestamp()
        else:
            live_since = (now - dt.timedelta(days=a.days)).timestamp()
        for acct in a.accounts:
            fol, ferr = read_followers(acct)
            if fol is not None:
                followers_today[acct] = fol
            else:
                print(f'[collector] followers gap {acct}: {ferr}', file=sys.stderr)
            live, terr = read_timeline(acct, live_since, a.max_pages, now_epoch)
            for p in live:
                day = jst_day(p.get('created_at'))
                if day and since_day <= day <= until_day:
                    p['account'] = acct
                    posts.setdefault(p['id'], p)
            print(f'[collector] live {acct}: {len(live)} posts read (err={terr})', file=sys.stderr)

    # 2b) specific ids (days too deep to page) + ids stamped in POST-LOG
    id_list = list(a.read_ids or [])
    if a.ids_from_post_log:
        id_list += post_ids_from_post_log(a.ids_from_post_log, _days_between(since_day, until_day))
    read_seen = 0
    for pid in dict.fromkeys(id_list):
        p, perr = read_post_id('diceai0', pid, now_epoch)
        if not p:
            print(f'[collector] id gap {pid}: {perr}', file=sys.stderr)
            continue
        day = jst_day(p.get('created_at'))
        if day and since_day <= day <= until_day and pid not in posts:
            p['account'] = 'diceai0'
            posts[pid] = p
            read_seen += 1
    if id_list:
        print(f'[collector] read-ids: {read_seen}/{len(dict.fromkeys(id_list))} in window', file=sys.stderr)

    # cap per (account, day) to the newest N originals, matching the historical convention
    if a.per_day_cap:
        by_day = {}
        for pid, p in posts.items():
            day = p.get('date_jst') or jst_day(p.get('created_at')) or jst_day(snowflake_ts(pid))
            by_day.setdefault((p['account'], day), []).append((p.get('created_at') or '', pid))
        keep = set()
        for key, items in by_day.items():
            items.sort(reverse=True)  # newest first
            for _, pid in items[:a.per_day_cap]:
                keep.add(pid)
        posts = {pid: p for pid, p in posts.items() if pid in keep}

    # 3) build rows
    post_rows, profile_rows = [], []
    for pid, p in posts.items():
        acct = p['account']
        if (acct, pid) in have_post:
            continue
        day = p.get('date_jst') or jst_day(p.get('created_at')) or jst_day(snowflake_ts(pid))
        fol = KNOWN_FOLLOWERS.get((acct, day)) or followers_today.get(acct)
        post_rows.append(build_post_row(p, fol))

    for acct in a.accounts:
        for day in _days_between(since_day, until_day):
            if (acct, day) in have_profile_day:
                continue
            fol = KNOWN_FOLLOWERS.get((acct, day))
            if fol is None and day == today_jst:
                fol = followers_today.get(acct)
            if fol is None:
                continue
            profile_rows.append(build_profile_row(acct, day, fol))

    post_rows.sort(key=lambda r: (r['date_jst'], r['account'], r['posted_at_jst']))
    profile_rows.sort(key=lambda r: (r['date_jst'], r['account']))

    if a.dry_run:
        for r in profile_rows + post_rows:
            print(json.dumps(r, ensure_ascii=False))
        print(f'[collector] DRY: {len(profile_rows)} profile + {len(post_rows)} post rows', file=sys.stderr)
        return 0

    append_rows(a.csv, profile_rows + post_rows)
    print(json.dumps(dict(profile_rows=len(profile_rows), post_rows=len(post_rows),
                          window=[since_day, until_day], follow_now=followers_today),
                     ensure_ascii=False))
    return 0


def _days_between(a, b):
    d0 = dt.datetime.strptime(a, '%Y-%m-%d').date()
    d1 = dt.datetime.strptime(b, '%Y-%m-%d').date()
    out = []
    while d0 <= d1:
        out.append(d0.strftime('%Y-%m-%d'))
        d0 += dt.timedelta(days=1)
    return out


if __name__ == '__main__':
    sys.exit(main())
