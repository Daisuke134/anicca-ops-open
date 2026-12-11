#!/usr/bin/env python3
"""Contract test for refresh_open_data.py (T1211-1430-DASH-OPEN-REFRESH).

Pins the behaviours that let the box refresh data.json without inventing numbers:
  * rich sections (apps_breakdown, social_accounts, self_vs_winner, ...) survive untouched;
  * updated_at is stamped and the MRR kpi + summary.mrr_split agree with the fresh metrics;
  * a stale month, an MRR drift, or a missing MRR is refused (exit 1) — never a fresh time over
    unknown data.
Offline, stdlib only.
"""
import copy
import datetime as dt
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load_mod():
    spec = importlib.util.spec_from_file_location('refresh_open_data', HERE / 'refresh_open_data.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_mod()
NOW = dt.datetime(2026, 12, 11, 17, 30, tzinfo=dt.timezone(dt.timedelta(hours=9)))


def rich_data(month='2026-12'):
    return {
        'version': 2,
        'updated_at': '2026-12-07 13:49 JST',
        'month': month,
        'currency': 'USD',
        'kpis': [{'key': 'rev7', 'usd': 0}, {'key': 'mrr', 'usd': 12.34, 'label': 'MRR'}],
        'summary': {'platforms': [{'platform': 'Coconala'}], 'mrr_split': {'revenuecat': 12.34, 'total': 12.34}},
        'apps_breakdown': [{'app': 'Daily Affirmations', 'this_month_usd': 0}],
        'social_accounts': [{'account': 'X @diceai0', 'followers': 928}],
        'self_vs_winner': [{'pair': 'Affirmations EN', 'gap': 'x'}],
        'rankings': [{'a': 1}],
    }


def fresh_metrics(total=12.34):
    return {
        'updated_at': '2026-12-11 14:57 JST',
        'totals': {'mrr_usd': total},
        'mrr_breakdown': {'revenuecat': total, 'capafy': 0.0, 'stripe': None, 'total': total,
                          'method': 'RC overview'},
    }


class RefreshOpenDataTest(unittest.TestCase):
    def test_preserves_rich_sections_and_refreshes_mrr(self):
        base = rich_data()
        out = MOD.refresh(copy.deepcopy(base), fresh_metrics(), now=NOW)
        # rich sections carried forward untouched
        for k in ('apps_breakdown', 'social_accounts', 'self_vs_winner', 'rankings', 'summary'):
            if k in ('summary',):
                continue
            self.assertEqual(out[k], base[k], k)
        self.assertEqual(out['summary']['platforms'], base['summary']['platforms'])
        # timestamp + mrr refreshed consistently
        self.assertEqual(out['updated_at'], '2026-12-11 17:30 JST')
        mrr_kpi = next(k for k in out['kpis'] if k['key'] == 'mrr')
        self.assertEqual(mrr_kpi['usd'], 12.34)
        self.assertEqual(out['summary']['mrr_split']['total'], 12.34)
        self.assertEqual(out['summary']['mrr_split']['revenuecat'], 12.34)
        self.assertIn('box_refresh', out)
        self.assertIn('apps_breakdown', out['box_refresh']['preserved_rich_sections'])

    def test_stale_month_refused(self):
        with self.assertRaises(SystemExit) as cm:
            MOD.refresh(rich_data(month='2026-11'), fresh_metrics(), now=NOW)
        self.assertEqual(cm.exception.code, 1)

    def test_mrr_drift_refused(self):
        m = fresh_metrics(total=12.34)
        m['totals']['mrr_usd'] = 16.47  # disagrees with mrr_breakdown.total
        with self.assertRaises(SystemExit) as cm:
            MOD.refresh(rich_data(), m, now=NOW)
        self.assertEqual(cm.exception.code, 1)

    def test_missing_mrr_refused(self):
        m = {'updated_at': 'x', 'totals': {}, 'mrr_breakdown': {}}
        with self.assertRaises(SystemExit) as cm:
            MOD.refresh(rich_data(), m, now=NOW)
        self.assertEqual(cm.exception.code, 1)

    def test_falls_back_to_totals_when_breakdown_total_absent(self):
        m = {'updated_at': 'x', 'totals': {'mrr_usd': 12.34}, 'mrr_breakdown': {'revenuecat': 12.34}}
        out = MOD.refresh(rich_data(), m, now=NOW)
        self.assertEqual(out['summary']['mrr_split']['total'], 12.34)

    def test_cli_roundtrip_offline(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            cur = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m')
            (d / 'data.json').write_text(json.dumps(rich_data(month=cur)))
            (d / 'metrics.json').write_text(json.dumps(fresh_metrics()))
            out = d / 'out.json'
            rc = MOD.main(['--data', str(d / 'data.json'), '--metrics', str(d / 'metrics.json'),
                           '--out', str(out)])
            self.assertEqual(rc, 0)
            got = json.loads(out.read_text())
            self.assertEqual(got['summary']['mrr_split']['total'], 12.34)
            self.assertNotEqual(got['updated_at'], '2026-12-07 13:49 JST')


if __name__ == '__main__':
    unittest.main()
