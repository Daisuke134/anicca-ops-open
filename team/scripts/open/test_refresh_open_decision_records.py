#!/usr/bin/env python3
"""Contract test for refresh_open_decision_records.py (T1213-1615-RAILWAY-BILLING-AND-TWIN-VERIFY).

Pins the behaviours that let the box publish real suffering-reduction counts to
aniccaai.com/open/data.json without inventing numbers:
  * a live summary is copied verbatim into `suffering_reduction.counts`, with the
    `real_*` fields and `synthetic_excluded_count` (so a reviewer can see synthetic
    rows were excluded, not counted);
  * an unavailable endpoint (404/None, e.g. a manager-product build predating #9906)
    writes `status: "unavailable"`, `counts: null` — no fabricated number;
  * existing data.json keys are preserved;
  * the CLI round-trips offline (--from-json) and --strict fails closed when not live.
Offline, stdlib only.
"""
import datetime as dt
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load_mod():
    spec = importlib.util.spec_from_file_location(
        'refresh_open_decision_records', HERE / 'refresh_open_decision_records.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_mod()
NOW = dt.datetime(2026, 12, 13, 17, 30, tzinfo=dt.timezone(dt.timedelta(hours=9)))

LIVE_SUMMARY = {
    'real_decisions_total': 7,
    'real_outcomes_measured': 5,
    'real_suffering_reduced_count': 4,
    'real_suffering_reduced_rate': 0.8,
    'real_unique_people_measured': 3,
    'real_unique_people_reduced': 3,
    'synthetic_excluded_count': 11,
    'revoked_excluded_count': 1,
}


def base_data():
    return {'month': '2026-12', 'updated_at': '2026-12-12 09:00 JST',
            'apps_breakdown': [{'app': 'Daily Affirmations'}], 'summary': {'mrr_split': {'total': 12.34}}}


class RefreshOpenDecisionRecordsTest(unittest.TestCase):
    def test_live_summary_copied_verbatim(self):
        out = MOD.refresh(base_data(), LIVE_SUMMARY, 200, now=NOW)
        sec = out['suffering_reduction']
        self.assertEqual(sec['status'], 'live')
        self.assertEqual(sec['counts']['real_suffering_reduced_count'], 4)
        self.assertEqual(sec['counts']['real_outcomes_measured'], 5)
        self.assertEqual(sec['counts']['real_suffering_reduced_rate'], 0.8)
        # synthetic rows are surfaced as excluded, never counted
        self.assertEqual(sec['counts']['synthetic_excluded_count'], 11)
        self.assertEqual(sec['measured_at'], '2026-12-13 17:30 JST')
        self.assertIn('is_synthetic=true excluded', sec['source'])

    def test_unavailable_404_writes_null_not_zero(self):
        out = MOD.refresh(base_data(), {'detail': 'Not Found'}, 404, now=NOW)
        sec = out['suffering_reduction']
        self.assertEqual(sec['status'], 'unavailable')
        self.assertIsNone(sec['counts'])
        self.assertIn('404', sec['reason'])
        self.assertIsNone(out['suffering_reduction'].get('real_suffering_reduced_count'))

    def test_unreachable_none_status(self):
        out = MOD.refresh(base_data(), {'error': 'URLError: timeout'}, None, now=NOW)
        sec = out['suffering_reduction']
        self.assertEqual(sec['status'], 'unavailable')
        self.assertIsNone(sec['counts'])

    def test_live_but_non_numeric_withheld(self):
        bad = dict(LIVE_SUMMARY)
        bad['real_suffering_reduced_count'] = 'n/a'
        out = MOD.refresh(base_data(), bad, 200, now=NOW)
        sec = out['suffering_reduction']
        self.assertEqual(sec['status'], 'unavailable')
        self.assertIsNone(sec['counts'])

    def test_preserves_existing_keys(self):
        out = MOD.refresh(base_data(), LIVE_SUMMARY, 200, now=NOW)
        self.assertEqual(out['apps_breakdown'], [{'app': 'Daily Affirmations'}])
        self.assertEqual(out['summary']['mrr_split']['total'], 12.34)
        self.assertEqual(out['month'], '2026-12')

    def test_cli_offline_roundtrip_live(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / 'data.json').write_text(json.dumps(base_data()))
            (d / 'sum.json').write_text(json.dumps(LIVE_SUMMARY))
            out = d / 'out.json'
            rc = MOD.main(['--data', str(d / 'data.json'), '--from-json', str(d / 'sum.json'),
                           '--from-status', '200', '--out', str(out), '--strict'])
            self.assertEqual(rc, 0)
            got = json.loads(out.read_text())
            self.assertEqual(got['suffering_reduction']['status'], 'live')
            self.assertEqual(got['suffering_reduction']['counts']['real_suffering_reduced_count'], 4)

    def test_cli_strict_fails_when_unavailable(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / 'data.json').write_text(json.dumps(base_data()))
            (d / 'sum.json').write_text(json.dumps({'detail': 'Not Found'}))
            out = d / 'out.json'
            rc = MOD.main(['--data', str(d / 'data.json'), '--from-json', str(d / 'sum.json'),
                           '--from-status', '404', '--out', str(out), '--strict'])
            self.assertEqual(rc, 1)
            # still writes the honest unavailable section
            got = json.loads(out.read_text())
            self.assertEqual(got['suffering_reduction']['status'], 'unavailable')

    def test_fetch_summary_uses_guest_token(self):
        calls = []

        def fake_http(method, url, headers=None, body=None, timeout=25):
            calls.append((method, url, headers))
            if url.endswith('/api/auth/guest'):
                return 200, {'token': 'tok-123'}
            return 200, LIVE_SUMMARY

        st, summary = MOD.fetch_summary('https://x', http=fake_http)
        self.assertEqual(st, 200)
        self.assertEqual(summary['real_suffering_reduced_count'], 4)
        self.assertTrue(any(h and h.get('Authorization') == 'Bearer tok-123'
                            for _, _, h in calls if h))


if __name__ == '__main__':
    unittest.main()
