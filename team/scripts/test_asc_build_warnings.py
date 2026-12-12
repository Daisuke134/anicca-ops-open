#!/usr/bin/env python3
"""Offline contract test for team/scripts/asc_build_warnings.py.

Pins: buildUploads state.warnings are parsed, an AWAITING_UPLOAD duplicate row is
ignored, `--check` fails on a warned newest COMPLETE build and passes when only an
older build is warned, and an `asc` failure is exit 2 (never a silent clean read).
No network.
"""
import importlib.util
import json
import os
import types

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "asc_build_warnings", os.path.join(_HERE, "asc_build_warnings.py"))
abw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(abw)


def _fake_asc(payload, rc=0, stderr=""):
    def run(cmd, capture_output=True, text=True, timeout=None):
        return types.SimpleNamespace(returncode=rc, stdout=json.dumps(payload), stderr=stderr)
    return run


def _upload(version, build, state, warnings=None, uploaded="2026-12-12T05:00:00Z"):
    attrs = {"cfBundleShortVersionString": version, "cfBundleVersion": build,
             "uploadedDate": uploaded, "state": {"state": state}}
    if warnings is not None:
        attrs["state"]["warnings"] = warnings
    return {"type": "buildUploads", "attributes": attrs}


WARN_90725 = [{"code": "90725", "description": "SDK version issue. iOS 27 SDK required."}]


def test_warned_newest_fails_check(monkeypatch, capsys):
    payload = {"data": [_upload("1.0.0", "1", "COMPLETE"),
                        _upload("1.12.5", "202612122153", "COMPLETE", WARN_90725)]}
    monkeypatch.setattr(abw, "_run", _fake_asc(payload))
    rc = abw.main(["--app", "1", "--check"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "ITMS-90725" in out
    assert "RESULT newest=1.12.5/202612122153 complete=2 warned=1" in out


def test_clean_newest_passes_even_if_older_warned(monkeypatch):
    payload = {"data": [_upload("1.12.4", "900", "COMPLETE", WARN_90725,
                                uploaded="2026-12-12T01:00:00Z"),
                        _upload("1.12.5", "202612122200", "COMPLETE", None,
                                uploaded="2026-12-12T06:00:00Z")]}
    monkeypatch.setattr(abw, "_run", _fake_asc(payload))
    assert abw.main(["--app", "1", "--check"]) == 0


def test_awaiting_upload_duplicate_ignored(monkeypatch):
    payload = {"data": [_upload("1.12.5", "202612122153", "COMPLETE", WARN_90725),
                        _upload("1.12.5", "202612122153", "AWAITING_UPLOAD")]}
    monkeypatch.setattr(abw, "_run", _fake_asc(payload))
    records = abw.classify(abw.fetch_uploads("1"))
    assert len(records) == 1 and records[0]["build"] == "202612122153"


def test_asc_failure_is_exit_2(monkeypatch, capsys):
    monkeypatch.setattr(abw, "_run", _fake_asc({}, rc=1, stderr="boom"))
    rc = abw.main(["--app", "1", "--check"])
    assert rc == 2
    assert "ERROR" in capsys.readouterr().err


def test_no_complete_upload_is_not_a_failure(monkeypatch):
    payload = {"data": [_upload("1.12.5", "202612122153", "AWAITING_UPLOAD")]}
    monkeypatch.setattr(abw, "_run", _fake_asc(payload))
    assert abw.main(["--app", "1", "--check"]) == 0


def test_selftest(capsys):
    assert abw.main(["--selftest"]) == 0
    assert "selftest OK" in capsys.readouterr().out
