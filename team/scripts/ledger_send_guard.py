#!/usr/bin/env python3
"""EXTERNAL-SEND-LEDGER guard (issue #1511, stage 2). Read-only check.
usage: ledger_send_guard.py check --to <org> [--hours 24]
Reads ledger rows (comments and issue body table) of anicca-ops #1510 and exits 1 if the
organization appears in a row dated within the window. Token: env GITHUB_TOKEN (optional)."""
import argparse, json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com/repos/Daisuke134/anicca-ops/issues/1510"

def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["check"])
    p.add_argument("--to", required=True)
    p.add_argument("--hours", type=int, default=24)
    a = p.parse_args()
    org = a.to.lower()
    since = datetime.now(timezone.utc) - timedelta(hours=a.hours)
    hits = []
    issue = get(API)
    for line in (issue.get("body") or "").splitlines():
        if line.startswith("|") and org in line.lower() and re.search(r"\d+/\d+", line):
            hits.append(("body", line.strip()))
    for c in get(API + "/comments?per_page=100"):
        ts = datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))
        if ts >= since and org in (c.get("body") or "").lower():
            hits.append((c["created_at"], (c["body"] or "")[:200].replace("\n", " ")))
    if hits:
        print("STOP: ledger already mentions %s in the window; use the original sender:" % a.to)
        for h in hits:
            print(" -", h[0], h[1])
        sys.exit(1)
    print("OK: no ledger row for %s in the last %dh. Append a row after sending." % (a.to, a.hours))

if __name__ == "__main__":
    main()
