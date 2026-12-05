import csv
import datetime
import hashlib
import json
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import x_presim


EN_TEXT = "Shipped a new paywall flow in 3 days. Revenue is up 12% this week."
JA_TEXT = "新しいエージェントを公開しました。売上が12%上がっています。"


def test_feats_language_detection():
    assert x_presim.feats(JA_TEXT)['lang'] == 'ja'
    assert x_presim.feats(EN_TEXT)['lang'] == 'en'
    # mixed: any CJK character triggers ja
    assert x_presim.feats("Hello 世界")['lang'] == 'ja'


def test_feats_flags():
    f = x_presim.feats("Check https://example.com for details. Hi @alice!")
    assert f['link'] is True
    assert f['mention'] is True
    assert f['nums'] == 0
    assert f['question'] is False

    f2 = x_presim.feats("We made 2,500 downloads in 7 days. Why?")
    assert f2['link'] is False
    assert f2['mention'] is False
    assert f2['nums'] >= 2
    assert f2['question'] is True
    # hook_num: first line contains a digit
    assert f2['hook_num'] is True


def test_feats_hook_short():
    short = "one line hook\nsecond line"
    assert x_presim.feats(short)['hook_short'] is True
    long = "x" * 100 + "\nsecond"
    assert x_presim.feats(long)['hook_short'] is False


def test_heuristic_panel_one_row_per_persona():
    panel = x_presim.heuristic_panel(EN_TEXT)
    assert len(panel) == len(x_presim.PERSONAS)
    assert {r['persona'] for r in panel} == {p['name'] for p in x_presim.PERSONAS}
    for r in panel:
        assert 0 <= r['stop'] <= 1
        assert 0 <= r['like'] <= 1
        assert 0 <= r['reply'] <= 1
        assert 0 <= r['follow'] <= 1
        assert r['why']


def test_aggregate_higher_stop_gives_higher_impr():
    base = 1000.0
    low = [dict(persona=p['name'], stop=0.01, like=0.0, reply=0.0, follow=0.0)
           for p in x_presim.PERSONAS]
    high = [dict(r, stop=0.5) for r in low]
    a_low = x_presim.aggregate(low, base, lang='*')
    a_high = x_presim.aggregate(high, base, lang='*')
    assert a_high['pred_impr'] > a_low['pred_impr']


def test_aggregate_impr_clamped():
    base = 1000.0
    lo_clip, hi_clip = x_presim.CURVE_CLIP
    tiny = [dict(persona=p['name'], stop=0.001, like=0.0, reply=0.0, follow=0.0)
            for p in x_presim.PERSONAS]
    huge = [dict(r, stop=1.0) for r in tiny]
    lo = x_presim.aggregate(tiny, base, lang='*')
    hi = x_presim.aggregate(huge, base, lang='*')
    # curve never leaves the clip window
    assert lo_clip * base <= lo['pred_impr'] <= hi_clip * base
    assert lo_clip * base <= hi['pred_impr'] <= hi_clip * base
    # extreme stop rates are genuinely clamped at both ends
    extreme = [dict(r, stop=1e6) for r in tiny]
    assert x_presim.aggregate(extreme, base, lang='*')['pred_impr'] == pytest.approx(hi_clip * base, abs=1)
    assert lo['pred_impr'] == pytest.approx(lo_clip * base, abs=1)


def test_model_version_present():
    assert x_presim.MODEL_VERSION == 'v0.2'


def test_aggregate_top_weak_fields():
    panel = x_presim.heuristic_panel(EN_TEXT)
    a = x_presim.aggregate(panel, 1000.0, lang='en')
    assert a['top_persona'] in {p['name'] for p in x_presim.PERSONAS}
    assert a['weak_persona'] in {p['name'] for p in x_presim.PERSONAS}
    assert a['top_persona'] != a['weak_persona'] or len(panel) == 1
    assert a['stop_rate'] > 0
    for k in ('pred_likes', 'pred_replies', 'pred_follows'):
        assert k in a and a[k] >= 0


def _write_metrics(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['account', 'format', 'impressions', 'age_h'])
        w.writeheader()
        for r in rows:
            w.writerow(r)


def test_baseline_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'nope.csv'))
    assert x_presim.baseline('anyaccount') == 50.0


def test_baseline_median_qualifying_rows(tmp_path, monkeypatch):
    csv_path = tmp_path / 'metrics.csv'
    _write_metrics(csv_path, [
        dict(account='acc1', format='post', impressions='100', age_h='30'),
        dict(account='acc1', format='post', impressions='200', age_h='48'),
        dict(account='acc1', format='post', impressions='300', age_h='72'),
        dict(account='acc1', format='post', impressions='400', age_h='96'),
        # excluded: young
        dict(account='acc1', format='post', impressions='99999', age_h='1'),
        # excluded: bad formats
        dict(account='acc1', format='reply', impressions='99999', age_h='48'),
        dict(account='acc1', format='profile', impressions='99999', age_h='48'),
        dict(account='acc1', format='retweet', impressions='99999', age_h='48'),
        dict(account='acc1', format='self_reply_link', impressions='99999', age_h='48'),
        # excluded: other account
        dict(account='acc2', format='post', impressions='88888', age_h='48'),
    ])
    monkeypatch.setattr(x_presim, 'METRICS', str(csv_path))
    # median of [100,200,300,400] = 250.0
    assert x_presim.baseline('acc1') == 250.0


def test_baseline_no_qualifying_rows(tmp_path, monkeypatch):
    csv_path = tmp_path / 'metrics.csv'
    _write_metrics(csv_path, [
        dict(account='acc1', format='reply', impressions='500', age_h='48'),
    ])
    monkeypatch.setattr(x_presim, 'METRICS', str(csv_path))
    assert x_presim.baseline('acc1') == 50.0


def _write_presim_log(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=x_presim.FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in x_presim.FIELDS})


def _log_row(**kw):
    base = dict(ts_jst='2026-01-01 00:00', surface='x', account='acc', post_id='', text_sha='',
                backend='heuristic', baseline_impr='100', stop_rate='0.1',
                pred_impr='100', pred_likes='1', pred_replies='0.1', pred_follows='0.1',
                top_persona='p', weak_persona='q', fix_hint='',
                actual_impr='100', actual_likes='1', actual_replies='', actual_follows='',
                abs_log_err_impr='0.5', abs_log_err_likes='0.3',
                text_preview=EN_TEXT)
    base.update(kw)
    return base


@pytest.fixture
def presim_log(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(surface='x', backend='heuristic', abs_log_err_impr='0.2', abs_log_err_likes='0.1',
                 text_preview=EN_TEXT),
        _log_row(surface='y', backend='heuristic', abs_log_err_impr='0.6', abs_log_err_likes='0.5',
                 text_preview=JA_TEXT),
        _log_row(surface='x', backend='codex', abs_log_err_impr='1.0', abs_log_err_likes='0.9',
                 text_preview=JA_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    return csv_path


def test_report_default_groups_by_backend(presim_log, capsys):
    x_presim.report()
    out = capsys.readouterr().out
    lines = out.strip().split('\n')
    assert len(lines) == 2
    assert lines[0].startswith('codex: n=1 ')
    assert 'impr=1.00' in lines[0] and 'likes=0.90' in lines[0]
    assert lines[1].startswith('heuristic: n=2 ')
    assert 'impr=0.40' in lines[1] and 'likes=0.30' in lines[1]


def test_report_by_surface(presim_log, capsys):
    x_presim.report(by='surface')
    out = capsys.readouterr().out
    lines = out.strip().split('\n')
    assert len(lines) == 2
    assert lines[0].startswith('x: n=2 ')
    assert 'impr=0.60' in lines[0] and 'likes=0.50' in lines[0]
    assert lines[1].startswith('y: n=1 ')
    assert 'impr=0.60' in lines[1] and 'likes=0.50' in lines[1]


def test_report_by_lang(presim_log, capsys):
    x_presim.report(by='lang')
    out = capsys.readouterr().out
    lines = out.strip().split('\n')
    assert len(lines) == 2
    assert lines[0].startswith('en: n=1 ')
    assert 'impr=0.20' in lines[0] and 'likes=0.10' in lines[0]
    assert lines[1].startswith('ja: n=2 ')
    assert 'impr=0.80' in lines[1] and 'likes=0.70' in lines[1]


CONNECT_TEXT = "I want to meet more people shipping indie apps. つながりたい"


def test_connect_baseline_too_few_rows(tmp_path):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(actual_impr='400', text_preview=CONNECT_TEXT),
        # zero/negative actuals don't count
        _log_row(actual_impr='0', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='-5', text_preview=CONNECT_TEXT),
        # non-connect rows don't count
        _log_row(actual_impr='9999', text_preview=EN_TEXT),
    ])
    assert x_presim.connect_baseline(str(csv_path)) is None


def test_connect_baseline_median(tmp_path):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(actual_impr='400', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='600', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='800', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='9999', text_preview=EN_TEXT),
        _log_row(actual_impr='9999', text_preview=JA_TEXT + "？"),
    ])
    assert x_presim.connect_baseline(str(csv_path)) == 600.0


def test_connect_baseline_missing_file(tmp_path):
    assert x_presim.connect_baseline(str(tmp_path / 'nope.csv')) is None


def test_score_uses_connect_baseline_for_connect_text(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(actual_impr='400', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='600', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='800', text_preview=CONNECT_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing-metrics.csv'))
    (row, _) = x_presim.score([dict(id='1', text=CONNECT_TEXT)], 'acc', 'heuristic', 'x', write=False)[0]
    assert row['baseline_impr'] == 600.0


def test_score_keeps_account_baseline_for_non_connect_text(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(actual_impr='400', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='600', text_preview=CONNECT_TEXT),
        _log_row(actual_impr='800', text_preview=CONNECT_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing-metrics.csv'))
    (row, _) = x_presim.score([dict(id='2', text=EN_TEXT)], 'acc', 'heuristic', 'x', write=False)[0]
    assert row['baseline_impr'] == 50.0


def test_le_zero_for_equal():
    assert x_presim.le(10, 10) == 0
    assert x_presim.le(0, 0) == 0


def test_le_symmetric_log_space():
    a, b = 10, 40
    assert x_presim.le(a, b) == pytest.approx(x_presim.le(b, a))
    # roughly |log ratio|: log(41/11) ~ 1.315
    assert x_presim.le(a, b) == pytest.approx(abs(math.log(41 / 11)), abs=0.001)
    # larger gap -> larger error
    assert x_presim.le(10, 100) > x_presim.le(10, 40)


def test_loo_bias_three_pairs():
    rows = [
        dict(pred_impr='100', actual_impr='100'),
        dict(pred_impr='300', actual_impr='100'),
        dict(pred_impr='100', actual_impr='300'),
        # skipped: no actual / bad actual / no pred
        dict(pred_impr='999', actual_impr=''),
        dict(pred_impr='999', actual_impr='abc'),
        dict(pred_impr='', actual_impr='100'),
        dict(pred_impr=None, actual_impr='100'),
    ]
    expected = sum(
        math.log1p(float(p)) - math.log1p(float(a))
        for p, a in [('100', '100'), ('300', '100'), ('100', '300')]
    ) / 3
    assert x_presim.loo_bias(rows) == pytest.approx(expected)
    # positive when predictions run hot on average
    hot = [dict(pred_impr='300', actual_impr='100'),
           dict(pred_impr='200', actual_impr='50')]
    assert x_presim.loo_bias(hot) > 0
    assert x_presim.loo_bias([]) == 0.0
    assert x_presim.loo_bias([dict(pred_impr='1', actual_impr='')]) == 0.0


def _seed_bias_log(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _log_row(pred_impr='300', actual_impr='100', text_preview=EN_TEXT),
        _log_row(pred_impr='200', actual_impr='50', text_preview=JA_TEXT),
        _log_row(pred_impr='100', actual_impr='300', text_preview=EN_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing-metrics.csv'))
    return csv_path


def test_score_bias_correct_off_unchanged(tmp_path, monkeypatch):
    _seed_bias_log(tmp_path, monkeypatch)
    [(row, _)] = x_presim.score([dict(id='1', text=EN_TEXT)], 'acc', 'heuristic', 'x', write=False)
    assert row['backend'] == 'heuristic'
    raw = x_presim.aggregate(x_presim.heuristic_panel(EN_TEXT), 50.0, 'en')['pred_impr']
    # The presim panel is the residual arm; the default point estimate is the
    # trailing median of the account's recent originals (50.0 with no metrics).
    assert row['pred_impr_presim'] == raw
    assert row['pred_impr'] == 50.0
    assert row['presim_residual'] == pytest.approx(
        math.log1p(raw) - math.log1p(50.0), abs=1e-3)


def test_score_bias_correct_on(tmp_path, monkeypatch):
    csv_path = _seed_bias_log(tmp_path, monkeypatch)
    with open(csv_path, encoding='utf-8') as fh:
        bias = x_presim.loo_bias(list(csv.DictReader(fh)))
    assert bias != 0.0
    [(row, _)] = x_presim.score([dict(id='1', text=EN_TEXT)], 'acc', 'heuristic', 'x',
                              write=False, bias_correct=True)
    assert row['backend'] == 'heuristic+bc'
    raw = x_presim.aggregate(x_presim.heuristic_panel(EN_TEXT), 50.0, 'en')['pred_impr']
    expected = math.expm1(math.log1p(raw) - bias)
    # bias correction applies to the presim residual arm, not the trailing-median default
    assert row['pred_impr_presim'] == pytest.approx(expected, abs=0.2)
    # correction actually moved the prediction (bias is nonzero)
    assert row['pred_impr_presim'] != raw
    assert row['pred_impr'] == 50.0


# --- actual --posts-json -------------------------------------------------

OLD_POST = dict(id='12345', text=EN_TEXT,
                created_at='2020-01-01T00:00:00Z',
                public_metrics=dict(impression_count=500, like_count=10, reply_count=2))
NOW = datetime.datetime(2026, 11, 28, tzinfo=datetime.timezone.utc)


def _unfilled_row(**kw):
    return _log_row(actual_impr='', actual_likes='', actual_replies='',
                    abs_log_err_impr='', abs_log_err_likes='', **kw)


def _posts_file(tmp_path, posts):
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps({'data': posts}), encoding='utf-8')
    return str(p)


def _read_log(path):
    with open(path, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def test_actual_posts_json_fills_one(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _unfilled_row(post_id='abc', pred_impr='100', pred_likes='1', text_preview=EN_TEXT),
        _unfilled_row(post_id='999', text_preview='a completely different post text'),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [OLD_POST]), now=NOW)
    rows = _read_log(csv_path)
    assert rows[0]['actual_impr'] == '500'
    assert rows[0]['actual_likes'] == '10'
    assert rows[0]['actual_replies'] == '2'
    assert rows[0]['abs_log_err_impr'] == str(x_presim.le(100, 500))
    assert rows[0]['abs_log_err_likes'] == str(x_presim.le(1, 10))
    # non-numeric post_id gets '|<status_id>' appended
    assert rows[0]['post_id'] == 'abc|12345'
    # unmatched row untouched
    assert rows[1]['actual_impr'] == ''
    assert rows[1]['post_id'] == '999'


def test_actual_posts_json_numeric_post_id_unchanged(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _unfilled_row(post_id='777', pred_impr='100', pred_likes='1', text_preview=EN_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [OLD_POST]), now=NOW)
    rows = _read_log(csv_path)
    assert rows[0]['post_id'] == '777'
    assert rows[0]['actual_impr'] == '500'


def test_actual_posts_json_skips_under_24h(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _unfilled_row(post_id='abc', text_preview=EN_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    young = dict(OLD_POST, created_at='2026-11-27T20:00:00Z')  # 4h old vs NOW
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [young]), now=NOW)
    rows = _read_log(csv_path)
    assert rows[0]['actual_impr'] == ''
    assert rows[0]['post_id'] == 'abc'


def test_actual_posts_json_skips_ambiguous(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [
        _unfilled_row(post_id='a1', text_preview=EN_TEXT),
        _unfilled_row(post_id='a2', text_preview=EN_TEXT),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [OLD_POST]), now=NOW)
    rows = _read_log(csv_path)
    assert all(r['actual_impr'] == '' for r in rows)


def test_actual_posts_json_normalises_whitespace(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    messy = 'Shipped a new  paywall\nflow in 3 days.   Revenue is up 12% this week.'
    _write_presim_log(csv_path, [
        _unfilled_row(post_id='abc', text_preview=messy),
    ])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    post = dict(OLD_POST)  # text == EN_TEXT == collapsed messy preview
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [post]), now=NOW)
    rows = _read_log(csv_path)
    assert rows[0]['actual_impr'] == '500'


# --- coverage -------------------------------------------------------------

COV_NOW = '2026-11-28T12:00:00+00:00'


def _cov_post(pid, text, created_at='2026-11-28T06:00:00Z', **kw):
    p = dict(id=pid, text=text, created_at=created_at)
    p.update(kw)
    return p


def _cov_json(tmp_path, posts):
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps({'data': posts}), encoding='utf-8')
    return str(p)


def _cov_out(capsys):
    return json.loads(capsys.readouterr().out.strip().split('\n')[-1])


def test_coverage_excludes_replies_mentions_rts(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    posts = [
        _cov_post('1', EN_TEXT),
        _cov_post('2', 'a reply', in_reply_to_user_id='u9'),
        _cov_post('3', '@someone hello there'),
        _cov_post('4', 'RT @someone: retweeted this'),
    ]
    x_presim.coverage(_cov_json(tmp_path, posts), hours=24, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 1
    assert out['covered'] == 0
    assert out['coverage'] == 0.0
    assert out['uncovered_ids'] == ['1']


def test_coverage_sha_match(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / 'presim-log.csv'
    sha = hashlib.sha1(EN_TEXT.encode()).hexdigest()[:10]
    _write_presim_log(csv_path, [_log_row(text_sha=sha, text_preview='unrelated')])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    posts = [_cov_post('10', EN_TEXT), _cov_post('11', JA_TEXT)]
    x_presim.coverage(_cov_json(tmp_path, posts), hours=24, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 2
    assert out['covered'] == 1
    assert out['coverage'] == 0.5
    assert out['uncovered_ids'] == ['11']


def test_coverage_prefix_match(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / 'presim-log.csv'
    # preview normalises to same 40-char prefix as post text but sha differs
    messy = 'Shipped a new  paywall\nflow in 3 days.   Revenue is up 12% this week.'
    _write_presim_log(csv_path, [_log_row(text_sha='deadbeef00', text_preview=messy)])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    posts = [_cov_post('20', EN_TEXT)]
    x_presim.coverage(_cov_json(tmp_path, posts), hours=24, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 1
    assert out['covered'] == 1
    assert out['uncovered_ids'] == []


def test_coverage_window_filters_old_posts(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    posts = [
        _cov_post('30', EN_TEXT, created_at='2026-11-26T00:00:00Z'),  # >48h old
        _cov_post('31', JA_TEXT, created_at='2026-11-28T10:00:00Z'),  # 2h old
    ]
    x_presim.coverage(_cov_json(tmp_path, posts), hours=24, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 1
    assert out['uncovered_ids'] == ['31']
    # wider window includes both
    x_presim.coverage(_cov_json(tmp_path, posts), hours=72, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 2
    assert out['uncovered_ids'] == ['30', '31']


def test_coverage_missing_log_all_uncovered(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(x_presim, 'LOG', str(tmp_path / 'nope.csv'))
    posts = [_cov_post('40', EN_TEXT), _cov_post('41', JA_TEXT)]
    x_presim.coverage(_cov_json(tmp_path, posts), hours=24, now=COV_NOW)
    out = _cov_out(capsys)
    assert out['originals'] == 2
    assert out['covered'] == 0
    assert out['uncovered_ids'] == ['40', '41']


def test_actual_posts_json_preserves_header_order(tmp_path, monkeypatch):
    csv_path = tmp_path / 'presim-log.csv'
    header = ['post_id', 'text_preview', 'pred_impr', 'pred_likes', 'actual_impr',
              'actual_likes', 'actual_replies', 'abs_log_err_impr', 'abs_log_err_likes']
    with open(csv_path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerow(['abc', EN_TEXT, '100', '1', '', '', '', '', ''])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    x_presim.fill_actual_from_posts(_posts_file(tmp_path, [OLD_POST]), now=NOW)
    with open(csv_path, newline='', encoding='utf-8') as fh:
        first = fh.readline().strip()
    assert first.split(',') == header
    rows = _read_log(csv_path)
    assert rows[0]['actual_impr'] == '500'


def test_spearman_rho_perfect_and_inverse():
    assert x_presim.spearman_rho([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert x_presim.spearman_rho([1, 2, 3, 4], [40, 30, 20, 10]) == -1.0


def test_spearman_rho_ties_and_degenerate():
    assert x_presim.spearman_rho([1, 1, 1], [1, 2, 3]) == 0.0
    assert x_presim.spearman_rho([5], [5]) == 0.0
    assert x_presim.spearman_rho([], []) == 0.0


def test_spearman_rho_matches_scipy_when_available():
    try:
        from scipy.stats import spearmanr
    except Exception:
        pytest.skip('scipy missing')
    pred = [3258, 118, 56, 109, 133, 3701, 91, 102, 123]
    act = [460, 138, 39, 60, 103, 122, 26, 38, 56]
    assert round(x_presim.spearman_rho(pred, act), 4) == round(float(spearmanr(pred, act).statistic), 4)


def test_expected_calibration_error_perfect_when_equal():
    out = x_presim.expected_calibration_error([10, 20, 30], [10, 20, 30])
    assert out['ece'] == 0.0
    assert out['n'] == 3


def test_expected_calibration_error_bounded_and_nonzero():
    out = x_presim.expected_calibration_error([100, 100, 100], [10, 10, 10])
    assert 0.0 < out['ece'] <= 1.0
    assert out['n_bins'] == 5


def test_calib_report_writes_n_rho_mae_ece(tmp_path, monkeypatch):
    monkeypatch.setattr(x_presim, 'LOG', str(tmp_path / 'empty.csv'))
    posts = [
        dict(id='a', slot='t1', text=EN_TEXT, age=5.0, views=100, likes=2),
        dict(id='b', slot='t2', text=JA_TEXT, age=4.0, views=50, likes=0),
        dict(id='c', slot='t3', text=EN_TEXT, age=1.0, views=999, likes=9),
    ]
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps(dict(posts=posts)))
    out = tmp_path / 'calib.json'
    rep = x_presim.calib_report(str(p), out_path=str(out), min_age_h=3.0)
    assert rep['n'] == 2
    for k in ('rho', 'mae', 'mae_log', 'ece'):
        assert isinstance(rep[k], float)
    saved = json.loads(out.read_text())
    assert saved['n'] == 2 and 'ece' in saved and 'rows' in saved


# --- Guo log-offset calibration (--calibrated) ----------------------------

def _calib_json(tmp_path, rows):
    p = tmp_path / 'calib.json'
    p.write_text(json.dumps({'n': len(rows), 'rows': rows}), encoding='utf-8')
    return str(p)


def test_load_calib_rows_skips_incomplete(tmp_path):
    path = _calib_json(tmp_path, [
        dict(pred_impr=300, actual_impr=100),
        dict(pred_impr=100, actual_impr=100),
        dict(pred_impr='', actual_impr=50),      # no pred
        dict(pred_impr=50, actual_impr=None),    # no actual
        dict(pred_impr='abc', actual_impr='x'),  # unparseable
    ])
    rows = x_presim.load_calib_rows(path)
    assert len(rows) == 2
    assert x_presim.load_calib_rows(str(tmp_path / 'nope.json')) == []


def test_log_offset_is_mean_signed_residual():
    rows = [dict(pred_impr=300, actual_impr=100), dict(pred_impr=100, actual_impr=100)]
    expected = (math.log1p(300) - math.log1p(100) + math.log1p(100) - math.log1p(100)) / 2
    assert x_presim.log_offset(rows) == pytest.approx(expected)
    assert x_presim.log_offset([]) == 0.0


def test_apply_log_offset_shrinks_overpredictor():
    # offset>0 must reduce a too-high prediction; offset exact inversion round-trips
    assert x_presim.apply_log_offset(1000, math.log1p(1000) - math.log1p(100)) == pytest.approx(100)
    assert x_presim.apply_log_offset(100, 0.0) == pytest.approx(100)
    assert x_presim.apply_log_offset(0, 5.0) == 0.0


def test_loo_calibrated_metrics_removes_bias_when_residual_constant():
    # build preds whose log1p residual is the SAME constant c for every row:
    # pred = expm1(log1p(actual) + c)  ->  a single offset c zeroes bias and ECE.
    c = math.log(3)
    rows = [dict(pred_impr=x_presim.apply_log_offset(a, -c), actual_impr=a)
            for a in (10, 40, 90, 250)]
    m = x_presim.loo_calibrated_metrics(rows)
    assert m['n'] == 4
    assert abs(m['calibrated']['bias_log']) < 1e-6
    assert m['calibrated']['ece'] < 1e-6
    assert m['raw']['bias_log'] > 0.5
    assert abs(m['offset_full'] - c) < 1e-3  # offset_full is rounded to 4 dp


def test_loo_calibrated_metrics_empty():
    m = x_presim.loo_calibrated_metrics([])
    assert m['n'] == 0 and m['offset_full'] == 0.0


def test_calib_report_offset_adds_raw_and_calibrated(tmp_path, monkeypatch):
    monkeypatch.setattr(x_presim, 'LOG', str(tmp_path / 'empty.csv'))
    posts = [
        dict(id='a', text=EN_TEXT, age=5.0, views=100, likes=2),
        dict(id='b', text=JA_TEXT, age=4.0, views=50, likes=0),
        dict(id='c', text=EN_TEXT, age=6.0, views=200, likes=3),
    ]
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps(dict(posts=posts)))
    off = 1.0
    rep = x_presim.calib_report(str(p), min_age_h=3.0, offset=off)
    assert rep['calibrated']['offset'] == off
    for blk in ('raw', 'calibrated'):
        for k in ('ece', 'mae_log'):
            assert isinstance(rep[blk][k], float)
    # raw mirror matches the top-level raw metrics
    assert rep['raw']['ece'] == rep['ece']
    assert rep['raw']['mae_log'] == rep['mae_log']
    # without offset no blocks are emitted (back-compat)
    rep2 = x_presim.calib_report(str(p), min_age_h=3.0)
    assert 'calibrated' not in rep2


def test_score_calibrated_offset_tags_and_shrinks(tmp_path, monkeypatch):
    monkeypatch.setattr(x_presim, 'LOG', str(tmp_path / 'empty.csv'))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing.csv'))
    [(row, _)] = x_presim.score([dict(id='1', text=EN_TEXT)], 'acc', 'heuristic', 'x',
                                write=False, calibrated_offset=1.0)
    assert row['backend'] == 'heuristic+cal'
    raw = x_presim.aggregate(x_presim.heuristic_panel(EN_TEXT), 50.0, 'en')['pred_impr']
    # the calibrated offset shrinks the presim residual arm; the default is the trailing median
    assert row['pred_impr_presim'] < raw
    assert row['pred_impr'] == 50.0


def test_load_posts_file_plain_text(tmp_path):
    # runbook writes the exact post text to a .txt and passes --file
    p = tmp_path / 'x-quote.txt'
    p.write_text("Building got cheap. Attention didn't.", encoding='utf-8')
    posts = x_presim.load_posts_file(str(p))
    assert posts == [dict(id='', text="Building got cheap. Attention didn't.")]


def test_load_posts_file_plain_text_keeps_raw_for_gate_sha(tmp_path):
    # a trailing newline must be preserved so text_sha == post_gate's sha of the same file
    p = tmp_path / 'x-quote.txt'
    p.write_text("line one\nline two\n", encoding='utf-8')
    posts = x_presim.load_posts_file(str(p))
    assert posts[0]['text'] == "line one\nline two\n"
    assert hashlib.sha1(posts[0]['text'].encode()).hexdigest()[:10] == \
        hashlib.sha1(p.read_bytes()).hexdigest()[:10]


def test_load_posts_file_json_list(tmp_path):
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps([dict(id='1', text=EN_TEXT), dict(id='2', text=JA_TEXT)]), encoding='utf-8')
    posts = x_presim.load_posts_file(str(p))
    assert [x['id'] for x in posts] == ['1', '2']


def test_load_posts_file_json_dict_wrapped(tmp_path):
    p = tmp_path / 'posts.json'
    p.write_text(json.dumps({'posts': [dict(id='9', text=EN_TEXT)]}), encoding='utf-8')
    assert x_presim.load_posts_file(str(p))[0]['id'] == '9'


def test_load_posts_file_empty_exits(tmp_path):
    p = tmp_path / 'empty.txt'
    p.write_text('', encoding='utf-8')
    with pytest.raises(SystemExit):
        x_presim.load_posts_file(str(p))


def test_score_from_plain_text_file_writes_gate_row(tmp_path, monkeypatch):
    # end-to-end: --file with a .txt must score and log a row post_gate can match
    csv_path = tmp_path / 'presim-log.csv'
    _write_presim_log(csv_path, [])
    monkeypatch.setattr(x_presim, 'LOG', str(csv_path))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing.csv'))
    p = tmp_path / 'q.txt'
    p.write_text("Building got cheap. Attention didn't.", encoding='utf-8')
    posts = x_presim.load_posts_file(str(p))
    [(row, _)] = x_presim.score(posts, 'diceai0', 'heuristic', 'quote', write=True)
    assert row['pred_impr'] > 0
    rows = _read_log(csv_path)
    assert len(rows) == 1
    assert rows[0]['text_sha'] == hashlib.sha1(p.read_bytes()).hexdigest()[:10]


def test_repo_calib_1201_offset_is_prereg_rounded():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        '..', '..', 'files/eval/presim/calib-1201.json')
    if not os.path.exists(path):
        pytest.skip('calib-1201.json not present')
    off = x_presim.log_offset(x_presim.load_calib_rows(path))
    assert round(off, 4) == 1.0418


# --- trailing-median default + presim residual (PRESIM baseline, T1205-1545) ---

def test_trailing_median_missing_file_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'nope.csv'))
    assert x_presim.trailing_median('anyaccount') == 50.0
    assert x_presim.TRAILING_WINDOW == 20


def test_trailing_median_no_qualifying_rows(tmp_path, monkeypatch):
    csv_path = tmp_path / 'metrics.csv'
    _write_metrics(csv_path, [
        dict(account='acc1', format='reply', impressions='500', age_h='48'),
        dict(account='acc1', format='post', impressions='900', age_h='1'),  # too young
    ])
    monkeypatch.setattr(x_presim, 'METRICS', str(csv_path))
    assert x_presim.trailing_median('acc1') == 50.0


def test_trailing_median_windows_to_last_20(tmp_path, monkeypatch):
    import statistics
    csv_path = tmp_path / 'metrics.csv'
    # 30 chronological originals for acc1; only the last 20 count for the window.
    rows = [dict(account='acc1', format='post', impressions=str(1000 + i), age_h='48')
            for i in range(30)]
    _write_metrics(csv_path, rows)
    monkeypatch.setattr(x_presim, 'METRICS', str(csv_path))
    last20 = [1000 + i for i in range(10, 30)]
    assert x_presim.trailing_median('acc1') == pytest.approx(float(statistics.median(last20)))
    # n=None means "all rows"
    assert x_presim.trailing_median('acc1', n=None) == pytest.approx(
        float(statistics.median([1000 + i for i in range(30)])))


def test_trailing_median_differs_from_baseline_on_drift(tmp_path, monkeypatch):
    csv_path = tmp_path / 'metrics.csv'
    rows = [dict(account='acc1', format='post', impressions=str(v), age_h='48')
            for v in [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 1000, 1100, 1200]]
    _write_metrics(csv_path, rows)
    monkeypatch.setattr(x_presim, 'METRICS', str(csv_path))
    # last 4 = [100, 1000, 1100, 1200] -> median 1050 (recency pulls it far
    # above the all-rows baseline of 70.0).
    assert x_presim.trailing_median('acc1', n=4) == pytest.approx(1050.0)


def test_presim_residual_sign_and_magnitude():
    # presim above default -> positive residual; below -> negative; equal -> 0.
    assert x_presim.presim_residual(100.0, 300.0) == pytest.approx(
        math.log1p(300.0) - math.log1p(100.0))
    assert x_presim.presim_residual(100.0, 300.0) > 0
    assert x_presim.presim_residual(300.0, 100.0) < 0
    assert x_presim.presim_residual(100.0, 100.0) == pytest.approx(0.0)
    # non-positive inputs are clamped at 0 before log1p (no domain error)
    assert x_presim.presim_residual(-5.0, 0.0) == pytest.approx(0.0)
