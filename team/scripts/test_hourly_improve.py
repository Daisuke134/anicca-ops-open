#!/usr/bin/env python3
"""Tests for hourly_improve.py lane judges. No network, no clock drift."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hourly_improve as hi  # noqa: E402

JST = timezone(timedelta(hours=9))


def _write_tree(tmp: Path, ledger: list[dict], champion: dict, latest: dict) -> Path:
    (tmp / "team/bench/colab").mkdir(parents=True, exist_ok=True)
    (tmp / "team/benchmark").mkdir(parents=True, exist_ok=True)
    (tmp / "files/eval/managerbench").mkdir(parents=True, exist_ok=True)
    with (tmp / "team/bench/colab/LEDGER.jsonl").open("w") as fh:
        for r in ledger:
            fh.write(json.dumps(r) + "\n")
    (tmp / "team/bench/colab/CHAMPION.json").write_text(json.dumps(champion))
    (tmp / "team/benchmark/latest.json").write_text(json.dumps(latest))
    (tmp / "files/eval/managerbench/baseline-2026-11-15.json").write_text("{}")
    return tmp


def _patch_root(monkeypatch_root: Path, fn):
    old = hi.ROOT
    hi.ROOT = monkeypatch_root
    try:
        return fn()
    finally:
        hi.ROOT = old


def test_model_kept_ok(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    ledger = [{"status": "KEPT", "candidate": "c0", "ts_jst": "2026-12-01 18:47 JST",
               "receipt": {"eval_mae_log1p": 0.5654}}]
    root = _write_tree(tmp_path, ledger, {"eval_mae_log1p": 0.5654}, {"generated_at": "2026-12-01T18:00:00+09:00", "overall": 31.3})
    lane = _patch_root(root, lambda: hi.lane_model(now))
    assert lane["status"] == "OK", lane
    assert lane["last_mae"] == 0.5654


def test_model_failed(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    ledger = [{"status": "FAILED", "candidate": "c6", "ts_jst": "2026-12-01 17:50 JST"}]
    root = _write_tree(tmp_path, ledger, {"eval_mae_log1p": 0.5654}, {})
    lane = _patch_root(root, lambda: hi.lane_model(now))
    assert lane["status"] == "FAILED"
    assert "job.log" in lane["next_action"]


def test_model_regression(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    ledger = [{"status": "KEPT", "ts_jst": "2026-12-01 18:47 JST",
               "receipt": {"eval_mae_log1p": 0.9}}]
    root = _write_tree(tmp_path, ledger, {"eval_mae_log1p": 0.5654}, {})
    lane = _patch_root(root, lambda: hi.lane_model(now))
    assert lane["status"] == "REGRESSION"


def test_model_stale(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    ledger = [{"status": "KEPT", "ts_jst": "2026-12-01 10:00 JST",
               "receipt": {"eval_mae_log1p": 0.5}}]
    root = _write_tree(tmp_path, ledger, {"eval_mae_log1p": 0.5654}, {})
    lane = _patch_root(root, lambda: hi.lane_model(now))
    assert lane["status"] == "STALE"
    assert lane["age_h"] == 9.0


def test_eval_missing_is_unmeasured(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    root = _write_tree(tmp_path, [], {}, {})
    lane = _patch_root(root, lambda: hi.lane_eval(now))
    assert lane["status"] == "UNMEASURED"


def test_publication_missing_number(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    (tmp_path / "files/research-master-deck").mkdir(parents=True)
    (tmp_path / "files/research-book-master.md").write_text("champion 0.5890")
    (tmp_path / "files/autonomous-company-book.md").write_text("champion")
    (tmp_path / "files/research-master-deck/master-deck.md").write_text("deck")
    lane = _patch_root(tmp_path, lambda: hi.lane_publication(now, 0.5654))
    assert lane["status"] == "STALE"
    assert set(lane["missing_champion_number"]) == {"book", "company_book", "deck"}


def test_publication_all_present(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    (tmp_path / "files/research-master-deck").mkdir(parents=True)
    (tmp_path / "files/research-book-master.md").write_text("MAE 0.5654")
    (tmp_path / "files/autonomous-company-book.md").write_text("MAE 0.5654")
    (tmp_path / "files/research-master-deck/master-deck.md").write_text("MAE 0.5654")
    lane = _patch_root(tmp_path, lambda: hi.lane_publication(now, 0.5654))
    assert lane["missing_champion_number"] == []


def test_product_unmeasured_without_tests(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    (tmp_path / "team/product/sim-product").mkdir(parents=True)
    lane = _patch_root(tmp_path, lambda: hi.lane_product(now))
    assert lane["status"] == "UNMEASURED"


def test_xresearch_lane(tmp_path):
    now = datetime(2026, 12, 1, 19, 0, tzinfo=JST)
    (tmp_path / "team/research").mkdir(parents=True)
    lane = _patch_root(tmp_path, lambda: hi.lane_xresearch(now))
    assert lane["status"] == "STALE"
    (tmp_path / "team/research/X-DIGEST-2026-12-01.md").write_text("## 19:00 JST\nitem\n")
    lane = _patch_root(tmp_path, lambda: hi.lane_xresearch(now))
    assert lane["status"] == "OK"
