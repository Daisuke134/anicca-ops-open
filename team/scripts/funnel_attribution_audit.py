#!/usr/bin/env python3
"""Live conformance audit of the Anicca install/paywall attribution funnel.

Measures three things on the LIVE site (no mocks):

  1. /go/anicca?ct=<ct>  -> 302 to apps.apple.com with the exact `ct` echoed.
  2. no-ct / empty-ct behavior of /go/anicca. The known leak is HTTP 400;
     a healthy funnel redirects to the App Store with a fallback ct.
  3. the landing page (https://aniccaai.com/?ct=<ct>) carries the
     `data-app-store-ct` forwarder so a social/paid visitor's ?ct= is
     propagated to the App Store button (issue #85), not left hardcoded.

Exit code 0 only when every surface redirect passes AND /go never errors on a
bare link AND the landing forwarder is present. `--json` prints a scorecard
the revenue loop can store as the metric.

Usage:
    python3 team/scripts/funnel_attribution_audit.py
    python3 team/scripts/funnel_attribution_audit.py --json
    python3 team/scripts/funnel_attribution_audit.py --ct home_en --ct web_quotes
"""

import argparse
import json
import sys
import urllib.request
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

BASE = "https://aniccaai.com"
GO = BASE + "/go/anicca"
LANDING = BASE + "/"
APP_STORE_HOST = "apps.apple.com"
REDIRECTS = {301, 302, 307, 308}
TIMEOUT = 15
DEFAULT_CTS = ["home_en", "web_quotes", "tiktok_anicca_buddha_bio"]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http(url):
    """Return (status, headers) without following redirects."""
    try:
        resp = _OPENER.open(url, timeout=TIMEOUT)
        return resp.status, resp.headers
    except HTTPError as e:
        return e.code, e.headers
    except URLError as e:
        return 0, {"error": str(e.reason)}


def check_go(ct):
    """Return (ok, detail) for /go/anicca?ct=<ct>."""
    status, headers = http(f"{GO}?ct={ct}")
    if status not in REDIRECTS:
        return False, f"status {status}"
    location = headers.get("Location", "")
    parsed = urlparse(location)
    if parsed.hostname != APP_STORE_HOST:
        return False, f"host {parsed.hostname}"
    if parse_qs(parsed.query).get("ct", []) != [ct]:
        return False, f"ct mismatch {parse_qs(parsed.query).get('ct')}"
    return True, ""


def check_no_ct():
    """Classify /go/anicca and /go/anicca?ct= behavior.

    healthy  = redirect (any 3xx)  -> install recovered, ct=web_direct.
    leak     = 4xx/5xx             -> user dead-ends, install lost.
    """
    out = {}
    for path in ("/go/anicca", "/go/anicca?ct="):
        status, headers = http(BASE + path)
        out[path] = {
            "status": status,
            "redirect": status in REDIRECTS,
            "leak": status >= 400 or status == 0,
            "location": headers.get("Location", ""),
        }
    out["healthy"] = not out["/go/anicca"]["leak"] and not out["/go/anicca?ct="]["leak"]
    return out


def check_landing(ct):
    """True if the landing page forwards an incoming ?ct= to App Store links."""
    status, headers = http(f"{LANDING}?ct={ct}")
    if status != 200:
        return False, f"status {status}"
    # Headers object from urllib cannot .read(); re-fetch body explicitly.
    with urllib.request.urlopen(f"{LANDING}?ct={ct}", timeout=TIMEOUT) as r:
        body = r.read().decode("utf-8", "replace")
    has_forwarder = "data-app-store-ct" in body
    hardcoded = "ct=home_en" in body
    if not has_forwarder:
        return False, "no data-app-store-ct forwarder"
    return True, ("hardcoded ct=home_en remains (ok: forwarder overrides on ?ct=)"
                  if hardcoded else "")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ct", action="append", dest="cts", help="ct surface to verify (repeatable)")
    ap.add_argument("--json", action="store_true", help="emit JSON scorecard")
    args = ap.parse_args(argv)

    cts = args.cts or DEFAULT_CTS
    go_results = {ct: check_go(ct) for ct in cts}
    no_ct = check_no_ct()
    landing_ok, landing_detail = check_landing("probe_audit")

    go_pass = sum(1 for ok, _ in go_results.values() if ok)
    go_total = len(go_results)
    conformant = go_pass == go_total and no_ct["healthy"] and landing_ok

    scorecard = {
        "audited_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).isoformat(),
        "go": {
            "pass": go_pass,
            "total": go_total,
            "surfaces": {ct: {"ok": ok, "detail": d} for ct, (ok, d) in go_results.items()},
        },
        "no_ct": no_ct,
        "landing_forwarder": {"ok": landing_ok, "detail": landing_detail},
        "conformant": conformant,
    }

    if args.json:
        print(json.dumps(scorecard, indent=2))
    else:
        for ct, (ok, d) in go_results.items():
            print(f"{'PASS' if ok else 'FAIL'} /go/anicca?ct={ct} {d}".rstrip())
        print(f"go pass={go_pass}/{go_total}")
        nc = no_ct
        state = "OK (redirects)" if nc["healthy"] else "LEAK (4xx on bare link)"
        print(f"no-ct behavior: {state} "
              f"[bare={nc['/go/anicca']['status']} empty={nc['/go/anicca?ct=']['status']}]")
        print(f"landing forwarder: {'PASS' if landing_ok else 'FAIL'} {landing_detail}".rstrip())
        print(f"CONFORMANT={conformant}")

    return 0 if conformant else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
