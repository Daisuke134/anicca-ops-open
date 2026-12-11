#!/usr/bin/env python3
import datetime as dt
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delegation_coverage import (
    JST, box_loop_starts, classify, compute, iter_open_tasks,
    load_activity_times, parse_ts, release_stale_claims, stamp_text,
)

NOW = dt.datetime(2026, 12, 1, 9, 20, tzinfo=JST)

INBOX = """
- [ ] @command-code T1201-0900-KABU-PAPER: do paper trading. deadline: NOW
- [~] @command-code T1201-0910-FLYWHEEL-IMPL-PR: open the PR. — CLAIMED commandcode@box 2026-12-01 09:10 JST
- [~] @command-code T1201-0420-ZINNHUB-ID: leftover claim. — CLAIMED commandcode@box 2026-12-01 04:20 JST
- [x] @command-code T1201-0700-DONE: finished
- [ ] do something with no owner and no id
"""

ACT = """
- 2026-12-01 09:12 JST | @command-code | START | T1201-0910-FLYWHEEL-IMPL-PR: opening PR | commit abc
- 2026-12-01 04:21 JST | @command-code | START | T1201-0420-ZINNHUB-ID: started hours ago | commit def
"""


class TestCoverage(unittest.TestCase):
    def test_buckets(self):
        tasks = iter_open_tasks(INBOX, "command-code")
        ids = {t["id"] for t in tasks}
        self.assertIn("T1201-0900-KABU-PAPER", ids)
        self.assertIn("T1201-0910-FLYWHEEL-IMPL-PR", ids)
        self.assertIn("T1201-0420-ZINNHUB-ID", ids)
        self.assertNotIn("T1201-0700-DONE", ids)
        activity = load_activity_times(ACT)
        buckets = {t["id"] or "noid": classify(t, activity, NOW) for t in tasks}
        self.assertEqual(buckets["T1201-0900-KABU-PAPER"], "queued_unclaimed")
        self.assertEqual(buckets["T1201-0910-FLYWHEEL-IMPL-PR"], "in_progress_real")
        self.assertEqual(buckets["T1201-0420-ZINNHUB-ID"], "stale_claimed")
        self.assertEqual(buckets["noid"], "unowned")

    def test_dedupe_requeue_and_closed(self):
        from delegation_coverage import dedupe
        a = iter_open_tasks("- [ ] @codex T1201-0945-MG06-UPLIFTRF: x\n- [ ] @codex T1201-0100-OLD: y\n- [ ] @codex T1201-0200-RET: **SUPERSEDED 2026-12-01** z", "codex")
        b = iter_open_tasks("- [~] @codex T1201-0945-MG06-UPLIFTRF: x — CLAIMED cc@box 2026-12-01 09:10 JST", "command-code")
        self.assertEqual(len(a), 2)  # SUPERSEDED line is not open work
        rows = a + b
        for t in rows:
            t["bucket"] = classify(t, {}, NOW)
        out = dedupe(rows, {"T1201-0100-OLD"})
        self.assertEqual([t["id"] for t in out], ["T1201-0945-MG06-UPLIFTRF"])
        self.assertEqual(out[0]["worker"], "command-code")

    def test_bare_captured_stamp_parses(self):
        # Regression T1206-1030-COVERAGE-CLAIM: ACT_RE / CLAIM_TS_RE capture the
        # stamp WITHOUT the trailing "JST"; STAMP_RE used to require " JST", so
        # every claim and ACTIVITY proof parsed to None and a live claim read as
        # stale_claimed (in_progress_real=0 while command-code held MG06 at 10:27).
        self.assertEqual(stamp_text("2026-12-06 10:27"), "2026-12-06 10:27")
        self.assertEqual(stamp_text("2026-12-06 10:2x"), "2026-12-06 10:25")
        self.assertEqual(stamp_text("… 2026-12-06 10:27 JST …"), "2026-12-06 10:27")
        self.assertIsNotNone(parse_ts(stamp_text("2026-12-06 10:27") or ""))


LIVE_INBOX = (
    "- [~] @command-code T1206-0945-MG06-POWER-COMMIT-R2: reproduce the DR-learner "
    "power sizing | from: @sanbo — CLAIMED commandcode@box 2026-12-06 10:27 JST\n"
)
LIVE_ACT = (
    "- 2026-12-06 10:27 JST | @command-code (box loop) | START | "
    "T1206-0945-MG06-POWER-COMMIT-R2 claimed by commandcode@box (self-driven loop)\n"
)


class TestLiveClaimIsCounted(unittest.TestCase):
    """The exact 10:28 JST state: a box loop claim written 10:27 with a START
    ACTIVITY line the same minute must read in_progress_real, not stale_claimed."""

    NOW_1028 = dt.datetime(2026, 12, 6, 10, 28, tzinfo=JST)

    def test_claimed_with_fresh_activity(self):
        activity = load_activity_times(LIVE_ACT)
        self.assertIsNotNone(activity.get("T1206-0945-MG06-POWER-COMMIT-R2"))
        task = iter_open_tasks(LIVE_INBOX, "command-code")[0]
        self.assertIsNotNone(task["claim_ts"])
        self.assertEqual(classify(task, activity, self.NOW_1028), "in_progress_real")

    def test_claim_ts_alone_is_fresh(self):
        # Even if the ACTIVITY line has not landed, a 10:27 claim is proof at 10:28.
        task = iter_open_tasks(LIVE_INBOX, "command-code")[0]
        self.assertEqual(classify(task, {}, self.NOW_1028), "in_progress_real")


class TestBoxLoopAndSixDigitIds(unittest.TestCase):
    """T261211-1835: 6-digit (T261211) ids were invisible to the metric and the
    box loop's START/DONE read in_progress_real=0."""

    NOW = dt.datetime(2026, 12, 11, 18, 40, tzinfo=JST)
    START = ("- 2026-12-11 18:37 JST | @command-code (box loop) | START | "
             "T261211-1835-GEMINI-LOOP-LIVENESS claimed by commandcode@box (self-driven loop)\n")

    def test_six_digit_id_is_parsed(self):
        task = iter_open_tasks(
            "- [~] @command-code T261211-1835-GEMINI-LOOP-LIVENESS: x "
            "— CLAIMED commandcode@box 2026-12-11 18:37 JST\n",
            "command-code",
        )[0]
        self.assertEqual(task["id"], "T261211-1835-GEMINI-LOOP-LIVENESS")

    def test_box_loop_start_without_inbox_line_is_in_progress(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team").mkdir()
            (root / "team" / "ACTIVITY.md").write_text(self.START)
            out = compute(root, self.NOW)
            self.assertEqual(out["in_progress_real"], 1)
            self.assertEqual(out["samples"]["in_progress_real"][0]["id"],
                             "T261211-1835-GEMINI-LOOP-LIVENESS")

    def test_box_loop_start_older_than_window_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team").mkdir()
            (root / "team" / "ACTIVITY.md").write_text(self.START)
            out = compute(root, dt.datetime(2026, 12, 11, 19, 30, tzinfo=JST))
            self.assertEqual(out["in_progress_real"], 0)

    def test_box_loop_starts_helper(self):
        starts = box_loop_starts(self.START)
        self.assertIn("T261211-1835-GEMINI-LOOP-LIVENESS", starts)


class TestReleaseStaleFinishedClaim(unittest.TestCase):
    """T1203-0040-PROFILE-PASTE: a [~] claim kept open 6 days after its DONE."""

    NOW = dt.datetime(2026, 12, 11, 18, 40, tzinfo=JST)

    def _root(self, d: str, act: str, inbox: str) -> Path:
        root = Path(d)
        (root / "team" / "inbox").mkdir(parents=True)
        (root / "team" / "ACTIVITY.md").write_text(act)
        (root / "team" / "inbox" / "command-code.md").write_text(inbox)
        return root

    def test_releases_when_done_after_claim(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:18 JST | @command-code (box loop) | DONE | "
                "T1203-0040-PROFILE-PASTE → out/T1203-0040-PROFILE-PASTE.md\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            written = release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"})
            self.assertEqual(len(written), 1)
            body = (root / "team" / "inbox" / "command-code.md").read_text()
            self.assertIn("- [x] @command-code T1203-0040-PROFILE-PASTE", body)
            self.assertIn("RELEASED", body)
            # idempotent: a second pass finds nothing to release
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])

    def test_keeps_claim_with_no_done(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:20 JST | @command-code (box loop) | START | T1203-0040-PROFILE-PASTE\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])
            self.assertIn("- [~]", (root / "team" / "inbox" / "command-code.md").read_text())

    def test_done_before_claim_does_not_release(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:10 JST | @command-code (box loop) | DONE | T1203-0040-PROFILE-PASTE\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])


if __name__ == "__main__":
    unittest.main()
