#!/usr/bin/env python3
"""Contract test for the shrunk presim default (T1208-0030-PRESIM-SHRINK-DEFAULT).

x_presim.score writes `score_shrunk = trailing_median + 0.1*(presim - trailing_median)`
(FPP3 shrinkage). Holdout-1207 measured w=0.1 at MAE 220.31 vs null 277.14
(-20.5%, the grid minimum). Raw `pred_impr` stays the trailing median.

Run:  python3 -m pytest -q team/scripts/tests -k shrunk
"""
import csv
import math
import os
import sys

import pytest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import x_presim


def test_shrunk_w_is_pooled_optimum():
    # T1212-1630-PRESIM-W-POOLED-REDO: the finer {0,0.05,0.1,0.15,0.2,0.3} grid
    # over holdout-1207 + holdout-1211 puts the argmin at 0.15 (see
    # test_presim_pooled_w.py for the recomputation from the frozen cohorts).
    assert x_presim.SHRINK_W == 0.15


def test_score_shrunk_formula():
    # score_shrunk = (1-w)*median + w*presim, with w = SHRINK_W
    w = x_presim.SHRINK_W
    assert x_presim.score_shrunk(100.0, 200.0) == pytest.approx((1 - w) * 100.0 + w * 200.0)
    assert x_presim.score_shrunk(100.0, 100.0) == pytest.approx(100.0)
    # ordering: median <= shrunk <= presim when presim is higher
    d, p = 100.0, 400.0
    s = x_presim.score_shrunk(d, p)
    assert d < s < p
    # presim below the median pulls the point estimate down
    assert x_presim.score_shrunk(400.0, 100.0) < 400.0


def test_score_shrunk_clamps_negative_inputs():
    # a negative residual never yields negative reach
    w = x_presim.SHRINK_W
    assert x_presim.score_shrunk(-50.0, -50.0) == 0.0
    assert x_presim.score_shrunk(100.0, -999.0) == pytest.approx((1 - w) * 100.0)


def _empty_log(tmp_path):
    path = tmp_path / 'presim-log.csv'
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        csv.writer(fh).writerow(x_presim.FIELDS)
    return path


def test_score_row_has_score_shrunk_equal_to_formula(tmp_path, monkeypatch):
    log = _empty_log(tmp_path)
    monkeypatch.setattr(x_presim, 'LOG', str(log))
    monkeypatch.setattr(x_presim, 'METRICS', str(tmp_path / 'missing.csv'))

    text = 'Shipped a new paywall flow in 3 days. Revenue is up 12% this week.'
    (row, _) = x_presim.score([dict(id='1', text=text)], 'acc', 'heuristic', 'x', write=False)[0]

    assert 'score_shrunk' in row
    # raw point estimate stays the trailing median (50.0 with no metrics history)
    assert row['pred_impr'] == 50.0
    # shrunk = (1-w)*50 + w*presim, i.e. the median lifted toward the panel
    w = x_presim.SHRINK_W
    expected = (1 - w) * 50.0 + w * row['pred_impr_presim']
    assert row['score_shrunk'] == pytest.approx(round(expected, 1), abs=0.05)
    # the shrink only nudges the median, it does not replace it with the panel
    assert row['score_shrunk'] != row['pred_impr_presim']
