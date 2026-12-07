#!/usr/bin/env python3
"""Offline contract test for ledger_send_guard.py (T1207-1022-SEND-LEDGER).

Pins the two behaviours that make RULE EXTERNAL-SEND-LEDGER enforceable:
  1. token resolution falls back to the `gh auth token` session when no env var is set
     (the box authenticates with `gh`, so the old env-only path 404'd and never ran);
  2. check exits 1 (STOP) when the org is in the ledger and 0 (OK) when it is not.
No network: urllib.request.urlopen is monkeypatched with canned issue/comment payloads.
"""
import importlib.util
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lsg", os.path.join(HERE, "ledger_send_guard.py"))
lsg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lsg)


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
        return False


def _urlopen_factory(body_text, comments):
    def fake(req, timeout=20):
        url = req.full_url
        data = comments if url.endswith("/comments?per_page=100") else {"body": body_text}
        return _Resp(json.dumps(data).encode())
    return fake


class TestTokenFallback(unittest.TestCase):
    def test_env_wins(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "envtok"}, clear=False):
            self.assertEqual(lsg.gh_token(), "envtok")

    def test_gh_session_fallback(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(lsg.shutil, "which", return_value="/usr/bin/gh"), \
             mock.patch.object(lsg.subprocess, "run",
                               return_value=mock.Mock(returncode=0, stdout="ghtok\n")):
            self.assertEqual(lsg.gh_token(), "ghtok")

    def test_no_source_is_none(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(lsg.shutil, "which", return_value=None):
            self.assertIsNone(lsg.gh_token())


class TestCheck(unittest.TestCase):
    def _run(self, body, comments, argv):
        buf = io.StringIO()
        with mock.patch.object(lsg.urllib.request, "urlopen", _urlopen_factory(body, comments)), \
             mock.patch.object(sys, "argv", argv), redirect_stdout(buf):
            try:
                lsg.main()
                rc = 0
            except SystemExit as e:
                rc = e.code
        return rc, buf.getvalue()

    def test_stop_when_org_in_body(self):
        body = "| 12/6 21:14 | x | Sakana AI | ref | 1a2 | y |"
        rc, out = self._run(body, [], ["lsg", "check", "--to", "Sakana AI"])
        self.assertEqual(rc, 1)
        self.assertIn("STOP", out)

    def test_stop_when_org_in_recent_comment(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        comments = [{"created_at": now, "body": "I did not send to SpaceData"}]
        rc, out = self._run("", comments, ["lsg", "check", "--to", "SpaceData"])
        self.assertEqual(rc, 1)

    def test_ok_when_org_absent(self):
        rc, out = self._run("| 12/6 21:14 | x | Sakana AI | ref | 1a2 | y |", [],
                            ["lsg", "check", "--to", "ExampleCorp"])
        self.assertEqual(rc, 0)
        self.assertIn("OK", out)


if __name__ == "__main__":
    unittest.main()
