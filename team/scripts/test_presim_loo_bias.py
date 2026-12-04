"""Tests for x_presim.calib_loo_bias and the calib-loo CLI (T1204-0945-PRESIM-LOO-BIAS)."""
import csv
import json
import math
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_presim

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x_presim.py')


def _expected(pairs):
    diffs = [math.log1p(float(p)) - math.log1p(float(a)) for p, a in pairs]
    n = len(diffs)
    mae = sum(abs(d) for d in diffs) / n
    if n == 1:
        return n, mae, mae
    loo = sum(abs(d - (sum(diffs) - d) / (n - 1)) for d in diffs) / n
    return n, mae, loo


def test_calib_loo_bias_matches_manual_loo():
    pairs = [(100.0, 50.0), (200.0, 100.0), (50.0, 25.0), (10.0, 10.0)]
    n, mae, loo = _expected(pairs)
    res = x_presim.calib_loo_bias(pairs)
    assert res['n'] == n
    assert res['mae_log'] == pytest.approx(mae)
    assert res['mae_log_loo'] == pytest.approx(loo)
    # removing each pair's own residual from the offset estimate must help here
    assert res['mae_log_loo'] < res['mae_log']


def test_calib_loo_bias_empty():
    assert x_presim.calib_loo_bias([]) == dict(n=0, mae_log=0.0, mae_log_loo=0.0)
    assert x_presim.calib_loo_bias(None) == dict(n=0, mae_log=0.0, mae_log_loo=0.0)


def test_calib_loo_bias_single_pair():
    res = x_presim.calib_loo_bias([(10.0, 5.0)])
    assert res['n'] == 1
    # LOO offset undefined with one pair: falls back to the raw mae_log
    assert res['mae_log_loo'] == res['mae_log'] == pytest.approx(math.log1p(10.0) - math.log1p(5.0))


def test_calib_loo_bias_dict_pairs_and_skips():
    pairs = [
        {'pred_impr': '100', 'actual_impr': '50'},
        {'pred_impr': '200', 'actual_impr': ''},      # no actual: skipped
        {'pred': '300', 'actual': '100'},              # alternate key names
        {'pred_impr': 'oops', 'actual_impr': '5'},     # non-numeric pred: skipped
        'garbage',                                     # not a pair: skipped
    ]
    usable = [(100.0, 50.0), (300.0, 100.0)]
    n, mae, loo = _expected(usable)
    res = x_presim.calib_loo_bias(pairs)
    assert res['n'] == n == 2
    assert res['mae_log'] == pytest.approx(mae)
    assert res['mae_log_loo'] == pytest.approx(loo)
    # with two pairs each LOO offset is just the other diff, so corrected errors are equal
    assert res['mae_log_loo'] == pytest.approx(abs((math.log1p(100) - math.log1p(50)) - (math.log1p(300) - math.log1p(100))))


def test_calib_loo_cli(tmp_path):
    """calib-loo prints {n, mae_log, mae_log_loo} from the presim log (ANICCA_OPS-rooted)."""
    log_dir = tmp_path / 'team' / 'metrics'
    log_dir.mkdir(parents=True)
    log_path = log_dir / 'presim-log.csv'
    with open(log_path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=x_presim.FIELDS)
        w.writeheader()
        w.writerow({'pred_impr': '100', 'actual_impr': '50', 'text_preview': 'a'})
        w.writerow({'pred_impr': '200', 'actual_impr': '100', 'text_preview': 'b'})
        w.writerow({'pred_impr': '999', 'actual_impr': '', 'text_preview': 'unscored'})
    env = dict(os.environ, ANICCA_OPS=str(tmp_path))
    r = subprocess.run([sys.executable, SCRIPT, 'calib-loo'], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    n, mae, loo = _expected([(100.0, 50.0), (200.0, 100.0)])
    assert out['n'] == n == 2
    assert out['mae_log'] == pytest.approx(mae)
    assert out['mae_log_loo'] == pytest.approx(loo)


def test_calib_loo_cli_missing_log(tmp_path):
    env = dict(os.environ, ANICCA_OPS=str(tmp_path))
    r = subprocess.run([sys.executable, SCRIPT, 'calib-loo'], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout.strip()) == dict(n=0, mae_log=0.0, mae_log_loo=0.0)
