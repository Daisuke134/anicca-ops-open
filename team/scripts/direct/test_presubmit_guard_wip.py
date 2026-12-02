#!/usr/bin/env python3
"""Mock E2E for the WIP pre-publish gate on `anicca-dist-pub-tiktok` (Issue #1259).

Contract under test (files/central-decisions-2026-11-30.md 06:01 JST decision):
  - A failing fixture must produce ZERO provider calls (FAIL-CLOSED).
  - A passing fixture must reach ONLY the mock provider (exactly once).
  - Any inability to verify (missing gate tool, incomplete manifest, gate error, missing
    manifest file) is FAIL-CLOSED: the provider is never reached.

No network, no real TikTok API, no cron: a fake `pre_submit_gate.py` (real subprocess, exit
code only) stands in for the tool, and `publish_fn` is an in-memory mock provider counter.
"""
import json, os, sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import presubmit_guard as guard
import slot_runner_guard_wip as wip


def _fake_gate(tmp_path, rc, verdict):
    """Write a fake pre_submit_gate.py that exits `rc` and prints VERDICT <verdict>."""
    body = (
        "import sys\n"
        "print('VERDICT %s')\n"
        "print('wired_source_gate FAIL 15 (fixture)')\n"
        "sys.exit(%d)\n" % (verdict, rc)
    )
    p = tmp_path / ("gate_%d.py" % rc)
    p.write_text(body, encoding="utf-8")
    return str(p)


def _good_pack(pack_id="TS2-81", mode="video"):
    pack = {
        "id": pack_id,
        "mode": mode,
        "platform": "tiktok",
        "product": "anicca",
        "language": "en",
        "format": "slideshow" if mode == "slideshow" else "video",
        "format_type": "affirmation",
        "aspect": "9:16",
        "duration_sec": 6,
        "winner_account": "@iam.affirmations",
        "winner_post_url": "https://www.tiktok.com/@iam.affirmations/video/7512345678901234567",
        "winner_metrics": {"views": 120000, "likes": 8400},
        "format_elements": ["hook-first3s", "on-screen affirmation", "ct-coded end card"],
        "source_recorded_at": "2026-11-29",
        "mspw": "who=stressed student @21:30; wants=one calm line before sleep",
    }
    if mode == "slideshow":
        pack["pixelmatch"] = {"surface": "en", "pairs": [{"winner": "w.png", "ours": "o.png"}]}
    return pack


def _counting_provider():
    calls = []

    def publish(cfg, item):
        calls.append(item.get("id"))
        return {"published": True, "mock": True, "id": item.get("id")}

    return calls, publish


def _queue(tmp_path, pack, status="queued"):
    item = dict(pack)
    item.update({"due_jst": "2026-11-30 05:30", "status": status})
    q = {"items": [item]}
    p = tmp_path / "queue.json"
    p.write_text(json.dumps(q), encoding="utf-8")
    return str(p)


# ---------------------------------------------------------------- failing fixture
def test_fail_fixture_zero_provider_calls(tmp_path):
    gate = _fake_gate(tmp_path, 1, "FAIL")
    cfg = {"gate": gate, "py": sys.executable, "log": str(tmp_path / "gate.jsonl"),
           "job": "anicca-dist-pub-tiktok"}
    d = guard.verify_before_publish(_good_pack(), cfg)
    assert d.ok is False and d.exit_code == 1 and d.verdict == "FAIL"
    calls, publish = _counting_provider()
    res = wip.run(_queue(tmp_path, _good_pack()), config=cfg, publish_fn=publish,
                  now=__import__("datetime").datetime(2026, 11, 30, 6, 0,
                                                      tzinfo=__import__("datetime").timezone(
                                                          __import__("datetime").timedelta(hours=9))))
    assert res["provider_called"] is False
    assert calls == []                      # ZERO provider calls
    assert res["item"]["status"] == "gate_blocked"


# ---------------------------------------------------------------- passing fixture
def test_pass_fixture_reaches_only_mock_provider(tmp_path):
    gate = _fake_gate(tmp_path, 0, "PASS")
    cfg = {"gate": gate, "py": sys.executable, "log": str(tmp_path / "gate.jsonl"),
           "job": "anicca-dist-pub-tiktok"}
    d = guard.verify_before_publish(_good_pack(), cfg)
    assert d.ok is True and d.exit_code == 0 and d.verdict == "PASS"
    calls, publish = _counting_provider()
    import datetime as dt
    res = wip.run(_queue(tmp_path, _good_pack()), config=cfg, publish_fn=publish,
                  now=dt.datetime(2026, 11, 30, 6, 0, tzinfo=guard.JST))
    assert res["provider_called"] is True
    assert calls == ["TS2-81"]              # ONLY the mock provider, exactly once
    assert res["result"]["mock"] is True


def test_slideshow_mode_requires_pixelmatch(tmp_path):
    gate = _fake_gate(tmp_path, 0, "PASS")
    cfg = {"gate": gate, "py": sys.executable, "job": "anicca-dist-pub-tiktok"}
    pack = _good_pack(mode="slideshow")
    assert guard.verify_before_publish(pack, cfg).ok is True
    del pack["pixelmatch"]
    d = guard.verify_before_publish(pack, cfg)
    assert d.ok is False and "pixelmatch" in d.reason


# ---------------------------------------------------------------- FAIL-CLOSED cases
def test_missing_gate_tool_fail_closed(tmp_path):
    cfg = {"gate": str(tmp_path / "does_not_exist.py"), "py": sys.executable}
    d = guard.verify_before_publish(_good_pack(), cfg)
    assert d.ok is False and "gate tool missing" in d.reason


def test_incomplete_manifest_never_invokes_gate(tmp_path):
    gate = _fake_gate(tmp_path, 0, "PASS")
    invoked = []

    def runner(cmd, timeout):
        invoked.append(cmd)
        raise AssertionError("gate must not run when the manifest is incomplete")

    pack = _good_pack()
    del pack["winner_metrics"]
    d = guard.verify_before_publish(pack, {"gate": gate, "py": sys.executable}, runner=runner)
    assert d.ok is False and "winner_metrics" in d.reason
    assert invoked == []


def test_gate_execution_error_fail_closed(tmp_path):
    gate = _fake_gate(tmp_path, 0, "PASS")

    def runner(cmd, timeout):
        raise RuntimeError("boom")

    d = guard.verify_before_publish(_good_pack(), {"gate": gate, "py": sys.executable}, runner=runner)
    assert d.ok is False and "execution error" in d.reason


def test_provider_not_reached_when_manifest_incomplete(tmp_path):
    gate = _fake_gate(tmp_path, 0, "PASS")
    cfg = {"gate": gate, "py": sys.executable, "log": str(tmp_path / "gate.jsonl")}
    pack = _good_pack()
    del pack["mspw"]
    calls, publish = _counting_provider()
    import datetime as dt
    res = wip.run(_queue(tmp_path, pack), config=cfg, publish_fn=publish,
                  now=dt.datetime(2026, 11, 30, 6, 0, tzinfo=guard.JST))
    assert res["provider_called"] is False and calls == []


# ---------------------------------------------------------------- logging
def test_verdict_is_appended_to_gate_log(tmp_path):
    log = tmp_path / "pre-submit-gate-log.jsonl"
    d = guard.verify_before_publish(_good_pack(), {"gate": _fake_gate(tmp_path, 1, "FAIL"),
                                                  "py": sys.executable})
    guard.append_gate_log(str(log), d)
    line = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert line["job"] == "anicca-dist-pub-tiktok"
    assert line["pack_id"] == "TS2-81"
    assert line["verdict"] == "FAIL" and line["exit_code"] == 1
    assert "anicca-dist-pub-tiktok" not in (line.get("rerun_mode", "") + "")  # job is its own field
    assert "pre_submit_gate.py video" in line["rerun_mode"]
