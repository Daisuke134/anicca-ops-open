#!/usr/bin/env python3
"""Contract test for delegation_reconcile --expire-stale-idless (T261212-0230-COVERAGE-REAL-PRUNE).

Reconcile retires an id-less `[ ]` note bullet whose leading date is more than 7
days old (a "deadline NOW" nudge from three weeks ago that never closed), so the
stale note stops counting as queued work — without touching a `[~]` claim, an
id-bearing line, or a recent note, and idempotently.
"""
import datetime as dt
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delegation_reconcile import reconcile, _leading_date
from delegation_coverage import JST

NOW = dt.datetime(2026, 12, 12, 2, 30, tzinfo=JST)


def _run(lines: str, expire=True):
    counts = dict.fromkeys(
        ("requeued_stale", "assigned_unowned", "parked_wait", "released_wait",
         "closed_done", "unowned_dead", "skipped_not_aligned", "superseded_stale",
         "expired_stale_idless"), 0)
    out = reconcile(lines, "command-code", NOW, {}, set(), counts,
                    expire_stale_idless=expire, expire_only=expire)
    return out, counts


LINES = (
    "- [ ] 2026-11-21 12:2x JST @a: stale demo note, deadline NOW\n"       # >7d id-less -> retired
    "- [ ] 2026-12-10 09:0x JST @a: recent note (2 days old)\n"            # recent -> untouched
    "- [~] @a: live claim — CLAIMED a@box 2026-12-12 02:25 JST\n"          # [~] -> never touched
    "- [ ] @a T1201-0100-OLD: id-bearing task with its own date\n"        # has id -> untouched
)


class TestExpireStaleIdless(unittest.TestCase):
    def test_stale_idless_note_is_retired(self):
        out, counts = _run(LINES)
        self.assertEqual(counts["expired_stale_idless"], 1)
        self.assertEqual(out.count("**SUPERSEDED"), 1)
        stale_line = next(l for l in out.splitlines() if "stale demo note" in l)
        self.assertIn("**SUPERSEDED", stale_line)
        self.assertTrue(stale_line.startswith("- [ ]"))  # line preserved, never deleted

    def test_recent_and_id_bearing_untouched(self):
        out, _ = _run(LINES)
        recent = next(l for l in out.splitlines() if "recent note" in l)
        idbearing = next(l for l in out.splitlines() if "id-bearing task" in l)
        self.assertNotIn("SUPERSEDED", recent)
        self.assertNotIn("SUPERSEDED", idbearing)
        self.assertEqual(recent, "- [ ] 2026-12-10 09:0x JST @a: recent note (2 days old)")
        self.assertEqual(idbearing, "- [ ] @a T1201-0100-OLD: id-bearing task with its own date")

    def test_claim_is_never_touched(self):
        out, _ = _run(LINES)
        claim = next(l for l in out.splitlines() if "live claim" in l)
        self.assertTrue(claim.startswith("- [~]"))
        self.assertNotIn("SUPERSEDED", claim)

    def test_expire_only_skips_base_passes(self):
        # A stale [~] claim would normally be requeued by the base pass; with
        # expire_only it must survive untouched (never touch another's claim).
        stale_claim = "- [~] @a: old claim — CLAIMED a@box 2026-12-01 09:00 JST\n"
        out, counts = _run(stale_claim)
        self.assertTrue(out.startswith("- [~]"))
        self.assertEqual(counts["requeued_stale"], 0)

    def test_idempotent(self):
        out1, c1 = _run(LINES)
        out2, c2 = _run(out1)
        self.assertEqual(c1["expired_stale_idless"], 1)
        self.assertEqual(c2["expired_stale_idless"], 0)  # marker makes it superseded
        self.assertEqual(out1, out2)

    def test_leading_date(self):
        self.assertEqual(_leading_date("2026-11-21 12:2x JST @a: x").isoformat(), "2026-11-21")
        self.assertEqual(_leading_date("@handle 2026-12-01 11:4x JST from 参謀").isoformat(), "2026-12-01")
        self.assertIsNone(_leading_date("XO-1 no date at start"))


if __name__ == "__main__":
    unittest.main()
