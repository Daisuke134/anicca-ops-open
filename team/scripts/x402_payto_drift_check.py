#!/usr/bin/env python3
"""x402 payTo drift check (Incident INC-2026-12-12-X402-RAILWAY-WALLET-SWITCH).

Read-only. Compares the payTo advertised in the LIVE x402 402 challenge of each
Anicca seller origin against the canonical payTo held in the repo
(`team/runbooks/cloudflare-port/x402-agents/src/routes.js`, `USDC.payTo`).

Why: on 2026-12-11 the live Railway `/funding-rates` 402 paid
`0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f` -- an address that exists in no
commit, no code and no team wallet list -- instead of the canonical
`0x6664FAD04618fe330079557CB0Bfb744276FE18A` (key held). The amount, asset and
network were unchanged, the classic payout-hijack signature. Nobody noticed
because no check compared the live payTo to the canonical one.

Exit 0 = every origin pays the canonical address; 1 = drift or fetch error.
`--selftest` exercises the pure comparison offline (no network) and proves it
is sensitive (a mismatched payTo must fail).
"""

import argparse
import base64
import json
import sys
import urllib.error
import urllib.request

# Mirrors USDC.payTo in team/runbooks/cloudflare-port/x402-agents/src/routes.js.
CANONICAL_PAYTO = "0x6664FAD04618fe330079557CB0Bfb744276FE18A"

TARGETS = {
    "railway": "https://x402-agents-production.up.railway.app/funding-rates",
    "worker": "https://x402-agents.anicca-ai.workers.dev/funding-rates",
}


def extract_payto(headers, body):
    """PayTo from the `payment-required` header (canonical), else the body JSON."""
    h = headers.get("payment-required")
    if h:
        try:
            return json.loads(base64.b64decode(h))["accepts"][0]["payTo"]
        except Exception:
            pass
    try:
        return body["accepts"][0]["payTo"]
    except Exception:
        return None


def compare(expected, observed):
    if not observed:
        return "NO_PAYTO"
    return "OK" if observed.lower() == expected.lower() else "MISMATCH"


def drifted(results):
    """Return [(name, observed, status)] for every non-OK result."""
    return [(n, o, s) for (n, o, s) in results if s != "OK"]


def probe(url, timeout=15):
    """GET the route; a 402 is expected. Return (http_code, payTo|None)."""
    req = urllib.request.Request(
        url,
        headers={"accept": "application/json", "user-agent": "anicca-x402-payto-check/1 (+https://aniccaai.com)"},
    )
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        code, headers, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        code, headers, raw = e.code, e.headers, e.read()
    body = {}
    try:
        body = json.loads(raw) if raw else {}
    except Exception:
        body = {}
    lower_headers = {k.lower(): v for k, v in headers.items()}
    return code, extract_payto(lower_headers, body)


def selftest():
    """Offline: exercise extract/compare/verdict, prove a mismatch fails."""
    def header(payto):
        body = {"accepts": [{"payTo": payto}]}
        return {"payment-required": base64.b64encode(json.dumps(body).encode()).decode()}

    ok = compare(CANONICAL_PAYTO, extract_payto(header(CANONICAL_PAYTO), {}))
    bad = compare(CANONICAL_PAYTO, extract_payto(header("0xdeadbeef"), {}))
    body_only = compare(CANONICAL_PAYTO, extract_payto({}, {"accepts": [{"payTo": CANONICAL_PAYTO}]}))
    missing = compare(CANONICAL_PAYTO, extract_payto({}, {}))
    good_run = drifted([("railway", CANONICAL_PAYTO, ok)])
    bad_run = drifted([("railway", "0xdeadbeef", bad)])

    checks = [
        ("header_match", ok == "OK"),
        ("header_mismatch", bad == "MISMATCH"),
        ("body_fallback", body_only == "OK"),
        ("missing_payto", missing == "NO_PAYTO"),
        ("verdict_clean", good_run == []),
        ("verdict_sensitive", len(bad_run) == 1),
    ]
    failed = [n for n, passed in checks if not passed]
    for n, passed in checks:
        print(("PASS " if passed else "FAIL ") + n)
    print(f"RESULT selftest {'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 0 if not failed else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="x402 payTo drift check (read-only)")
    ap.add_argument("--expect", default=CANONICAL_PAYTO, help="canonical payTo to require")
    ap.add_argument("--selftest", action="store_true", help="offline sensitivity test")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    results = []
    for name, url in TARGETS.items():
        try:
            code, payto = probe(url, timeout=args.timeout)
            status = compare(args.expect, payto)
            if code != 402:
                status = f"HTTP_{code}"
        except Exception as e:
            payto, status = None, f"ERROR_{type(e).__name__}"
        results.append((name, payto, status))

    if args.json:
        print(json.dumps({
            "expect": args.expect,
            "results": [{"origin": n, "payto": o, "status": s} for n, o, s in results],
            "drift": bool(drifted(results)),
        }, indent=2))
    else:
        for name, payto, status in results:
            print(f"{status:12} {name:8} payTo={payto}")
        bad = drifted(results)
        print(f"RESULT {'DRIFT' if bad else 'OK'} canonical={args.expect} drifted={len(bad)}/{len(results)}")
    return 1 if drifted(results) else 0


if __name__ == "__main__":
    sys.exit(main())
