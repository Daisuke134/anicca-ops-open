import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import funnel_attribution_audit as audit


PT_ANCHOR = '<a href="https://apps.apple.com/app/id6755129214?pt=93486075&amp;ct=home_en&amp;mt=8">Get</a>'


def test_check_go_pass(monkeypatch):
    def fake_http(url):
        ct = url.split("ct=")[1]
        return 302, {"Location": f"https://apps.apple.com/app/id1?ct={ct}&pt=93486075&mt=8"}

    monkeypatch.setattr(audit, "http", fake_http)
    ok, detail = audit.check_go("web_quotes")
    assert ok and detail == ""


def test_check_go_fails_when_provider_token_dropped(monkeypatch):
    # Reaches the App Store but pt is gone: the install can never be attributed.
    def fake_http(url):
        ct = url.split("ct=")[1]
        return 302, {"Location": f"https://apps.apple.com/app/id1?ct={ct}&mt=8"}

    monkeypatch.setattr(audit, "http", fake_http)
    ok, detail = audit.check_go("web_quotes")
    assert not ok and "pt mismatch" in detail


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
    monkeypatch.setattr(
        audit, "fetch_html",
        lambda url: (200, '<script data-app-store-ct>(function(){})()</script>'),
    )
    ok, detail = audit.check_landing("x")
    assert ok


def test_landing_forwarder_missing(monkeypatch):
    monkeypatch.setattr(
        audit, "fetch_html",
        lambda url: (200, '<a href="https://apps.apple.com/app/id1?ct=home_en">x</a>'),
    )
    ok, detail = audit.check_landing("x")
    assert not ok and "forwarder" in detail


def test_check_pathway_pass(monkeypatch):
    monkeypatch.setattr(
        audit, "fetch_html",
        lambda url: (200, PT_ANCHOR + "<script data-app-store-ct></script>"),
    )
    p = audit.check_pathway("/en")
    assert p["ok"] and p["with_pt"] == 1 and p["forwarder"] is True


def test_check_pathway_missing_pt_fails(monkeypatch):
    # Anchor exists but dropped the provider token: the install is uncountable.
    monkeypatch.setattr(
        audit, "fetch_html",
        lambda url: (200, '<a href="https://apps.apple.com/app/id1?ct=home_en&amp;mt=8">x</a>'),
    )
    p = audit.check_pathway("/affirmation-app")
    assert not p["ok"] and "attribution lost" in p["reason"]


def test_check_pathway_no_anchor_fails(monkeypatch):
    monkeypatch.setattr(audit, "fetch_html", lambda url: (200, "<p>no link here</p>"))
    p = audit.check_pathway("/ja")
    assert not p["ok"] and "no App Store anchor" in p["reason"]


def test_check_pathway_forwarder_absent_reported_not_fatal(monkeypatch):
    # pt-bearing anchor keeps the install countable; missing forwarder is only noted.
    monkeypatch.setattr(audit, "fetch_html", lambda url: (200, PT_ANCHOR))
    p = audit.check_pathway("/affirmation-app/ja")
    assert p["ok"] is True and p["forwarder"] is False


def _scorecard(conformant=True):
    return {
        "audited_at": "2026-12-10T05:30:00+00:00",
        "go": {"pass": 3, "total": 3, "surfaces": {}},
        "no_ct": {"healthy": True},
        "landing_forwarder": {"ok": True},
        "pathways": [{"ok": True, "forwarder": True}, {"ok": True, "forwarder": False}],
        "conformant": conformant,
    }


def test_record_idempotent_per_day(tmp_path):
    csv_path = tmp_path / "funnel-conformance.csv"
    audit.record(str(csv_path), _scorecard())
    audit.record(str(csv_path), _scorecard())
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 1
    assert rows[0]["date_utc"] == "2026-12-10"
    assert rows[0]["pathways_pass"] == "2"
    assert rows[0]["pathways_forwarder"] == "1"
    assert rows[0]["conformant"] == "1"


def test_record_appends_new_day(tmp_path):
    csv_path = tmp_path / "funnel-conformance.csv"
    audit.record(str(csv_path), _scorecard(conformant=False))
    sc = _scorecard(conformant=True)
    sc["audited_at"] = "2026-12-11T05:30:00+00:00"
    audit.record(str(csv_path), sc)
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert [r["date_utc"] for r in rows] == ["2026-12-10", "2026-12-11"]
    assert rows[0]["conformant"] == "0" and rows[1]["conformant"] == "1"


def test_main_conformant_exit_zero(monkeypatch, capsys):
    def fake_http(url):
        if "/go/anicca?ct=" in url:
            ct = url.split("ct=")[1]
            return 302, {"Location": f"https://apps.apple.com/app/id1?ct={ct}&pt=93486075&mt=8"}
        if "/go/anicca" in url:
            return 302, {"Location": "https://apps.apple.com/app/id1?ct=web_direct&pt=93486075&mt=8"}
        return 200, {}

    def fake_fetch_html(url):
        if "ct=probe_audit" in url:
            return 200, '<script data-app-store-ct></script>' + PT_ANCHOR
        return 200, PT_ANCHOR

    monkeypatch.setattr(audit, "http", fake_http)
    monkeypatch.setattr(audit, "fetch_html", fake_fetch_html)
    rc = audit.main(["--json"])
    assert rc == 0
    out = capsys.readouterr().out
    assert '"conformant": true' in out


def test_main_leak_nonzero(monkeypatch):
    monkeypatch.setattr(audit, "http", lambda url: (400, {}))
    monkeypatch.setattr(audit, "fetch_html", lambda url: (200, PT_ANCHOR))
    rc = audit.main([])
    assert rc == 1


def test_main_record_writes_csv(monkeypatch, tmp_path):
    def fake_http(url):
        if "/go/anicca?ct=" in url:
            return 302, {"Location": "https://apps.apple.com/app/id1?ct=x&pt=93486075&mt=8"}
        return 400, {}

    monkeypatch.setattr(audit, "http", fake_http)
    monkeypatch.setattr(audit, "fetch_html", lambda url: (200, PT_ANCHOR))
    csv_path = tmp_path / "out.csv"
    rc = audit.main(["--record", str(csv_path)])
    assert rc == 1  # bare-link leak keeps the funnel non-conformant
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 1
    assert rows[0]["no_ct_healthy"] == "0"
    assert rows[0]["conformant"] == "0"
