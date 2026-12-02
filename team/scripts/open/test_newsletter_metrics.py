import contextlib
import http.server
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'team' / 'metrics'))
sys.path.insert(0, str(ROOT / 'team' / 'scripts'))
import newsletter  # noqa: E402
import newsletter_metrics_daily as daily  # noqa: E402


class _StubHandler(http.server.BaseHTTPRequestHandler):
    payload = b'{"ok":true,"count":4}'

    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(self.payload)

    def log_message(self, *a):  # silence server log
        pass


@contextlib.contextmanager
def stub_server(payload):
    handler = type('H', (_StubHandler,), {'payload': payload})
    httpd = http.server.HTTPServer(('127.0.0.1', 0), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        yield f'http://127.0.0.1:{httpd.server_port}/count'
    finally:
        httpd.shutdown()
        httpd.server_close()


def write_snapshot(team, dist, gaps):
    p = Path(team) / 'metrics' / 'snapshots'
    p.mkdir(parents=True)
    (p / 'latest.json').write_text(json.dumps(dict(distribution=dist, gaps=gaps)))


class ParseTest(unittest.TestCase):
    def test_parse_valid(self):
        self.assertEqual(newsletter.parse_count({'ok': True, 'count': 4}), 4)

    def test_parse_zero(self):
        self.assertEqual(newsletter.parse_count({'ok': True, 'count': 0}), 0)

    def test_rejects_not_ok(self):
        with self.assertRaises(ValueError):
            newsletter.parse_count({'ok': False, 'count': 4})

    def test_rejects_non_int(self):
        for bad in ('4', -1, True, None, 4.0):
            with self.assertRaises(ValueError):
                newsletter.parse_count({'ok': True, 'count': bad})

    def test_rejects_non_object(self):
        with self.assertRaises(ValueError):
            newsletter.parse_count([1, 2, 3])


class FetchTest(unittest.TestCase):
    def test_fetch_live_stub(self):
        with stub_server(b'{"ok":true,"count":4}') as url:
            self.assertEqual(newsletter.fetch_count(url), 4)

    def test_fetch_rejects_error_payload(self):
        with stub_server(b'{"ok":false,"error":"nope"}') as url:
            with self.assertRaises(ValueError):
                newsletter.fetch_count(url)

    def test_delta(self):
        self.assertEqual(newsletter.delta(4, 3), 1)
        self.assertEqual(newsletter.delta(0, 0), 0)
        self.assertIsNone(newsletter.delta(None, 3))
        self.assertIsNone(newsletter.delta(4, None))


class DailyReporterTest(unittest.TestCase):
    def test_prints_recorded_count(self):
        with tempfile.TemporaryDirectory() as team:
            write_snapshot(team, dict(newsletter_subscribers=4, newsletter_prev=3, newsletter_delta=1), [])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = daily.main(['--team', team])
            self.assertEqual(rc, 0)
            self.assertIn('M8 newsletter subscribers = 4', out.getvalue())
            self.assertIn('change +1', out.getvalue())

    def test_no_count_is_exit_1_and_names_gap(self):
        with tempfile.TemporaryDirectory() as team:
            write_snapshot(team, {}, [dict(item='Newsletter subscribers (M8)', why='URLError: timeout')])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = daily.main(['--team', team])
            self.assertEqual(rc, 1)
            self.assertIn('URLError: timeout', out.getvalue())

    def test_activity_append(self):
        with tempfile.TemporaryDirectory() as team:
            write_snapshot(team, dict(newsletter_subscribers=4, newsletter_prev=None, newsletter_delta=None), [])
            (Path(team) / 'ACTIVITY.md').write_text('# activity\n')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = daily.main(['--team', team, '--activity'])
            self.assertEqual(rc, 0)
            body = (Path(team) / 'ACTIVITY.md').read_text()
            self.assertIn('| SHARE | M8 newsletter subscribers = 4', body)
            self.assertIn('lm-newsletter-signup?action=count', body)


class WiringTest(unittest.TestCase):
    def test_collect_all_records_newsletter(self):
        src = (ROOT / 'team' / 'metrics' / 'collect_all.py').read_text()
        self.assertIn("import newsletter", src)
        self.assertIn("newsletter_subscribers", src)

    def test_public_metrics_exposes_m8(self):
        src = (ROOT / 'team' / 'scripts' / 'open' / 'build_open_metrics.py').read_text()
        self.assertIn('newsletter=_newsletter', src)
        self.assertIn("metric_id='M8'", src)

    def test_update_open_runs_reporter(self):
        src = (ROOT / 'team' / 'scripts' / 'open' / 'update_open.sh').read_text()
        self.assertIn('newsletter_metrics_daily.py --activity', src)


if __name__ == '__main__':
    unittest.main()
