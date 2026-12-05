#!/usr/bin/env python3
"""Mirror the canonical Capafy hourly ledger (team/capafy-collector/ledger.csv, written by the
browser-lease collector) into the human-readable team/ledgers/capafy-hourly.md.

Why this exists: collection migrated from the old Publisher-Console web-token loop (which wrote
the .md directly) to the browser-lease collector at team/capafy-collector/ on 2026-12-04. The
.mm was abandoned from 2026-12-04T10:44Z while the collector kept running, so the .md looked
stale although live collection was fine. This writer keeps the .md as a continuous mirror of the
canonical CSV. It is append-only and idempotent per observed minute (re-running adds nothing).

Column map (CSV -> .md):
  7d_exposure -> exp7 | 7d_detail -> dv7 | 7d_cvr_pct -> cvr7 | 7d_orders -> ord7
  7d_gross_usd -> gross7 | 30d_gross_usd -> gross30

since_launch ($ creator revenue, cumulative) is NOT in the CSV and its only source (the
capafy-publisher web_token) expired 2026-11-15, so the last read value is carried forward with a
trailing '*' and a footnote. Never invented.

Usage: python3 team/scripts/capafy_hourly_mirror.py [--dry-run] [--repo-root DIR]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

FOOTNOTE = ("\\* = since-launch $ carried from the last live read (2026-12-04T10:44Z); the "
            "capafy-publisher web_token expired 2026-11-15 so this column was not re-read. "
            "See team/BLOCKERS.md Capafy HANDOFF for 参謀.")
ROW_RE = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})")


def _money(v: str) -> str:
    try:
        return f"{float(v):.2f}"
    except (TypeError, ValueError):
        return "?"


def _cvr(v: str) -> str:
    try:
        return f"{float(v):.2f}"
    except (TypeError, ValueError):
        return "?"


def _last_md_minute(lines: list[str]) -> str | None:
    last = None
    for line in lines:
        m = ROW_RE.match(line)
        if m:
            last = m.group(1)
    return last


def _last_since(lines: list[str]) -> str | None:
    # newest numeric since-launch in the .md, strip the carried marker
    for line in reversed(lines):
        if ROW_RE.match(line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells:
                val = cells[-1].rstrip("*").strip()
                if val and val != "?":
                    return val
    return None


def mirror(repo_root: Path, dry_run: bool = False) -> int:
    csv_path = repo_root / "team/capafy-collector/ledger.csv"
    md_path = repo_root / "team/ledgers/capafy-hourly.md"
    if not csv_path.exists():
        print(f"WAITING: {csv_path} missing", file=sys.stderr)
        return 2

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    if not rows:
        print("WAITING: canonical CSV empty", file=sys.stderr)
        return 2

    md = md_path.read_text(encoding="utf-8").splitlines()
    last_minute = _last_md_minute(md)
    since = _last_since(md) or "?"

    to_add = []
    for r in rows:
        ts = (r.get("observed_at_utc") or "").strip()
        if not ts:
            continue
        minute = ts[:16]  # YYYY-MM-DDTHH:MM
        if last_minute and minute <= last_minute:
            continue
        to_add.append(f"| {minute} | {r['7d_exposure']} | {r['7d_detail']} | "
                      f"{_cvr(r['7d_cvr_pct'])} | {r['7d_orders']} | "
                      f"{_money(r['7d_gross_usd'])} | {_money(r['30d_gross_usd'])} | {since}* |")

    if not to_add:
        print(f"OK: .md already current (last row {last_minute}); nothing to append")
        return 0

    # insert after the last data row, before the trailing blank line
    out = list(md)
    insert_at = None
    for i, line in enumerate(out):
        if ROW_RE.match(line):
            insert_at = i + 1
    if insert_at is None:
        print("ERR: no data rows found in .md table", file=sys.stderr)
        return 1
    out[insert_at:insert_at] = to_add
    text = "\n".join(out)
    if FOOTNOTE not in text:
        text = text.rstrip("\n") + "\n\n" + FOOTNOTE + "\n"

    if dry_run:
        print(f"DRY-RUN would append {len(to_add)} rows: {to_add[0]} ... {to_add[-1]}")
        return 0
    md_path.write_text(text, encoding="utf-8")
    print(f"OK: appended {len(to_add)} rows; newest {to_add[-1]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    a = p.parse_args(argv)
    return mirror(a.repo_root, dry_run=a.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
