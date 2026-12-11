#!/usr/bin/env python3
"""Offline contract test for team/scripts/notification_novelty.py (no network, no secrets).

Run: python3 team/scripts/test_notification_novelty.py

Guards the novelty rule: the modelled deterministic rotation repeats templates
within a person's 7-day window, the 7-day no-repeat selector removes every such
repeat, and the selector is proven sensitive (without it the repeats return).
"""
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("nn", os.path.join(HERE, "notification_novelty.py"))
nn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nn)

CAT = [f"q{i:03d}" for i in range(1, 201)]


class TestRotation(unittest.TestCase):
    def test_day_slot_overlaps_adjacent_days(self):
        # day 0 slot 1 -> index 1; day 1 slot 0 -> index 1 (same template)
        self.assertEqual(nn.quote_id_for_slot(0, 1, 3, 200, "day_slot"), 1)
        self.assertEqual(nn.quote_id_for_slot(1, 0, 3, 200, "day_slot"), 1)

    def test_sequential_does_not_overlap(self):
        self.assertEqual(nn.quote_id_for_slot(0, 1, 3, 200, "sequential"), 1)
        self.assertEqual(nn.quote_id_for_slot(1, 0, 3, 200, "sequential"), 3)

    def test_unknown_mode_raises(self):
        with self.assertRaises(ValueError):
            nn.quote_id_for_slot(0, 0, 3, 200, "nope")


class TestSelector(unittest.TestCase):
    def test_advances_past_recent(self):
        idx = nn.select_with_novelty(3, CAT, {CAT[3]}, {}, 0)
        self.assertNotEqual(idx, 3)
        self.assertNotIn(CAT[idx], {CAT[3]})

    def test_keeps_base_when_not_recent(self):
        self.assertEqual(nn.select_with_novelty(3, CAT, set(), {}, 0), 3)

    def test_lru_fallback_on_exhaustion(self):
        tiny = ["a", "b"]
        idx = nn.select_with_novelty(0, tiny, {"a", "b"}, {"a": 0, "b": 1}, 2)
        self.assertEqual(tiny[idx], "a")  # older (day 0) beats day 1


class TestSimulation(unittest.TestCase):
    def test_day_slot_repeats_without_novelty(self):
        m = nn.simulate(CAT, 56, rotation_mode="day_slot", use_novelty=False)
        self.assertGreater(m["repeat_rate"], 0.3)

    def test_novelty_removes_all_within_window_repeats(self):
        m = nn.simulate(CAT, 56, rotation_mode="day_slot", use_novelty=True)
        self.assertEqual(m["repeat_rate"], 0.0)
        self.assertEqual(m["persons_with_any_repeat"], 0)

    def test_sensitivity_neutering_selector_reintroduces_repeats(self):
        # without the rule the day+slot scheduler repeats; the fix is not a no-op
        off = nn.simulate(CAT, 56, rotation_mode="day_slot", use_novelty=False)
        on = nn.simulate(CAT, 56, rotation_mode="day_slot", use_novelty=True)
        self.assertGreater(off["repeat_rate"], on["repeat_rate"])

    def test_rate_bounded_and_deterministic(self):
        a = nn.simulate(CAT, 20, use_novelty=True, active_prob=0.85)
        b = nn.simulate(CAT, 20, use_novelty=True, active_prob=0.85)
        self.assertEqual(a, b)
        self.assertGreaterEqual(a["repeat_rate"], 0.0)
        self.assertLessEqual(a["repeat_rate"], 1.0)


class TestRealCatalog(unittest.TestCase):
    def test_real_catalog_loads(self):
        cat = nn.load_catalog()
        self.assertEqual(len(cat), 200)
        self.assertEqual(len(set(cat)), 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
