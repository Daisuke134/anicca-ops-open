#!/usr/bin/env python3
"""self_improve_pass_due.py — is the 2-hour BEST-PRACTICE-SELF-IMPROVE pass overdue?

Measured defect (T1201-1430-BP-SELF-IMPROVE-P1 reassign, 2026-12-05): the loop ran
pass 1 at 2026-12-01 20:32 JST and then stopped for 4 days. No cron existed and no
detector read the ledger, so "a loop that died" looked identical to "a loop with
nothing to report". This makes silence observable: it reads the newest timestamp in
team/best-practice/LEDGER.md and exits non-zero when it is older than the 2-hour
cadence (plus grace).

Sources for the pattern (healthchecks-style, silence = alert):
  https://healthchecks.io/docs/          (self-hostable, BSD-3-Clause)
  https://sre.google/sre-book/monitoring-distributed-systems/  (alert on symptoms)

Read-only, stdlib only, no network.

Usage:
  python3 team/scripts/self_improve_pass_due.py            # human line
  python3 team/scripts/self_improve_pass_due.py --json     # machine
  python3 team/scripts/self_improve_pass_due.py --out F    # also write JSON to F

Exit: 0 = OK (a pass is recent) · 1 = DUE (overdue) · 2 = ledger missing/unreadable.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(os.environ.get("ANICCA_OPS_REPO") or Path(__file__).resolve().parents[2])
LEDGER = ROOT / "team" / "best-practice" / "LEDGER.md"

CADENCE_H = 2.0          # loop contract: one pass every 2 hours
GRACE_H = 0.5            # allow a late pass without a false alarm

TS_RE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})\s+(\d{1,2}):(\d{2})")


def parse_rows(text: str):
    """Return (ts, area) for every table row whose 2nd cell is a JST timestamp.

    Ledger rows look like: | pass | 2026-12-01 20:32 | area | source | gap | fix | status |
    KING-H rows use the same shape. Header and separator rows do not parse and are
    skipped: we never fabricate a timestamp.
    """
    out = []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        m = TS_RE.match(cells[1])
        if not m:
            continue
        day, hh, mm = m.group(1), int(m.group(2)), int(m.group(3))
        try:
            ts = datetime.strptime(day, "%Y-%m-%d").replace(
                hour=hh, minute=mm, tzinfo=JST
            )
        except ValueError:
            continue
        out.append((ts, cells[2]))
    return out


def evaluate(rows, now=None):
    now = now or datetime.now(JST)
    if not rows:
        return {
            "status": "UNKNOWN",
            "newest_ts": None,
            "age_hours": None,
            "due": True,
            "threshold_hours": CADENCE_H + GRACE_H,
            "reason": "no timestamped pass row in LEDGER.md",
        }
    newest_ts, newest_area = max(rows, key=lambda r: r[0])
    age_h = (now - newest_ts).total_seconds() / 3600.0
    threshold = CADENCE_H + GRACE_H
    due = age_h > threshold
    return {
        "status": "DUE" if due else "OK",
        "newest_ts": newest_ts.isoformat(),
        "newest_area": newest_area,
        "age_hours": round(age_h, 2),
        "due": due,
        "threshold_hours": threshold,
        "passes_rows": len(rows),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--now", help="override now, ISO JST (tests)")
    args = ap.parse_args(argv)

    if not LEDGER.exists():
        print(f"BLOCKED: ledger missing at {LEDGER}", file=sys.stderr)
        return 2
    text = LEDGER.read_text(encoding="utf-8")
    rows = parse_rows(text)

    now = None
    if args.now:
        now = datetime.fromisoformat(args.now)
        if now.tzinfo is None:
            now = now.replace(tzinfo=JST)

    res = evaluate(rows, now)
    payload = json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True)

    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")

    if args.json:
        print(payload)
    else:
        if res["status"] == "OK":
            print(
                f"OK: newest pass {res['newest_ts']} ({res['age_hours']}h ago, "
                f"area={res.get('newest_area')}) — within {res['threshold_hours']}h"
            )
        elif res["status"] == "DUE":
            print(
                f"DUE: newest pass {res['newest_ts']} is {res['age_hours']}h old "
                f"(>{res['threshold_hours']}h) — queue the next pass NOW"
            )
        else:
            print(f"UNKNOWN: {res['reason']}")

    return 0 if res["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
