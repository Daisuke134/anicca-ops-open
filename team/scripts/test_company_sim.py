"""Contract test for team/scripts/company_sim.py (T1208-0735-COMPANY-SIM).

Locks the honesty rules the deliverable depends on:
  1. Grok weekly 100% comes from the inputs file and reads DEPLETED with its reset
     and hours-to-reset (a reported fact, not invented in code).
  2. A seat with no exposed percent prints UNMEASURED, never a guessed number.
  3. The revenue scenarios are anchored to the canonical REVENUE-BY-SOURCE values
     (RC MRR 12.34, honne 4.13), and revenue28d cash is 0 (annual subs), not faked.
  4. The markdown carries the pstack proof line and never prints a real balance
     for a seat that has no measured source.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import company_sim as cs  # noqa: E402

JST = timezone(__import__("datetime").timedelta(hours=9))
NOW = datetime(2026, 12, 8, 16, 43, tzinfo=JST)


def _inputs():
    return cs.load_json(cs.INPUTS)


def test_grok_depleted_from_inputs_with_reset():
    rows = cs.seat_rows(_inputs(), NOW)
    grok = next(r for r in rows if r["worker"] == "grok-sanbo")
    assert grok["capacity"] == "DEPLETED"
    assert "100% used" in grok["remaining"]
    assert grok["reset_jst"] == "2026-12-11 13:30 JST"
    # ~69h from 12-08 16:43 to 12-11 13:30
    assert grok["hours_to_reset"] is not None and 60 < grok["hours_to_reset"] < 75
    assert "extra credits $0" in grok["note"]


def test_unmeasured_seat_never_guesses_a_percent():
    rows = cs.seat_rows(_inputs(), NOW)
    cc = next(r for r in rows if r["worker"] == "command-code")
    assert cc["capacity"].startswith("OK")
    assert cc["remaining"].startswith("UNMEASURED")
    muse = next(r for r in rows if r["worker"] == "muse")
    assert muse["remaining"] == cs.UNMEASURED


def test_measured_balance_is_used_when_present():
    rows = cs.seat_rows(_inputs(), NOW)
    oc = next(r for r in rows if r["worker"] == "opencode")
    assert "OpenRouter" in oc["remaining"] and "$" in oc["remaining"]


def test_revenue_scenarios_anchor_to_canonical_mrr():
    rev = cs.revenue_scenarios(cs.load_json(cs.REVENUE))
    assert rev["mrr_anicca"] == 12.34
    assert rev["mrr_honne"] == 4.13
    s = rev["scenarios"]
    assert s["flat"]["rc"] == round(12.34 + 4.13, 2)
    assert rev["revenue28d_usd"] == 0.0
    # 90d cash is 3x the 30d cash (cash only from Capafy + contract, not annual MRR)
    for name in ("bear", "flat", "bull"):
        assert s[name]["cash_90d"] == round(3 * s[name]["cash_30d"], 2)


def test_render_has_proof_line_and_routes():
    inputs = _inputs()
    rows = cs.seat_rows(inputs, NOW)
    routes = cs.route_rows(rows)
    rev = cs.revenue_scenarios(cs.load_json(cs.REVENUE))
    md = cs.render(inputs, rows, routes, rev, NOW)
    assert "pstack:" in md and "proof:" in md
    assert "## 1. Per-seat depletion forecast" in md
    assert "## 3. Revenue scenarios" in md
    # a degraded seat must not carry a lane while an ALIVE backup exists
    lane = next(r for r in routes if r["lane"] == "TIKTOK")
    assert lane["now"] == "@command-code"
