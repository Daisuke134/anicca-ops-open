"""Tests for x_presim calibration helpers: calib_error, calib_error_pairs, load_calib_rows."""
import json
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_presim


def test_calib_error_scalars():
    assert x_presim.calib_error(100.0, 50.0) == pytest.approx(abs(math.log(100.0 / 50.0)))
    assert x_presim.calib_error(50.0, 50.0) == 0.0


def test_calib_error_lists():
    # averaged elementwise over equal-length lists
    e1 = abs(math.log(200.0 / 100.0))
    e2 = abs(math.log(50.0 / 100.0))
    assert x_presim.calib_error([200.0, 50.0], [100.0, 100.0]) == pytest.approx((e1 + e2) / 2)


def test_calib_error_skips_nonpositive():
    assert x_presim.calib_error(0.0, 0.0) == 0.0          # equal zeros count as 0
    assert x_presim.calib_error(0.0, 10.0) == 0.0         # skipped -> no valid pairs
    assert x_presim.calib_error(-5.0, 10.0) == 0.0
    assert x_presim.calib_error('x', 10.0) == 0.0


def test_calib_error_pairs_tuples_and_dicts():
    pairs = [(100.0, 50.0), {'pred_impr': '200', 'actual_impr': '100'},
             {'pred': '50', 'actual': '25'}, {'pred_impr': '9', 'actual_impr': ''}]
    res = x_presim.calib_error_pairs(pairs)
    diffs = [math.log1p(100.0) - math.log1p(50.0),
             math.log1p(200.0) - math.log1p(100.0),
             math.log1p(50.0) - math.log1p(25.0)]
    assert res['n'] == 3
    assert res['mae_log'] == pytest.approx(sum(abs(d) for d in diffs) / 3)
    assert res['bias_log'] == pytest.approx(sum(diffs) / 3)


def test_calib_error_pairs_empty():
    assert x_presim.calib_error_pairs([]) == dict(n=0, mae_log=0.0, bias_log=0.0)
    assert x_presim.calib_error_pairs(None) == dict(n=0, mae_log=0.0, bias_log=0.0)


def test_load_calib_rows(tmp_path):
    path = tmp_path / 'calib-1.json'
    path.write_text(json.dumps({'rows': [
        {'pred_impr': '100', 'actual_impr': '50'},
        {'pred_impr': '', 'actual_impr': '10'},
        {'pred_impr': 'oops', 'actual_impr': '10'},
        'junk',
        {'pred_impr': '30', 'actual_impr': '15'},
    ]}), encoding='utf-8')
    rows = x_presim.load_calib_rows(str(path))
    assert rows == [dict(pred_impr=100.0, actual_impr=50.0),
                    dict(pred_impr=30.0, actual_impr=15.0)]


def test_load_calib_rows_missing_and_bare_list(tmp_path):
    assert x_presim.load_calib_rows(str(tmp_path / 'nope.json')) == []
    bad = tmp_path / 'bad.json'
    bad.write_text('{not json', encoding='utf-8')
    assert x_presim.load_calib_rows(str(bad)) == []
    bare = tmp_path / 'bare.json'
    bare.write_text(json.dumps([{'pred_impr': 10, 'actual_impr': 5}]), encoding='utf-8')
    assert x_presim.load_calib_rows(str(bare)) == [dict(pred_impr=10.0, actual_impr=5.0)]
