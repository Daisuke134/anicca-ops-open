"""Dry-run / unit check that the shared loop preamble points at TEAM-STANDARD."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop


def test_rules_require_team_standard_first():
    text = agent_loop.RULES
    assert "team/TEAM-STANDARD.md" in text
    assert "HIGH-AGENCY" in text
    assert "HIGH-URGENCY" in text
    assert "ITERATION-SPEED" in text
