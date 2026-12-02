#!/usr/bin/env python3
"""Tests for scripts/trace_event.py + the RULE TRACE-ALL daily file contract.

Run: python3 -m pytest team/scripts/test_trace_event.py -q

Covers:
  * record schema / validation (status + required fields)
  * append -> one JSON line, dedupe on re-run
  * today's real team/traces/YYYY-MM-DD.jsonl exists with >= 1 valid line
    (the T1201-0935-BP-TRACE-MISS acceptance: "today's trace file exists with
    >=1 line from the loop + test passes")
"""

import argparse
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace_event as te  # noqa: E402

JST = timezone(timedelta(hours=9))
REQUIRED = ("ts", "agent", "task", "platform", "action", "status", "proof_url", "money_jpy", "trace_id")


def ns(**kw):
    base = dict(agent="@command-code", task="T-DEMO", platform="agent_loop",
               action="claim", status="started", proof_url="", money_jpy=0,
               ts="2026-12-01 11:20 JST")
    base.update(kw)
    return argparse.Namespace(**base)


def test_build_record_ok():
    rec, dt = te.build_record(ns())
    for k in REQUIRED:
        assert k in rec, k
    assert rec["status"] == "started"
    assert len(rec["trace_id"]) == 32
    assert dt.tzinfo is not None


def test_build_record_bad_status():
    with pytest.raises(SystemExit):
        te.build_record(ns(status="bogus"))


def test_build_record_requires_fields():
    with pytest.raises(SystemExit):
        te.build_record(ns(agent=""))


def test_append_then_dedupe(tmp_path):
    rec, dt = te.build_record(ns())
    path = te.jsonl_path_for(dt, tmp_path)
    te.append_jsonl(path, rec)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["trace_id"] == rec["trace_id"]
    # same event again -> trace_id already present, not appended twice
    existing = te.load_existing_ids(path)
    assert rec["trace_id"] in existing


def test_today_file_contract():
    """The acceptance for T1201-0935-BP-TRACE-MISS: today's trace file exists
    with >= 1 valid line (written by the loop via scripts/trace_event.py)."""
    today = datetime.now(JST).strftime("%Y-%m-%d")
    path = ROOT / "team" / "traces" / f"{today}.jsonl"
    assert path.exists(), f"missing today's trace file: {path.relative_to(ROOT)}"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines, f"empty trace file: {path.relative_to(ROOT)}"
    for ln in lines:
        obj = json.loads(ln)  # every line must be valid JSON
        for k in REQUIRED:
            assert k in obj, f"line missing {k}"
        assert obj["status"] in te.STATUSES
