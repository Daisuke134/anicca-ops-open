#!/usr/bin/env python3
"""Offline contract test for team/scripts/logicpot_daily.py (T1206-2035).

No network, no key. Uses the committed 2026-12-06 instance and synthetic
mini-instances. Locks in:
  * knapsack_set returns the exact area-knapsack upper bound and a set whose
    area fits the bin,
  * verify_pack rejects overflow and overlap,
  * bestpair_pack + fill_gaps always produce a valid (no-overlap, no-overflow)
    packing,
  * solve_pack beats the 12/06 baseline and stays <= the upper bound,
  * to_solution emits the documented {"solution":[{id,x,y,r}]} shape,
  * the submission-rate counter reads the jsonl log correctly.

Run: python3 -m pytest team/scripts/test_logicpot_daily.py -q
"""
import json
import os
import sys
import time

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logicpot_daily as lp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INST = os.path.join(os.path.dirname(HERE), "benchmark", "logicpot", "2026-12-06.json")


def _mini(width=10, height=6):
    # a tiny instance with known optimum: two 5x3 (value 6) + two 5x3 (value 5)
    items = [
        {"id": 0, "w": 5, "h": 3, "value": 6},
        {"id": 1, "w": 3, "h": 5, "value": 6},
        {"id": 2, "w": 5, "h": 3, "value": 5},
        {"id": 3, "w": 5, "h": 3, "value": 5},
        {"id": 4, "w": 10, "h": 7, "value": 99},  # does not fit (too tall)
    ]
    return {"day": "mini", "family": "pack", "width": width, "height": height,
            "baseline": 0, "keeper": 0, "items": items}


def test_knapsack_upper_bound_matches_reference():
    inst = json.load(open(INST))
    ub, chosen = lp.knapsack_set(inst["items"], inst["width"] * inst["height"])
    assert ub == 174637
    area = sum(it["w"] * it["h"] for it in chosen)
    assert area <= inst["width"] * inst["height"]


def test_verify_pack_detects_overflow_and_overlap():
    by_id = {0: {"id": 0, "w": 4, "h": 4, "value": 1}, 1: {"id": 1, "w": 4, "h": 4, "value": 1}}
    ok, _, why = lp.verify_pack([(0, 8, 8, 0)], by_id, 10, 10)  # 8+4>10 font
    assert not ok and why == "overflow"
    ok, _, why = lp.verify_pack([(0, 0, 0, 0), (1, 0, 0, 0)], by_id, 10, 10)
    assert not ok and why == "overlap"
    ok, v, why = lp.verify_pack([(0, 0, 0, 0)], by_id, 10, 10)
    assert ok and v == 1 and why == "ok"


def test_bestpair_and_fill_are_always_valid():
    inst = _mini()
    ub, chosen = lp.knapsack_set(inst["items"], inst["width"] * inst["height"])
    by_id = {it["id"]: it for it in inst["items"]}
    for alpha, ew, ww in ((1.0, 2000, 0.5), (3.0, 5000, 1.0), (0.5, 1000, 0.0)):
        free, placed = lp.bestpair_pack(inst["width"], inst["height"], chosen, alpha, ew, ww)
        used = {p[0] for p in placed}
        free, placed = lp.fill_gaps(free, placed, [it for it in inst["items"] if it["id"] not in used])
        ok, v, why = lp.verify_pack(placed, by_id, inst["width"], inst["height"])
        assert ok, why
        # the 10x7 item can never be placed, so j=4 is never chosen
        assert 4 not in {p[0] for p in placed}


def test_solve_pack_beats_baseline_and_bounds():
    inst = json.load(open(INST))
    best, placed, ub = lp.solve_pack(inst, time_limit=8.0, seed=1)
    assert ub == 174637
    by_id = {it["id"]: it for it in inst["items"]}
    ok, v, why = lp.verify_pack(placed, by_id, inst["width"], inst["height"])
    assert ok, why
    assert v == best
    assert best > inst["baseline"]          # 106,983
    assert best <= ub                        # never exceed the area bound


def test_solution_shape():
    placed = [(7, 0, 0, 1), (9, 3, 4, 0)]
    sol = lp.to_solution(placed)
    assert list(sol) == ["solution"]
    assert sol["solution"][0] == {"id": 7, "x": 0, "y": 0, "r": 1}


def test_submission_counter(tmp_path, monkeypatch):
    log = tmp_path / "s.jsonl"
    monkeypatch.setattr(lp, "SUBMIT_LOG", str(log))
    now = time.time()
    rows = [
        {"at": now - 10, "day": "x"},
        {"at": now - 3700, "day": "x"},  # older than an hour -> not counted
        {"at": now - 5, "day": "x"},
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert lp.submissions_last_hour() == 2


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
