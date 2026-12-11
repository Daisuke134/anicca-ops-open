#!/usr/bin/env python3
"""Offline contract test for team/scripts/notif_opened_query.py (no network, no secrets).

Run: python3 team/scripts/test_notif_opened_query.py

Guards the query shape (events + version filter + window), the key regex, the
version-unattached / version-filtered / no-events interpretation, and that the
rendered markdown never carries a key or a person id.
"""
import importlib.util
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("noq", os.path.join(HERE, "notif_opened_query.py"))
noq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(noq)


class TestQueryShape(unittest.TestCase):
    def test_version_query_has_events_and_filter(self):
        q = noq.version_query("1.12.3", 24)
        for ev in noq.EVENTS:
            self.assertIn(ev, q)
        self.assertIn("properties.$app_version = '1.12.3'", q)
        self.assertIn("interval 24 hour", q)

    def test_all_versions_query_has_no_version_filter(self):
        q = noq.all_versions_query(24)
        self.assertNotIn("$app_version =", q)
        self.assertIn("notification_sent", q)


class TestKeyRegex(unittest.TestCase):
    def test_finds_phx(self):
        m = noq.PHX_RE.search('--posthogApiKey", "phx_ABCDEF1234567890"')
        self.assertIsNotNone(m)
        self.assertTrue(m.group(1).startswith("phx_"))

    def test_absent_is_none(self):
        self.assertIsNone(noq.PHX_RE.search("no key here"))


class TestInterpret(unittest.TestCase):
    def test_version_unattached(self):
        res = noq.interpret("1.12.3", 24, [],
                            [["notification_sent", 136, 67, "a", "b"]],
                            [["notification_sent", None, 136]])
        self.assertEqual(res["verdict"], "VERSION_UNATTACHED")
        self.assertAlmostEqual(res["open_rate_send_level"], 0.0)

    def test_version_filtered(self):
        res = noq.interpret("1.12.3", 24,
                            [["notification_sent", 10, 5, "a", "b"]],
                            [["notification_sent", 10, 5, "a", "b"]],
                            [["notification_sent", "1.12.3", 10]])
        self.assertEqual(res["verdict"], "VERSION_FILTERED")

    def test_no_events(self):
        self.assertEqual(noq.interpret("1.12.3", 24, [], [], [])["verdict"], "NO_EVENTS_24H")

    def test_open_rate_band(self):
        # 10 opened / 136 sent ~ 7.4% -> below band
        res = noq.interpret("1.12.3", 24, [],
                            [["notification_sent", 136, 67, "a", "b"],
                             ["notification_opened", 10, 8, "a", "b"]],
                            [["notification_sent", None, 136]])
        self.assertEqual(res["open_rate_band"], "BELOW_AIRSHIP_BAND")


class TestMarkdownNoSecrets(unittest.TestCase):
    def test_markdown_has_no_key_or_person_id(self):
        res = noq.interpret("1.12.3", 24, [],
                            [["notification_sent", 136, 67, "a", "b"]],
                            [["notification_sent", None, 136]])
        md = noq.render_markdown(res)
        self.assertNotIn("phx_", md)
        self.assertIsNone(re.search(r"\b[0-9a-f]{8}-[0-9a-f]{4}-", md))


if __name__ == "__main__":
    unittest.main(verbosity=2)
