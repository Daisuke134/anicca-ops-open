#!/usr/bin/env python3
"""List LOOPS-4PILLARS change-log rows that still have an empty keep/revert cell.

The ledger at team/LOOPS-4PILLARS.md ends every change-log row with
`| result | keep/revert |`. A row is open when the keep/revert cell is blank.
Rows are ordered oldest-first by the date in cell 1 so a run can take the
oldest N and never lose its place.

Usage:
  loops_judge.py                     # count + oldest 20 with their metric/source
  loops_judge.py --limit 5 --tsv     # machine-readable slice
  loops_judge.py --path other.md

Exit 0 = listed. Exit 2 = file missing / no table found.
"""
import argparse
import re
import sys

DEFAULT = "team/LOOPS-4PILLARS.md"
DATE_RE = re.compile(r"^\|\s*(2026-\d\d-\d\d)(?:\s+(\d+):(\d*)x?)?\s*\|")


def parse_date(cell):
    m = DATE_RE.match("| " + cell + " |")
    if not m:
        return None
    day, hh, mm = m.group(1), m.group(2), m.group(3)
    return (day, int(hh or 0), int(mm or 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=DEFAULT)
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--tsv", action="store_true")
    a = ap.parse_args()

    try:
        lines = open(a.path, encoding="utf-8").read().split("\n")
    except OSError as e:
        print(f"BLOCKED: cannot read {a.path}: {e}", file=sys.stderr)
        return 2

    open_rows = []
    for lineno, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 9:
            continue
        key = parse_date(cells[0])
        if key is None:
            continue
        if cells[-1]:
            continue
        open_rows.append((key, lineno, cells))

    if not open_rows:
        print("0 open rows — every change-log row has a result and a verdict.")
        return 0

    open_rows.sort(key=lambda r: (r[0], r[1]))
    print(f"open rows: {len(open_rows)}  (oldest {open_rows[0][0][0]})")

    for key, lineno, cells in open_rows[: a.limit]:
        pillar, app, change, metric = cells[1], cells[2], cells[3], cells[4]
        if a.tsv:
            print("\t".join([cells[0], f"L{lineno}", pillar, app, metric, change[:80]]))
        else:
            print(f"L{lineno}  {cells[0]}  [{pillar}/{app}]")
            print(f"    change : {change[:150]}")
            print(f"    metric : {metric}")
            print(f"    source : {cells[5][:100]}  due {cells[6][:40]}")
    if len(open_rows) > a.limit:
        print(f"... {len(open_rows) - a.limit} more after these")
    return 0


if __name__ == "__main__":
    sys.exit(main())
