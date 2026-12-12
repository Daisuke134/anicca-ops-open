#!/usr/bin/env python3
"""Offline contract test for spend_reserve.py (ledger-enforced spend caps).

Sensitivity: the deny tests fail if the cap check is removed, and the nested
test fails if parent scopes stop consuming child reservations.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spend_reserve as sr

BASE = datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc)


class SpendReserveTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.caps = os.path.join(self.d.name, "caps.json")
        self.ledger = os.path.join(self.d.name, "ledger.json")
        with open(self.caps, "w", encoding="utf-8") as f:
            json.dump({"scopes": {
                "operating": {"cap": 5.0},
                "team": {"cap": 8.0},
                "child": {"cap": 3.0, "parent": "team"},
            }}, f)

    def tearDown(self):
        self.d.cleanup()

    def _entries(self):
        if not os.path.exists(self.ledger):
            return []
        return json.load(open(self.ledger, encoding="utf-8"))["entries"]

    def test_reserve_under_cap(self):
        r = sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)
        self.assertTrue(r["ok"])
        self.assertEqual(r["remaining"], 1.0)
        self.assertEqual(len(self._entries()), 1)

    def test_deny_over_cap_leaves_ledger_unchanged(self):
        sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)
        before = self._entries()
        r = sr.reserve(self.ledger, self.caps, "operating", 2, now=BASE)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "CAP")
        self.assertEqual(len(self._entries()), len(before))

    def test_two_reservations_cannot_race_past_cap(self):
        # sequential analogue of the check-then-act race: 4 + 4 > 5
        self.assertTrue(sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)["ok"])
        self.assertFalse(sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)["ok"])

    def test_nested_parent_cap_is_consumed(self):
        self.assertTrue(sr.reserve(self.ledger, self.caps, "child", 3, now=BASE)["ok"])
        s = sr.summarize(self.ledger, self.caps, now=BASE)
        self.assertEqual(s["scopes"]["team"]["used"], 3.0)
        # 3 already used on the parent by the child; 6 more would breach 8
        self.assertFalse(sr.reserve(self.ledger, self.caps, "team", 6, now=BASE)["ok"])
        self.assertTrue(sr.reserve(self.ledger, self.caps, "team", 5, now=BASE)["ok"])

    def test_release_frees_headroom(self):
        r = sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)
        self.assertTrue(sr.transition(self.ledger, r["id"], "released", now=BASE)["ok"])
        self.assertTrue(sr.reserve(self.ledger, self.caps, "operating", 4, now=BASE)["ok"])

    def test_ttl_releases_on_next_operation(self):
        e = sr.reserve(self.ledger, self.caps, "operating", 1, ttl_min=10, now=BASE)
        s = sr.summarize(self.ledger, self.caps, now=BASE + timedelta(minutes=11))
        self.assertEqual(s["scopes"]["operating"]["used"], 0.0)
        rec = [x for x in self._entries() if x["id"] == e["id"]][0]
        self.assertEqual(rec["status"], "released")
        self.assertEqual(rec["release_reason"], "ttl")

    def test_missing_scope_cap_fails_closed(self):
        with self.assertRaises(sr.ConfigError):
            sr.reserve(self.ledger, self.caps, "ghost", 1, now=BASE)

    def test_settle_is_terminal(self):
        r = sr.reserve(self.ledger, self.caps, "operating", 1, now=BASE)
        self.assertTrue(sr.transition(self.ledger, r["id"], "settled", now=BASE)["ok"])
        again = sr.transition(self.ledger, r["id"], "released", now=BASE)
        self.assertFalse(again["ok"])
        self.assertEqual(again["reason"], "STATE")

    def test_unknown_id_not_found(self):
        r = sr.transition(self.ledger, "rnope", "settled", now=BASE)
        self.assertEqual(r["reason"], "NOT_FOUND")

    def test_selftest(self):
        self.assertEqual(sr.selftest(), 0)


if __name__ == "__main__":
    unittest.main()
