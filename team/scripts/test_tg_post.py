#!/usr/bin/env python3
"""Contract test for team/scripts/tg_post.py (offline, stdlib only).

Proves the presence log that lane_freshness_check.py depends on:
  - a successful send appends exactly one `ts<TAB>agent<TAB>topic<TAB>message_id` row
  - a failed send (ok=false / HTTP error) logs nothing
  - the secret refusal raises before any network call and logs nothing
  - the row is TSV-safe: a tab or newline in agent/topic cannot break the columns
  - the log path honours $TG_POSTS_LOG so production stays at team/state/TG-POSTS.log

No network, no bot token: send()'s urllib is monkeypatched.

Run: python3 team/scripts/test_tg_post.py
"""
import io
import json
import os
import sys
import tempfile
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tg_post as t  # noqa: E402


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _run_send(ok_body, raise_err=None):
    """Call t.send() with urllib stubbed; return (result, log_lines)."""
    def fake_urlopen(req, timeout=20):
        if raise_err is not None:
            raise raise_err
        return _Resp(json.dumps(ok_body).encode())
    orig = t.urllib.request.urlopen
    t.urllib.request.urlopen = fake_urlopen
    try:
        r = t.send("command-code", "hello world", "general", None)
    finally:
        t.urllib.request.urlopen = orig
    p = Path(os.environ["TG_POSTS_LOG"])
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    return r, lines


def _fresh_log():
    d = tempfile.mkdtemp()
    os.environ["TG_POSTS_LOG"] = os.path.join(d, "TG-POSTS.log")
    os.environ["TELEGRAM_BOT_TOKEN"] = "test-token"  # skip secret.py lookup


def test_success_logs_one_tsv_row():
    _fresh_log()
    r, lines = _run_send({"ok": True, "result": {"message_id": 4242}})
    assert r["ok"] is True
    assert len(lines) == 1, lines
    cols = lines[0].split("\t")
    assert len(cols) == 4, cols
    assert cols[1] == "command-code" and cols[2] == "general" and cols[3] == "4242", cols
    assert len(cols[0]) == 16 and cols[0][4] == "-", cols  # YYYY-MM-DD HH:MM


def test_failed_ok_false_logs_nothing():
    _fresh_log()
    r, lines = _run_send({"ok": False, "description": "chat not found"})
    assert r["ok"] is False
    assert lines == [], lines


def test_http_error_logs_nothing():
    _fresh_log()
    err = urllib.error.HTTPError("u", 400, "bad", {}, io.BytesIO(b'{"ok": false}'))
    r, lines = _run_send(None, raise_err=err)
    assert r["ok"] is False
    assert lines == [], lines


def test_secret_refusal_logs_nothing_and_no_network():
    _fresh_log()
    def explode(*a, **k):
        raise AssertionError("network must not be reached on a secret refusal")
    orig = t.urllib.request.urlopen
    t.urllib.request.urlopen = explode
    try:
        try:
            t.send("command-code", "ghp_" + "a" * 36, "general")
        except SystemExit:
            pass
        else:
            raise AssertionError("expected SystemExit on a secret-looking text")
    finally:
        t.urllib.request.urlopen = orig
    assert not Path(os.environ["TG_POSTS_LOG"]).exists()


def test_tsv_safe_agent_and_topic():
    _fresh_log()
    t.log_post("bad\tagent", "gen\neral", 7)
    cols = Path(os.environ["TG_POSTS_LOG"]).read_text(encoding="utf-8").splitlines()[0].split("\t")
    assert len(cols) == 4, cols
    assert "\n" not in cols[2]


def test_default_path_is_state_dir():
    old = os.environ.pop("TG_POSTS_LOG", None)
    try:
        assert t.log_path().endswith(os.path.join("team", "state", "TG-POSTS.log")), t.log_path()
    finally:
        if old is not None:
            os.environ["TG_POSTS_LOG"] = old


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"\n{len(fns)} tests PASS")
