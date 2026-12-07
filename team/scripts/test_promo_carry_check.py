"""Offline regression coverage for the promo-text watch in #1314."""

import io
import json
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import promo_carry_check as check


NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
ANICCA = check.APPS["Anicca"]
EN = "Live now: 21 Days of Calmer Holidays. One affirmation a day through Dec 12."
JA = "開催中：21日間のおだやかな年末（12/12まで）。"
EVERGREEN = "Try three days free, then start your morning with an affirmation."


def localization(locale, text):
    return {"attributes": {"locale": locale, "promotionalText": text}}


class PromoCarryCheckTest(unittest.TestCase):
    def claims(self, text, locale="en-US", now=NOW, app_id=ANICCA):
        return check.stale_claims(text, app_id, locale, now)

    def test_fixture_one_differing_locale(self):
        path = Path(__file__).with_name("fixtures") / "promo_carry_fixture.json"
        fixture = json.loads(path.read_text())
        diffs = check.diff_locales(check.extract_promo_by_locale(fixture["prev"]),
                                   check.extract_promo_by_locale(fixture["new"]))
        self.assertEqual([diff["locale"] for diff in diffs], ["en-US"])

    def test_snapshot_guard(self):
        self.assertTrue(check.should_apply("new-season", "stale", "stale")[0])
        self.assertFalse(check.should_apply("new-season", "edited-after-release", "stale")[0])
        self.assertFalse(check.should_apply("new-season", "stale", None)[0])
        self.assertFalse(check.should_apply("same", "same", "same")[0])

    def test_early_event_end_overrides_printed_deadline_in_both_languages(self):
        before_end = datetime(2026, 11, 29, 10, 39, tzinfo=timezone.utc)
        for locale, text in (("en-US", EN), ("en-GB", EN), ("ja", JA)):
            with self.subTest(locale=locale):
                self.assertEqual(self.claims(text, locale, before_end), [])
                self.assertIn("6840220033", self.claims(text, locale, check.CALMER_HOLIDAYS_END)[0])
                self.assertEqual(self.claims(text, locale, app_id="another app"), [])

    def test_passed_dates_and_future_or_current_deadlines(self):
        for text in ("Offer ends Nov. 30th, 2026", "Offer through 2026-11-30", "11月30日まで"):
            with self.subTest(text=text):
                self.assertIn("2026-11-30", self.claims(text)[0])
        for text in ("Offer until Dec 2", "Offer through Dec 12", "Offer until Jan 2",
                     "Offer ends 2027-01-02", "Offer ends Feb 30", EVERGREEN):
            with self.subTest(text=text):
                self.assertEqual(self.claims(text), [])
        january = datetime(2027, 1, 2, tzinfo=timezone.utc)
        self.assertIn("2026-12-31", self.claims("Offer through Dec 31", now=january)[0])

    def test_seasons_and_thanksgiving_week(self):
        self.assertIn("2026-11-29", self.claims("Thanksgiving week: take a breath.")[0])
        self.assertIn("2026-11-30", self.claims("Fall 2026 challenge")[0])
        self.assertEqual(self.claims("Winter 2026 challenge"), [])
        self.assertEqual(self.claims("Holiday season, calmer nights."), [])
        self.assertEqual(self.claims("Thanksgiving week: take a breath.", "en-CA"), [])
        self.assertEqual(self.claims("Summer 2026 challenge", "en-AU"), [])

    def test_newest_live_copy_checked_with_one_version_or_no_diff(self):
        copy = [localization("ja", JA)]
        for count in (1, 2):
            with self.subTest(versions=count):
                versions = [{"id": str(i)} for i in range(count)]
                with patch.object(check, "versions_for_app", return_value=versions), patch.object(
                    check, "localizations_for_version", return_value=copy
                ):
                    result = check.check_app("Anicca", ANICCA, {}, NOW)
                self.assertEqual(result["diffs"], [])
                self.assertEqual(list(result["stale"]), ["ja"])

    def test_stale_previous_text_is_not_a_carry_candidate(self):
        for previous, eligible, guard in ((EN, False, "stale_previous_text"),
                                          ("A fresh affirmation each morning.", True, "ok")):
            with self.subTest(guard=guard):
                versions = [{"id": "new"}, {"id": "previous"}]
                with patch.object(check, "versions_for_app", return_value=versions), patch.object(
                    check, "localizations_for_version",
                    side_effect=[[localization("en-US", EVERGREEN)], [localization("en-US", previous)]],
                ):
                    result = check.check_app("Anicca", ANICCA, {ANICCA: {"en-US": EVERGREEN}}, NOW)
                self.assertEqual(result["stale"], {})
                self.assertEqual(len(result["diffs"]), 1)
                self.assertEqual(result["diffs"][0]["apply_eligible"], eligible)
                self.assertEqual(result["diffs"][0]["guard"], guard)

    def test_fixture_cli_returns_one_for_stale_without_diff(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directory:
            fixture = Path(directory) / "promo.json"
            copy = [localization("en-US", EN)]
            fixture.write_text(json.dumps({"app_id": ANICCA, "prev": copy, "new": copy}))
            output = io.StringIO()
            with patch.object(check.sys, "argv", ["promo_carry_check", "--fixture", str(fixture)]), patch.object(
                check, "datetime"
            ) as clock, redirect_stdout(output):
                clock.now.return_value = NOW
                self.assertEqual(check.main(), 1)
        self.assertIn("0 differing locale(s)", output.getvalue())
        self.assertIn("STALE en-US event 6840220033", output.getvalue())


class CarryClassificationTest(unittest.TestCase):
    """2026-12-07 acceptance: a diff only blocks when the OLD text was edited
    (shipped) inside the 14-day window and the NEW text was not re-shipped."""

    def now(self):
        return datetime(2026, 12, 7, 3, 0, tzinfo=timezone.utc)

    def test_recent_old_text_is_a_regression(self):
        prev = "3 days free, then a calm morning."
        new = "Affirmations for your Lock Screen."
        kind, why = check.classify_diff(prev, new, date(2026, 11, 28), None, self.now())
        self.assertEqual(kind, "REGRESSION")

    def test_old_text_outside_window_is_report_only(self):
        kind, _ = check.classify_diff("old", "new", date(2026, 10, 1), None, self.now())
        self.assertEqual(kind, "DIFF")

    def test_deliberate_change_never_blocks(self):
        # 1.12.0 twin copy: the new text was itself shipped inside the window.
        kind, _ = check.classify_diff("old", "new", date(2026, 11, 20), date(2026, 12, 5), self.now())
        self.assertEqual(kind, "DELIBERATE")

    def test_new_text_older_than_old_text_is_not_deliberate(self):
        kind, _ = check.classify_diff("old", "new", date(2026, 12, 5), date(2026, 11, 20), self.now())
        self.assertEqual(kind, "REGRESSION")

    def test_new_locale_and_dropped(self):
        self.assertEqual(check.classify_diff(None, "text", None, None, self.now())[0], "NEW_LOCALE")
        self.assertEqual(
            check.classify_diff("text", "", date(2026, 12, 5), None, self.now())[0], "REGRESSION")
        self.assertEqual(
            check.classify_diff("text", "", date(2026, 1, 1), None, self.now())[0], "DROPPED")


class ProofIndexAndBlockerTest(unittest.TestCase):
    def test_load_proof_index_reads_real_repo(self):
        index = check.load_proof_index(str(Path(check.__file__).resolve().parents[2]))
        # Honne en-US "Holiday group chats..." was shipped 2026-12-01 (proof file).
        honne = [k for k in index if k[0] == "Honne" and k[1] == "en-US" and "Holiday group chats" in k[2]]
        self.assertTrue(honne, "Honne en-US proof row missing from index")
        self.assertEqual(index[honne[0]], date(2026, 12, 1))

    def test_write_blockers_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "BLOCKERS.md"
            path.write_text("# BLOCKERS\n")
            reg = {"app": "Anicca", "locale": "en-US", "prev": "old text",
                   "new": "new text", "prev_edit": "2026-11-28",
                   "prev_version_id": "aaaaaaaa", "new_version_id": "bbbbbbbb"}
            written = check.write_blockers(str(path), [reg], datetime(2026, 12, 7, tzinfo=timezone.utc))
            again = check.write_blockers(str(path), [reg], datetime(2026, 12, 7, tzinfo=timezone.utc))
            self.assertEqual((written, again), (1, 0))
            body = path.read_text()
            self.assertEqual(body.count("PROMO-CARRY Anicca en-US aaaaaaaa->bbbbbbbb"), 1)

    def test_fixture_cli_flags_regression_and_excuses_deliberate(self):
        fixture = Path(check.__file__).with_name("fixtures") / "promo_carry_regression_fixture.json"
        out = io.StringIO()
        with redirect_stdout(out):
            rc = check.run_fixture(str(fixture), datetime(2026, 12, 7, tzinfo=timezone.utc))
        text = out.getvalue()
        self.assertEqual(rc, 1)  # en-US regression present
        self.assertIn("en-US: [REGRESSION]", text)
        self.assertIn("de-DE: [DELIBERATE]", text)
        self.assertNotIn("ja: [REGRESSION]", text)
        self.assertEqual(text.count("carry regression(s)"), 1)


if __name__ == "__main__":
    unittest.main()
