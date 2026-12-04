#!/usr/bin/env python3
"""Self-contained tests for presim_holdout_backtest.py (tmp_path only, no network)."""
import json, math, os, statistics, sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presim_holdout_backtest as pb
import x_presim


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


def test_real_holdout_file_shape():
    # The shipped holdout parses and every row yields a usable pair count.
    if not os.path.exists(pb.DEFAULT_HOLDOUT):
        pytest.skip('holdout file not present')
    rows = pb.load_holdout(pb.DEFAULT_HOLDOUT)
    assert len(rows) > 0
    assert all('id' in r and 'impressions' in r for r in rows)
