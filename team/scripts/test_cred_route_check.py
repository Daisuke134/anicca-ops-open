#!/usr/bin/env python3
"""Offline contract test for team/scripts/cred_route_check.py (T1209-1142-GM-PRO).

Pins that the registry ratchet accepts the real registry and rejects each drift
class the human_dependency metric must never tolerate: a cited row that was
already migrated (done), a row that no longer exists, a named tool that does not
exist, and a malformed registry.
"""
import importlib.util
import json
import os
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("cred_route_check", os.path.join(_HERE, "cred_route_check.py"))
crc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crc)

ROOT = os.path.dirname(os.path.dirname(_HERE))


def _write(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def _inv(tmp):
    inv = os.path.join(tmp, "inv.md")
    with open(inv, "w", encoding="utf-8") as fh:
        fh.write(
            "| Service | a | b | c | d | State |\n"
            "|---|---|---|---|---|---|\n"
            "| LiveRow | x | x | x | x | TODO |\n"
            "| GoneRow | x | x | x | x | DONE (read) |\n"
            "## next\n"
            "| Ignored | x | x | x | x | TODO |\n"
        )
    return inv


def _row(inventory_row="LiveRow", tool=None):
    r = {"inventory_row": inventory_row, "account": "a", "agent_owned_route": "api",
         "doc_urls": ["https://example.com"], "steps": ["s"], "remaining_step": "r",
         "status": "partially_removed", "owner_agent": "@x"}
    if tool:
        r["tool"] = tool
    return r


def _reg(rows):
    return {"updated": "2026-12-09", "metric": "human_dependency", "target": "0", "rows": rows}


def test_real_registry_passes_offline():
    ok, problems = crc.check(net=False)
    assert ok, problems
    # the 5 oldest not-done rows are exactly what the registry names
    assert len(json.load(open(crc.REG, encoding="utf-8"))["rows"]) == 5


def test_inventory_parse_stops_at_next_section():
    tmp = tempfile.mkdtemp()
    rows = crc.inventory_rows(_inv(tmp))
    assert "LiveRow" in rows and "GoneRow" in rows
    assert "Ignored" not in rows


def test_accepts_live_row():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    _write(p, _reg([_row()]))
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert ok, problems


def test_rejects_done_row():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    _write(p, _reg([_row("GoneRow")]))
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert not ok and any("P3" in x for x in problems)


def test_rejects_ghost_row():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    _write(p, _reg([_row("GhostRow")]))
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert not ok and any("P3" in x for x in problems)


def test_rejects_missing_tool_path():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    _write(p, _reg([_row("LiveRow", tool="team/scripts/nope_xyz.py")]))
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert not ok and any("P4" in x for x in problems)


def test_rejects_missing_required_field():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    r = _row()
    del r["steps"]
    _write(p, _reg([r]))
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert not ok and any("P2" in x for x in problems)


def test_rejects_unreadable_registry():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "r.json")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("{not json")
    ok, problems = crc.check(p, _inv(tmp), net=False)
    assert not ok and any("P1" in x for x in problems)


def test_selftest_green():
    assert crc.selftest() == 0
