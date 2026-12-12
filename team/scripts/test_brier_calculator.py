#!/usr/bin/env python3
"""Offline contract test for team/scripts/brier_calculator.py.

Proves: Brier math, append-only lock refusal (the whole point), scoring skips
unresolved rows, and the client-dialog score over the real repo file.
Run: python3 -m pytest team/scripts/test_brier_calculator.py -q
"""
import json
import pathlib
import subprocess
import sys
import tempfile

SCRIPT = pathlib.Path(__file__).resolve().parent / "brier_calculator.py"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True)


def test_brier_values():
    sys.path.insert(0, str(SCRIPT.parent))
    import brier_calculator as bc
    assert abs(bc.brier(0.8, 1) - 0.04) < 1e-12
    assert abs(bc.brier(0.2, 0) - 0.04) < 1e-12
    assert bc.brier(0.5, 0) == 0.25 and bc.brier(0.5, 1) == 0.25
    mean, n = bc.mean_brier([(0.8, 1), (0.2, 0)])
    assert abs(mean - 0.04) < 1e-12 and n == 2
    assert bc.mean_brier([]) == (None, 0)


def test_lock_is_append_only():
    with tempfile.TemporaryDirectory() as d:
        lp = pathlib.Path(d) / "locks.jsonl"
        a = run("lock", "--surface", "x_post", "--stimulus-id", "s1",
                "--intervention-id", "i1", "--p", "0.3",
                "--outcome-def", "likes_gt_median", "--model-version", "m1",
                "--locks", str(lp))
        assert a.returncode == 0, a.stderr
        assert len(lp.read_text().splitlines()) == 1
        # identical lock is refused, file unchanged
        b = run("lock", "--surface", "x_post", "--stimulus-id", "s1",
                "--intervention-id", "i1", "--p", "0.9",
                "--outcome-def", "likes_gt_median", "--model-version", "m1",
                "--locks", str(lp))
        assert b.returncode != 0 and "REFUSED" in (b.stderr + b.stdout)
        assert len(lp.read_text().splitlines()) == 1
        rec = json.loads(lp.read_text().splitlines()[0])
        assert rec["p_pred"] == 0.3  # original value never overwritten
        # a different intervention appends
        c = run("lock", "--surface", "x_post", "--stimulus-id", "s2",
                "--intervention-id", "i2", "--p", "0.6",
                "--outcome-def", "likes_gt_median", "--model-version", "m1",
                "--locks", str(lp))
        assert c.returncode == 0
        assert len(lp.read_text().splitlines()) == 2


def test_lock_rejects_bad_probability():
    with tempfile.TemporaryDirectory() as d:
        lp = pathlib.Path(d) / "locks.jsonl"
        r = run("lock", "--surface", "s", "--stimulus-id", "s", "--intervention-id", "i",
                "--p", "1.5", "--outcome-def", "d", "--model-version", "m", "--locks", str(lp))
        assert r.returncode != 0 and not lp.exists()


def test_score_joins_outcomes_and_skips_unresolved():
    with tempfile.TemporaryDirectory() as d:
        lp = pathlib.Path(d) / "locks.jsonl"
        op = pathlib.Path(d) / "outcomes.jsonl"
        for iid, p in (("i1", 0.8), ("i2", 0.2), ("i3", 0.5)):
            run("lock", "--surface", "s", "--stimulus-id", iid, "--intervention-id", iid,
                "--p", str(p), "--outcome-def", "d", "--model-version", "m", "--locks", str(lp))
        # i1 -> 1, i2 -> 0 ; i3 unresolved
        op.write_text(json.dumps({"intervention_id": "i1", "y_obs": 1}) + "\n" +
                      json.dumps({"intervention_id": "i2", "y_obs": 0}) + "\n")
        r = run("score", "--locks", str(lp), "--outcomes", str(op), "--json")
        assert r.returncode == 0, r.stderr
        out = json.loads(r.stdout)
        assert out["n"] == 2 and out["unresolved"] == 1
        assert abs(out["mean_brier"] - 0.04) < 1e-12


def test_client_dialog_real_rows_score():
    r = run("score", "--source", "client-dialog", "--json")
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    # 18 terminal rows exist in the real repo file today; 20 are 'pending'.
    assert out["n"] == 18
    assert abs(out["mean_brier"] - 0.0520) < 0.0005
    assert out["unresolved"] == 20


def test_inventory_complete_pairs_now_is_zero():
    r = run("inventory")
    assert r.returncode == 0, r.stderr
    inv = json.loads(r.stdout)
    assert inv["stimulus_response_log"]["complete_pairs"] == 0
    assert inv["client_dialog_interventions"]["locked_before_execution"] == 0
    assert inv["_summary"]["brier_scorable_complete_pairs_now"] == 0


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
