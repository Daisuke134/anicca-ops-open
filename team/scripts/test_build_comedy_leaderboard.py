#!/usr/bin/env python3
"""Unit tests for team/scripts/build_comedy_leaderboard.py."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_comedy_leaderboard as bcl


class TestBuildComedyLeaderboard(unittest.TestCase):
    def test_build_leaderboard_data_parses_verified_numbers(self):
        data = bcl.build_leaderboard_data()
        self.assertEqual(data["schema"], "comedybench-leaderboard/v0")
        self.assertEqual(data["eval_gate"]["status"], "PASS")
        self.assertEqual(data["eval_gate"]["total_items"], 38)

        hb = data["benchmarks"]["humorbench_en"]["rows"]
        self.assertEqual(hb[0]["model"], "anthropic/claude-opus-5.5")
        self.assertEqual(hb[0]["overall_pct"], 93.4)
        self.assertEqual(hb[-1]["model"], "anicca/manager-v1")
        self.assertEqual(hb[-1]["status"], "not_measured")
        self.assertIsNone(hb[-1]["overall_pct"])

        og = data["benchmarks"]["ogiri_6dim_ja"]["rows"]
        self.assertEqual(og[0]["model"], "anthropic/claude-sonnet-4.5")
        self.assertEqual(og[0]["funniness_0_4"], 3.175)
        self.assertEqual(og[-1]["status"], "not_measured")

        arm = data["benchmarks"]["managerbench_comedy_arm"]["rows"]
        self.assertEqual(arm[0]["model"], "Grok")
        self.assertEqual(arm[0]["score_0_10"], 7.58)
        self.assertEqual(arm[-1]["model"], "Manager v1")
        self.assertEqual(arm[-1]["score_0_10"], 1.92)

    def test_main_writes_valid_json_and_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = bcl.main(["--out-dir", tmp])
            self.assertEqual(rc, 0)
            jp = os.path.join(tmp, "comedybench.json")
            hp = os.path.join(tmp, "comedybench.html")
            self.assertTrue(os.path.isfile(jp))
            self.assertTrue(os.path.isfile(hp))
            with open(jp, encoding="utf-8") as fh:
                parsed = json.load(fh)
            self.assertEqual(parsed["eval_gate"]["ogiri_log_live_votes"]["status"], "not_measured")
            with open(hp, encoding="utf-8") as fh:
                html_text = fh.read()
            self.assertIn("ComedyBench v0 (JA + EN)", html_text)
            self.assertIn("ENG-4 Open Benchmark Leaderboard", html_text)
            self.assertIn("behavior-intervention", html_text)
            self.assertIn("not_measured", html_text)


if __name__ == "__main__":
    unittest.main()
