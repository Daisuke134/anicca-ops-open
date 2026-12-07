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


def test_preamble_requires_restating_goal_and_finish():
    """RULE POTETO-GARDEN: a fire states the goal in its own words and the finish condition."""
    text = agent_loop.RULES
    assert "Goal (in my words)" in text
    assert "Done looks like" in text
    assert "samwise_garden.py" in text

