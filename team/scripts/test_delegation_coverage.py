#!/usr/bin/env python3
import datetime as dt
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delegation_coverage import (
    JST, classify, iter_open_tasks, load_activity_times, parse_ts, stamp_text,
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


if __name__ == "__main__":
    unittest.main()
