#!/usr/bin/env python3
"""Contract tests for team/scripts/clientwork_eval_loop.py (offline, stdlib only).

What is proven here (each item is a promise the loop relies on):
  T1  Wilson 95% interval is the real score interval (known values, n=0 guard).
  T2  Brier / hit rate / baselines are computed from the rows, not estimated.
  T3  A ledger with a wrong header or a probability outside [0,1] is reported as invalid
      (exit 3) instead of silently scoring garbage.
  T4  --summary says 判定保留 below 20 resolved rows and only claims skill at n>=20 when the
      Wilson lower bound clears 50% AND the majority / mock baselines are beaten.
  T5  --check-due lists exactly the rows whose 48h (and 14d) horizon passed with no outcome.
  T6  --add validates (p in [0,1], p_win<=p_reply, mock Y/N, rationale required) and appends.
  T7  --resolve fills the four resolution fields once, refuses a second fill, refuses a win
      without a reply, and never changes a forecast column.

Run: python3 team/scripts/test_clientwork_eval_loop.py
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clientwork_eval_loop as cel  # noqa: E402

SCRIPT = Path(cel.__file__)


def write_ledger(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cel.COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cel.COLUMNS})


def row(i: int, created: str, p_reply: float, p_win: float, replied="", won="", mock="N",
        platform="Lancers", resolved_at="", evidence="") -> dict:
    return {
        "forecast_id": f"CWF-TEST-{i:03d}",
        "created_at_jst": created,
        "platform": platform,
        "job_id": str(1000000 + i),
        "proposal_url": f"https://example.test/{1000000 + i}",
        "bid_amount": "JPY 8000",
        "has_mock": mock,
        "p_reply_48h": f"{p_reply:.2f}",
        "p_win_14d": f"{p_win:.2f}",
        "predicted_outcome": "no_reply",
        "rationale": "test row",
        "resolved_at_jst": resolved_at,
        "actual_replied_48h": replied,
        "actual_won_14d": won,
        "source_evidence": evidence,
    }


def run(*args: str, ledger: Path | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if ledger is not None:
        env["CLIENTWORK_EVAL_LEDGER"] = str(ledger)
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)


class TestStatistics(unittest.TestCase):
    """T1/T2: the numbers."""

    def test_wilson_known_values(self):
        lo, hi = cel.wilson(15, 20)          # 75% of 20 -> documented lower bound ~0.531
        self.assertAlmostEqual(lo, 0.5313, places=3)
        self.assertAlmostEqual(hi, 0.8881, places=3)
        lo, hi = cel.wilson(5, 5)            # all successes: lower bound must stay < 1
        self.assertLess(lo, 1.0)
        self.assertAlmostEqual(hi, 1.0, places=6)
        self.assertEqual(cel.wilson(0, 0), (0.0, 1.0))
        lo, hi = cel.wilson(0, 10)
        self.assertEqual(lo, 0.0)            # 0 successes: lower bound is exactly 0
        self.assertGreater(hi, 0.0)
        self.assertGreater(cel.wilson(1, 10)[0], 0.0)   # 1 success: lower bound > 0

    def test_wilson_20_pairs_rule_from_1562(self):
        """14/20 (70%) must NOT clear 50%; 15/20 (75%) is the first value that does."""
        self.assertLess(cel.wilson(14, 20)[0], 0.5)
        self.assertGreater(cel.wilson(15, 20)[0], 0.5)

    def test_brier_and_metrics(self):
        rows = [
            {"_p_reply_48h": 1.0, "_actual_replied_48h": 1},
            {"_p_reply_48h": 0.0, "_actual_replied_48h": 0},
            {"_p_reply_48h": 0.5, "_actual_replied_48h": 0},
        ]
        m = cel.binary_metrics(rows, "_p_reply_48h", "_actual_replied_48h")
        self.assertEqual(m["n"], 3)
        self.assertEqual(m["positives"], 1)
        self.assertAlmostEqual(m["brier"], (0 + 0 + 0.25) / 3)
        self.assertAlmostEqual(m["hit_rate"], 2 / 3)        # 0.5 counts as a "reply" prediction
        self.assertAlmostEqual(m["base_rate"], 1 / 3)
        self.assertAlmostEqual(m["brier_base"], (1 / 3) * (2 / 3))
        self.assertGreater(m["skill"], 0)

    def test_empty_metrics_are_none_not_zero(self):
        m = cel.binary_metrics([], "_p_reply_48h", "_actual_replied_48h")
        self.assertEqual(m["n"], 0)
        for k in ("base_rate", "hit_rate", "brier", "brier_base", "mean_p"):
            self.assertIsNone(m[k], k)


class TestLedgerParsing(unittest.TestCase):
    """T3: bad ledgers are refused, never silently scored."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"

    def test_header_mismatch_is_invalid(self):
        self.ledger.write_text("forecast_id,platform\nCWF-1,Lancers\n", encoding="utf-8")
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
        self.assertIn("header mismatch", p.stdout)

    def test_probability_out_of_range_is_invalid(self):
        bad = row(1, "2026-12-08 06:00", 1.4, 0.1)
        write_ledger(self.ledger, [bad])
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 3)
        self.assertIn("outside [0,1]", p.stdout)

    def test_duplicate_forecast_id_is_invalid(self):
        a = row(1, "2026-12-08 06:00", 0.1, 0.02)
        b = dict(a)
        write_ledger(self.ledger, [a, b])
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 3)
        self.assertIn("duplicate forecast_id", p.stdout)

    def test_missing_ledger_summary_is_empty_not_crash(self):
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 3)          # "ledger not found" is a problem
        self.assertIn("ledger not found", p.stdout)


class TestSummaryGate(unittest.TestCase):
    """T4: no claim below 20 resolved rows; a claim needs Wilson lower > 50% and both baselines."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"

    def test_under_20_resolved_says_pending(self):
        rows = [row(i, "2026-12-08 06:00", 0.1, 0.02, replied="N", won="N") for i in range(1, 6)]
        write_ledger(self.ledger, rows)
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("判定保留 (resolved n=5 < 20)", p.stdout)
        self.assertNotIn("主張可", p.stdout)

    def test_20_plus_with_real_skill_claims(self):
        """25 rows, mock flag uncorrelated with outcome: our probabilities beat base rate."""
        rows = []
        for i in range(1, 26):
            replied = "Y" if i <= 5 else "N"
            p_reply = 0.9 if i <= 5 else 0.05     # correct on all 25
            rows.append(row(i, "2026-12-01 06:00", p_reply, 0.01, replied=replied,
                            won="N", mock="Y" if i % 2 == 0 else "N"))
        write_ledger(self.ledger, rows)
        p = run("--summary", "--json", ledger=self.ledger)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        s = json.loads(p.stdout)
        r = s["reply_48h"]
        self.assertEqual(r["n"], 25)
        self.assertAlmostEqual(r["hit_rate"], 1.0)
        self.assertAlmostEqual(r["brier"], 0.004)
        self.assertTrue(r["verdict"].startswith("48h返信: 主張可"), r["verdict"])
        self.assertIn("Wilson下限", r["verdict"])
        self.assertLess(r["mock_rule"]["accuracy"], r["hit_rate"])

    def test_uninformative_forecast_cannot_claim(self):
        """Same 25 rows but every prediction is the base rate -> must not be called skill."""
        rows = []
        for i in range(1, 26):
            replied = "Y" if i <= 5 else "N"
            rows.append(row(i, "2026-12-01 06:00", 0.20, 0.01, replied=replied, won="N"))
        write_ledger(self.ledger, rows)
        p = run("--summary", ledger=self.ledger)
        self.assertEqual(p.returncode, 0)
        self.assertIn("主張できない", p.stdout)
        self.assertNotIn("判定保留", p.stdout)

    def test_json_summary_shape(self):
        rows = [row(1, "2026-12-08 06:00", 0.1, 0.02, replied="N", won="N")]
        write_ledger(self.ledger, rows)
        p = run("--summary", "--json", ledger=self.ledger)
        s = json.loads(p.stdout)
        self.assertEqual(s["rows"], 1)
        self.assertEqual(s["reply_48h"]["resolved"], 1)
        self.assertEqual(s["reply_48h"]["n"], 1)
        self.assertIn("verdict", s["win_14d"])
        self.assertEqual(s["problems"], [])


class TestCheckDue(unittest.TestCase):
    """T5: exactly the rows past their horizon and still open."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"

    def test_due_listing(self):
        rows = [
            row(1, "2026-11-24 10:00", 0.1, 0.02),                       # 48h and 14d due
            row(2, "2026-12-08 06:00", 0.1, 0.02),                       # 50h at 12-10 -> 48h due
            row(3, "2026-11-20 10:00", 0.1, 0.02, replied="N",           # 48h closed, 14d due
                resolved_at="2026-11-22 10:00", evidence="https://x.test/3"),
            row(4, "2026-12-07 10:00", 0.1, 0.02, replied="N", won="N",  # fully resolved
                resolved_at="2026-12-09 10:00", evidence="https://x.test/4"),
            row(5, "2026-12-07 20:00", 0.1, 0.02),                       # 60h -> 48h due
        ]
        write_ledger(self.ledger, rows)
        p = run("--check-due", "--now", "2026-12-10 08:00", "--json", ledger=self.ledger)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        s = json.loads(p.stdout)
        self.assertEqual({r["forecast_id"] for r in s["due_48h"]},
                         {"CWF-TEST-001", "CWF-TEST-002", "CWF-TEST-005"})
        self.assertEqual({r["forecast_id"] for r in s["due_14d"]},
                         {"CWF-TEST-001", "CWF-TEST-003"})
        p2 = run("--check-due", "--now", "2026-12-09 12:00", "--json", ledger=self.ledger)
        s2 = json.loads(p2.stdout)
        self.assertEqual({r["forecast_id"] for r in s2["due_48h"]}, {"CWF-TEST-001"})
        self.assertNotIn("CWF-TEST-002", {r["forecast_id"] for r in s2["due_48h"]})
        self.assertIn("48h返信が未解決で期限超過: 3 行",
                      run("--check-due", "--now", "2026-12-10 08:00", ledger=self.ledger).stdout)

    def test_fail_if_due_exit_code(self):
        write_ledger(self.ledger, [row(1, "2026-12-01 10:00", 0.1, 0.02)])
        p = run("--check-due", "--fail-if-due", "--now", "2026-12-10 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 4)
        p2 = run("--check-due", "--fail-if-due", "--now", "2026-12-01 12:00", ledger=self.ledger)
        self.assertEqual(p2.returncode, 0)


class TestAdd(unittest.TestCase):
    """T6: validation + append."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"
        write_ledger(self.ledger, [])

    def add(self, *extra: str) -> subprocess.CompletedProcess:
        base = ["--add", "--platform", "Lancers", "--job-id", "5638525",
                "--url", "https://www.lancers.jp/work/detail/5638525",
                "--bid", "JPY 8000", "--mock", "Y", "--p-reply", "0.12", "--p-win", "0.03",
                "--rationale", "Lancers窓85件で返信5-10%", "--at", "2026-12-08 08:00"]
        return run(*base, *extra, ledger=self.ledger)

    def test_add_appends_valid_row(self):
        p = self.add()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("CWF-20261208-0800-01", p.stdout)
        rows, problems = cel.read_rows(self.ledger)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["platform"], "Lancers")
        self.assertEqual(rows[0]["_p_reply_48h"], 0.12)
        self.assertEqual(rows[0]["actual_replied_48h"], "")

    def test_second_add_gets_next_id(self):
        self.add()
        p = self.add()
        self.assertIn("CWF-20261208-0800-02", p.stdout)

    def test_rejects_win_probability_above_reply_probability(self):
        p = self.add("--p-win", "0.9", "--predicted-outcome", "win")
        self.assertEqual(p.returncode, 2)
        self.assertIn("cannot exceed", p.stderr)

    def test_rejects_out_of_range_probability(self):
        p = self.add("--p-reply", "1.5")
        self.assertEqual(p.returncode, 2)
        self.assertIn("within [0,1]", p.stderr)

    def test_rejects_missing_rationale(self):
        p = self.add("--rationale", "   ")
        self.assertEqual(p.returncode, 2)
        self.assertIn("--rationale is required", p.stderr)

    def test_rejects_bad_mock_flag(self):
        p = self.add("--mock", "maybe")
        self.assertEqual(p.returncode, 2)
        self.assertIn("--mock must be Y or N", p.stderr)

    def test_rejects_inconsistent_predicted_outcome(self):
        p = self.add("--p-win", "0.7", "--p-reply", "0.8", "--predicted-outcome", "no_reply")
        self.assertEqual(p.returncode, 2)


class TestResolve(unittest.TestCase):
    """T7: fill once, with evidence, never touching the forecast."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"
        write_ledger(self.ledger, [row(1, "2026-12-08 06:00", 0.15, 0.04)])

    def test_resolve_fills_and_preserves_forecast(self):
        before, _ = cel.read_rows(self.ledger)
        p = run("--resolve", "CWF-TEST-001", "--replied", "Y", "--won", "N",
                "--evidence", "https://www.lancers.jp/mypage/message 2026-12-09 08:00 読取",
                "--at", "2026-12-09 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        after, problems = cel.read_rows(self.ledger)
        self.assertEqual(problems, [])
        for c in cel.FORECAST_COLS:
            self.assertEqual(before[0][c], after[0][c], c)
        self.assertEqual(after[0]["actual_replied_48h"], "Y")
        self.assertEqual(after[0]["actual_won_14d"], "N")
        self.assertEqual(after[0]["resolved_at_jst"], "2026-12-09 08:00")
        self.assertIn("lancers.jp", after[0]["source_evidence"])

    def test_second_resolve_is_refused(self):
        run("--resolve", "CWF-TEST-001", "--replied", "N", "--won", "-",
            "--evidence", "https://x.test/1", "--at", "2026-12-09 08:00", ledger=self.ledger)
        p = run("--resolve", "CWF-TEST-001", "--replied", "Y", "--won", "Y",
                "--evidence", "https://x.test/2", "--at", "2026-12-10 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 2)
        self.assertIn("already resolved", p.stderr)
        rows, _ = cel.read_rows(self.ledger)
        self.assertEqual(rows[0]["actual_replied_48h"], "N")   # unchanged

    def test_allow_refill_is_explicit(self):
        run("--resolve", "CWF-TEST-001", "--replied", "N", "--won", "-",
            "--evidence", "https://x.test/1", "--at", "2026-12-09 08:00", ledger=self.ledger)
        p = run("--resolve", "CWF-TEST-001", "--replied", "Y", "--won", "-",
                "--evidence", "corrected: https://x.test/2", "--at", "2026-12-09 09:00",
                "--allow-refill", ledger=self.ledger)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rows, _ = cel.read_rows(self.ledger)
        self.assertEqual(rows[0]["actual_replied_48h"], "Y")

    def test_win_without_reply_is_refused(self):
        p = run("--resolve", "CWF-TEST-001", "--replied", "N", "--won", "Y",
                "--evidence", "https://x.test/1", "--at", "2026-12-09 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 2)
        self.assertIn("win without a reply", p.stderr)

    def test_evidence_required(self):
        p = run("--resolve", "CWF-TEST-001", "--replied", "N", "--won", "-",
                "--evidence", "  ", "--at", "2026-12-09 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 2)
        self.assertIn("--evidence is required", p.stderr)

    def test_resolved_at_before_created_at_refused(self):
        p = run("--resolve", "CWF-TEST-001", "--replied", "N", "--won", "-",
                "--evidence", "https://x.test/1", "--at", "2026-12-07 08:00", ledger=self.ledger)
        self.assertEqual(p.returncode, 2)
        self.assertIn("before created_at", p.stderr)

    def test_unknown_id_refused(self):
        p = run("--resolve", "CWF-NOPE", "--replied", "N", "--won", "-",
                "--evidence", "https://x.test/1", ledger=self.ledger)
        self.assertEqual(p.returncode, 2)
        self.assertIn("no row with forecast_id", p.stderr)


class TestRepoLedger(unittest.TestCase):
    """The committed ledger must parse and stay honest (it ships with the loop)."""

    def test_committed_ledger_is_valid(self):
        if not cel.DEFAULT_LEDGER.exists():
            self.skipTest("ledger not checked out (sparse checkout)")
        rows, problems = cel.read_rows(cel.DEFAULT_LEDGER)
        self.assertEqual(problems, [], problems)
        self.assertGreaterEqual(len(rows), 1)
        for r in rows:
            self.assertLessEqual(r["_p_reply_48h"], 1.0)
            self.assertLessEqual(r["_p_win_14d"], 1.0)
            self.assertLessEqual(r["_p_win_14d"], r["_p_reply_48h"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
