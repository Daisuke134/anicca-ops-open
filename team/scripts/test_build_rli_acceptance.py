#!/usr/bin/env python3
"""Offline contract tests for team/scripts/build_rli_acceptance.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "team/scripts/build_rli_acceptance.py"
sys.path.insert(0, str(ROOT / "team/scripts"))

import build_rli_acceptance as rli
import company_score


def make_fixture_repo(td: Path, rows_csv: str, latest_rate: float = 161.05) -> Path:
    (td / "team/benchmark").mkdir(parents=True, exist_ok=True)
    (td / "team/finance").mkdir(parents=True, exist_ok=True)
    (td / "team/evidence.md").write_text("primary proof\n", encoding="utf-8")
    (td / "team/finance/fx-ecb-usdjpy-by-date.json").write_text(
        json.dumps({"2026-10-01": {"rate": 150.0}, "2026-11-22": {"rate": 160.0}}),
        encoding="utf-8",
    )
    (td / "team/finance/fx-usdjpy.json").write_text(
        json.dumps({"rate": latest_rate, "date": "2026-12-09"}),
        encoding="utf-8",
    )
    (td / "team/finance/REVENUE-BY-SOURCE.json").write_text(
        json.dumps({
            "fx_jpy_per_usd": 156.84,
            "by_platform": [
                {"name": "Coconala", "contract": True, "mtd_jpy": 0, "alltime_jpy": 15000},
                {"name": "CrowdWorks", "contract": True, "mtd_jpy": None, "alltime_jpy": None},
            ],
        }),
        encoding="utf-8",
    )
    (td / "team/finance/REVENUE-BY-SOURCE.csv").write_text(
        "date,platform,product,amount_jpy,amount_orig,currency,status,source\n"
        "2026-10-01,Coconala,Coconala contract work,15000,15000,JPY,paid,team/evidence.md:L1\n",
        encoding="utf-8",
        newline="\n",
    )
    (td / "team/benchmark/client-projects.csv").write_text(rows_csv, encoding="utf-8")
    return td


class TestBuildRliAcceptance(unittest.TestCase):
    def test_accepted_vs_unverified_usd_separation(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "Coconala,1,2026-10-01,2026-10-01,yes,15000,team/evidence.md:L1 (Client A; accepted)\n"
            "Coconala,unknown,unknown,unknown,unknown,30000,team/evidence.md:L1 (2026-10-01 dashboard unsplit)\n"
            "CrowdWorks,2,2026-11-20,2026-11-22,no,0,team/evidence.md:L1 (Client B; cancelled)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), rows)
            _, summary, errs = rli.render_rli_artifacts(repo)
            self.assertEqual(errs, [])
            self.assertEqual(summary["accepted_yes"], 1)
            self.assertEqual(summary["accepted_no"], 1)
            self.assertEqual(summary["accepted_unknown"], 1)
            self.assertAlmostEqual(summary["earned_usd_accepted"], 100.0)
            self.assertAlmostEqual(summary["paid_usd_unverified"], 200.0)
            self.assertAlmostEqual(summary["earned_usd_total"], 300.0)
            self.assertAlmostEqual(summary["automation_rate_strict"], round(1 / 3, 4))
            self.assertAlmostEqual(summary["automation_rate_resolvable"], 0.5)

    def test_dynamic_blockers_drop_resolved_row(self) -> None:
        base = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "CrowdWorks,999,2026-11-19,2026-11-22,unknown,unknown,team/evidence.md:L1 (Pending)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), base)
            _, s1, _ = rli.render_rli_artifacts(repo)
            self.assertEqual(s1["accepted_unknown"], 1)
            self.assertTrue(any("999" in line for line in s1["missing_facts_blocking_rate"]))

            (repo / "team/benchmark/client-projects.csv").write_text(
                base.replace(",unknown,unknown,", ",yes,1600,"), encoding="utf-8"
            )
            _, s2, _ = rli.render_rli_artifacts(repo)
            self.assertEqual(s2["accepted_unknown"], 0)
            self.assertEqual(s2["missing_facts_blocking_rate"], [])
            self.assertAlmostEqual(s2["earned_usd_accepted"], 10.0)

    def test_historical_fx_carry_forward_is_immune_to_latest_fx(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "Coconala,10,unknown,unknown,yes,15000,team/evidence.md:L1 (accepted 2026-10-05)\n"
            "CrowdWorks,20,unknown,unknown,unknown,0,team/evidence.md:L1 (unpaid contract)\n"
        )
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            r1 = make_fixture_repo(Path(td1), rows, latest_rate=155.0)
            r2 = make_fixture_repo(Path(td2), rows, latest_rate=180.0)
            csv1, sum1, _ = rli.render_rli_artifacts(r1)
            csv2, sum2, _ = rli.render_rli_artifacts(r2)
            self.assertEqual(csv1, csv2)
            self.assertEqual(sum1["fx_dates_used"], {"2026-10-01": 150.0})
            self.assertEqual(sum1, sum2)

    def test_check_fails_on_csv_and_summary_drift(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "CrowdWorks,10,2026-11-20,2026-11-22,yes,1600,team/evidence.md:L1 (Done)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), rows)
            rc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo)], capture_output=True, text=True)
            self.assertEqual(rc.returncode, 0, rc.stdout + rc.stderr)

            chk = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", "--repo", str(repo)], capture_output=True, text=True
            )
            self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)

            csv_path = repo / "team/benchmark/rli-acceptance.csv"
            original_csv = csv_path.read_text(encoding="utf-8")
            csv_path.write_text(original_csv.replace("10.00", "9.99"), encoding="utf-8")
            chk_bad_csv = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", "--repo", str(repo)], capture_output=True, text=True
            )
            self.assertEqual(chk_bad_csv.returncode, 1)
            csv_path.write_text(original_csv, encoding="utf-8")

            sum_path = repo / "team/benchmark/rli-acceptance-summary.json"
            bad_sum = json.loads(sum_path.read_text(encoding="utf-8"))
            bad_sum["accepted_yes"] = 0
            sum_path.write_text(json.dumps(bad_sum, indent=2) + "\n", encoding="utf-8")
            chk_bad_sum = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", "--repo", str(repo)], capture_output=True, text=True
            )
            self.assertEqual(chk_bad_sum.returncode, 1)

    def test_check_fails_on_schema_defects(self) -> None:
        good = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "CrowdWorks,10,2026-11-20,2026-11-22,yes,1600,team/evidence.md:L1 (Done)\n"
        )
        cases = [
            good.replace(",yes,", ",pending,"),
            good.replace(",1600,", ",abc,"),
            good.replace(",1600,", ",-500,"),
            good + "CrowdWorks,10,2026-11-20,2026-11-22,yes,1600,team/evidence.md:L1 (Dup)\n",
            good.replace("team/evidence.md", "team/does-not-exist.md"),
        ]
        for bad_csv in cases:
            with tempfile.TemporaryDirectory() as td:
                repo = make_fixture_repo(Path(td), bad_csv)
                ok, issues = rli.check_rli_sync(repo)
                self.assertFalse(ok)
                self.assertTrue(len(issues) >= 1)

    def test_selftest_cli(self) -> None:
        proc = subprocess.run([sys.executable, str(SCRIPT), "--selftest"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("SELFTEST PASS", proc.stdout)

    def test_live_repo_artifacts_and_company_score_agree(self) -> None:
        ok, issues = rli.check_rli_sync(ROOT)
        self.assertTrue(ok, f"live repo RLI artifacts drifted: {issues}")
        summary = json.loads((ROOT / "team/benchmark/rli-acceptance-summary.json").read_text(encoding="utf-8"))
        score = company_score.paid_project_earnings()
        self.assertEqual(score["projects_attempted"], summary["rows"])
        self.assertEqual(score["projects_accepted"], summary["accepted_yes"])
        self.assertEqual(score["projects_rejected"], summary["accepted_no"])
        self.assertEqual(score["projects_unknown"], summary["accepted_unknown"])
        self.assertEqual(score["automation_rate"], summary["automation_rate_strict"])
        self.assertEqual(score["platforms_measured"], summary["reconciliation"]["contract_platforms_measured_names"])
        self.assertIn("Coconala", score["platforms_measured"])
        self.assertIn("CrowdWorks", score["platforms_measured"])
        self.assertEqual(summary["reconciliation"]["unwired_accepted_platforms"], [])

    def test_unwired_accepted_platforms_detected_and_cleared(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "CrowdWorks,10,2026-11-20,2026-11-22,yes,1600,team/evidence.md:L1 (Done)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), rows)
            _, s_unwired, errs = rli.render_rli_artifacts(repo)
            self.assertEqual(errs, [])
            self.assertEqual(
                [u["platform"] for u in s_unwired["reconciliation"]["unwired_accepted_platforms"]],
                ["CrowdWorks"],
            )
            self.assertIn("CrowdWorks", s_unwired["reconciliation"]["note"])

            ledger_path = repo / "team/finance/REVENUE-BY-SOURCE.json"
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            for entry in ledger["by_platform"]:
                if entry["name"] == "CrowdWorks":
                    entry["mtd_jpy"] = 0
                    entry["alltime_jpy"] = 1600
            ledger_path.write_text(json.dumps(ledger), encoding="utf-8")

            _, s_wired, errs2 = rli.render_rli_artifacts(repo)
            self.assertEqual(errs2, [])
            self.assertEqual(s_wired["reconciliation"]["unwired_accepted_platforms"], [])
            self.assertEqual(
                s_wired["reconciliation"]["contract_platforms_measured_names"],
                ["Coconala", "CrowdWorks"],
            )
            self.assertIn("All platforms with accepted RLI payouts are wired", s_wired["reconciliation"]["note"])

    def test_live_revenue_ledger_crowdworks_and_fx_cache(self) -> None:
        ledger = json.loads((ROOT / "team/finance/REVENUE-BY-SOURCE.json").read_text(encoding="utf-8"))
        by_plat = {p["name"]: p for p in ledger["by_platform"]}
        cw = by_plat["CrowdWorks"]
        self.assertTrue(cw.get("contract"))
        self.assertEqual(cw["alltime_jpy"], 868)
        self.assertEqual(cw["mtd_jpy"], 0)
        self.assertEqual(cw["today_jpy"], 0)
        self.assertNotIn("CrowdWorks", ledger["totals"]["null_platforms"])
        self.assertFalse(any(nc["platform"] == "CrowdWorks" for nc in ledger["not_connected"]))

        # Unverified contract platforms stay null (never falsely zero-filled).
        for unverified in ("Lancers", "Upwork", "Fiverr", "Mercor"):
            self.assertIsNone(by_plat[unverified]["mtd_jpy"])
            self.assertIsNone(by_plat[unverified]["alltime_jpy"])

        fx_cache = json.loads((ROOT / "team/finance/fx-ecb-usdjpy-by-date.json").read_text(encoding="utf-8"))
        for needed_date in ("2026-11-20", "2026-11-24", "2026-11-27", "2026-11-30"):
            self.assertIn(needed_date, fx_cache, f"missing ECB cache entry for {needed_date}")

    def test_build_revenue_ledger_offline_reproducible_and_preserves_null_guard(self) -> None:
        import csv
        import os

        fx_cache = json.loads((ROOT / "team/finance/fx-ecb-usdjpy-by-date.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            tmp_root = Path(td)
            (tmp_root / "team/finance").mkdir(parents=True)
            (tmp_root / "team/metrics").mkdir(parents=True)
            (tmp_root / "marketing/cfo/ledger").mkdir(parents=True)
            for fn in ("build_revenue_ledger.py", "capafy_settlement_evidence.py"):
                (tmp_root / "team/finance" / fn).write_text(
                    (ROOT / "team/finance" / fn).read_text(encoding="utf-8"), encoding="utf-8"
                )
            (tmp_root / "team/metrics/applications.csv").write_text(
                "date,platform,owner,count,note,kind,id\n", encoding="utf-8"
            )
            env = dict(os.environ, ANICCA_ROOT=str(tmp_root))
            proc = subprocess.run(
                [sys.executable, str(tmp_root / "team/finance/build_revenue_ledger.py"), "--offline"],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            out = json.loads((tmp_root / "team/finance/REVENUE-BY-SOURCE.offline.json").read_text(encoding="utf-8"))
            by_plat = {p["name"]: p for p in out["by_platform"]}
            self.assertEqual(by_plat["CrowdWorks"]["alltime_jpy"], 868)
            self.assertEqual(by_plat["CrowdWorks"]["mtd_jpy"], 0)
            self.assertIsNone(by_plat["Guru"]["alltime_jpy"])
            self.assertIsNone(by_plat["Lancers"]["mtd_jpy"])

            csv_path = tmp_root / "team/finance/REVENUE-BY-SOURCE.offline.csv"
            self.assertNotIn(b"\r\n", csv_path.read_bytes(), "generated CSV must use LF, not CRLF")
            with csv_path.open(newline="", encoding="utf-8") as f:
                cw_rows = [r for r in csv.DictReader(f) if r["platform"] == "CrowdWorks"]
            self.assertEqual(len(cw_rows), 7)
            self.assertEqual(sum(int(float(r["amount_jpy"])) for r in cw_rows), 868)
            for row in cw_rows:
                self.assertTrue(row["status"].startswith("検収済み"))
                self.assertIn(row["date"], fx_cache, f"missing ECB cache entry for {row['date']}")


    def test_check_fails_on_ledger_csv_crlf_and_json_drift(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "Coconala,1,2026-10-01,2026-10-01,yes,15000,team/evidence.md:L1 (Done)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), rows)
            rc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo)], capture_output=True, text=True)
            self.assertEqual(rc.returncode, 0, rc.stdout + rc.stderr)
            ok, issues = rli.check_rli_sync(repo)
            self.assertTrue(ok, issues)

            ledger_csv = repo / "team/finance/REVENUE-BY-SOURCE.csv"
            clean_csv = ledger_csv.read_text(encoding="utf-8")

            # CRLF in REVENUE-BY-SOURCE.csv must fail closed.
            ledger_csv.write_bytes(clean_csv.replace("\n", "\r\n").encode("utf-8"))
            ok, issues = rli.check_rli_sync(repo)
            self.assertFalse(ok)
            self.assertTrue(any("CRLF" in i for i in issues), issues)

            # Missing paid row + stale not-connected row for measured contract platform must fail closed.
            ledger_csv.write_text(
                "date,platform,product,amount_jpy,amount_orig,currency,status,source\n"
                "2026-12-07,Coconala,Coconala contract work,,,JPY,not connected: stale,team/evidence.md:L1\n",
                encoding="utf-8",
                newline="\n",
            )
            ok, issues = rli.check_rli_sync(repo)
            self.assertFalse(ok)
            self.assertTrue(any("Coconala" in i and "drift" in i for i in issues), issues)
            self.assertTrue(any("not connected" in i for i in issues), issues)

    def test_live_revenue_ledger_csv_lf_crowdworks_and_revenue_facts(self) -> None:
        import csv
        import urllib.request

        csv_path = ROOT / "team/finance/REVENUE-BY-SOURCE.csv"
        raw = csv_path.read_bytes()
        self.assertNotIn(b"\r\n", raw, "live REVENUE-BY-SOURCE.csv must use LF, not CRLF")

        with csv_path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cw_rows = [r for r in rows if r["platform"] == "CrowdWorks"]
        self.assertEqual(len(cw_rows), 7)
        self.assertEqual(sum(int(float(r["amount_jpy"])) for r in cw_rows), 868)
        for row in cw_rows:
            self.assertTrue(row["status"].startswith("検収済み"))
            self.assertFalse(row["status"].startswith("not connected"))

        # Verify revenue_facts resolves Nov 2026 (including all 7 CrowdWorks rows) completely offline.
        cfo_dir = str(ROOT / "team/cfo")
        if cfo_dir not in sys.path:
            sys.path.insert(0, cfo_dir)
        import fx_basis as FB
        import revenue_facts as RF

        orig_t, orig_cache, orig_urlopen = RF.T, FB.CACHE, urllib.request.urlopen
        try:
            RF.T = str(ROOT / "team")
            FB.CACHE = str(ROOT / "team/finance/fx-ecb-usdjpy-by-date.json")
            urllib.request.urlopen = lambda *a, **kw: (_ for _ in ()).throw(AssertionError("network blocked"))
            nov = RF.month("2026-11")
            dec = RF.month("2026-12")
        finally:
            RF.T, FB.CACHE, urllib.request.urlopen = orig_t, orig_cache, orig_urlopen

        self.assertEqual(nov, {"jpy": 5868.78, "usd": 37.23, "n": 9})
        self.assertEqual(dec, {"jpy": 0, "usd": 0, "n": 0})

    def test_peer_comparison_sync_and_company_score_rli_enrichment(self) -> None:
        rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "Coconala,1,2026-10-01,2026-10-01,yes,15000,team/evidence.md:L1 (Done)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = make_fixture_repo(Path(td), rows)
            rc = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo)], capture_output=True, text=True)
            self.assertEqual(rc.returncode, 0, rc.stdout + rc.stderr)
            peer = repo / "team/benchmark/peer-comparison.json"
            peer.write_text(
                json.dumps({"areas": [{"our_metric": "paid_project_earnings", "verdict": "UNMEASURED: no automation rate yet"}]}),
                encoding="utf-8",
            )
            ok, issues = rli.check_rli_sync(repo)
            self.assertFalse(ok)
            self.assertTrue(any("peer-comparison.json" in i for i in issues), issues)

            peer.write_text(
                json.dumps({"areas": [{"our_metric": "paid_project_earnings", "verdict": "MEASURED (partial): 100.0% (1/1)"}]}),
                encoding="utf-8",
            )
            ok2, issues2 = rli.check_rli_sync(repo)
            self.assertTrue(ok2, issues2)

        score = company_score.paid_project_earnings()
        summary = json.loads((ROOT / "team/benchmark/rli-acceptance-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(score["automation_rate_resolvable"], summary["automation_rate_resolvable"])
        self.assertEqual(score["earned_usd_accepted"], summary["earned_usd_accepted"])
        self.assertEqual(score["paid_usd_unverified"], summary["paid_usd_unverified"])
        self.assertEqual(score["missing_facts_blocking_rate"], summary["missing_facts_blocking_rate"])
        verdict = company_score.format_paid_client_work_verdict(score)
        self.assertTrue(verdict.startswith("MEASURED (partial):"))
        self.assertIn("66.0%", verdict)
        self.assertIn("89.2%", verdict)
        self.assertIn("2/14", verdict)
        self.assertNotIn("UNMEASURED", verdict)


if __name__ == "__main__":
    unittest.main()
