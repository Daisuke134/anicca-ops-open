#!/usr/bin/env python3
"""Contract test for the `--record` half of youtube_live_continuity_check.py — run:
   python3 -m pytest team/scripts/direct/test_youtube_live_continuity_check.py -q

Pins the invariants that let "record a run line while the token is blocked" be one deterministic
command instead of an agent retyping it every wake:

  1. A record appends exactly one dated line carrying the passed/total, distinct, runway, horizon
     and verdict of the run, ending in a newline.
  2. It is idempotent per JST day: a second record for the same day appends nothing.
  3. It appends safely when the notes file has no trailing newline (no line merge).
  4. A line for a different day still appends when another day is already present.
  5. A REGRESSION verdict is recorded honestly, not suppressed.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import youtube_live_continuity_check as c  # noqa: E402


def _result(today="2026-12-13", verdict="OK", passed=5):
    return {
        "today": today,
        "days_simulated": 45,
        "runway_days": 30,
        "horizon_end": "2027-01-11",
        "distinct": 45,
        "passed": passed,
        "total": 5,
        "verdict": verdict,
    }


def test_record_appends_one_line(tmp_path):
    p = tmp_path / "notes.md"
    rec = c.record_run_line(_result(), path=p)
    assert rec["recorded"] is True
    lines = p.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    line = lines[0]
    assert line.startswith("- 2026-12-13 ")
    assert "continuity:youtube_live_continuity_check" in line
    assert "5/5 checks" in line
    assert "distinct=45" in line
    assert "runway=30d" in line
    assert "horizon_end=2027-01-11" in line
    assert "verdict=OK" in line
    assert p.read_text(encoding="utf-8").endswith("\n")


def test_record_is_idempotent_per_day(tmp_path):
    p = tmp_path / "notes.md"
    assert c.record_run_line(_result(), path=p)["recorded"] is True
    rec2 = c.record_run_line(_result(), path=p)
    assert rec2["recorded"] is False
    assert rec2["reason"] == "already recorded today"
    assert len(p.read_text(encoding="utf-8").splitlines()) == 1


def test_record_after_file_without_trailing_newline(tmp_path):
    p = tmp_path / "notes.md"
    p.write_text("- 2026-12-12 06:38 continuity:youtube_live_continuity_check old", encoding="utf-8")
    c.record_run_line(_result(today="2026-12-13"), path=p)
    lines = p.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[1].startswith("- 2026-12-13 ")
    assert lines[1].endswith("CSV untouched)")


def test_record_different_day_still_appends(tmp_path):
    p = tmp_path / "notes.md"
    c.record_run_line(_result(today="2026-12-12"), path=p)
    c.record_run_line(_result(today="2026-12-13"), path=p)
    lines = p.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0].startswith("- 2026-12-12 ")
    assert lines[1].startswith("- 2026-12-13 ")


def test_regression_is_recorded_honestly(tmp_path):
    p = tmp_path / "notes.md"
    c.record_run_line(_result(verdict="REGRESSION", passed=4), path=p)
    line = p.read_text(encoding="utf-8").strip()
    assert "4/5 checks" in line
    assert "verdict=REGRESSION" in line
