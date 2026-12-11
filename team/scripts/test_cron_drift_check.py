#!/usr/bin/env python3
"""Contract test for cron_drift_check's live-missing-path ratchet (T1208-0550-ONE-FLESH-STATE).

Root cause guarded: commandcode lane 2 was declared ACTIVE in cron but its worktree
/workspace/commandcode-cron-wt-s2 had been deleted, so every fire errored with
agent_loop.py: No such file. The drift check only compared script basenames against the
live crontab, and setdefault on the shared basename let lane 1's live worktree mask lane 2,
so the dead lane was invisible. These tests pin: (1) a live line whose cd target is gone is
flagged, (2) two lanes sharing a script basename are each checked, (3) an existing path is
not flagged.
"""
from __future__ import annotations

import importlib.util
import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "cron_drift_check", os.path.join(ROOT, "team", "scripts", "cron_drift_check.py")
)
cdc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cdc)


def test_missing_cd_target_is_flagged():
    line = "*/5 * * * * cd /tmp/nonexistent-lane-s2 && python3 /tmp/nonexistent-lane-s2/team/scripts/agent_loop.py"
    bad = cdc.missing_paths([line])
    paths = [p for _, p in bad]
    assert "/tmp/nonexistent-lane-s2" in paths
    assert "/tmp/nonexistent-lane-s2/team/scripts/agent_loop.py" in paths


def test_two_lanes_share_basename_each_checked():
    with tempfile.TemporaryDirectory() as good:
        good_script = os.path.join(good, "agent_loop.py")
        open(good_script, "w").close()
        live = (
            f"2-59/5 * * * * python3 {good_script}\n"
            "0-59/5 * * * * python3 /tmp/definitely-missing/agent_loop.py\n"
        )
        # parse_jobs would collapse both to one 'agent_loop.py'; parse_lines keeps both.
        lines = cdc.parse_lines(live)
        assert len(lines) == 2
        bad = cdc.missing_paths(lines)
        missing = [p for _, p in bad]
        assert "/tmp/definitely-missing/agent_loop.py" in missing
        assert good_script not in missing


def test_existing_path_not_flagged():
    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, "job.py")
        open(script, "w").close()
        line = f"*/5 * * * * cd {d} && python3 {script}"
        assert cdc.missing_paths([line]) == []


def test_referenced_paths_only_box_roots():
    line = "*/5 * * * * cd /opt/elsewhere && python3 /opt/elsewhere/x.py"
    assert cdc.referenced_paths(line) == []
