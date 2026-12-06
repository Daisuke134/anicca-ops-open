#!/usr/bin/env python3
"""Contract test for T1204-1355-FOCUS-R: escaped "\\n" hid real open tasks.

Root cause measured 2026-12-07: a routine writer (commit 8cb4e65c08, platform-loop)
appended task lines as one Python string containing a literal two-character "\\n"
instead of a real line break. Every inbox reader anchors its checkbox regex at a
real line start, so 13 open tasks across 4 live inboxes (command-code 4, gemini 3,
opencode 4, muse 3) were invisible to pick(), claim_task(), count_open_tasks and
delegation_coverage. The earlier HACKATHON-FILTER skip (T1204-1355-FOCUS) could not
land for exactly this reason: its DARK-FACTORY target line was one of them.

Pins:
  * a task written after a literal "\\n" is parsed as an open task (not hidden);
  * a literal "\\n" inside prose or a shell snippet is NOT split;
  * normalizing is idempotent and deletes no content;
  * append_inbox_line writes the escaped boundary as a real newline;
  * delegation_reconcile repairs the file on apply, losing zero lines.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop_support as als
import delegation_coverage as dc


class TestNormalize(unittest.TestCase):
    def test_hidden_task_becomes_visible(self):
        text = (
            "- [x] done thing\\n"
            "- [ ] @command-code T1203-1355-DARK-FACTORY: build the demo\\n"
            "\\n- [ ] @gemini T1203-1455-CONTEXTCON: plan\\n"
        )
        ids = {t["id"] for t in dc.iter_open_tasks(text, "command-code")}
        self.assertIn("T1203-1355-DARK-FACTORY", ids)
        self.assertIn("T1203-1455-CONTEXTCON", ids)

    def test_hidden_heading_splits(self):
        text = "note\\n## 2026-12-05 00:3x JST 参謀 → @dots\\n- [ ] @dots T1205-0001-X: do it\\n"
        out = als.normalize_inbox_text(text)
        self.assertTrue(out.startswith("note\n## 2026-12-05"))

    def test_prose_and_shell_literals_untouched(self):
        for text in (
            "run this: printf 'a\\nb' | grep a\\n- not a task\\n",
            "the string '\\n' appears here, plain text\\n",
        ):
            self.assertEqual(als.normalize_inbox_text(text), text)

    def test_idempotent_and_lossless(self):
        text = "a\\n- [ ] @x T1205-0002-Y: b\\n- [~] @x T1205-0003-Z: c"
        once = als.normalize_inbox_text(text)
        self.assertEqual(als.normalize_inbox_text(once), once)
        # only boundary escapes are replaced; every other character survives
        self.assertEqual(once.replace("\n", ""), text.replace("\\n", ""))

    def test_trailing_escape_not_a_boundary_is_kept(self):
        text = "task text ends with an escape\\n"
        self.assertEqual(als.normalize_inbox_text(text), text)


class TestAppendWritesRealNewline(unittest.TestCase):
    def test_append_inbox_line_normalizes(self):
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="esc-"))
        rel = "team/inbox/command-code.md"
        (d / rel).parent.mkdir(parents=True)
        (d / rel).write_text("# inbox\n")
        ok = als.append_inbox_line(d, rel, "\\n- [ ] @command-code T1205-0004-W: task\\n")
        self.assertTrue(ok)
        body = (d / rel).read_text()
        self.assertNotIn("\\n- [ ]", body)
        self.assertIn("\n- [ ] @command-code T1205-0004-W: task", body)


class TestReconcileRepairsFile(unittest.TestCase):
    def test_apply_fixes_and_preserves_lines(self):
        import tempfile
        import delegation_reconcile as dr
        d = Path(tempfile.mkdtemp(prefix="esc-rec-"))
        inbox = d / "team/inbox/command-code.md"
        inbox.parent.mkdir(parents=True)
        (d / "team/ACTIVITY.md").write_text("")
        raw = "# inbox\\n- [ ] @command-code T1205-0005-V: keep me\\n"
        inbox.write_text(raw)
        # the reconcile read path normalizes, so the task is seen and written real
        norm = dc.normalize_inbox_text(inbox.read_text())
        self.assertIn("\n- [ ] @command-code T1205-0005-V: keep me", norm)
        out = dr.reconcile(norm, "command-code", __import__("datetime").datetime(2026, 12, 7, tzinfo=dc.JST),
                           {}, set(), dict.fromkeys(("requeued_stale", "assigned_unowned", "parked_wait",
                                                    "released_wait", "closed_done", "unowned_dead"), 0))
        self.assertEqual(len(out.splitlines()), len(norm.splitlines()))
        self.assertIn("T1205-0005-V: keep me", out)


if __name__ == "__main__":
    unittest.main()
