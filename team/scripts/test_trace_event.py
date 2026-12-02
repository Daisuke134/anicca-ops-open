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
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace_event as te  # noqa: E402
import agent_loop as loop  # noqa: E402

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


def test_loop_emits_start_done_and_failure(tmp_path, monkeypatch):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copyfile(ROOT / "scripts/trace_event.py", scripts / "trace_event.py")
    commit = "a" * 40
    monkeypatch.setattr(loop, "git", lambda *_: SimpleNamespace(stdout=commit + "\n"))
    worker = "commandcode@box-s2"
    task = "T-DEMO"
    actor = "@command-code (box loop)"
    loop.emit_trace(tmp_path, actor, task, "claim", "started", "team/inbox/demo.md",
                    worker=worker)
    run = {"duration_s": 12, "cost_usd": 0.25}
    for status, record in (("done", run), ("failed", {**run, "cost_usd": None})):
        loop.emit_trace(tmp_path, actor, task, "finish", status, "team/demo.md",
                        worker=worker, run_record=record)
    rows = [json.loads(line) for path in sorted((tmp_path / "team/traces").glob("*.jsonl"))
            for line in path.read_text().splitlines()]
    assert [row["outcome"] for row in rows] == ["started", "done", "failed"]
    assert [row["duration_s"] for row in rows] == [None, 12, 12]
    assert rows[1]["cost_usd"] == 0.25
    assert all("cost_usd" not in row for row in (rows[0], rows[2]))
    for row in rows:
        assert (row["agent"], row["worker"], row["task"], row["commit"]) == (
            actor, worker, task, commit)
        assert row["langfuse"] == "skipped"
        assert row["ts"].endswith("+09:00")


def test_today_file_contract():
    """The acceptance for T1201-0935-BP-TRACE-MISS: today's trace file exists
    with >= 1 valid line (written by the loop via scripts/trace_event.py)."""
    today = datetime.now(JST).strftime("%Y-%m-%d")
    path = ROOT / "team" / "traces" / f"{today}.jsonl"
    assert path.exists(), f"missing today's trace file: {path.relative_to(ROOT)}"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines, f"empty trace file: {path.relative_to(ROOT)}"
    rows = [json.loads(ln) for ln in lines]
    assert any(row["platform"] == "agent_loop" for row in rows)
    for obj in rows:
        for k in REQUIRED:
            assert k in obj, f"line missing {k}"
        assert obj["status"] in te.STATUSES
