#!/usr/bin/env python3
"""Contract test for T1206-2030-COVERAGE-RECONCILE: the --close-done and
--unown-dead passes in delegation_reconcile.py.

Pins the rules the task required:
  * a real DONE proof (ACTIVITY DONE subject, or a non-draft/non-BLOCKED out
    file) closes the open line to [x] and adds a CLOSED marker;
  * a self-declared DRAFT / BLOCKED out file is NOT completion;
  * a DEAD / NOT-ROUTED owner's genuine [ ] work is relabelled UNOWNED with a
    reason and the dead @handle removed, so coverage counts it unowned;
  * neutralized (! STANDBY / MOVED / "do not start") lines are untouched;
  * no line is ever deleted and both passes are idempotent;
  * the base pass (no flags) is unchanged.
"""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import delegation_coverage as dc
import delegation_reconcile as dr

NOW = dt.datetime(2026, 12, 7, 1, 40, tzinfo=dc.JST)


def _counts():
    return dict.fromkeys(
        ("requeued_stale", "assigned_unowned", "parked_wait", "released_wait",
         "closed_done", "unowned_dead", "skipped_not_aligned"), 0)


class TestCloseDone(unittest.TestCase):
    def test_activity_done_closes_and_preserves_line(self):
        line = "- [~] @command-code T1206-0001-REAL: do it — CLAIMED cc@box 2026-12-06 09:00 JST\n"
        done = {"T1206-0001-REAL": "ACTIVITY DONE"}
        out = dr.reconcile(line, "command-code", NOW, {}, set(), _counts(), done, False)
        self.assertTrue(out.startswith("- [x] @command-code T1206-0001-REAL: do it"))
        self.assertIn("CLOSED 2026-12-07 JST", out)
        self.assertIn("proof: ACTIVITY DONE", out)

    def test_out_file_complete_vs_draft(self):
        import tempfile
        root = Path(tempfile.mkdtemp(prefix="dr-"))
        (root / "team/command-code/out").mkdir(parents=True)
        (root / "team/ACTIVITY.md").write_text("")
        # a finished deliverable
        (root / "team/command-code/out/T1206-0002-OK.md").write_text(
            "# T1206-0002-OK — done\n\nStatus: DONE\n\nProof: cmd rc=0\n")
        # a self-declared draft, must NOT close
        (root / "team/command-code/out/T1206-0003-DRAFT.md").write_text(
            "# T1206-0003-DRAFT — draft\n\nStatus: **DRAFT — not posted.**\n")
        done = dr.done_proofs(root)
        self.assertIn("T1206-0002-OK", done)
        self.assertNotIn("T1206-0003-DRAFT", done)

    def test_park_line_not_closed(self):
        # a [!] park/standby note keeps its disposition even with a DONE proof
        line = "- [!] @command-code T1206-0004-PARK: standby — WAIT command-code until 2026-12-07 JST\n"
        out = dr.reconcile(line, "command-code", NOW, {}, set(), _counts(),
                           {"T1206-0004-PARK": "ACTIVITY DONE"}, False)
        self.assertFalse(out.startswith("- [x]"))


class TestUnownDead(unittest.TestCase):
    def test_dead_owner_relabelled_unowned(self):
        line = "- [ ] @codex T1205-0035-CHERIE-1399: implement. deadline: NOW.\n"
        c = _counts()
        out = dr.reconcile(line, "codex", NOW, {}, set(), c, None, unown_dead=True)
        self.assertIn("— UNOWNED:", out)
        self.assertIn("@codex DEAD", out)
        self.assertNotIn("@codex T1205", out)  # dead assignee handle removed
        self.assertEqual(c["unowned_dead"], 1)
        # and coverage must count it unowned, not owned
        tasks = dc.iter_open_tasks(out, "codex")
        self.assertFalse(tasks[0]["has_owner_handle"])
        self.assertEqual(dc.classify(tasks[0], {}, NOW), "unowned")

    def test_alive_owner_untouched(self):
        line = "- [ ] @x-operator XO-2: post 5 times.\n"
        out = dr.reconcile(line, "x-operator", NOW, {}, set(), _counts(), None, unown_dead=True)
        self.assertEqual(out, line)

    def test_neutralized_and_park_untouched(self):
        for line in (
            "- [ ] @devin T1201-1501-KING-OSS-ACCESS: MOVED to @command-code — do not start\n",
            "- [!] @devin T1201-1508-KING-OSS-ACCESS-BACKUP: STANDBY.\n",
            "- [ ] @codex T1201-0940-TEAM-STANDARD: x — UNOWNED: @codex DEAD — y\n",
        ):
            self.assertEqual(dr.reconcile(line, "devin" if "devin" in line else "codex",
                                          NOW, {}, set(), _counts(), None, True), line)

    def test_base_pass_unchanged(self):
        # default flags: no closed_done, no unowned_dead for a dead owner
        line = "- [ ] @codex T1205-0035-CHERIE-1399: implement. deadline: NOW.\n"
        c = _counts()
        out = dr.reconcile(line, "codex", NOW, {}, set(), c, None, False)
        self.assertEqual(out, line)
        self.assertEqual(c["closed_done"], 0)
        self.assertEqual(c["unowned_dead"], 0)


class TestApplySkips(unittest.TestCase):
    def test_declared_skip_marks_line_and_is_idempotent(self):
        line = "- [ ] @command-code T1203-1355-DARK-FACTORY: build the demo\n"
        skips = {"T1203-1355-DARK-FACTORY": "generic contest, no compute/investor link"}
        c = _counts()
        once = dr.reconcile(line, "command-code", NOW, {}, set(), c, None, False, skips)
        self.assertTrue(once.startswith("- [!] "))
        self.assertIn("SKIPPED-NOT-ALIGNED 2026-12-07 JST", once)
        self.assertIn("T1203-1355-DARK-FACTORY: build the demo", once)  # body preserved
        self.assertEqual(c["skipped_not_aligned"], 1)
        twice = dr.reconcile(once, "command-code", NOW, {}, set(), _counts(), None, False, skips)
        self.assertEqual(once, twice)

    def test_undeclared_task_untouched(self):
        line = "- [ ] @command-code T1205-0001-KEEP: aligned work\n"
        out = dr.reconcile(line, "command-code", NOW, {}, set(), _counts(), None, False,
                           {"T9999-9999-OTHER": "x"})
        self.assertEqual(out, line)

    def test_skip_file_parsed_tabs(self):
        import tempfile
        root = Path(tempfile.mkdtemp(prefix="skips-"))
        (root / "team/state").mkdir(parents=True)
        (root / "team/state/inbox-skips.md").write_text(
            "# comment\n"
            "T1203-1355-DARK-FACTORY\t2026-12-07\tcommand-code\tgeneric contest, off-baseline\n"
            "malformed no tabs\n"
        )
        got = dr.load_skips(root)
        self.assertEqual(got["T1203-1355-DARK-FACTORY"], "generic contest, off-baseline")
        self.assertEqual(len(got), 1)


class TestIdempotentNoLoss(unittest.TestCase):
    def test_second_run_is_noop(self):
        lines = (
            "- [~] @command-code T1206-0001-REAL: do it — CLAIMED cc@box 2026-12-06 09:00 JST\n"
            "- [ ] @codex T1205-0035-CHERIE-1399: implement.\n"
        )
        done = {"T1206-0001-REAL": "ACTIVITY DONE"}
        once = dr.reconcile(lines, "command-code", NOW, {}, set(), _counts(), done, True)
        twice = dr.reconcile(once, "command-code", NOW, {}, set(), _counts(), done, True)
        self.assertEqual(once, twice)
        # no line lost: every original body is still present somewhere
        self.assertEqual(len(lines.splitlines()), len(once.splitlines()))

    def test_line_count_preserved(self):
        lines = "".join(f"- [ ] @codex T1205-000{i}-X: task {i}\n" for i in range(5))
        out = dr.reconcile(lines, "codex", NOW, {}, set(), _counts(), None, True)
        self.assertEqual(len(lines.splitlines()), len(out.splitlines()))


if __name__ == "__main__":
    unittest.main()
