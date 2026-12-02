import csv
import datetime
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import x_calib_day


def _write_post_log(tmp_path, rows):
    p = tmp_path / 'POST-LOG.csv'
    with open(p, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        for r in rows:
            w.writerow(r)
    return str(p)


def test_post_ids_compact_row_with_comma_in_copy(tmp_path):
    # "$2,188" in the copy column shifts fields; the id must still be found by shape
    log = _write_post_log(tmp_path, [
        ['2026-12-02 08:2x JST', 'original', 'Q-P1 JA J-StarX $2,188 (progress)', 'ja', '2127603938417422756', 'useful-ja', 'u'],
        ['2026-12-02 09:1x JST', 'quote', 'plain copy', 'en', '2127556687426892119', 'quote', 'u'],
        ['2026-12-01 23:1x JST', 'original', 'other day', 'ja', '2127000000000000000', 'x', 'u'],
    ])
    ids = x_calib_day.post_ids_for_day(log, '2026-12-02')
    assert ids == ['2127603938417422756', '2127556687426892119']


def test_post_ids_legacy_shape_and_dedupe(tmp_path):
    log = _write_post_log(tmp_path, [
        ['2026-12-02', '11:08', 'diceai0', 'article', 'ja', 'https://x.com/diceai0/status/2127223222806417608', 'ct'],
        ['2026-12-02', '11:09', 'diceai0', 'article', 'ja', 'https://x.com/diceai0/status/2127223222806417608', 'dup'],
        ['2026-12-02', '12:00', 'mastodon_anicca', 'post', 'en', 'https://m/s/1', '-'],
    ])
    assert x_calib_day.post_ids_for_day(log, '2026-12-02') == ['2127223222806417608']


def test_post_ids_missing_log(tmp_path):
    assert x_calib_day.post_ids_for_day(str(tmp_path / 'nope.csv'), '2026-12-02') == []


def test_parse_status_normalises():
    payload = {'tweet': dict(id='123', text='hi', created_at='Mon Nov 30 23:22:53 +0000 2026',
                             created_timestamp=1764544973, lang='en', views=572, likes=24,
                             replies=4, retweets=2, quotes=0, bookmarks=1)}
    p = x_calib_day.parse_status(payload, fallback_id='9')
    assert p['id'] == '123' and p['views'] == 572 and p['created_ts'] == 1764544973


def test_created_dt_parses_rfc2822_and_epoch():
    rfc = x_calib_day._created_dt(dict(created_at='Mon Nov 30 23:22:53 +0000 2026'))
    assert rfc.year == 2026 and rfc.month == 11 and rfc.day == 30
    epoch = x_calib_day._created_dt(dict(created_ts=0))
    assert epoch.year == 1970
    assert x_calib_day._created_dt(dict(created_at='')) is None


def test_build_posts_sets_age_and_skips_null_views():
    now = datetime.datetime(2026, 12, 2, 12, 0, tzinfo=datetime.timezone.utc)
    statuses = [
        dict(id='1', created_ts=now.timestamp() - 5 * 3600, views=100),
        dict(id='2', created_ts=now.timestamp() - 1 * 3600, views=None),
    ]
    posts = x_calib_day.build_posts(statuses, now=now)
    assert len(posts) == 1
    assert posts[0]['age'] == 5.0


def test_main_no_fetch_lists_ids(tmp_path, capsys):
    log = _write_post_log(tmp_path, [
        ['2026-12-02 08:2x JST', 'original', 'copy', 'ja', '2127603938417422756', 't', 'u'],
    ])
    rc = x_calib_day.main(['--date', '2026-12-02', '--post-log', log, '--no-fetch'])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out == dict(date='2026-12-02', n=1, ids=['2127603938417422756'])


def test_main_fetches_and_reports(tmp_path, monkeypatch, capsys):
    log = _write_post_log(tmp_path, [
        ['2026-12-02 08:2x JST', 'original', 'copy', 'ja', '2127603938417422756', 't', 'u'],
        ['2026-12-02 09:2x JST', 'original', 'copy2', 'en', '2127556687426892119', 't', 'u'],
    ])
    now = datetime.datetime.now(datetime.timezone.utc)

    def fake_fetch(pid, **kw):
        return dict(id=pid, text='Shipped 3 things and 12 users paid', created_at='',
                    created_ts=(now - datetime.timedelta(hours=6)).timestamp(),
                    lang='en', views=100, likes=2, replies=0, retweets=0, quotes=0, bookmarks=0)

    monkeypatch.setattr(x_calib_day, 'fetch_status', fake_fetch)
    out = tmp_path / 'raw-1202-posts.json'
    rep = tmp_path / 'calib-1202.json'
    rc = x_calib_day.main(['--date', '2026-12-02', '--post-log', log, '--out', str(out),
                           '--calibrated', '--offset', '1.0', '--report-out', str(rep)])
    assert rc == 0
    assert json.loads(out.read_text())['posts']
    saved = json.loads(rep.read_text())
    assert saved['calibrated']['offset'] == 1.0
    assert 'raw' in saved and 'ece' in saved['raw']
