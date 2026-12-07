#!/usr/bin/env python3
"""EXTERNAL-SEND-LEDGER guard (issue #1510, #1511 stage 2). Read-only check.
usage: ledger_send_guard.py check --to <org> [--hours 24]
Reads ledger rows (comments and issue body table) of anicca-ops #1510 and exits 1 if the
organization appears in a row dated within the window.

Token resolution (T1207-1022-SEND-LEDGER): env GITHUB_TOKEN, then GH_TOKEN, then the
`gh auth token` session. The box authenticates with `gh`, not an env var, so the old
env-only path 404'd on the private issue and the mandatory pre-send check never ran."""
import argparse, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com/repos/Daisuke134/anicca-ops/issues/1510"


def gh_token():
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        v = os.environ.get(key)
        if v:
            return v
    exe = shutil.which("gh")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "auth", "token"], capture_output=True, text=True, timeout=15)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    tok = gh_token()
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
    try:
        issue = get(API)
        comments = get(API + "/comments?per_page=100")
    except urllib.error.HTTPError as e:
        print("ERROR: cannot read ledger #1510 (HTTP %s). No token? Run `gh auth login`." % e.code,
              file=sys.stderr)
        sys.exit(2)
    for line in (issue.get("body") or "").splitlines():
        if line.startswith("|") and org in line.lower() and re.search(r"\d+/\d+", line):
            hits.append(("body", line.strip()))
    for c in comments:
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
