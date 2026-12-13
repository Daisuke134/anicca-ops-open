#!/usr/bin/env python3
"""Offline contract test for live_voice_test (T1213-1545-LIVE-ROOM-SHIP).

Guards the /live room harness that "ships it" by measurement: health 200/404
classification, cost math from gpt-4o-mini list price, 4-turn parse (tokens +
latency), a failed/limit turn surfacing as failure, and the markdown log
append-never-clobber behavior. No network, no key.
"""
from __future__ import annotations

import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "live_voice_test", os.path.join(ROOT, "team", "scripts", "live_voice_test.py"))
lvt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lvt)


def _with_http(fake, fn):
    saved = lvt.http_json
    lvt.http_json = fake
    try:
        return fn()
    finally:
        lvt.http_json = saved


def test_cost_math():
    assert lvt.cost_usd(None, None) == 0.0
    # 120 in + 30 out at $0.15/$0.60 per 1M
    assert abs(lvt.cost_usd(120, 30) - (120 / 1e6 * 0.15 + 30 / 1e6 * 0.60)) < 1e-12
    # output is 4x input price
    assert abs(lvt.cost_usd(0, 1e6) - 0.60) < 1e-9
    assert abs(lvt.cost_usd(1e6, 0) - 0.15) < 1e-9


def test_health_ok_vs_404():
    def ok(m, u, body=None, timeout=20):
        return 200, {"ok": True}

    def dead(m, u, body=None, timeout=20):
        return 404, {"_raw": "Cannot GET /api/live/health"}

    okd = _with_http(ok, lambda: lvt.health("http://x/api"))
    assert okd[0] is True and okd[1] == 200 and okd[3].endswith("/api/live/health")
    ded = _with_http(dead, lambda: lvt.health("http://x/api"))
    assert ded[0] is False and ded[1] == 404


def test_health_200_but_not_ok_json_is_not_ok():
    # a 200 that is not {"ok": true} must not pass
    def fake(m, u, body=None, timeout=20):
        return 200, {"status": "starting"}
    assert _with_http(fake, lambda: lvt.health("http://x/api"))[0] is False


def test_run_four_turns_records_tokens_and_latency():
    def fake(m, u, body=None, timeout=20):
        return 200, {"reply": "Walk.", "model": "gpt-4o-mini", "latencyMs": 1500,
                     "usage": {"input_tokens": 120, "output_tokens": 30}}

    ok, rows, err = _with_http(fake, lambda: lvt.run_turns("http://x/api", 4))
    assert ok and err is None and len(rows) == 4
    s = lvt.summarize(rows)
    assert s["turns"] == 4
    assert s["sum_input_tokens"] == 480 and s["sum_output_tokens"] == 120
    assert s["avg_latency_ms"] == 1500 and s["sum_latency_ms"] == 6000
    assert abs(s["total_cost_usd"] - 4 * lvt.cost_usd(120, 30)) < 1e-12
    # cost per minute of model-time = total / (sum_latency minutes)
    assert abs(s["cost_per_min_usd"] - s["total_cost_usd"] / (6000 / 60000.0)) < 1e-12


def test_history_is_capped_and_grows():
    seen = {}

    def fake(m, u, body, timeout=20):
        seen[len(body.get("history", []))] = True
        return 200, {"reply": "r", "latencyMs": 100,
                     "usage": {"input_tokens": 1, "output_tokens": 1}}

    _with_http(fake, lambda: lvt.run_turns("http://x/api", 4))
    # history sent grows 0,2,4,6 and never exceeds the -10 window
    assert 0 in seen and 6 in seen and all(k <= 10 for k in seen)


def test_turn_failure_surfaces():
    def limit(m, u, body=None, timeout=20):
        return 429, {"error": "rate_limited"}

    ok, rows, err = _with_http(limit, lambda: lvt.run_turns("http://x/api", 1))
    assert ok is False and rows == [] and "429" in err and "rate_limited" in err


def test_markdown_append_never_clobbers(tmp_path=None):
    import tempfile
    d = tempfile.mkdtemp()
    path = os.path.join(d, "LIVE-VOICE-TEST.md")
    s = {"turns": 4, "sum_input_tokens": 480, "sum_output_tokens": 120,
         "sum_latency_ms": 6000, "avg_latency_ms": 1500,
         "total_cost_usd": 0.000144, "cost_per_min_usd": 0.00144}
    rows = [{"turn": i, "reply": "x", "input_tokens": 120, "output_tokens": 30,
             "latency_ms": 1500, "cost_usd": 0.000036} for i in range(1, 5)]
    block = lvt.markdown_block("http://x/api", rows, s, now="2026-12-13T00:00:00Z")
    lvt.append_markdown(path, block)
    lvt.append_markdown(path, block)
    content = open(path, encoding="utf-8").read()
    assert content.count("### Run 2026-12-13T00:00:00Z") == 2
    assert content.count("RESULT turns=4") == 2
    assert content.startswith("# LIVE-VOICE-TEST")
    assert "| 1 | 120 | 30 | 1500 | 1 | 0.000036 |" in content


def test_selftest_passes():
    assert lvt.selftest() == 0
