#!/usr/bin/env python3
"""Offline contract test for team/scripts/notif_template_report.py (no network, no secrets).

Run: python3 -m pytest team/scripts/test_notif_template_report.py -q

Guards the two measurements the report exists for: sent/opened per template,
and the 7-day repeat-open rate per distinct_id. Also checks field fallback,
local export parsing, the live-row adapter, and that no distinct_id leaks into
the rendered markdown.
"""
import importlib.util
import json
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "ntr", os.path.join(HERE, "notif_template_report.py")
)
ntr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ntr)

from datetime import date


def _ev(event, did, ts, **props):
    return {"event": event, "distinct_id": did, "timestamp": ts, "properties": props}


class TestRepeatDefinition(unittest.TestCase):
    def test_two_distinct_days_inside_window_repeat(self):
        self.assertTrue(ntr.is_repeat({date(2026, 1, 1), date(2026, 1, 7)}, 7))

    def test_seven_days_apart_is_outside_the_window(self):
        self.assertFalse(ntr.is_repeat({date(2026, 1, 1), date(2026, 1, 8)}, 7))

    def test_same_day_only_is_not_repeat(self):
        self.assertFalse(ntr.is_repeat({date(2026, 1, 1)}, 7))

    def test_empty_is_not_repeat(self):
        self.assertFalse(ntr.is_repeat(set(), 7))


class TestTemplateAggregation(unittest.TestCase):
    def setUp(self):
        self.events = [
            _ev("notification_sent", "a", "2026-01-01T10:00:00Z", variant="breathing"),
            _ev("notification_sent", "a", "2026-01-03T10:00:00Z", variant="breathing"),
            _ev("notification_sent", "b", "2026-01-02T10:00:00Z", variant="humor"),
            _ev("notification_opened", "a", "2026-01-01T10:05:00Z", variant="breathing"),
            _ev("notification_opened", "a", "2026-01-04T10:05:00Z", variant="breathing"),
            _ev("notification_opened", "b", "2026-01-02T10:06:00Z", variant="humor"),
            # irrelevant event name is ignored
            _ev("notification_received", "b", "2026-01-02T10:06:30Z", variant="humor"),
        ]
        self.report = ntr.build_report(
            ntr.events_to_rows(self.events, "variant"), "variant"
        )

    def test_totals(self):
        t = self.report["totals"]
        self.assertEqual(t["sent"], 3)
        self.assertEqual(t["opened"], 3)
        self.assertAlmostEqual(t["open_rate_send"], 1.0)
        self.assertEqual(t["sent_persons"], 2)
        self.assertEqual(t["opened_persons"], 2)

    def test_per_template_split(self):
        pt = self.report["per_template"]
        self.assertEqual(set(pt), {"breathing", "humor"})
        self.assertEqual((pt["breathing"]["sent"], pt["breathing"]["opened"]), (2, 2))
        self.assertEqual((pt["humor"]["sent"], pt["humor"]["opened"]), (1, 1))

    def test_repeat_open_rate(self):
        r = self.report["repeat_open"]
        self.assertEqual(r["openers"], 2)  # a and b both opened
        self.assertEqual(r["repeat_openers"], 1)  # only a opened on 2+ days
        self.assertAlmostEqual(r["repeat_open_rate"], 0.5)
        self.assertEqual(self.report["per_template"]["breathing"]["repeat_openers"], 1)
        self.assertEqual(self.report["per_template"]["humor"]["repeat_openers"], 0)


class TestFieldFallback(unittest.TestCase):
    def test_detects_template_id_when_present_on_both(self):
        events = [
            _ev("notification_sent", "a", "2026-01-01T10:00:00Z", template_id="T1"),
            _ev("notification_opened", "a", "2026-01-01T10:05:00Z", template_id="T1"),
        ]
        self.assertEqual(ntr.detect_field(events), "template_id")

    def test_falls_back_to_variant_and_marks_gap(self):
        events = [
            _ev("notification_sent", "a", "2026-01-01T10:00:00Z", variant="breathing"),
            _ev("notification_opened", "a", "2026-01-01T10:05:00Z", variant="breathing"),
        ]
        field = ntr.detect_field(events)
        self.assertEqual(field, "variant")
        report = ntr.build_report(ntr.events_to_rows(events, field), field)
        self.assertTrue(any("template_id is not instrumented" in g
                            for g in report["gaps"]))

    def test_unattached_events_are_kept_visible(self):
        events = [
            _ev("notification_sent", "a", "2026-01-01T10:00:00Z"),
            _ev("notification_opened", "a", "2026-01-01T10:05:00Z"),
        ]
        report = ntr.build_report(ntr.events_to_rows(events, "template_id"), "template_id")
        self.assertIn("unattached", report["per_template"])
        self.assertEqual(report["per_template"]["unattached"]["sent"], 1)


class TestLocalExportParsing(unittest.TestCase):
    def test_jsonl_and_array_and_events_dict(self):
        events = [
            _ev("notification_sent", "a", "2026-01-01T10:00:00Z", template_id="T1"),
            _ev("notification_opened", "a", "2026-01-01T10:05:00Z", template_id="T1"),
        ]
        with tempfile.TemporaryDirectory() as d:
            p_jsonl = os.path.join(d, "e.jsonl")
            with open(p_jsonl, "w", encoding="utf-8") as fh:
                fh.write("\n".join(json.dumps(e) for e in events) + "\n")
            p_arr = os.path.join(d, "e.json")
            with open(p_arr, "w", encoding="utf-8") as fh:
                json.dump(events, fh)
            p_obj = os.path.join(d, "e2.json")
            with open(p_obj, "w", encoding="utf-8") as fh:
                json.dump({"events": events}, fh)
            for path in (p_jsonl, p_arr, p_obj):
                self.assertEqual(len(ntr.load_events(path)), 2, path)


class TestLiveRowAdapter(unittest.TestCase):
    def test_hogql_rows_map_to_report(self):
        results = [
            ["notification_sent", "breathing", "a", "2026-01-01", 2],
            ["notification_sent", "humor", "b", "2026-01-02", 1],
            ["notification_opened", "breathing", "a", "2026-01-01", 1],
            ["notification_opened", "breathing", "a", "2026-01-04", 1],
            ["notification_opened", None, "c", "2026-01-05", 1],
        ]
        report = ntr.build_report(ntr.rows_from_hogql(results), "variant", window_hours=168)
        self.assertEqual(report["totals"]["sent"], 3)
        self.assertEqual(report["totals"]["opened"], 3)
        self.assertEqual(report["repeat_open"]["repeat_openers"], 1)
        self.assertIn("unattached", report["per_template"])


class TestNoIdLeak(unittest.TestCase):
    def test_markdown_has_no_distinct_id(self):
        events = [
            _ev("notification_sent", "user-secret-1", "2026-01-01T10:00:00Z",
                template_id="T1"),
            _ev("notification_opened", "user-secret-1", "2026-01-01T10:05:00Z",
                template_id="T1"),
        ]
        report = ntr.build_report(ntr.events_to_rows(events, "template_id"), "template_id")
        md = ntr.render_markdown(report)
        self.assertNotIn("user-secret-1", md)
        self.assertNotIn("distinct_id", md.replace("distinct_id is not", ""))
        self.assertIn("repeat-open", md)


class TestSelftest(unittest.TestCase):
    def test_selftest_passes(self):
        self.assertEqual(ntr.selftest(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
