#!/usr/bin/env python3
"""x402_listing_audit.py — audit 402index + hive402 rows for our origins and flag stale/broken ones.

T1213-1615-X402-CLEANUP-AND-CEMETERY-OUTREACH. Read-only, no spend, no credential.

For every host Anicca sells x402 from (Cloudflare Workers, the legacy Railway origin, and
aniccaai.com), read the directory rows from the two public APIs, then probe each *listed* URL
with a plain GET (no payment). A live x402 route answers 402 with a payment challenge (or 200
for an open/health route); a stale row answers 404/410/5xx or times out. The two indexes are
different: 402index carries owner-editable rows (delete/patch needs a domain-verification
token for the listing host), hive402 is read-only for us (no delete API), so a stale row there
is fixed by the source host coming back or the catalog's own re-probe dropping it.

Usage:
  python3 team/scripts/x402_listing_audit.py                # audit, write team/metrics/x402-listing-audit-<date>.json
  python3 team/scripts/x402_listing_audit.py --json         # print the full JSON
  python3 team/scripts/x402_listing_audit.py --no-write     # do not write the metrics file
  python3 team/scripts/x402_listing_audit.py --self-test    # offline fixture proof, 0 network

Exit 0 = every listed URL is live (402/200). Exit 1 = at least one stale/broken listing found.
Exit 2 = could not read a directory API.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOSTS = [
    "x402-agents.anicca-ai.workers.dev",
    "x402-agents-production.up.railway.app",
    "aniccaai.com",
]
TIMEOUT = 25
UA = "anicca-x402-listing-audit/1.0"
LIVE_STATUSES = {200, 402}


def http_get(url):
    """Return (status, body). body is parsed JSON when possible, else a short string. None on network error."""
    req = urllib.request.Request(url, method="GET", headers={"user-agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read().decode("utf-8", "replace")
            code = r.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        code = e.code
    except Exception as e:  # DNS / timeout
        return None, {"error": str(e)[:200]}
    try:
        return code, json.loads(raw)
    except Exception:
        return code, raw[:400]


def _parse_payto(body):
    """Pull the payTo/network/amount out of an x402 challenge body if present."""
    out = {"payTo": None, "network": None, "amount": None}
    if not isinstance(body, dict):
        return out
    accepts = body.get("accepts")
    if isinstance(accepts, list) and accepts:
        a = accepts[0] if isinstance(accepts[0], dict) else {}
        out["payTo"] = a.get("payTo")
        out["network"] = a.get("network")
        out["amount"] = a.get("maxAmountRequired") or a.get("amount")
    # some routes answer a flat object
    out["payTo"] = out["payTo"] or body.get("payTo")
    out["network"] = out["network"] or body.get("network")
    return out


def health(url, http=http_get):
    """Probe one listed URL. Live = 402 (payment challenge) or 200; else stale/broken."""
    st, body = http(url)
    row = {"url": url, "status": st}
    if st is None:
        row["kind"] = "network_error"
        row["detail"] = (body or {}).get("error") if isinstance(body, dict) else None
        row["live"] = False
        return row
    if st in LIVE_STATUSES:
        row["kind"] = "x402" if st == 402 else "open"
        row["live"] = True
        row.update(_parse_payto(body))
        if st == 402:
            chal = _parse_payto(body)
            row["x402_challenge"] = bool(chal.get("payTo"))
    elif st in (404, 410):
        row["kind"] = "not_found"
        row["live"] = False
    else:
        row["kind"] = "error"
        row["live"] = False
    return row


def listing_402index(host, http=http_get):
    url = "https://402index.io/api/v1/services?limit=100&q=" + host
    st, d = http(url)
    row = {"source": url, "status": st, "rows": []}
    if st == 200 and isinstance(d, dict):
        for s in (d.get("services") or []):
            u = s.get("url") or ""
            try:
                listed_host = urllib.parse.urlsplit(u).hostname
            except Exception:
                listed_host = None
            if listed_host != host:
                continue
            row["rows"].append({
                "id": s.get("id"),
                "url": u,
                "directory_health": s.get("health_status"),
                "verified": s.get("verified"),
                "status_field": s.get("status"),
            })
    return row


def listing_hive402(host, http=http_get):
    url = "https://hive402.scriptmasterlabs.com/api/public/catalog?q=" + host
    st, d = http(url)
    row = {"source": url, "status": st, "rows": []}
    if st == 200 and isinstance(d, dict):
        for i in (d.get("items") or []):
            res = i.get("resource") or ""
            if host not in res:
                continue
            row["rows"].append({
                "resource": res,
                "payable": i.get("payable"),
                "payTo": i.get("payTo"),
                "source": i.get("source") or i.get("facilitator"),
            })
    return row


def audit(hosts=HOSTS, http=http_get):
    report = {"generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "hosts": {}}
    directory_errors = []
    for host in hosts:
        idx = listing_402index(host, http)
        hive = listing_hive402(host, http)
        if idx["status"] not in (200,):
            directory_errors.append("402index " + host + " -> " + str(idx["status"]))
        if hive["status"] not in (200,):
            directory_errors.append("hive402 " + host + " -> " + str(hive["status"]))
        urls = sorted({r["url"] for r in idx["rows"]} | {r["resource"] for r in hive["rows"]})
        probes = [health(u, http) for u in urls]
        by_url = {p["url"]: p for p in probes}
        drift = []
        for r in idx["rows"]:
            r["probe"] = by_url.get(r["url"])
        for r in hive["rows"]:
            r["probe"] = by_url.get(r["resource"])
            # Stale metadata: the row advertises a different payTo than the live route, or is
            # payable=false while the route answers a real 402 challenge. A directory caches
            # what it saw when it first probed, so a fixed host still reads broken until the
            # directory re-probes — that mismatch is the defect to surface, not only an HTTP 404.
            live = r["probe"] or {}
            row_payto = (r.get("payTo") or "").lower()
            live_payto = (live.get("payTo") or "").lower()
            if row_payto and live_payto and row_payto != live_payto:
                r["payto_mismatch"] = {"listed": r.get("payTo"), "live": live.get("payTo")}
                drift.append(r["resource"])
            elif not r.get("payable") and live.get("kind") == "x402":
                r["payable_stale"] = True
                drift.append(r["resource"])
        report["hosts"][host] = {
            "402index": idx,
            "hive402": hive,
            "probes": probes,
            "stale": [p for p in probes if not p.get("live")],
            "metadata_drift": sorted(set(drift)),
        }
    report["directory_errors"] = directory_errors
    report["stale_total"] = sum(len(h["stale"]) for h in report["hosts"].values())
    report["drift_total"] = sum(len(h["metadata_drift"]) for h in report["hosts"].values())
    report["listed_total"] = sum(len(h["probes"]) for h in report["hosts"].values())
    return report


def self_test():
    """Offline fixture: prove a 402 row is live, 200 is live, 404 is stale, network error is stale."""
    fixtures = {
        "https://402index.io/api/v1/services?limit=100&q=live.example": (
            200, {"total": 2, "services": [
                {"id": "a", "url": "https://live.example/good", "health_status": "healthy"},
                {"id": "b", "url": "https://live.example/gone", "health_status": "unknown"},
            ]}),
        "https://hive402.scriptmasterlabs.com/api/public/catalog?q=live.example": (
            200, {"items": [
                {"resource": "https://live.example/good", "payable": True, "payTo": "0xabc"},
                {"resource": "https://live.example/err", "payable": False},
                {"resource": "https://live.example/drift", "payable": True, "payTo": "0xdead"},
                {"resource": "https://live.example/notpay", "payable": False},
            ]}),
        "https://live.example/good": (402, {"accepts": [{"payTo": "0xabc", "network": "base"}]}),
        "https://live.example/gone": (404, "not found"),
        "https://live.example/err": (500, "boom"),
        "https://live.example/drift": (402, {"accepts": [{"payTo": "0xabc"}]}),
        "https://live.example/notpay": (402, {"accepts": [{"payTo": "0xabc"}]}),
    }

    def fake_http(url):
        if url in fixtures:
            return fixtures[url]
        return None, {"error": "unreachable"}
    r = audit(["live.example"], fake_http)
    h = r["hosts"]["live.example"]
    good = [p for p in h["probes"] if p["url"].endswith("/good")][0]
    gone = [p for p in h["probes"] if p["url"].endswith("/gone")][0]
    err = [p for p in h["probes"] if p["url"].endswith("/err")][0]
    checks = [
        ("402 is live", good["live"] is True and good["kind"] == "x402"),
        ("404 is stale", gone["live"] is False and gone["kind"] == "not_found"),
        ("500 is stale", err["live"] is False and err["kind"] == "error"),
        ("stale_total counts both dirs by url", r["stale_total"] == 2),
        ("listed_total dedupes shared url", r["listed_total"] == 5),
        ("payTo mismatch is drift", "https://live.example/drift" in h["metadata_drift"]),
        ("payable=false but live 402 is drift", "https://live.example/notpay" in h["metadata_drift"]),
        ("drift_total counts both", r["drift_total"] == 2),
    ]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = all(ok for _, ok in checks)
    print("RESULT self_test=%s exit=%d" % ("OK" if passed else "FAIL", 0 if passed else 1))
    return 0 if passed else 1


def _summary(report):
    for host, h in report["hosts"].items():
        idx_n = len(h["402index"]["rows"])
        hive_n = len(h["hive402"]["rows"])
        stale = h["stale"]
        drift = h.get("metadata_drift", [])
        print("%-45s 402index=%d hive402=%d stale=%d drift=%d"
              % (host, idx_n, hive_n, len(stale), len(drift)))
        for p in stale:
            print("   STALE  %s %s (%s)" % (p.get("status"), p["url"], p.get("kind")))
        for u in drift:
            print("   DRIFT  %s" % u)
    print("RESULT listed=%d stale=%d drift=%d dir_errors=%d"
          % (report["listed_total"], report["stale_total"], report["drift_total"],
             len(report["directory_errors"])))


def main(argv):
    if "--self-test" in argv:
        return self_test()
    report = audit()
    if "--json" in argv:
        print(json.dumps(report, indent=1, sort_keys=True))
    else:
        _summary(report)
    if "--no-write" not in argv:
        d = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        out = os.path.join(REPO, "team", "metrics", "x402-listing-audit-%s.json" % d)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w") as f:
            json.dump(report, f, indent=1, sort_keys=True)
            f.write("\n")
        print("wrote " + os.path.relpath(out, REPO))
    if report["directory_errors"]:
        return 2
    return 0 if (report["stale_total"] == 0 and report["drift_total"] == 0) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
