#!/usr/bin/env python3
"""Offline contract test for team/scripts/asc_release_state.py.

Pins the real 2026-12-13 misread: an App Review "ready for distribution" email cited
submission 4a1b90a4, which is an appCustomProductPageVersion for 1.12.3, while app
version 1.12.4 was still WAITING_FOR_REVIEW. The checker must not report a release.
Also pins exit 3 only for PENDING_DEVELOPER_RELEASE, exit 2 on an asc failure, and
that the public App Store version is read from the lookup response. No network.
"""
import importlib.util
import json
import os
import types

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "asc_release_state", os.path.join(_HERE, "asc_release_state.py"))
ars = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ars)


def _fake_asc(versions_payload, history_payload, rc=0, stderr=""):
    def run(cmd, capture_output=True, text=True, timeout=None):
        payload = versions_payload if "versions" in cmd else history_payload
        return types.SimpleNamespace(returncode=rc, stdout=json.dumps(payload), stderr=stderr)
    return run


def _fake_urlopen(payload):
    class _Resp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps(payload).encode("utf-8")
    def opener(url, timeout=None):
        return _Resp()
    return opener


VERSIONS = {"data": [
    {"id": "v124", "attributes": {"versionString": "1.12.4", "platform": "IOS",
                                  "appStoreState": "WAITING_FOR_REVIEW",
                                  "createdDate": "2026-12-09T10:52:09-08:00"}},
    {"id": "v123", "attributes": {"versionString": "1.12.3", "platform": "IOS",
                                  "appStoreState": "READY_FOR_SALE",
                                  "createdDate": "2026-12-07T14:43:08-08:00"}},
]}
HISTORY = [
    {"submissionId": "4a1b90a4", "versionString": "1.12.3", "state": "COMPLETE",
     "outcome": "approved",
     "items": [{"type": "appCustomProductPageVersion", "state": "APPROVED"}]},
    {"submissionId": "d72f28fa", "versionString": "1.12.4", "state": "WAITING_FOR_REVIEW",
     "outcome": "waiting_for_review",
     "items": [{"type": "appStoreVersion", "state": "READY_FOR_REVIEW"}]},
]
LOOKUP = {"resultCount": 1, "results": [{"version": "1.12.3"}]}


def test_custom_page_email_does_not_trigger_release(monkeypatch, capsys):
    monkeypatch.setattr(ars, "_run", _fake_asc(VERSIONS, HISTORY))
    monkeypatch.setattr(ars, "_urlopen", _fake_urlopen(LOOKUP))
    rc = ars.main(["--app", "1", "--submission", "4a1b90a4"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "release_required=false" in out
    assert "submission_kind=appCustomProductPageVersion" in out
    assert "submission_is_app_version=false" in out
    assert "app_store_page=1.12.3" in out
    assert "verdict=in_review" in out


def test_app_version_submission_is_identified(monkeypatch):
    monkeypatch.setattr(ars, "_run", _fake_asc(VERSIONS, HISTORY))
    report = ars.build_report("1", VERSIONS, HISTORY, "d72f28fa", "1.12.3")
    assert report["submission_affects_app_release"] is True
    assert report["release_required"] is False


def test_pending_developer_release_exits_3(monkeypatch, capsys):
    pending = {"data": [{"id": "v", "attributes": {
        "versionString": "1.12.5", "platform": "IOS",
        "appStoreState": "PENDING_DEVELOPER_RELEASE",
        "createdDate": "2026-12-13T00:00:00Z"}}]}
    monkeypatch.setattr(ars, "_run", _fake_asc(pending, []))
    rc = ars.main(["--app", "1", "--no-net"])
    out = capsys.readouterr().out
    assert rc == 3
    assert "release_required=true" in out and "verdict=release_pending" in out


def test_asc_failure_is_exit_2(monkeypatch, capsys):
    monkeypatch.setattr(ars, "_run", _fake_asc({}, {}, rc=1, stderr="boom"))
    rc = ars.main(["--app", "1", "--no-net"])
    assert rc == 2
    assert "ERROR" in capsys.readouterr().err


def test_no_submission_reads_none(monkeypatch, capsys):
    monkeypatch.setattr(ars, "_run", _fake_asc(VERSIONS, HISTORY))
    monkeypatch.setattr(ars, "_urlopen", _fake_urlopen(LOOKUP))
    rc = ars.main(["--app", "1"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "submission=none submission_kind=none" in out


def test_no_net_reports_unknown(monkeypatch, capsys):
    monkeypatch.setattr(ars, "_run", _fake_asc(VERSIONS, HISTORY))

    def _boom(url, timeout=None):
        raise AssertionError("network must not be touched with --no-net")

    monkeypatch.setattr(ars, "_urlopen", _boom)
    rc = ars.main(["--app", "1", "--no-net"])
    assert rc == 0
    assert "app_store_page=UNKNOWN" in capsys.readouterr().out


def test_selftest(capsys):
    assert ars.main(["--selftest"]) == 0
    assert "selftest OK" in capsys.readouterr().out
