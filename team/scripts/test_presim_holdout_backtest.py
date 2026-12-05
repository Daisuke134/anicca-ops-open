#!/usr/bin/env python3
"""Self-contained tests for presim_holdout_backtest.py (tmp_path only, no network)."""
import json, math, os, statistics, sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presim_holdout_backtest as pb

x_presim = pb.x_presim


def _write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r) + '\n')


def _write_json(path, obj):
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh)


def _expected(pairs):
    errs = [abs(math.log(p / a)) for p, a in pairs]
    return dict(
        n=len(pairs),
        median_abs_ln_ratio=round(statistics.median(errs), 6),
        mean_abs_ln_ratio=round(statistics.mean(errs), 6),
        mae=round(sum(abs(p - a) for p, a in pairs) / len(pairs), 4),
    )


def test_backtest_metrics_match_hand_computation(tmp_path):
    rows = [
        {"id": "1", "text": "we shipped a paid ios app, $1200 mrr", "created_at": "2026-10-13T00:00:00Z", "impressions": 100},
        {"id": "2", "text": "good morning", "created_at": "2026-10-13T01:00:00Z", "impressions": 10},
        {"id": "3", "text": "", "created_at": "2026-10-13T02:00:00Z", "impressions": 5},
    ]
    holdout = tmp_path / 'holdout.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"n": 3, "null_mae": 42.5, "null_mae_mean": 50.0, "null_mae_median": 40.0})
    out = tmp_path / 'out.json'

    report = pb.main(['--holdout', str(holdout), '--null', str(null),
                      '--out', str(out), '--account', 'testacct'])

    data = json.loads(out.read_text(encoding='utf-8'))
    pairs = [(pb.predict_impressions(r['text'], 'testacct'), float(r['impressions'])) for r in rows]
    exp = _expected(pairs)
    for k, v in exp.items():
        assert data[k] == pytest.approx(v)
    assert data['n'] == 3
    assert data['null_mae'] == 42.5
    assert data['null_mae_mean'] == 50.0
    assert data['null_mae_median'] == 40.0
    assert data['backend'] == 'heuristic'
    assert data['mae_minus_null_mae'] == pytest.approx(data['mae'] - 42.5)
    assert report['n'] == 3


def test_predict_impressions_uses_heuristic_panel(tmp_path, monkeypatch):
    # Same inputs -> same prediction; and it equals the manual heuristic pipeline.
    text = 'agent eval repo, open source'
    p1 = pb.predict_impressions(text, 'diceai0')
    p2 = pb.predict_impressions(text, 'diceai0')
    assert p1 == p2
    assert p1 > 0

    # Recompute independently through x_presim primitives.
    base = x_presim.baseline('diceai0')
    panel = x_presim.heuristic_panel(text)
    manual = float(x_presim.aggregate(panel, base, x_presim.feats(text)['lang'])['pred_impr'])
    assert p1 == pytest.approx(manual)


def test_empty_and_missing_actuals_are_skipped(tmp_path):
    rows = [
        {"id": "1", "text": "hi", "impressions": 0},          # non-positive actual -> skipped
        {"id": "2", "text": "hi", "impressions": None},       # missing actual -> skipped
        {"id": "3", "text": "hi", "impressions": "notanum"},  # bad actual -> skipped
        {"id": "4", "text": "hi", "impressions": 7},
    ]
    holdout = tmp_path / 'h.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'n.json'
    _write_json(null, {"null_mae": 10.0})

    report = pb.backtest(str(holdout), str(null), account='testacct')
    assert report['n'] == 1
    assert report['mae'] == pytest.approx(abs(pb.predict_impressions('hi', 'testacct') - 7.0), abs=1e-4)


def test_empty_holdout(tmp_path):
    holdout = tmp_path / 'empty.jsonl'
    holdout.write_text('', encoding='utf-8')
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 1.0})
    report = pb.backtest(str(holdout), str(null), account='testacct')
    assert report['n'] == 0
    assert report['median_abs_ln_ratio'] == 0.0
    assert report['mean_abs_ln_ratio'] == 0.0
    assert report['mae'] == 0.0
    assert report['mae_minus_null_mae'] is None


def test_shrink_w0_equals_trailing_median():
    # w=0 -> pred is the trailing median of prior actuals (first row keeps presim pred).
    examples = [(100.0, 10.0), (100.0, 20.0), (100.0, 30.0)]
    preds = pb.shrink_predictions(examples, 0.0)
    assert preds == pytest.approx([100.0, 10.0, 15.0])
    mae = sum(abs(p - a) for p, (_, a) in zip(preds, examples)) / len(examples)
    assert mae == pytest.approx((90.0 + 10.0 + 15.0) / 3)


def test_trailing_window_uses_only_last_20_priors():
    examples = [(100.0, float(v)) for v in range(1, 41)]  # 40 actuals: 1..40
    meds = pb._trailing_medians(examples)
    assert meds[0] is None                       # no priors -> presim fallback
    hist_before_last = [float(v) for v in range(1, 40)]
    assert meds[-1] == statistics.median(hist_before_last[-pb.TRAILING_WINDOW:])
    assert pb.TRAILING_WINDOW == 20


def test_default_predictions_are_trailing_median_not_presim():
    examples = [(999.0, float(v)) for v in range(1, 26)]  # presim pred is a constant 999
    preds = pb.default_predictions(examples)
    assert preds[0] == 999.0                     # only the first row falls back to presim
    prior = [float(v) for v in range(1, 25)]
    assert preds[-1] == statistics.median(prior[-pb.TRAILING_WINDOW:])
    # every later prediction is the account median, never the persona panel
    assert all(p != 999.0 for p in preds[1:])


def test_shrink_w1_equals_presim():
    examples = [(123.0, 10.0), (45.0, 20.0), (67.0, 30.0)]
    preds = pb.shrink_predictions(examples, 1.0)
    assert preds == pytest.approx([p for p, _ in examples])


def test_shrink_loo_picks_min_and_writes_report(tmp_path, monkeypatch):
    # Trailing median tracks the actuals far better than the constant presim pred,
    # so leave-one-out MAE is minimized at w=0.
    texts = ['t1', 't2', 't3', 't4']
    acts = [10.0, 10.0, 10.0, 100.0]
    examples = [(50.0, a) for a in acts]

    grid = [k / 10 for k in range(11)]
    maes = {}
    for w in grid:
        preds = pb.shrink_predictions(examples, w)
        maes[w] = sum(abs(p - a) for p, (_, a) in zip(preds, examples)) / len(examples)
    best_w = min(maes, key=maes.get)
    w, mae_shrunk = pb.shrink_search(examples)
    assert w == pytest.approx(best_w)
    assert mae_shrunk == pytest.approx(maes[best_w])
    assert w == 0.0
    assert mae_shrunk == pytest.approx(32.5)

    # End-to-end: --shrink writes w, mae_shrunk and null_mae to --out.
    rows = [{"id": str(i), "text": t, "created_at": "2026-10-13T00:00:00Z", "impressions": a}
            for i, (t, a) in enumerate(zip(texts, acts))]
    holdout = tmp_path / 'holdout.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 42.5})
    out = tmp_path / 'out.json'
    pred_map = {t: 50.0 for t in texts}
    monkeypatch.setattr(pb, 'predict_impressions',
                        lambda text, account='diceai0': pred_map[text])

    pb.main(['--holdout', str(holdout), '--null', str(null),
             '--out', str(out), '--account', 'testacct', '--shrink'])

    data = json.loads(out.read_text(encoding='utf-8'))
    assert data['shrink'] is True
    assert data['w'] == pytest.approx(0.0)
    assert data['mae_shrunk'] == pytest.approx(32.5)
    assert data['null_mae'] == 42.5
    # w*=0 -> presim adds nothing, so it is kept only as a residual flag
    assert data['presim_residual_useful'] is False
    assert data['trailing_window'] == 20
    assert data['default_prediction'] == 'trailing_median_last_20_same_account_originals'
    # the default (trailing-median) prediction is at least as good as the presim-only MAE
    assert data['mae_trailing_default'] == pytest.approx(32.5)


def test_shrink_reports_trailing_median_mae_when_median_beats_presim(tmp_path, monkeypatch):
    # Constant presim predictions (50) are far from the actuals; the trailing
    # median of prior posts tracks them, so --shrink must pick w=0 and report
    # a shrunk MAE below the plain presim MAE.
    acts = [20.0, 20.0, 20.0, 80.0]
    texts = ['t1', 't2', 't3', 't4']
    rows = [{"id": str(i), "text": t, "created_at": "2026-10-13T00:00:00Z", "impressions": a}
            for i, (t, a) in enumerate(zip(texts, acts))]
    holdout = tmp_path / 'holdout.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 100.0})
    out = tmp_path / 'out.json'
    monkeypatch.setattr(pb, 'predict_impressions',
                        lambda text, account='diceai0': 50.0)

    pb.main(['--holdout', str(holdout), '--null', str(null),
             '--out', str(out), '--account', 'testacct', '--shrink'])

    data = json.loads(out.read_text(encoding='utf-8'))
    # presim MAE: |50-20|*3 + |50-80| over 4 rows.
    assert data['mae'] == pytest.approx(30.0)
    # w=0 -> shrunk preds are trailing medians: [50, 20, 20, 20].
    # errors: 30, 0, 0, 60 -> mae 22.5, which beats the presim MAE of 30.
    assert data['w'] == pytest.approx(0.0)
    assert data['mae_shrunk'] == pytest.approx(22.5)
    assert data['mae_shrunk'] < data['mae']


def test_load_holdout_roundtrip(tmp_path):
    # load_holdout parses JSONL lines, skips blanks, keeps dict rows.
    holdout = tmp_path / 'h.jsonl'
    holdout.write_text(
        json.dumps({"id": "1", "text": "a", "impressions": 5}) + '\n'
        '\n'
        + json.dumps({"id": "2", "text": "b", "impressions": 9}) + '\n',
        encoding='utf-8')
    rows = pb.load_holdout(str(holdout))
    assert [r['id'] for r in rows] == ['1', '2']
    assert rows[0]['impressions'] == 5


def test_real_holdout_file_shape():
    # The shipped holdout parses and every row yields a usable pair count.
    if not os.path.exists(pb.DEFAULT_HOLDOUT):
        pytest.skip('holdout file not present')
    rows = pb.load_holdout(pb.DEFAULT_HOLDOUT)
    assert len(rows) > 0
    assert all('id' in r and 'impressions' in r for r in rows)


# --- BASELINE-TEST contract (T1205-1545) -----------------------------------
# Required by 参謀: "add test that presim_holdout_backtest --shrink reports
# trailing-median mae on a toy holdout where median beats presim".

def _toy_holdout(tmp_path, texts, acts):
    rows = [{"id": str(i), "text": t, "created_at": "2026-10-13T00:00:00Z",
             "impressions": a} for i, (t, a) in enumerate(zip(texts, acts))]
    holdout = tmp_path / 'toy.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 10.0})
    # every text's presim prediction is a constant, far from the actuals
    return holdout, null, {t: 500.0 for t in texts}


def test_shrink_reports_trailing_median_mae_when_median_beats_presim(tmp_path, monkeypatch):
    # Actuals hover around 100; the constant presim pred (500) is far off, so the
    # trailing median of the last 20 originals should win and w* must be 0.
    texts = [f'post {i}' for i in range(6)]
    acts = [100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
    holdout, null, pred_map = _toy_holdout(tmp_path, texts, acts)
    monkeypatch.setattr(pb, 'predict_impressions', lambda text, account='diceai0': pred_map[text])

    out = tmp_path / 'out.json'
    pb.main(['--holdout', str(holdout), '--null', str(null),
             '--out', str(out), '--account', 'toy', '--shrink'])
    data = json.loads(out.read_text(encoding='utf-8'))

    # trailing-median default: first row has no priors -> presim fallback (500),
    # the rest predict the prior median (100) -> MAE = 400/6.
    expected_default = (abs(500.0 - 100.0) + 0 * 5) / 6
    assert data['default_prediction'] == 'trailing_median_last_20_same_account_originals'
    assert data['trailing_window'] == 20
    assert data['mae_trailing_default'] == pytest.approx(round(expected_default, 4))
    # presim-only MAE is much worse (constant 500 vs all 100s)
    assert data['mae'] == pytest.approx(400.0)
    # the search therefore keeps the trailing median (w*=0) and reports its MAE
    assert data['w'] == pytest.approx(0.0)
    assert data['mae_shrunk'] == pytest.approx(round(expected_default, 4))
    assert data['mae_shrunk'] < data['mae']
    assert data['presim_residual_useful'] is False


# --- --since filter (T1205-2145-FWD-MAE) -------------------------------------

def test_since_filters_rows_and_reports_n_and_mae_trailing_default(tmp_path, monkeypatch):
    # Toy holdout: one row before the cutoff, one exactly at it (excluded:
    # "after" is strict), two after it. Constant presim pred 500 vs actuals 100.
    rows = [
        {"id": "0", "text": "old",   "created_at": "2026-10-13T00:00:00Z", "impressions": 100},
        {"id": "1", "text": "edge",  "created_at": "2026-10-13T01:30:00Z", "impressions": 100},
        {"id": "2", "text": "new1",  "created_at": "2026-10-13T02:00:00Z", "impressions": 100},
        {"id": "3", "text": "new2",  "created_at": "2026-10-13T03:00:00Z", "impressions": 100},
    ]
    holdout = tmp_path / 'toy.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 10.0})
    out = tmp_path / 'out.json'
    monkeypatch.setattr(pb, 'predict_impressions',
                        lambda text, account='diceai0': 500.0)

    # Naive --since is treated as UTC; row timestamps carry 'Z'.
    pb.main(['--holdout', str(holdout), '--null', str(null),
             '--out', str(out), '--account', 'toy',
             '--since', '2026-10-13T01:30'])
    data = json.loads(out.read_text(encoding='utf-8'))

    # only the two rows strictly after 01:30 are scored
    assert data['n'] == 2
    # trailing-median default over the filtered rows: first has no priors ->
    # presim fallback (500 vs 100 -> err 400); second predicts median 100 -> 0.
    assert data['mae_trailing_default'] == pytest.approx(200.0)
    # presim-only MAE: both filtered rows predict 500 vs actual 100 -> 400.
    assert data['mae'] == pytest.approx(400.0)
    assert data['since'] == '2026-10-13T01:30'

    # without --since all four rows score
    report_all = pb.backtest(str(holdout), str(null), account='toy')
    assert report_all['n'] == 4
    # trailing default over all rows: [500, 100, 100, 100] -> MAE 100
    assert report_all['mae_trailing_default'] == pytest.approx(100.0)


def test_invalid_since_is_rejected(tmp_path):
    rows = [{"id": "0", "text": "x", "created_at": "2026-10-13T00:00:00Z", "impressions": 100}]
    holdout = tmp_path / 'toy.jsonl'
    _write_jsonl(holdout, rows)
    null = tmp_path / 'null.json'
    _write_json(null, {"null_mae": 10.0})
    with pytest.raises(SystemExit):
        pb.main(['--holdout', str(holdout), '--null', str(null),
                 '--out', str(tmp_path / 'out.json'), '--since', 'not-a-date'])
    with pytest.raises(ValueError):
        pb.backtest(str(holdout), str(null), account='toy', since='not-a-date')
