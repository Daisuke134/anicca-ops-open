import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import funnel_attribution_audit as audit


class Resp:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body.encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_check_go_pass(monkeypatch):
    def fake_http(url):
        ct = url.split("ct=")[1]
        return 302, {"Location": f"https://apps.apple.com/app/id1?ct={ct}&mt=8"}

    monkeypatch.setattr(audit, "http", fake_http)
    ok, detail = audit.check_go("web_quotes")
    assert ok and detail == ""


def test_check_go_wrong_host(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (302, {"Location": "https://evil.com/x"}))
    ok, detail = audit.check_go("x")
    assert not ok and "evil.com" in detail


def test_check_go_status_400(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (400, {}))
    ok, detail = audit.check_go("x")
    assert not ok and "400" in detail


def test_no_ct_leak_detected(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (400, {}))
    out = audit.check_no_ct()
    assert out["healthy"] is False
    assert out["/go/anicca"]["leak"] is True


def test_no_ct_healthy_on_redirect(monkeypatch):
    def fake_http(url):
        return 302, {"Location": "https://apps.apple.com/app/id1?ct=web_direct"}

    monkeypatch.setattr(audit, "http", fake_http)
    out = audit.check_no_ct()
    assert out["healthy"] is True


def test_landing_forwarder_present(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (200, {}))
    monkeypatch.setattr(
        audit.urllib.request, "urlopen",
        lambda url, timeout=0: Resp('<script data-app-store-ct>(function(){})()</script>'),
    )
    ok, detail = audit.check_landing("x")
    assert ok


def test_landing_forwarder_missing(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (200, {}))
    monkeypatch.setattr(
        audit.urllib.request, "urlopen",
        lambda url, timeout=0: Resp('<a href="https://apps.apple.com/app/id1?ct=home_en">x</a>'),
    )
    ok, detail = audit.check_landing("x")
    assert not ok and "forwarder" in detail


def test_main_conformant_exit_zero(monkeypatch, capsys):
    def fake_http(url):
        if "/go/anicca?ct=" in url:
            ct = url.split("ct=")[1]
            return 302, {"Location": f"https://apps.apple.com/app/id1?ct={ct}"}
        if "/go/anicca" in url:
            return 302, {"Location": "https://apps.apple.com/app/id1?ct=web_direct"}
        return 200, {}

    monkeypatch.setattr(audit, "http", fake_http)
    monkeypatch.setattr(
        audit.urllib.request, "urlopen",
        lambda url, timeout=0: Resp("<script data-app-store-ct></script>"),
    )
    rc = audit.main(["--json"])
    assert rc == 0
    out = capsys.readouterr().out
    assert '"conformant": true' in out


def test_main_leak_nonzero(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (400, {}))
    monkeypatch.setattr(
        audit.urllib.request, "urlopen",
        lambda url, timeout=0: Resp("<script data-app-store-ct></script>"),
    )
    rc = audit.main([])
    assert rc == 1
