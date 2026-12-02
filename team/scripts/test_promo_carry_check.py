"""Offline regression coverage for the promo-text watch in #1314."""

import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timezone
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


if __name__ == "__main__":
    unittest.main()
