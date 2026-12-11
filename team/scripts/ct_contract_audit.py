#!/usr/bin/env python3
"""Audit published ct links against the canonical /go contract.

Scans content for `.../go/anicca?ct=<value>` links and classifies each ct by what
the live redirect handler (`go-anicca.mjs` -> `ct_contract`) will do with it:

  preserved  the handler forwards the ct unchanged -> the install is attributable
             to that exact surface.
  weak       the handler preserves it but it is a placeholder (`test`, `abc`):
             attributed, but to a non-surface.
  collapsed  the handler rewrites it to `web_direct` (too long, or a character it
             refuses). The link still installs, but the surface is lost with no
             error. This is a silent attribution loss and fails the audit.

Usage:
  python3 team/scripts/ct_contract_audit.py
  python3 team/scripts/ct_contract_audit.py --json
  python3 team/scripts/ct_contract_audit.py --root marketing --record team/metrics/attribution/ct-contract.csv
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.parse import unquote

_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import ct_contract as contract

REPO = os.path.dirname(os.path.dirname(_SCRIPTS))
DEFAULT_ROOTS = ["marketing", "docs/briefs", "team/distribution", "team/proofs", "files"]
EXTS = (".md", ".json", ".py", ".txt", ".csv", ".mjs", ".ts")
# Only a real /go/anicca link with a ct token; stop at the first char a URL token
# cannot contain, so prose/backticks/trailing punctuation never leak into a ct.
CT_IN_LINK = re.compile(r"/go/anicca\?[^\s#]*?\bct=([A-Za-z0-9._%+-]+)")


def iter_ct_links(roots):
    """Yield (path, ct) for every /go/anicca?ct= link under `roots`."""
    for root in roots:
        base = root if os.path.isabs(root) else os.path.join(REPO, root)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirs, files in os.walk(base):
            if "node_modules" in dirpath or "/.git" in dirpath:
                continue
            for name in files:
                if not name.endswith(EXTS):
                    continue
                path = os.path.join(dirpath, name)
                try:
                    text = open(path, encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                for m in CT_IN_LINK.finditer(text):
                    yield path, m.group(1)


def classify(ct):
    """'preserved' | 'weak' | 'collapsed' for one ct token (already unquoted)."""
    if not contract.handler_preserves(ct):
        return "collapsed"
    if ct.lower() in contract.GENERIC_CTS:
        return "weak"
    return "preserved"


def audit(roots=None):
    roots = roots or DEFAULT_ROOTS
    links = 0
    seen = {}
    for path, raw in iter_ct_links(roots):
        ct = unquote(raw)
        links += 1
        # keep the strongest status per ct: collapsed beats weak beats preserved
        rank = {"preserved": 0, "weak": 1, "collapsed": 2}
        status = classify(ct)
        if ct not in seen or rank[status] > rank[seen[ct][0]]:
            seen[ct] = (status, path)
    counts = {"preserved": 0, "weak": 0, "collapsed": 0}
    collapsed_examples = []
    for ct, (status, path) in seen.items():
        counts[status] += 1
        if status == "collapsed":
            collapsed_examples.append({"ct": ct, "path": os.path.relpath(path, REPO)})
    return {
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "roots": roots,
        "links": links,
        "unique_ct": len(seen),
        "preserved": counts["preserved"],
        "weak": counts["weak"],
        "collapsed": counts["collapsed"],
        "collapsed_examples": sorted(collapsed_examples, key=lambda x: x["ct"]),
        "conformant": counts["collapsed"] == 0,
    }


def record(path, result):
    """Append one row per UTC day to a CSV, idempotent per day."""
    date = result["audited_at"][:10]
    row = {k: str(result[k]) for k in ("links", "unique_ct", "preserved", "weak", "collapsed")}
    row["date_utc"] = date
    cols = ["date_utc", "links", "unique_ct", "preserved", "weak", "collapsed"]
    existing = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("date_utc"):
                    existing[r["date_utc"]] = {c: r.get(c, "") for c in cols}
    existing[date] = row
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for d in sorted(existing):
            w.writerow(existing[d])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", action="append", dest="roots", help="content dir to scan (repeatable)")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--record", default="", help="append one row per UTC day to this CSV")
    args = ap.parse_args(argv)

    result = audit(args.roots)
    if args.record:
        record(args.record, result)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"ct links={result['links']} unique_ct={result['unique_ct']} "
              f"preserved={result['preserved']} weak={result['weak']} collapsed={result['collapsed']}")
        for ex in result["collapsed_examples"]:
            print(f"COLLAPSED ct={ex['ct']!r} -> web_direct at {ex['path']}")
        print(f"CONFORMANT={result['conformant']}")
        if args.record:
            print(f"RECORDED {args.record}")
    return 0 if result["conformant"] else 1


if __name__ == "__main__":
    sys.exit(main())
