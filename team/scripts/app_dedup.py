#!/usr/bin/env python3
"""Pre-proposal dedupe gate for a job listing (T1205-1252-LANCERS-5636606-DEDUP).

Why this exists: the same listing was proposed 3 times with different prices and
due dates because nothing checked applications.csv before a proposal was sent.
This gate is the code-side half of the fix; it sends nothing and logs in
nowhere. Run it before every proposal and stop if it exits 1.

    python3 team/scripts/app_dedup.py check 5636606
    python3 team/scripts/app_dedup.py check "https://www.lancers.jp/work/project/5636606?ref=x"
    python3 team/scripts/app_dedup.py check 5636606 --platform Lancer

Exit codes: 0 = clear (no earlier row), 1 = duplicate (earlier row(s) printed),
2 = usage/CSV error. Read-only and idempotent; safe to call from any loop.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

DEFAULT_CSV = Path(__file__).resolve().parents[1] / "metrics" / "applications.csv"


def needles(token: str) -> list[tuple[str, str]]:
    """-> [(kind, needle)]. kind is 'id' (whole token match) or 'url' (host+path).

    A listing URL is also checked by its last path segment, because the row that
    recorded the earlier proposal may hold a different path of the same listing
    (…/work/project/5636606 vs …/work/propose_finish/5636606).
    """
    t = token.strip().strip('"\'')
    if re.match(r"^https?://", t, re.I):
        t = re.sub(r"^https?://", "", t, flags=re.I)
    t = t.split("?")[0].split("#")[0].rstrip("/").lower()
    out: list[tuple[str, str]] = []
    if "/" in t:
        out.append(("url", t))
        seg = t.rsplit("/", 1)[-1]
        if re.match(r"^[0-9a-z][0-9a-z._-]{3,}$", seg):
            out.append(("id", seg))
        return out
    return [("id", t)]


def matches(kind: str, needle: str, row: dict) -> bool:
    hay = " ".join(
        (
            row.get("evidence", "") or "",
            row.get("row_id", "") or "",
            row.get("platform", "") or "",
        )
    ).lower()
    if kind == "url":
        bare = re.sub(r"^https?://", "", hay)
        return needle in bare
    # A bare id must appear as a whole digit/letter run, so 8856 does not match 188560.
    return re.search(r"(?<![0-9a-z])" + re.escape(needle) + r"(?![0-9a-z])", hay) is not None


def check(csv_path: Path, token: str) -> list[dict]:
    if not csv_path.exists():
        raise FileNotFoundError(csv_path)
    pairs = needles(token)
    if not any(n for _, n in pairs):
        raise ValueError("empty token")
    hits = []
    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if any(matches(kind, needle, row) for kind, needle in pairs):
                hits.append(row)
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Dedupe gate before sending a proposal")
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("token", help="job id or listing URL")
    ap.add_argument("--csv", default=str(DEFAULT_CSV))
    a = ap.parse_args(argv)
    try:
        hits = check(Path(a.csv), a.token)
    except Exception as e:  # usage / unreadable CSV
        print(f"app_dedup: ERROR {e}", file=sys.stderr)
        return 2
    if not hits:
        print(f"app_dedup: CLEAR {a.token} (no earlier row)")
        return 0
    print(f"app_dedup: DUPLICATE {a.token} -> {len(hits)} earlier row(s); do not propose again")
    for r in hits:
        ev = (r.get("evidence") or "").strip().replace("\n", " ")
        print(f"  {r.get('date','?')} | {r.get('platform','?')} | {r.get('agent','?')} | {r.get('kind','?')} | {r.get('row_id','?')} | {ev[:160]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
