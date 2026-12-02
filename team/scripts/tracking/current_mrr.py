#!/usr/bin/env python3
"""Current MRR = Capafy subscription MRR + RevenueCat MRR.

Capafy: the publisher API (api.capafy.ai, same auth as capafy_daily.py) has NO
subscription/MRR endpoint. /agent/sales/trend returns orders/revenue with no
recurring split; /agent/developer/payout-info returns balances only. So
capafy_active_subs_mrr is "unknown (no endpoint)" -- never 0. The token path
/dev/shm/anicca-secrets/macmini-capafy-publisher is used only if an endpoint is ever
added, and is never echoed.

RevenueCat: latest team/metrics/**/*revenuecat*.json by read_at; sum projects[].mrr.

Writes ONE line to team/metrics/current-mrr-YYYY-MM-DD.md and prints it.
"""
import glob
import json
import os
import sys
import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
METRICS = os.path.join(ROOT, "team", "metrics")
TOKEN_PATH = "/dev/shm/anicca-secrets/macmini-capafy-publisher"

# No subscription/MRR endpoint exists in the Capafy publisher API contract.
CAPAFY_SUBS_ENDPOINTS = []


def now_jst():
    jst = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(jst)


def _capafy_token():
    """Read the token without ever echoing it. Only called if an endpoint exists."""
    try:
        with open(TOKEN_PATH) as f:
            return json.load(f)["token"]
    except Exception:
        return None


def capafy_active_subs_mrr():
    if not CAPAFY_SUBS_ENDPOINTS:
        return (
            "unknown (no endpoint)",
            "api.capafy.ai publisher API has no subscription/MRR endpoint "
            "(/agent/sales/trend has no recurring split; "
            "/agent/developer/payout-info is balance only)",
        )
    token = _capafy_token()
    if not token:
        return "unknown (token unavailable)", "Capafy publisher token not readable"
    # Future endpoint path: query here, never print token.
    return "unknown (endpoint not implemented)", "Capafy subs endpoint not implemented"


def latest_revenuecat():
    files = glob.glob(os.path.join(METRICS, "**", "*revenuecat*.json"), recursive=True)
    best = None
    for path in files:
        try:
            with open(path) as f:
                data = json.load(f)
        except Exception:
            continue
        if not isinstance(data, dict) or "projects" not in data:
            continue
        key = data.get("read_at") or datetime.datetime.fromtimestamp(
            os.path.getmtime(path)
        ).strftime("%Y-%m-%d %H:%M")
        if best is None or key > best[0]:
            best = (key, path, data)
    return best


def revenuecat_mrr():
    found = latest_revenuecat()
    if not found:
        return None, "RevenueCat: no team/metrics/*revenuecat*.json file found"
    _, path, data = found
    total = sum(float(p.get("mrr") or 0) for p in data.get("projects", []))
    rel = os.path.relpath(path, ROOT)
    return total, f"RevenueCat: {rel} read_at {data.get('read_at', 'unknown')}"


def main():
    now = now_jst()
    capafy_val, capafy_src = capafy_active_subs_mrr()
    rc_val, rc_src = revenuecat_mrr()

    if rc_val is None:
        rc_str = "unknown"
        total_str = "unknown"
    else:
        rc_str = f"${rc_val:g}"
        if capafy_val.startswith("unknown"):
            total_str = f"unknown (>={rc_str} RevenueCat-only floor)"
        else:
            total_str = f"${rc_val + float(capafy_val):g}"

    line = (
        f"current MRR = Capafy subs {capafy_val} + RevenueCat {rc_str} = "
        f"{total_str} USD ({capafy_src}; {rc_src}; read_at "
        f"{now.strftime('%Y-%m-%d %H:%M JST')})"
    )

    out = os.path.join(METRICS, f"current-mrr-{now.strftime('%Y-%m-%d')}.md")
    with open(out, "w") as f:
        f.write(line + "\n")

    print(line)
    print(f"wrote {os.path.relpath(out, ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
