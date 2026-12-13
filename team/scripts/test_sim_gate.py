"""Tests for sim_gate FAIL-CLOSED preregistration (Issue #1953, presim-b).

A record without intervention_id, or without a prediction probability in
[0, 1], must FAIL: no preregistration record = no publish/reserve.
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_gate  # noqa: E402

VALID = {
    "action_id": "int-20261213-test-01",
    "action_type": "instagram_post",
    "alternatives": [{"id": "a", "description": "x"},
                     {"id": "b", "description": "y"}],
    "chosen_id": "a",
    "twin_reactions": [{"segment": "s", "likes": "l",
                        "dislikes": "d", "reason": "r"}],
    "prediction": {"metric": "views_24h", "range": "[100,500]",
                   "probability": 0.6},
    "registered_at": "2026-12-13T12:00:00+09:00",
    "intervention_id": "int-20261213-test-01",
}


def rec(**over):
    r = copy.deepcopy(VALID)
    r.update(over)
    return r


def test_valid_record_passes():
    assert sim_gate.check(rec()) == []


def test_missing_intervention_id_fails():
    r = rec()
    del r["intervention_id"]
    assert "missing:intervention_id" in sim_gate.check(r)


def test_empty_intervention_id_fails():
    assert "missing:intervention_id" in sim_gate.check(
        rec(intervention_id=""))


def test_missing_probability_fails():
    r = rec()
    del r["prediction"]["probability"]
    assert "prediction_probability_missing" in sim_gate.check(r)


def test_probability_out_of_range_fails():
    for p in (-0.1, 1.5, "high"):
        r = rec()
        r["prediction"]["probability"] = p
        assert "prediction_probability_invalid" in sim_gate.check(r), p


def test_probability_bounds_pass():
    for p in (0, 0.0, 1, 1.0):
        r = rec()
        r["prediction"]["probability"] = p
        assert sim_gate.check(r) == [], p
