"""Offline contract test for team/scripts/x402_payto_drift_check.py.

Pins the pure comparison logic so a payTo change on a live origin cannot pass
silently. No network.
"""

import base64
import importlib.util
import json
import pathlib

_MOD = pathlib.Path(__file__).with_name("x402_payto_drift_check.py")
_spec = importlib.util.spec_from_file_location("x402_payto_drift_check", _MOD)
drift = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drift)

CANON = "0x6664FAD04618fe330079557CB0Bfb744276FE18A"
OTHER = "0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f"


def _hdr(payto):
    body = {"accepts": [{"payTo": payto}]}
    return {"payment-required": base64.b64encode(json.dumps(body).encode()).decode()}


def test_payto_from_header():
    assert drift.extract_payto(_hdr(CANON), {}) == CANON


def test_payto_falls_back_to_body():
    assert drift.extract_payto({}, {"accepts": [{"payTo": CANON}]}) == CANON


def test_missing_payto_is_none():
    assert drift.extract_payto({}, {}) is None


def test_compare_is_case_insensitive():
    assert drift.compare(CANON, CANON.lower()) == "OK"
    assert drift.compare(CANON, OTHER) == "MISMATCH"
    assert drift.compare(CANON, None) == "NO_PAYTO"


def test_verdict_flags_the_real_incident_address():
    results = [("railway", OTHER, "MISMATCH"), ("worker", CANON, "OK")]
    bad = drift.drifted(results)
    assert len(bad) == 1 and bad[0][0] == "railway"


def test_verdict_clean_when_all_ok():
    assert drift.drifted([("worker", CANON, "OK")]) == []


def test_selftest_passes():
    assert drift.selftest() == 0
