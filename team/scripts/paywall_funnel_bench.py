#!/usr/bin/env python3
"""Reusable paywall funnel benchmark from the Mixpanel export API.

Funnel: paywall_shown -> purchase_started -> purchase_completed, plus
cancel/error rate by product_id and $app_version from purchase_result.
Writes team/metrics/PAYWALL-FUNNEL.md. Baseline 12/06-12/12: 407/15/0, 15/15 cancelled.
Auth: same vault path as collect_measurements.py (mixpanel service account).
Usage: python3 paywall_funnel_bench.py [--from 2026-12-06] [--to 2026-12-12]
       [--out team/metrics/PAYWALL-FUNNEL.md] [--project-id 3970220]
"""
import argparse, base64, collections, datetime, json, os, subprocess, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FUNNEL_EVENTS = ["paywall_shown", "purchase_started", "purchase_completed", "purchase_result"]

def creds():
    """User/secret/project_id from the vault probe, with env fallback (tests)."""
    env = {k: os.environ.get(k) for k in ("MIXPANEL_USERNAME", "MIXPANEL_API_SECRET", "MIXPANEL_PROJECT_ID")}
    if all(env.values()):
        return env["MIXPANEL_USERNAME"], env["MIXPANEL_API_SECRET"], env["MIXPANEL_PROJECT_ID"]
    sys.path.insert(0, HERE)
    import collect_measurements as cm
    cred = json.loads(cm.secret("mixpanel"))
    return (str(cred.get("username") or ""), str(cred.get("secret") or cred.get("env_MIXPANEL_API_SECRET") or ""),
            str(cred.get("project_id") or ""))

def fetch(username, secret, project_id, win_from, win_to, events=FUNNEL_EVENTS):
    auth = "Basic " + base64.b64encode(f"{username}:{secret}".encode()).decode()
    url = "https://data.mixpanel.com/api/2.0/export?" + urllib.parse.urlencode({
        "project_id": project_id, "from_date": win_from, "to_date": win_to,
        "event": json.dumps(events)})
    req = urllib.request.Request(url, headers={"Authorization": auth})
    body = urllib.request.urlopen(req, timeout=300).read().decode()
    return [json.loads(l) for l in body.strip().splitlines() if l.strip()]

def summarize(events):
    """Pure funnel aggregation (unit-tested)."""
    counts = {e: 0 for e in FUNNEL_EVENTS}
    by_product = collections.defaultdict(collections.Counter)   # product_id -> result counts
    by_version = collections.defaultdict(collections.Counter)   # app_version -> result counts
    for e in events:
        name = e.get("event"); pr = e.get("properties", {})
        if name in counts: counts[name] += 1
        if name == "purchase_result":
            res = str(pr.get("result") or "unknown")
            prod = str(pr.get("product_id") or "unknown")
            ver = str(pr.get("$app_version_string") or "unknown")
            by_product[prod][res] += 1
            by_version[ver][res] += 1
    shown, started, completed = counts["paywall_shown"], counts["purchase_started"], counts["purchase_completed"]
    results = collections.Counter()
    for c in by_product.values(): results.update(c)
    n = sum(results.values())
    cancelled = results.get("cancelled", 0)
    return {
        "counts": counts,
        "conv_start_pct": round(100 * started / shown, 2) if shown else None,
        "conv_complete_pct": round(100 * completed / shown, 2) if shown else None,
        "cancel_rate_pct": round(100 * cancelled / n, 2) if n else None,
        "by_product": {k: dict(v) for k, v in by_product.items()},
        "by_version": {k: dict(v) for k, v in by_version.items()},
    }

def render(window, s):
    c = s["counts"]
    lines = [f"# Paywall funnel benchmark (7d: {window})", "",
             f"- shown {c['paywall_shown']} / started {c['purchase_started']} / completed {c['purchase_completed']}",
             f"- shown->started {s['conv_start_pct']}%  shown->completed {s['conv_complete_pct']}%",
             f"- cancel rate (purchase_result): {s['cancel_rate_pct']}%"]
    if s["by_product"]:
        lines += ["", "## By product_id", ""]
        for p, res in sorted(s["by_product"].items()):
            lines.append(f"- {p}: " + ", ".join(f"{k}={v}" for k, v in sorted(res.items())))
    if s["by_version"]:
        lines += ["", "## By $app_version", ""]
        for v, res in sorted(s["by_version"].items()):
            lines.append(f"- {v}: " + ", ".join(f"{k}={x}" for k, x in sorted(res.items())))
    return "\n".join(lines) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="w_from", default=None)
    ap.add_argument("--to", dest="w_to", default=None)
    ap.add_argument("--out", default=os.path.join(HERE, "..", "metrics", "PAYWALL-FUNNEL.md"))
    ap.add_argument("--project-id", default=None)
    a = ap.parse_args()
    today = datetime.date.today()
    win_to = a.w_to or str(today - datetime.timedelta(days=1))
    win_from = a.w_from or str(today - datetime.timedelta(days=7))
    u, sec, pid = creds()
    pid = a.project_id or pid
    evs = fetch(u, sec, pid, win_from, win_to)
    s = summarize(evs)
    out = os.path.normpath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(render(f"{win_from}..{win_to}", s))
    print(json.dumps({"window": f"{win_from}..{win_to}", "events": len(evs), "summary": s["counts"],
                      "conv": [s["conv_start_pct"], s["conv_complete_pct"]], "cancel": s["cancel_rate_pct"],
                      "out": out}, ensure_ascii=False))

if __name__ == "__main__":
    main()
