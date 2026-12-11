#!/usr/bin/env python3
"""Offline contract tests for team/scripts/postiz_x_post.py (no network, no secrets, no posting).

Proves the two things that make x-selawmqt-posting honestly an `api` job:
  1. the Postiz /posts body uses the documented X settings schema (`__type: x`), which the
     post-gate maps back to the `x` platform, so an x-mapped integration is gated as X;
  2. @selawmqt resolves to its live integration id from the post-gate-owners block, and a
     wrong settings type would be refused as a platform mismatch (sensitivity).
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import postiz_x_post as px  # noqa: E402
import post_gate  # noqa: E402
import tiktok_post as tp  # noqa: E402

X_IID = "cmt4l2jld031tqp0y8qtyo983"


class TestPayload(unittest.TestCase):
    def test_x_settings_schema(self):
        p = px.build_x_payload(X_IID, "hello world")
        self.assertEqual(p["type"], "now")
        self.assertFalse(p["shortLink"])
        self.assertEqual(p["posts"][0]["integration"]["id"], X_IID)
        self.assertEqual(p["posts"][0]["value"][0]["content"], "hello world")
        st = p["posts"][0]["settings"]
        self.assertEqual(st["__type"], "x")                        # the documented X type
        self.assertEqual(st["who_can_reply_post"], "everyone")     # required for a normal post
        self.assertIn("community", st)
        self.assertIs(st["made_with_ai"], False)
        self.assertIs(st["paid_partnership"], False)

    def test_schedule_sets_type_and_date(self):
        when = "2026-12-11T12:00:00.000Z"
        p = px.build_x_payload(X_IID, "later", schedule=when)
        self.assertEqual(p["type"], "schedule")
        self.assertEqual(p["date"], when)

    def test_now_has_required_date(self):
        # Postiz 400s without `date` even for type=now
        self.assertTrue(px.build_x_payload(X_IID, "x")["date"].endswith("Z"))

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            px.build_x_payload(X_IID, "   ")

    def test_bad_who_can_reply_rejected(self):
        with self.assertRaises(ValueError):
            px.build_x_payload(X_IID, "x", who_can_reply="anyone")


class TestWiring(unittest.TestCase):
    def test_selawmqt_resolves_to_x_integration(self):
        owner, iid = tp.resolve("x", "@selawmqt")
        self.assertEqual(owner, "x-operator")
        self.assertEqual(iid, X_IID)

    def test_gate_maps_x_type_to_x_platform(self):
        self.assertEqual(post_gate._postiz_type_to_platform("x"), "x")
        # sensitivity: a non-x settings type must NOT read as x (a wrong type is caught as a mismatch)
        self.assertEqual(post_gate._postiz_type_to_platform("tiktok"), "tiktok")
        self.assertNotEqual(post_gate._postiz_type_to_platform("tiktok"), "x")


class TestDryRun(unittest.TestCase):
    def test_dry_run_is_offline_and_prints_x_payload(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("dry run caption — no post")
            path = f.name
        try:
            out = subprocess.run(
                [sys.executable, os.path.join(HERE, "postiz_x_post.py"),
                 "--caption-file", path, "--source-url", "https://x.com/someone/status/1", "--media", "demo.mp4", "--dry-run"],
                cwd=ROOT, capture_output=True, text=True, timeout=30,
            )
        finally:
            os.unlink(path)
        self.assertEqual(out.returncode, 0, out.stderr)
        body = json.loads(out.stdout)
        self.assertTrue(body["dry_run"])
        self.assertEqual(body["payload"]["posts"][0]["settings"]["__type"], "x")
        self.assertEqual(body["integration"], X_IID)


if __name__ == "__main__":
    unittest.main(verbosity=2)
