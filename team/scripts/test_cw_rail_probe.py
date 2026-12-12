#!/usr/bin/env python3
"""Offline contract test for cw_rail_probe.py (T1212-1510-CW-OKUMURA02-SEND).

Proves the probe's verdict is sensitive to the two real failure shapes measured
on 2026-12-12 (403 from the box egress tunnel; a logged-out redirect) and that a
genuine dashboard reads sendable. No network: `fetch` is injected.

Run: python3 -m pytest team/scripts/test_cw_rail_probe.py -q
"""

import importlib.util
import io
import pathlib
import sys

import pytest

SCRIPT = pathlib.Path(__file__).with_name("cw_rail_probe.py")


def _load():
    spec = importlib.util.spec_from_file_location("cw_rail_probe", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cw_rail_probe"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def probe():
    return _load()


class TestJudge:
    def test_403_is_egress_denied_exit1(self, probe):
        sendable, blocker, code = probe.judge({"status": 403, "final_url": "x"})
        assert (sendable, blocker, code) == (False, "egress_denied", 1)

    def test_redirect_to_login_is_logged_out_exit2(self, probe):
        sendable, blocker, code = probe.judge(
            {"status": 302, "location": "https://crowdworks.jp/login", "final_url": "x"}
        )
        assert (sendable, blocker, code) == (False, "logged_out", 2)

    def test_dashboard_200_is_sendable(self, probe):
        sendable, blocker, code = probe.judge(
            {"status": 200, "body": "<a href='/mypage'>マイページ</a> ログアウト", "final_url": "x"}
        )
        assert (sendable, blocker, code) == (True, "ok", 0)

    def test_login_form_200_is_logged_out(self, probe):
        sendable, blocker, code = probe.judge(
            {"status": 200, "body": "<form>メールアドレス パスワード ログイン</form>"}
        )
        assert (sendable, blocker, code) == (False, "logged_out", 2)

    def test_unknown_200_is_not_sendable(self, probe):
        # The platform-side fetch returns a JS-only error shell with 200; that is
        # not proof of a usable session.
        sendable, blocker, code = probe.judge(
            {"status": 200, "body": "ページを正しく表示できませんでした"}
        )
        assert sendable is False and code == 3 and blocker == "unknown_page"

    def test_network_failure_is_named(self, probe):
        sendable, blocker, code = probe.judge({"status": 0, "error": "boom"})
        assert (sendable, blocker, code) == (False, "network_unreachable", 3)


class TestMain:
    def test_main_prints_one_result_line_and_exit_code(self, probe, capsys, monkeypatch):
        monkeypatch.setattr(probe, "fetch", lambda url, proxy, timeout=20: {"status": 403})
        rc = probe.main(["--url", "https://crowdworks.jp/messages", "--proxy", "http://127.0.0.1:8791"])
        out = capsys.readouterr().out
        assert rc == 1
        assert out.splitlines()[0] == (
            "RESULT sendable=false blocker=egress_denied http=403 proxy=yes"
        )

    def test_json_mode_reports_blocker_without_secrets(self, probe, capsys, monkeypatch):
        monkeypatch.setattr(probe, "fetch", lambda url, proxy, timeout=20: {"status": 403})
        probe.main(["--json", "--proxy", "http://p"])
        out = capsys.readouterr().out.strip()
        assert '"blocker": "egress_denied"' in out
        for leak in ("cookie", "Cookie", "set-cookie", "token"):
            assert leak not in out

    def test_check_inbox_fails_on_a_claimed_cw_send_on_this_lane(self, probe, tmp_path, capsys):
        (tmp_path / "command-code.md").write_text(
            "- [~] @command-code T1: send https://crowdworks.jp/messages/1\n", encoding="utf-8"
        )
        rc = probe.main(["--check-inbox", "--inbox-dir", str(tmp_path)])
        out = capsys.readouterr().out
        assert rc == 1
        assert "MISROUTE claimed_cw_task command-code.md:1" in out
        assert "claimed_cw_tasks_on_blocked_lanes=1" in out

    def test_check_inbox_only_warns_on_an_unclaimed_assignment(self, probe, tmp_path, capsys):
        (tmp_path / "fo.md").write_text(
            "- [ ] @fo T1: https://crowdworks.jp/messages/1\n", encoding="utf-8"
        )
        rc = probe.main(["--check-inbox", "--inbox-dir", str(tmp_path)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "WARN unclaimed_cw_task fo.md:1" in out
        assert "claimed_cw_tasks_on_blocked_lanes=0" in out

    def test_check_inbox_ignores_lanes_that_own_a_working_cw_session(self, probe, tmp_path):
        (tmp_path / "pickle.md").write_text(
            "- [~] @pickle T1: https://crowdworks.jp/messages/1\n", encoding="utf-8"
        )
        assert probe.main(["--check-inbox", "--inbox-dir", str(tmp_path)]) == 0

    def test_check_inbox_passes_a_done_cw_line(self, probe, tmp_path):
        (tmp_path / "command-code.md").write_text(
            "- [x] @command-code T1: sent https://crowdworks.jp/messages/1\n", encoding="utf-8"
        )
        assert probe.main(["--check-inbox", "--inbox-dir", str(tmp_path)]) == 0

    def test_check_inbox_passes_a_claimed_non_cw_task(self, probe, tmp_path):
        (tmp_path / "command-code.md").write_text(
            "- [~] @command-code T1: build a tester\n", encoding="utf-8"
        )
        assert probe.main(["--check-inbox", "--inbox-dir", str(tmp_path)]) == 0

    def test_never_writes_untrusted_body_to_stdout(self, probe, capsys, monkeypatch):
        secret_body = "SECRET-COOKIE-VALUE-123"
        monkeypatch.setattr(
            probe,
            "fetch",
            lambda url, proxy, timeout=20: {"status": 200, "body": secret_body, "final_url": "u"},
        )
        probe.main(["--proxy", "http://p"])
        out = capsys.readouterr().out
        assert secret_body not in out
