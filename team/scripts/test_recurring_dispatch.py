"""Offline dispatcher and worker pickup contracts."""
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import agent_loop
import agent_loop_support
from recurring_dispatch import dispatch
from worker_liveness import parse_inbox_checkpoints

ROOT = Path(__file__).resolve().parents[2]
REL = "team/inbox/command-code.md"
GIG = "command-code T261202-1207-GIG-SCOUT"
LM = "command-code T261202-1207-LM-REMOTEWORK"


class RecurringDispatchTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.inbox = self.root / REL
        self.inbox.parent.mkdir(parents=True)
        self.inbox.write_bytes(b"# Inbox")
        self.table = self.root / "team/RECURRING.md"
        self.table.write_bytes((ROOT / "team/RECURRING.md").read_bytes())

    def run_slot(self, iso="2026-12-02T03:07:00+00:00", **options):
        return dispatch(self.root, datetime.fromisoformat(iso), **options)

    def test_both_due_at_noon_jst_and_worker_picks_full_id(self):
        self.assertEqual(self.run_slot(), [GIG, LM])
        self.assertTrue(self.inbox.read_bytes().startswith(b"# Inbox\n- [ ]"))
        for entry in (GIG, LM):
            task_id = entry.split()[1]
            with patch.object(agent_loop, "blame_times", return_value={}):
                selected = agent_loop.pick(self.root, REL, 1, 0, only=task_id)
            self.assertEqual(selected[1], task_id)
            self.assertEqual(agent_loop_support.TASK_ID_RE.search(selected[2])[1], task_id)
        self.assertEqual([entry["id"] for entry in parse_inbox_checkpoints(self.root)],
                         [entry.split()[1] for entry in (GIG, LM)])

    def test_repeat_after_completion_uses_same_slot_id(self):
        self.run_slot()
        original = self.inbox.read_bytes()
        self.assertEqual(self.run_slot(), [])
        self.assertEqual(self.inbox.read_bytes(), original)
        self.inbox.write_bytes(original.replace(b"[ ]", b"[x]"))
        self.assertEqual(self.run_slot("2026-12-02T12:37:00+09:00"), [])
        self.assertEqual(self.run_slot("2026-12-02T13:07:00+09:00"),
                         ["command-code T261202-1307-GIG-SCOUT"])

    def test_legacy_open_and_claimed_slugs_block(self):
        for status in (" ", "~"):
            with self.subTest(status=status):
                self.inbox.write_text(f"- [{status}] @command-code T1201-0830-GIG-SCOUT: old\n")
                self.assertEqual(self.run_slot(dry_run=True), [LM])

    def test_siblings_and_prose_mentions_do_not_block(self):
        original = (b"- [ ] @command-code T1201-0830-GIG-SCOUT-B: mentions GIG-SCOUT\n"
                    b"- [ ] @command-code T1201-1000-OTHER: see T1201-0835-LM-REMOTEWORK\n")
        self.inbox.write_bytes(original)
        self.assertEqual(self.run_slot(dry_run=True), [GIG, LM])
        self.assertEqual(self.inbox.read_bytes(), original)

    def test_fallback_and_jst_date_boundary(self):
        self.assertEqual(self.run_slot("2026-12-01T15:37:00+00:00", dry_run=True),
                         ["command-code T261202-0007-GIG-SCOUT",
                          "command-code T261202-0007-LM-REMOTEWORK"])
        self.assertEqual(self.run_slot("2026-12-02T00:06:00+09:00", dry_run=True),
                         ["command-code T261201-2307-GIG-SCOUT"])
        self.assertEqual(self.run_slot("2026-12-02T01:07:00+09:00", dry_run=True),
                         ["command-code T261202-0107-GIG-SCOUT"])

    def test_invalid_table_fails_before_writing(self):
        self.table.write_text(self.table.read_text().replace("7 */4", "7 */0"))
        with self.assertRaises(ValueError):
            self.run_slot()
        self.assertEqual(self.inbox.read_bytes(), b"# Inbox")

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            self.run_slot("2026-12-02T12:07:00")


if __name__ == "__main__":
    unittest.main()
