"""Tests for the per-run token/cost log (AE-TOKENS-1).

Feeds sample CLI output (captured verbatim from the real CLIs) to the parsers in
agent_loop.py and asserts the numbers that end up in team/benchmark/agent-runs.jsonl,
then checks agent_efficiency.py's 7-day aggregation into agent-tokens.json.

Run: python3 -m pytest team/scripts/test_agent_runs_log.py -q
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as al
import agent_efficiency as ae

JST = timezone(timedelta(hours=9))

# --- real captured CLI output (trimmed only for length) ---------------------------

# command-code -p ... --output-format json (2026-11-29, "Reply with the single word OK.")
CC_JSON = "\n".join([
    '{"type":"event","event":{"type":"model_request_end","model":"deepseek/deepseek-v4.1-flash",'
    '"usage":{"inputTokens":18428,"outputTokens":3,"cacheReadTokens":9984,"cacheWriteTokens":0},"stopReason":"stop"}}',
    '{"type":"event","event":{"type":"turn_end","turnNumber":1,"hadToolCalls":false,'
    '"usage":{"inputTokens":18428,"outputTokens":3,"cacheReadTokens":9984,"cacheWriteTokens":0}}}',
    '{"type":"result","subtype":"success","sessionId":"ffa926b0","stopReason":"end_turn",'
    '"usage":{"inputTokens":18428,"outputTokens":3,"cacheReadTokens":9984,"cacheWriteTokens":0},'
    '"durationMs":2071,"finalText":"OK"}',
])

# opencode run --format json (2026-11-29)
OC_JSON = "\n".join([
    '{"type":"step_start","sessionID":"ses_x","part":{"type":"step-start"}}',
    '{"type":"text","sessionID":"ses_x","part":{"type":"text","text":"OK",'
    '"time":{"start":1795962531217,"end":1795962531280}}}',
    '{"type":"step_finish","sessionID":"ses_x","part":{"type":"step-finish","reason":"stop",'
    '"tokens":{"total":10475,"input":8680,"output":3,"reasoning":0,"cache":{"write":0,"read":1792}},'
    '"cost":0}}',
])

# gemini -o json (2026-11-29); note the model id differs from the one requested
GEMINI_JSON = """YOLO mode is enabled. All tool calls will be automatically approved.
{
  "session_id": "c0ed8d54-fe6b-4867-bbe3-94eafdcc77fc",
  "response": "OK",
  "stats": {
    "models": {
      "gemini-3.5-flash-lite": {
        "tokens": {
          "input": 14825,
          "prompt": 14825,
          "candidates": 1,
          "total": 14893,
          "cached": 0,
          "thoughts": 67,
          "tool": 0
        }
      }
    },
    "tools": {"totalCalls": 0},
    "files": {"totalLinesAdded": 0, "totalLinesRemoved": 0}
  }
}
"""

# a CLI that prints nothing parseable -> every number must be null (never estimated)
GEMINI_NO_KEY = """YOLO mode is enabled. All tool calls will be automatically approved.
{
  "session_id": "511540c4",
  "error": {"type": "Error", "code": 41,
            "message": "When using Gemini API, you must specify the GEMINI_API_KEY environment variable."}
}
"""


def test_commandcode_result_usage():
    u = al.parse_commandcode_usage(CC_JSON)
    assert u["input_tokens"] == 18428
    assert u["output_tokens"] == 3
    assert u["cost_usd"] is None  # result line has no cost field -> null, not guessed


def test_opencode_step_finish_usage():
    u = al.parse_opencode_usage(OC_JSON)
    assert u["input_tokens"] == 8680
    assert u["output_tokens"] == 3
    assert u["cost_usd"] == 0.0


def test_gemini_stats_usage_noise_and_output_includes_thoughts():
    u = al.parse_gemini_usage(GEMINI_JSON)
    assert u["input_tokens"] == 14825          # prompt tokens
    assert u["output_tokens"] == 68            # candidates 1 + thoughts 67
    assert u["cost_usd"] is None               # free tier prints no dollar cost


def test_gemini_error_is_all_null_not_zero():
    u = al.parse_gemini_usage(GEMINI_NO_KEY)
    assert u["input_tokens"] is None
    assert u["output_tokens"] is None
    assert u["cost_usd"] is None


def test_text_footer_fallback():
    u = al.parse_engine_usage("commandcode", "OK\nInput tokens: 1,234\nOutput tokens: 56\nTotal cost: $0.0042")
    assert (u["input_tokens"], u["output_tokens"], u["cost_usd"]) == (1234, 56, 0.0042)


def test_no_usage_at_all_is_null():
    u = al.parse_engine_usage("opencode", "OK")  # text mode, nothing reported
    assert u == {"input_tokens": None, "output_tokens": None, "cost_usd": None}


def test_make_run_record_shape():
    now = datetime(2026, 11, 29, 23, 5, tzinfo=JST)
    rec = al.make_run_record("commandcode", "T1234-X-TEST", 0, 12.9, CC_JSON, now=now)
    assert list(rec) == ["ts_jst", "engine", "task_id", "exit", "duration_s",
                         "input_tokens", "output_tokens", "cost_usd"]
    assert rec["ts_jst"] == "2026-11-29 23:05 JST"
    assert rec["engine"] == "commandcode"
    assert rec["task_id"] == "T1234-X-TEST"
    assert rec["exit"] == 0
    assert rec["duration_s"] == 12
    assert rec["input_tokens"] == 18428 and rec["output_tokens"] == 3


def test_append_run_record_writes_one_json_line(tmp_path):
    rec = al.make_run_record("opencode", "T1-Y", 0, 3, OC_JSON)
    assert al.append_run_record(tmp_path, rec) is True
    assert al.append_run_record(tmp_path, rec) is True
    lines = (tmp_path / al.RUNS_LOG_REL).read_text().splitlines()
    assert len(lines) == 2
    parsed = json.loads(lines[0])
    assert parsed["input_tokens"] == 8680 and parsed["engine"] == "opencode"


def test_append_run_record_refuses_secret(tmp_path):
    rec = al.make_run_record("gemini", "sk-" + "a" * 30, 0, 1, GEMINI_JSON)
    assert al.append_run_record(tmp_path, rec) is False
    assert not (tmp_path / al.RUNS_LOG_REL).exists()


def test_display_text_extracts_readable():
    assert al.display_text("commandcode", CC_JSON) == "OK"
    assert al.display_text("opencode", OC_JSON) == "OK"
    assert "OK" in al.display_text("gemini", GEMINI_JSON)


# --- agent_efficiency 7-day aggregation into agent-tokens.json -------------------

def _write_runs(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_tokens_aggregation_sums_only_reported(tmp_path, monkeypatch):
    runs = tmp_path / "agent-runs.jsonl"
    now = datetime.now(JST)
    fresh = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M JST")
    old = (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M JST")
    rows = [
        {"ts_jst": fresh, "engine": "commandcode", "task_id": "T1", "exit": 0, "duration_s": 5,
         "input_tokens": 1000, "output_tokens": 100, "cost_usd": None},
        {"ts_jst": fresh, "engine": "commandcode", "task_id": "T2", "exit": 0, "duration_s": 4,
         "input_tokens": 500, "output_tokens": 50, "cost_usd": None},
        {"ts_jst": fresh, "engine": "opencode", "task_id": "T3", "exit": 0, "duration_s": 3,
         "input_tokens": None, "output_tokens": None, "cost_usd": None},  # reported nothing
        {"ts_jst": old, "engine": "commandcode", "task_id": "OLD", "exit": 0, "duration_s": 9,
         "input_tokens": 99999, "output_tokens": 99999, "cost_usd": 1.0},  # outside 7d
    ]
    _write_runs(runs, rows)
    monkeypatch.setattr(ae, "RUNS_LOG", runs)
    monkeypatch.setattr(ae, "TOKENS_OUT", tmp_path / "agent-tokens.json")
    per, total, bad = ae.run_tokens(7)
    assert total == 4 and bad == 0
    assert per["Command Code"]["runs"] == 2
    assert per["Command Code"]["total_tokens"] == 1650
    assert per["Command Code"]["input_tokens"] == 1500
    assert per["Command Code"]["output_tokens"] == 150
    assert per["Command Code"]["cost_usd"] is None  # nothing reported cost -> null
    assert per["OpenCode"]["runs"] == 1
    assert per["OpenCode"]["runs_without_usage"] == 1
    assert per["OpenCode"]["total_tokens"] == 0

    payload = ae.write_agent_tokens(per, total, bad, 7)
    on_disk = json.loads((tmp_path / "agent-tokens.json").read_text())
    assert on_disk["schema"] == "anicca-agent-tokens/v1"
    assert on_disk["totals"]["total_tokens"] == 1650
    assert payload["agents"]["Command Code"]["total_tokens"] == 1650
    # tokens_total feeds agent_efficiency rows
    assert ae.tokens_total(on_disk, "Command Code") == 1650
    assert ae.tokens_total(on_disk, "Gemini") is None


def test_agent_tokens_file_in_repo_parses():
    """The real committed file (if present) must be valid and schema-tagged."""
    f = Path(__file__).resolve().parents[1] / "benchmark/agent-tokens.json"
    if not f.exists():
        pytest.skip("agent-tokens.json not generated yet")
    data = json.loads(f.read_text())
    assert data["schema"] == "anicca-agent-tokens/v1"
    assert "agents" in data and "totals" in data
