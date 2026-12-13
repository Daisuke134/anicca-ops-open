#!/usr/bin/env python3
"""Contract test for platform_poster_readiness (T1209-0622-CC-PRO, platform_coverage).

Root cause guarded: the proactive play told this lane to "implement an API poster", so the lane
built a Bluesky poster twice while nothing scheduled it and the metric stayed 4/10. These tests pin
that the readiness check names that exact state as a failing WEED, and that it does not fail for a
platform that has no poster yet (a real build task) or one whose cron is declared pending.

Tests are offline: synthetic cron text + a synthetic snapshot, no secret.py, no network.
"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "platform_poster_readiness",
    os.path.join(ROOT, "team", "scripts", "platform_poster_readiness.py"),
)
ppr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ppr)


def _snapshot(tmpdir, rows):
    p = os.path.join(tmpdir, "snap.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"accounts": rows}, f)
    return p


def test_unscheduled_headless_poster_is_a_weed():
    # Bluesky in this repo has a real headless poster + app password but no live cron line.
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [{"platform": "Bluesky", "account": "x", "posts_7d": 0}])
        rows = ppr.build_rows("", snap)  # empty cron -> nothing scheduled
        weeds = ppr.unscheduled_posters(rows)
        assert "bluesky" in weeds
        bs = next(r for r in rows if r["platform"] == "bluesky")
        assert "UNSCHEDULED" in bs["blocker"]


def test_live_cron_line_clears_the_weed():
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [{"platform": "Bluesky", "account": "x", "posts_7d": 0}])
        cron = "*/3 * * * * cd /w && python3 team/scripts/bluesky_post_next.py --account anicca_app --live\n"
        rows = ppr.build_rows(cron, snap)
        bs = next(r for r in rows if r["platform"] == "bluesky")
        assert bs["live_scheduled"] is True
        assert ppr.unscheduled_posters(rows) == []


def test_pending_activation_clears_the_weed():
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [{"platform": "Bluesky", "account": "x", "posts_7d": 0}])
        cron = "# PENDING-ACTIVATION: python3 team/scripts/bluesky_post_next.py --live\n"
        rows = ppr.build_rows(cron, snap)
        bs = next(r for r in rows if r["platform"] == "bluesky")
        assert bs["declared_pending"] is True
        assert ppr.unscheduled_posters(rows) == []


def test_no_poster_platform_is_reported_not_failed():
    # A platform with no poster and no off-box rail is a build task, not a built-but-idle weed.
    # No such platform remains in PLATFORMS (facebook now has a poster), so pin the blocker logic
    # directly plus the off-box case that still has no poster.
    synthetic = {"live_scheduled": False, "off_box": "", "poster_exists": False,
                 "browser_free": False, "credential_headless": False, "snapshot": "absent",
                 "declared_pending": False}
    assert "build it" in ppr.blocker(synthetic)
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [])
        rows = ppr.build_rows("", snap)
        assert "instagram" not in ppr.unscheduled_posters(rows)  # off-box rail, no poster here
        ig = next(r for r in rows if r["platform"] == "instagram")
        assert ig["poster_exists"] is False and "off-box" in ig["blocker"]


def test_facebook_poster_built_advances_to_credential_blocker():
    # T1213-0747-CC-PRO: facebook now has a headless Meta Graph poster, so "no headless poster" is
    # gone and the next named blocker is the missing Page token (a credential handoff), not a build.
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [])
        rows = ppr.build_rows("", snap)
        fb = next(r for r in rows if r["platform"] == "facebook")
        assert fb["poster_exists"] is True
        assert fb["browser_free"] is True
        assert "credential is not headless-capable" in fb["blocker"]
        assert "facebook" not in ppr.unscheduled_posters(rows)  # no token yet -> not a weed


def test_always_null_snapshot_is_named_as_measurement_gap():
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [{"platform": "Threads", "account": "anicca.en", "posts_7d": None}])
        rows = ppr.build_rows("", snap)
        th = next(r for r in rows if r["platform"] == "threads")
        assert th["snapshot"] == "always_null"


def test_snapshot_measurable_detects_numeric_posts():
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [{"platform": "Bluesky", "account": "x", "posts_7d": 3}])
        rows = ppr.build_rows("", snap)
        bs = next(r for r in rows if r["platform"] == "bluesky")
        assert bs["snapshot"] == "measurable"
        assert bs["sample_posts_7d"] == 3


def test_scheduled_parser_ignores_disabled_lines():
    # A '#DISABLED' line must not count as live or pending.
    live, pending = ppr.scheduled(
        "#DISABLED-1130 old: python3 team/scripts/bluesky_post_next.py\n", ["bluesky_post_next.py"])
    assert (live, pending) == (False, False)


def test_pinterest_poster_built_advances_to_credential_blocker():
    # T1212-0720-CC-PRO: pinterest now has a headless API v5 poster, so the "no headless poster"
    # blocker must be gone and the platform must NOT be flagged as an unscheduled weed — the next
    # named blocker is the missing OAuth token (a credential handoff), not a build task.
    with tempfile.TemporaryDirectory() as d:
        snap = _snapshot(d, [])
        rows = ppr.build_rows("", snap)
        pin = next(r for r in rows if r["platform"] == "pinterest")
        assert pin["poster_exists"] is True
        assert pin["browser_free"] is True
        assert "credential is not headless-capable" in pin["blocker"]
        assert "pinterest" not in ppr.unscheduled_posters(rows)  # no token yet -> not a weed
