"""Ratchet for T1208-0230-OPEN-MRR-LIVE.

The public metrics.json must never publish an mrr_breakdown.total that disagrees with
totals.mrr_usd / goal.current_mrr_usd. The 2026-12-07 bug was exactly that: totals read the
verified RevenueCat portfolio ($16.47 = anicca $12.34 + honne-honyaku $4.13) while
mrr_breakdown was a raw snapshot passthrough ($12.34). This test builds the real JSON from
the repo's own team data and enforces the invariant, so the two can never drift again.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / "team" / "scripts" / "open" / "build_open_metrics.py"


def build(out_dir):
    env = dict(os.environ)
    env["OPEN_TEAM_DIR"] = str(ROOT / "team")
    env["OPEN_MARKETING_DIR"] = str(ROOT / "marketing")
    env.pop("OPEN_STRIPE_METRICS", None)
    out_path = Path(out_dir) / "metrics.json"
    result = subprocess.run(
        [sys.executable, str(BUILDER), str(out_path)],
        env=env,
        capture_output=True,
        text=True,
    )
    return result, out_path


class OpenMetricsMrrBreakdownInvariantTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="open-metrics-mrr-")
        cls.result, cls.out_path = build(cls._tmp.name)
        cls.data = json.loads(cls.out_path.read_text()) if cls.out_path.exists() else None

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_builder_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr[-3000:])
        self.assertIsNotNone(self.data)

    def test_breakdown_total_equals_totals_and_goal(self):
        mb = self.data["mrr_breakdown"]
        total = self.data["totals"]["mrr_usd"]
        goal = self.data["goal"]["current_mrr_usd"]
        self.assertEqual(mb["total"], total, "mrr_breakdown.total != totals.mrr_usd")
        self.assertEqual(mb["total"], goal, "mrr_breakdown.total != goal.current_mrr_usd")

    def test_breakdown_publishes_verified_portfolio_and_projects(self):
        mb = self.data["mrr_breakdown"]
        # When the finance file carries a verified portfolio, the breakdown must expose it
        # plus the per-project split (anicca project + honne-honyaku), never the project
        # value alone as the company total.
        rb_path = ROOT / "team" / "finance" / "REVENUE-BY-SOURCE.json"
        totals = json.loads(rb_path.read_text()).get("totals", {})
        portfolio = totals.get("mrr_usd_revenuecat_portfolio")
        if totals.get("mrr_status") != "verified" or not isinstance(portfolio, (int, float)):
            self.skipTest("no verified RC portfolio in finance file")
        self.assertEqual(mb.get("revenuecat_portfolio"), round(float(portfolio), 2))
        projects = mb.get("revenuecat_projects") or {}
        self.assertIn("anicca (projbb7b9d1b)", projects)
        self.assertIn("honne-honyaku (projcfa60dd8)", projects)
        self.assertEqual(mb.get("revenuecat_project_honne_honyaku"), 4.13)
        self.assertEqual(mb.get("revenuecat_project_anicca"), 12.34)


if __name__ == "__main__":
    unittest.main()
