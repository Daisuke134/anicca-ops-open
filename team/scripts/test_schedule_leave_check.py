#!/usr/bin/env python3
"""Offline contract test for team/scripts/schedule_leave_check.py.

Pins the 2026-12-07 defect: a day row was moved to MUIT 全休 while the
休暇が必要な日 section still said 午前半休, and nothing measured it.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schedule_leave_check as s

HEADER = """# test schedule

## 日別

| 日付 | 時刻 JST | 予定 | 状態・判断 | 出典 |
|---|---|---|---|---|
| 12/7(月) | 08:40–17:10 | MUIT | 通常 | カレンダー |
| 12/8(火) | 08:30–13:35 | **Transpose Founders Day** | {row} | カレンダー |
| 12/9(水) | 11:05–13:10 | JL315 | 移動 | カレンダー |

## 休暇が必要な日（MUIT）

- 12/8(火) {sec}
"""


def doc(row: str, sec: str) -> str:
    return HEADER.replace("{row}", row).replace("{sec}", sec)


class ParseTest(unittest.TestCase):
    def test_leave_kind_prefers_half(self):
        self.assertEqual(s.leave_kind("12/8(火) 午前半休（Transpose）"), "半休")
        self.assertEqual(s.leave_kind("12/8 MUIT全休（終日）"), "全休")
        self.assertEqual(s.leave_kind("12/8(火) 終日"), None)

    def test_leave_kind_uses_earliest_occurrence(self):
        """"A note that names the old kind after the new one must still read 全休."""
        self.assertEqual(s.leave_kind("12/8 全休（午前半休から全休へ確定）"), "全休")
        self.assertEqual(s.leave_kind("12/8 午前半休（Transpose）"), "半休")

    def test_dates_ignores_times_and_ids(self):
        self.assertEqual(s.dates("| 12/9–12/13 | 終日 | MUIT は全休 |"), ["12/9", "12/13"])
        self.assertEqual(s.dates("meeting 08:30–13:35 Gmail 1a1f517261c78bc4"), [])


class CheckTextTest(unittest.TestCase):
    def test_consistent_full_leave_passes(self):
        self.assertEqual(s.check_text(doc("**MUIT全休（終日）**", "MUIT全休（終日）")), [])

    def test_half_updated_row_is_caught(self):
        """"The real 2026-12-07 state: row updated to 全休, section left at 午前半休."""
        findings = s.check_text(doc("**MUIT全休（終日）**", "午前半休（Transpose 08:30–13:35）"))
        self.assertEqual([f["rule"] for f in findings], ["R2"])
        self.assertEqual(findings[0]["date"], "12/8")

    def test_reverse_half_updated_is_caught_too(self):
        findings = s.check_text(doc("**午前半休が必要**", "MUIT全休（終日）"))
        self.assertEqual([f["rule"] for f in findings], ["R2"])

    def test_leave_date_without_row(self):
        text = doc("**MUIT全休（終日）**", "MUIT全休（終日）").replace("| 12/9(水) | 11:05–13:10 | JL315 | 移動 | カレンダー |\n", "")
        text = text.replace("- 12/8(火) MUIT全休（終日）", "- 12/8(火) MUIT全休（終日）\n- 12/15(月) 全休（私用）")
        rules = [f["rule"] for f in s.check_text(text)]
        self.assertIn("R1", rules)

    def test_row_conflict_between_two_rows(self):
        text = doc("**MUIT全休（終日）**", "MUIT全休（終日）")
        text = text.replace(
            "| 12/9(水) | 11:05–13:10 | JL315 | 移動 | カレンダー |",
            "| 12/9(水) | 11:05–13:10 | JL315 | MUIT 全休 | カレンダー |\n| 12/9(水) | 18:00 | 会議 | MUIT 午前半休 | カレンダー |",
        )
        text = text.replace("- 12/8(火) MUIT全休（終日）", "- 12/8(火) MUIT全休（終日）\n- 12/9(水) 全休（J-StarX 九州）")
        rules = [f["rule"] for f in s.check_text(text)]
        self.assertIn("R3", rules)


class CliTest(unittest.TestCase):
    def test_exit_codes_and_json(self):
        import contextlib
        import io
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good.md"
            bad = Path(d) / "bad.md"
            good.write_text(doc("**MUIT全休（終日）**", "MUIT全休（終日）"), encoding="utf-8")
            bad.write_text(doc("**MUIT全休（終日）**", "午前半休"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(s.main([str(good)]), 0)
                self.assertEqual(s.main([str(bad), "--json"]), 1)
            self.assertEqual(s.main([str(Path(d) / "nope.md")]), 2)


if __name__ == "__main__":
    unittest.main()
