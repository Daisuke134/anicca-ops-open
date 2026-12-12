#!/usr/bin/env python3
"""Regression test for the pooled presim shrink weight (T1212-1630-PRESIM-W-POOLED-REDO).

Pins x_presim.SHRINK_W to the argmin of the pooled fine-grid MAE sweep over the
committed holdout cohorts (holdout-1207 + holdout-1211) and proves the win is real
(argmin beats the old coarse step-0.1 choice), so a silent regression back to 0.1 —
or an edit that drops a cohort — fails here.

The argmin is recomputed from the frozen holdout files with the shipped backtest
primitives (presim_holdout_backtest._pairs / shrink_predictions via presim_pooled_w),
so the test needs no network and cannot silently pass on a fabricated number.

Run:  python3 -m pytest -q team/scripts/tests/test_presim_pooled_w.py
Grep: SHRINK_W pooled argmin -> POOLED_OPT_W
"""
import os
import sys

import pytest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import x_presim
import presim_pooled_w as pw

# Pooled {0,0.05,0.1,0.15,0.2,0.3} argmin over holdout-1207 + holdout-1211.
POOLED_OPT_W = 0.15


def test_holdout_cohorts_present():
    for path in pw.DEFAULT_HOLDOUTS:
        assert os.path.exists(path), f'missing holdout cohort {path}'


def test_shrink_w_is_pooled_argmin():
    # grep-able pin: SHRINK_W == pooled argmin
    assert x_presim.SHRINK_W == POOLED_OPT_W


def test_pooled_sweep_argmin_recomputes_from_frozen_holdouts():
    res = pw.pooled_sweep(pw.DEFAULT_HOLDOUTS, pw.DEFAULT_GRID)
    assert res['argmin'] == POOLED_OPT_W
    # the finer grid must actually beat the old coarse step-0.1 choice
    assert res['pooled_mae'][POOLED_OPT_W] < res['pooled_mae'][0.1]
    # both committed cohorts are scored; total n equals the per-cohort sum
    assert res['n'] == sum(res['cohorts'].values())
    assert res['n'] >= 20


def test_each_cohort_contributes_rows():
    res = pw.pooled_sweep(pw.DEFAULT_HOLDOUTS, pw.DEFAULT_GRID)
    for name, n in res['cohorts'].items():
        assert n > 0, f'cohort {name} is empty'


def test_single_holdout_1207_also_prefers_finer_min():
    # The two-cohort argmin is not driven only by the tiny 1211 cohort: holdout-1207
    # alone (20 mature rows) also minimises at 0.15 on the finer grid.
    res = pw.pooled_sweep([pw.DEFAULT_HOLDOUTS[0]], pw.DEFAULT_GRID)
    assert res['argmin'] == POOLED_OPT_W
