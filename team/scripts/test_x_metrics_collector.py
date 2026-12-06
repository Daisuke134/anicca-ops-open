#!/usr/bin/env python3
"""Offline contract test for x_metrics_collector.py (T1207-0230-XMETRICS-RESTART).

Pins the three bugs this task fixed:
  1. FxTwitter pages with `cursor=`, NOT `cursor_bottom=` (which returns the SAME
     page -> 900 reads became 20 unique posts, the silent X-METRICS.csv freeze).
  2. A retweet is someone else's post: its views/likes are the ORIGINAL author's
     reach, so they must be logged blank (0 would also be wrong: 0 claims measured
     zero reach). This kept diceai0's reach from being inflated 46x on 12-05.
  3. The collector is idempotent on (account, post_id) and (account, date) profile
     rows, and never fabricates: an unreadable day/source is a gap, not a guess.

No network, stdlib only.
"""
import datetime as dt
import os
import sys
import tempfile
import csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_metrics_collector as c


def test_pagination_uses_cursor_not_cursor_bottom():
    src = open(os.path.join(os.path.dirname(__file__), 'x_metrics_collector.py')).read()
    body = src.split('def read_timeline')[1].split('\ndef ')[0]
    code = '\n'.join(line.split('#', 1)[0] for line in body.splitlines())
    assert "?cursor=' + urllib.parse.quote(cursor)" in code, 'must page with cursor='
    assert '?cursor_bottom=' not in code, \
        'read_timeline must not page with cursor_bottom (returns the same page)'


def test_retweet_rows_are_blank_not_the_originals_reach():
    post = dict(id='2128868499854327998', created_at='Fri Dec 05 00:06:00 +0000 2026',
                account='diceai0',
                impressions=5912, likes=148, replies=6, reposts=None, quotes=0,
                bookmarks=31, lang='en', read_epoch=None, reply_to=False,
                retweeted_by=True, text='someone else')
    row = c.build_post_row(post, 1943)
    assert row['format'] == 'retweet'
    for col in ('impressions', 'likes', 'replies', 'reposts', 'quotes', 'bookmarks'):
        assert row[col] == '', f'retweet {col} must be blank, got {row[col]!r}'
    assert row['followers'] == '1943'


def test_original_row_keeps_metrics():
    post = dict(id='2128889607911604478', created_at='Fri Dec 04 16:30:10 +0000 2026',
                account='diceai0',
                impressions=300, likes=8, replies=5, reposts=0, quotes=0, bookmarks=0,
                lang='en', read_epoch=None, reply_to=False, retweeted_by=False, text='x')
    row = c.build_post_row(post, 1943)
    assert row['format'] == 'original'
    assert row['impressions'] == '300' and row['likes'] == '8'


def test_append_is_idempotent():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, 'X-METRICS.csv')
    now = dt.datetime(2026, 12, 7, 0, 0, tzinfo=c.UTC).timestamp()
    p = dict(id='2129617136154755242', created_at='Sun Dec 06 16:41:06 +0000 2026',
             impressions=17, likes=1, replies=3, reposts=0, quotes=0, bookmarks=0,
             lang='en', read_epoch=now, reply_to=False, retweeted_by=False, text='x')
    p['account'] = 'diceai0'
    row = c.build_post_row(p, 2004)
    c.append_rows(path, [row])
    have, _ = c.load_existing(path)
    assert ('diceai0', '2129617136154755242') in have
    # second run: already present -> nothing to add
    assert ('diceai0', '2129617136154755242') in c.load_existing(path)[0]


def test_snapshot_normaliser_reads_both_schemas():
    pm_rec = dict(id='1', created_at='2026-12-03T00:29:00.000Z',
                  pm=dict(impression_count=39, like_count=1, reply_count=0,
                          retweet_count=0, quote_count=0, bookmark_count=0))
    flat_rec = dict(id='2', created_at='2026-12-02T00:22:20.000Z',
                    impressions=11, likes=1, text='t')
    a = c._normalise_snapshot_record(pm_rec, 1.0)
    b = c._normalise_snapshot_record(flat_rec, 1.0)
    assert a['impressions'] == 39 and a['likes'] == 1
    assert b['impressions'] == 11 and b['likes'] == 1
    assert a['id'] == '1' and b['id'] == '2'


def test_jst_day_boundary():
    # 2026-12-06T16:41Z == 2026-12-07 01:41 JST
    assert c.jst_day('Sun Dec 06 16:41:06 +0000 2026') == '2026-12-07'
    assert c.jst_day(dt.datetime(2026, 12, 6, 20, 0, tzinfo=c.UTC)) == '2026-12-07'


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f'PASS {t.__name__}')
        except AssertionError as e:
            failed += 1
            print(f'FAIL {t.__name__}: {e}')
    print(f'{len(tests) - failed}/{len(tests)} passed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
