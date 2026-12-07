#!/usr/bin/env python3
"""Keep team/life/SCHEDULE-YYYY-MM.md internally consistent about MUIT leave.

The weed this stops: the day table said 12/8 午前半休 while the night loop had
moved the day to MUIT 全休, and the same file's 休暇が必要な日 section kept the
old 午前半休. Half of a leave change landed, so one date carried two answers and
the next reader could pick either. The fix is one date -> leave-kind map per
file, cross-checked against every table row for that date.

Rules:
  R1 leave-row   every date in the leave section has a row in the day table
  R2 leave-kind  a table row that states a leave kind agrees with the leave section
  R3 table-kind  two rows for one date do not state different leave kinds

Usage:
  python3 team/scripts/schedule_leave_check.py [FILE ...] [--json]
  python3 team/scripts/schedule_leave_check.py            # every team/life/SCHEDULE-*.md

Exit 0 = consistent, 1 = findings, 2 = no file / unreadable file.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GLOB = "team/life/SCHEDULE-*.md"
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)")
LEAVE_HALF = ("午前半休", "午後半休", "半休")
LEAVE_FULL = ("全休", "全日")
LEAVE_SECTION = "## 休暇が必要な日"


def leave_kind(text: str) -> str | None:
    """The leave kind the text states FIRST ('半休' / '全休'), else None.

    Earliest occurrence, not a fixed precedence: a line that reads
    「全休（午前半休から全休へ確定）」 must read as 全休, while
    「午前半休（…）」 must read as 半休.
    """
    hits = []
    for kind, terms in (("半休", LEAVE_HALF), ("全休", LEAVE_FULL)):
        for t in terms:
            i = text.find(t)
            if i >= 0:
                hits.append((i, kind))
    return min(hits)[1] if hits else None


def dates(text: str) -> list[str]:
    return [f"{int(m)}/{int(d)}" for m, d in DATE_RE.findall(text)]


def parse(text: str) -> tuple[dict[str, str], dict[str, list[tuple[int, str | None]]]]:
    leave: dict[str, str] = {}
    table: dict[str, list[tuple[int, str | None]]] = {}
    in_leave = False
    for lineno, ln in enumerate(text.splitlines(), 1):
        s = ln.strip()
        if s.startswith("## "):
            in_leave = s.startswith(LEAVE_SECTION)
            continue
        if in_leave and s.startswith("- "):
            kind = leave_kind(s)
            if kind:
                for d in dates(s):
                    leave.setdefault(d, kind)
        elif s.startswith("|"):
            for d in dates(s):
                table.setdefault(d, []).append((lineno, leave_kind(s)))
    return leave, table


def check_text(text: str) -> list[dict]:
    leave, table = parse(text)
    findings: list[dict] = []
    for d, kind in leave.items():
        if d not in table:
            findings.append(
                {"rule": "R1", "date": d,
                 "detail": f"leave section says {kind} but the day table has no row for {d}"}
            )
            continue
        for lineno, row_kind in table[d]:
            if row_kind and row_kind != kind:
                findings.append(
                    {"rule": "R2", "date": d, "line": lineno,
                     "detail": f"row says {row_kind}, leave section says {kind}"}
                )
    for d, cells in table.items():
        kinds = sorted({k for _, k in cells if k})
        if len(kinds) > 1:
            findings.append(
                {"rule": "R3", "date": d,
                 "detail": f"table rows for one date disagree: {', '.join(kinds)}"}
            )
    return findings


def check_file(path: Path) -> list[dict]:
    return check_text(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*", help="schedule files (default: team/life/SCHEDULE-*.md)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    paths = [Path(p) for p in args.files] or sorted(ROOT.glob(DEFAULT_GLOB))
    if not paths:
        print("no schedule files found", file=sys.stderr)
        return 2

    out = []
    total = 0
    for p in paths:
        if not p.is_file():
            print(f"missing: {p}", file=sys.stderr)
            return 2
        findings = check_file(p)
        total += len(findings)
        out.append({"file": str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p),
                    "findings": findings})

    if args.json:
        print(json.dumps({"files": out, "count": total}, ensure_ascii=False, indent=2))
    else:
        for entry in out:
            print(f"RESULT file={entry['file']} findings={len(entry['findings'])}")
            for f in entry["findings"]:
                loc = f" line={f['line']}" if "line" in f else ""
                print(f"  {f['rule']} {f['date']}{loc}: {f['detail']}")
        print(f"total findings={total}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
