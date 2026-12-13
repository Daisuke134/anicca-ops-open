"""Offline contract test for asc_ci_ops.call() retry (T1213-1440-ASC-OPS).

Why: a real box-rail ASC read reached Apple and authenticated, then died on
`http.client.IncompleteRead` because the egress proxy truncated the chunked JSON
body mid-stream. `call()` only retried HTTP >=500, so one truncated chunk made the
whole read raise. The read is idempotent, so a transient truncation must be retried.

These tests patch `urlopen` and `token`, so they never touch the network.
"""
import http.client
import io
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asc_ci_ops as m


class _FakeResp:
    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class CallRetry(unittest.TestCase):
    def setUp(self):
        for p in (
            mock.patch.object(m, "token", return_value="t"),
            mock.patch.object(m.time, "sleep", return_value=None),
        ):
            p.start()
            self.addCleanup(p.stop)

    def test_transient_incomplete_read_is_retried(self):
        # First attempt truncates mid-chunk, second returns the full body.
        seq = [http.client.IncompleteRead(b'{"data":['), _FakeResp(b'{"data":[1]}')]

        def fake_urlopen(req, timeout=60):
            item = seq.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        with mock.patch.object(m.urllib.request, "urlopen", side_effect=fake_urlopen) as u:
            out = m.call("GET", "/v1/apps")
        self.assertEqual(out, {"data": [1]})
        self.assertEqual(u.call_count, 2)

    def test_persistent_incomplete_read_exits_after_retries(self):
        def fake_urlopen(req, timeout=60):
            raise http.client.IncompleteRead(b"partial")

        with mock.patch.object(m.urllib.request, "urlopen", side_effect=fake_urlopen) as u:
            with self.assertRaises(SystemExit) as cm:
                m.call("GET", "/v1/apps")
        self.assertIn("IncompleteRead", str(cm.exception))
        self.assertEqual(u.call_count, 4)

    def test_connection_reset_is_retried(self):
        seq = [ConnectionResetError("reset"), _FakeResp(b'{"ok":true}')]

        def fake_urlopen(req, timeout=60):
            item = seq.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        with mock.patch.object(m.urllib.request, "urlopen", side_effect=fake_urlopen):
            out = m.call("GET", "/v1/apps")
        self.assertEqual(out, {"ok": True})

    def test_http_4xx_exits_without_retry(self):
        err = urllib.error.HTTPError("u", 400, "bad", {}, io.BytesIO(b"nope"))
        with mock.patch.object(m.urllib.request, "urlopen", side_effect=err) as u:
            with self.assertRaises(SystemExit) as cm:
                m.call("GET", "/v1/apps")
        self.assertIn("HTTP 400", str(cm.exception))
        self.assertEqual(u.call_count, 1)


if __name__ == "__main__":
    unittest.main()
