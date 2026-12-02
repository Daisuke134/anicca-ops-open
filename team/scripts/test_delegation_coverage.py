#!/usr/bin/env python3
import datetime as dt
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delegation_coverage import (
    JST, classify, iter_open_tasks, load_activity_times, parse_ts,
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


if __name__ == "__main__":
    unittest.main()
