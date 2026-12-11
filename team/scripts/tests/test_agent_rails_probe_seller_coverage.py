"""Guard for the 2026-12-09 addition to agent_rails_probe.py: the host we actually sell from
(aniccaai.com) and 402index must be measured every run, not read by hand into a memo.

The probe talks only to public HTTP, so the calls are faked here; what is asserted is that
the new code (a) counts only rows whose URL contains the host, because 402index search is a
loose substring match, and (b) asks agent402.tools about the origin it is given.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent_rails_probe as probe  # noqa: E402


def test_402index_counts_only_rows_of_that_host(monkeypatch):
    payload = {
        "total": 3,
        "services": [
            {"url": "https://aniccaai.com/.netlify/functions/x402-affirm"},
            {"url": "https://aniccaai.com/.netlify/functions/x402-naive-reflect"},
            # loose-match noise: a different host whose URL merely mentions the string
            {"url": "https://minia2a.uk/svc/aniccaai.com-lookalike"},
        ],
    }
    monkeypatch.setattr(probe, "http", lambda url, *a, **k: (200, payload))
    out = probe.probe_402index()
    row = out["https://aniccaai.com"]
    assert row["status"] == 200
    assert row["listed"] == 2, row
    assert all("aniccaai.com" in u for u in row["urls"])
    # every host we sell from is measured, the Workers and legacy hosts included
    assert "https://x402-agents.anicca-ai.workers.dev" in out
    assert "https://x402-agents-production.up.railway.app" in out


def test_agent402_asks_about_the_origin_it_is_given(monkeypatch):
    seen = {}

    def fake(url, *a, **k):
        seen["url"] = url
        return 200, {"toolCount": 4, "routable": True, "health": 1, "tools": []}

    monkeypatch.setattr(probe, "http", fake)
    out = probe.probe_agent402("https://aniccaai.com")
    assert out["origin"] == "https://aniccaai.com"
    assert "aniccaai.com" in seen["url"]
    assert out["tool_count"] == 4
