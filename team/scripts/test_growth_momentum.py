import datetime as dt
import json
import unittest

import company_score as score
import growth_momentum as momentum


class GrowthMomentumTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot = dt.datetime(2026, 12, 1, 9, 27, tzinfo=score.JST)
        cls.revenue = score.revenue()
        cls.data = momentum.compute(score.ROOT, snapshot, cls.revenue,
                                    score.paying_customers(), score.read_csv)
        cls.pull = json.loads((score.ROOT / momentum.CAPAFY_PULL).read_text())

    def test_revenuecat_and_targets(self):
        data = self.data
        self.assertEqual(data["mrr_usd_portfolio"], self.revenue["mrr_usd"])
        self.assertEqual(data["mrr_usd_portfolio"], 16.47)
        self.assertEqual(data["arr_usd_implied"], 197.64)
        self.assertIsNone(data["capafy"]["active_mrr_usd"])
        self.assertAlmostEqual(data["wow"]["rate"], (12.34 - 20) / 20)
        self.assertEqual(data["wow"]["prior_date"], "2026-11-22")
        self.assertIsNone(data["wow_portfolio"]["rate"])
        self.assertIsNone(data["weeks_to_10k_mrr_at_current_rate"])
        self.assertIsNone(momentum.weeks_to_target(16.47, 0))
        self.assertEqual(data["weeks_to_10k_mrr_at_yc_good_5"], 131.4)
        self.assertEqual(data["trillion_required_arr_usd"], 100_000_000_000)

    def test_capafy_weeks(self):
        wow = self.data["capafy"]["wow_platform_net"]
        self.assertEqual((wow["current_week"], wow["prior_week"]), ("2026-W48", "2026-W47"))
        self.assertEqual((wow["current"], wow["prior"]), (19.98, 9.99))
        self.assertAlmostEqual(wow["rate"], (19.98 - 9.99) / 9.99)
        weekly, _ = momentum.complete_capafy_periods(self.pull)
        self.assertEqual(weekly["2026-W42"], 0)
        self.assertIsNone(momentum.weekly_comparison(weekly, "2026-W43")["rate"])
        self.assertIsNone(momentum.weekly_comparison(weekly, "2026-W49")["rate"])
        pull_with_gap = {**self.pull, "days": [day for day in self.pull["days"]
                                             if day["date"] != "2026-11-22"]}
        weekly, _ = momentum.complete_capafy_periods(pull_with_gap)
        self.assertIsNone(momentum.weekly_comparison(weekly, "2026-W48")["rate"])

    def test_monthly_flows_settlements_and_bank_payout(self):
        capafy = self.data["capafy"]
        self.assertEqual(capafy["bank_total_payout_usd"], 0)
        self.assertEqual(capafy["mom_platform_net"]["monthly_usd"],
                         {"2026-09": 82.77, "2026-10": 36.96, "2026-11": 79.92})
        self.assertAlmostEqual(capafy["mom_platform_net"]["rate"], (79.92 - 36.96) / 36.96)
        settlement = capafy["mom_settlement_credit"]
        self.assertEqual(settlement["monthly_usd"], {"2026-06": 8, "2026-07": None, "2026-08": 6.4,
                                                      "2026-09": 44.6, "2026-10": 24.78, "2026-11": None})
        combined = self.data["mom_realized_usd_including_capafy_api"]
        self.assertEqual(combined["monthly_usd"], {"2026-09": 511.48, "2026-10": 254.63, "2026-11": 111.73})
        self.assertEqual(combined["label"], "constructed_history_plus_capafy_platform_net_not_banked")
        self.assertAlmostEqual(combined["rate"], (111.73 - 254.63) / 254.63)
        self.assertEqual(self.data["weeks_to_10k_monthly_from_combined_at_yc_good_5"], 92.1)
        self.assertIsNone(self.data["weeks_to_10k_monthly_from_combined_at_current_company_wow"])


if __name__ == "__main__":
    unittest.main()
