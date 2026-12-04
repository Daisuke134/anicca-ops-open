"""Tests for the pure calib_error(pred, actual) = |ln(pred/actual)| in x_presim.py."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from x_presim import calib_error


def test_calib_error_equal_is_zero():
    assert calib_error(100.0, 100.0) == 0.0
    assert calib_error(1, 1) == 0.0


def test_calib_error_two_x_is_ln2():
    assert math.isclose(calib_error(2.0, 1.0), math.log(2), rel_tol=1e-12)
    assert math.isclose(calib_error(1.0, 2.0), math.log(2), rel_tol=1e-12)


def test_calib_error_zero_guard():
    # Zero/non-positive pairs must not raise or produce inf/nan.
    for pred, actual in [(0.0, 0.0), (5.0, 0.0), (0.0, 5.0), (-1.0, 3.0), (None, 2.0)]:
        err = calib_error(pred, actual)
        assert isinstance(err, float)
        assert math.isfinite(err)
    assert calib_error(0.0, 0.0) == 0.0
    assert calib_error(5.0, 0.0) == 0.0


def test_calib_error_list_mean():
    # Lists are averaged elementwise: mean(|ln(2/1)|, |ln(4/2)|) = ln(2).
    assert math.isclose(calib_error([2.0, 4.0], [1.0, 2.0]), math.log(2), rel_tol=1e-12)
    # Mixed list with a zero-guarded pair: only the valid pair counts.
    assert math.isclose(calib_error([2.0, 5.0], [1.0, 0.0]), math.log(2), rel_tol=1e-12)
