#!/usr/bin/env python3
"""Merge the live Manager suffering-reduction summary into aniccaai.com/open/data.json.

Why this exists (T1213-1615-RAILWAY-BILLING-AND-TWIN-VERIFY): the Manager product
service now exposes `GET /api/manager/decision-records/summary` (anicca #9906), which
returns real, consented suffering-reduction outcomes aggregated by
`models/manager/product/decision_records.summarize()`. That aggregator STRICTLY
excludes synthetic records (`is_synthetic is not False`), legacy non-v2 rows without
explicit consent, and any subject who logged `consent_revoked`. So the numbers this
script publishes are real consented outcomes only — never synthetic, never a guess.

The `/open` page's rich `data.json` is otherwise built/refreshed on the box by
`refresh_open_data.py`; this script runs right after it in `update_open.sh` and adds
one top-level `suffering_reduction` section to the SAME `data.json`, so the real
counts render live on https://aniccaai.com/open/ on the next daily publish.

Fail-soft by design: if the endpoint is unreachable or returns non-200 (e.g. the
manager-product build that predates #9906), the section is written with
`status: "unavailable"` and `counts: null` — it NEVER invents a number and never
blocks the metrics publish. Use `--strict` to turn a non-live fetch into exit 1.

Usage:
  refresh_open_decision_records.py --data IN.json --out OUT.json [--base-url U]
  refresh_open_decision_records.py --data IN.json --out OUT.json --from-json SUM.json   # offline / test
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.request
import uuid

JST = dt.timezone(dt.timedelta(hours=9))
DEFAULT_BASE = "https://anicca-production.up.railway.app"
SOURCE = "GET /api/manager/decision-records/summary (is_synthetic=true excluded at source)"
SECRET_RE = re.compile(r"sk_live|rk_live|refresh_token|client_secret|BEGIN [A-Z ]*PRIVATE KEY")

# Fields the aggregator returns; we copy them verbatim. `real_*` are real consented
# outcomes; `synthetic_excluded_count` / `revoked_excluded_count` prove what was dropped.
COUNT_KEYS = (
    "real_decisions_total",
    "real_outcomes_measured",
    "real_suffering_reduced_count",
    "real_suffering_reduced_rate",
    "real_unique_people_measured",
    "real_unique_people_reduced",
    "synthetic_excluded_count",
    "revoked_excluded_count",
)


def _num_or_none(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _http_json(method, url, headers=None, body=None, timeout=25):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        raw = r.read()
        return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, (json.loads(raw) if raw else {})
        except json.JSONDecodeError:
            return e.code, {"raw": raw.decode(errors="replace")[:200]}
    except Exception as e:  # noqa: BLE001 - network never blocks publish
        return None, {"error": "%s: %s" % (type(e).__name__, e)}


def fetch_summary(base_url, http=_http_json, device_id=None):
    """Guest-auth then GET the summary. Returns (status, summary_dict_or_error)."""
    dev = device_id or ("open-dr-" + uuid.uuid4().hex[:16])
    st, body = http("POST", base_url + "/api/auth/guest", body={"device_id": dev})
    token = body.get("token") if isinstance(body, dict) else None
    if not token:
        return st, {"error": "guest token not issued", "guest_status": st}
    gst, gbody = http("GET", base_url + "/api/manager/decision-records/summary",
                      headers={"Authorization": "Bearer " + token})
    return gst, gbody


def build_section(status, summary, now=None, reason=None):
    """Turn a summary response into the data.json `suffering_reduction` section."""
    now = now or dt.datetime.now(JST)
    stamp = now.strftime("%Y-%m-%d %H:%M JST")
    sec = {"status": "unavailable" if status != "live" else "live",
           "measured_at": stamp, "source": SOURCE,
           "counts": None, "note": None}
    if status == "live" and isinstance(summary, dict):
        counts = {k: summary.get(k) for k in COUNT_KEYS}
        # A live section is only honest if the numbers are present numbers.
        if _num_or_none(counts.get("real_suffering_reduced_count")) is not None and \
           _num_or_none(counts.get("real_outcomes_measured")) is not None:
            sec["counts"] = counts
            sec["note"] = ("Real, consented suffering-reduction outcomes aggregated server-side; "
                           "synthetic (is_synthetic=true), non-v2 and consent-revoked rows are "
                           "excluded before counting.")
            return sec
        sec["note"] = "endpoint responded but counts were not numeric; withheld"
        sec["status"] = "unavailable"
        return sec
    sec["reason"] = reason
    sec["note"] = ("Live counts unavailable (endpoint not deployed yet or unreachable); "
                   "no number is shown rather than an unverified one.")
    return sec


def refresh(data, summary, http_status, now=None):
    data = dict(data)
    live = http_status == 200 and isinstance(summary, dict) and \
        _num_or_none(summary.get("real_suffering_reduced_count")) is not None
    if live:
        sec = build_section("live", summary, now=now)
    else:
        reason = "http=%s" % http_status
        if isinstance(summary, dict) and summary.get("detail"):
            reason += " detail=%s" % summary.get("detail")
        elif isinstance(summary, dict) and summary.get("error"):
            reason += " error=%s" % summary.get("error")
        sec = build_section("unavailable", None, now=now, reason=reason)
    data["suffering_reduction"] = sec
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="current /open data.json (rich base)")
    ap.add_argument("--out", required=True, help="output data.json path")
    ap.add_argument("--base-url", default=DEFAULT_BASE)
    ap.add_argument("--from-json", default=None, help="offline: read a summary response JSON instead of fetching")
    ap.add_argument("--from-status", type=int, default=200, help="HTTP status to assume with --from-json")
    ap.add_argument("--strict", action="store_true", help="exit 1 if the live summary is not available")
    a = ap.parse_args(argv)

    try:
        data = json.load(open(a.data, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print("refresh_open_decision_records: cannot read %s: %s" % (a.data, type(e).__name__), file=sys.stderr)
        return 1

    if a.from_json:
        status, summary = a.from_status, json.load(open(a.from_json, encoding="utf-8"))
    else:
        status, summary = fetch_summary(a.base_url)

    out = refresh(data, summary, status)
    blob = json.dumps(out, ensure_ascii=False)
    m = SECRET_RE.search(blob)
    if m:
        print("refresh_open_decision_records: REFUSED secret-like string %s" % m.group(0), file=sys.stderr)
        return 1
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    sec = out["suffering_reduction"]
    if sec["status"] == "live":
        c = sec["counts"]
        print("refresh_open_decision_records: wrote suffering_reduction status=live "
              "reduced=%s measured=%s rate=%s synthetic_excluded=%s -> %s"
              % (c["real_suffering_reduced_count"], c["real_outcomes_measured"],
                 c["real_suffering_reduced_rate"], c["synthetic_excluded_count"], a.out))
    else:
        print("refresh_open_decision_records: wrote suffering_reduction status=unavailable reason=%s -> %s"
              % (sec.get("reason"), a.out))
    if a.strict and sec["status"] != "live":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
