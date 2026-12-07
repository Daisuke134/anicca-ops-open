#!/usr/bin/env python3
"""Offline contract test for mixpanel_cred_probe.py (T1207-2225-MIXPANEL-401).

The 2026-12-02..07 daily files said only "HTTP 401", which hid whether the fix
was "replace the secret" or "create a new service account". The probe must name
the exact cause from the response body and exit on a distinct code per cause.
All HTTP is injected, so this runs offline and never touches the network.

Run: python3 team/scripts/test_mixpanel_cred_probe.py
"""
import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name("mixpanel_cred_probe.py")
spec = importlib.util.spec_from_file_location("mixpanel_cred_probe", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

INGESTION_BODY = (
    '{"error": "Service account auth is limited to ingestion-api '
    'by service-accounts-ingestion-only", "error_code": '
    '"query_api.request.permission_denied"}'
)
CRED = {"username": "muse-agent-readonly.abc.mp-service-account",
        "secret": "x" * 32, "project_id": "3970220"}

failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")


def http_returning(routes):
    """Build an Http fn: routes is (substring, (status, body)); default 200."""
    def _http(url, headers):
        for needle, reply in routes:
            if needle in url:
                return reply
        return 200, ""
    return _http


def test_missing():
    check("none", mod.probe(None)["verdict"], "MISSING")
    check("no_secret", mod.probe({"username": "u", "project_id": "1"})["verdict"], "MISSING")
    check("no_project", mod.probe({"username": "u", "secret": "s"})["verdict"], "MISSING")


def test_ingestion_only():
    http = http_returning([("events/names", (403, INGESTION_BODY))])
    out = mod.probe(CRED, http=http)
    check("ingestion_verdict", out["verdict"], "INGESTION_ONLY")
    check("ingestion_http", out["http"], 403)
    check("exits_3", mod.EXIT["INGESTION_ONLY"], 3)


def test_rejected():
    http = http_returning([("events/names", (401, '{"error": "Invalid service account credentials"}'))])
    check("rejected", mod.probe(CRED, http=http)["verdict"], "REJECTED")

    http2 = http_returning([("events/names", (401, "Unable to authenticate request"))])
    check("rejected_unable", mod.probe(CRED, http=http2)["verdict"], "REJECTED")


def test_api_secret_disabled():
    http = http_returning([("events/names", (401, "API secret authentication is disabled. "
                                                     "Authenticate with a service account instead"))])
    check("api_secret", mod.probe(CRED, http=http)["verdict"], "API_SECRET_DISABLED")
    check("exits_5", mod.EXIT["API_SECRET_DISABLED"], 5)


def test_ok_requires_export():
    # Query endpoint 200 but the export endpoint is the real gate.
    http = http_returning([("events/names", (200, "[]")), ("export", (200, '{"event":"app_opened"}'))])
    out = mod.probe(CRED, http=http)
    check("ok_verdict", out["verdict"], "OK")
    check("ok_endpoint", out["endpoint"], "export")
    check("exits_0", mod.EXIT["OK"], 0)

    # Query 200 but export 403 ingestion-only must still surface as INGESTION_ONLY.
    http2 = http_returning([("events/names", (200, "[]")), ("export", (403, INGESTION_BODY))])
    check("ok_query_bad_export", mod.probe(CRED, http=http2)["verdict"], "INGESTION_ONLY")


def test_network():
    def dead(url, headers):
        raise ConnectionError("URLError")
    check("network", mod.probe(CRED, http=dead)["verdict"], "NETWORK")
    check("exits_6", mod.EXIT["NETWORK"], 6)


def test_env_secret_fallback():
    # If `secret` is empty, the legacy env_MIXPANEL_API_SECRET field is used.
    cred = {"username": "u", "secret": "", "project_id": "1",
            "env_MIXPANEL_API_SECRET": "y" * 32}
    http = http_returning([("events/names", (200, "[]")), ("export", (200, ""))])
    check("env_fallback_ok", mod.probe(cred, http=http)["verdict"], "OK")


def test_classify_direct():
    check("c_ingest", mod.classify(INGESTION_BODY, 403), "INGESTION_ONLY")
    check("c_200", mod.classify("anything", 200), "OK")
    check("c_other", mod.classify("weird", 500), "REJECTED")


test_missing()
test_ingestion_only()
test_rejected()
test_api_secret_disabled()
test_ok_requires_export()
test_network()
test_env_secret_fallback()
test_classify_direct()

if failures:
    print("FAIL")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("PASS: mixpanel_cred_probe verdicts (MISSING/INGESTION_ONLY/REJECTED/"
      "API_SECRET_DISABLED/OK/NETWORK)")
