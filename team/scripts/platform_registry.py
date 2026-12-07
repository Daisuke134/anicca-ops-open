#!/usr/bin/env python3
"""Read the PLATFORMS registry table (zero-LLM, stdlib only).

The canonical platform ledger is the `## 台帳（REGISTRY）` table at the top of
team/client-work/PLATFORMS.md (T1207-1300-PLATFORM-REGISTRY-ONE). /open and any
script must read that table only — never the log below it.

Usage:
    python3 team/scripts/platform_registry.py                 # JSON to stdout
    python3 team/scripts/platform_registry.py --json out.json  # write a file
    python3 team/scripts/platform_registry.py --tsv            # TSV to stdout
    python3 team/scripts/platform_registry.py --count          # "N rows" (for receipts)

Exit codes: 0 ok, 2 table not found / malformed row.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "client-work" / "PLATFORMS.md"
HEADER = "## 台帳（REGISTRY）"
STOP_MARKERS = ("### 状態が「閉じている」", "\n---\n")
COLUMNS = [
    "platform",
    "url",
    "account",
    "credential_location",
    "owner",
    "backup",
    "login_steps",
    "state",
    "metrics_7d",
    "last_verified",
]


def _cells(line: str) -> list[str]:
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return []
    return [c.strip() for c in line.strip("|").split("|")]


def parse_registry(text: str) -> dict:
    start = text.find(HEADER)
    if start < 0:
        raise ValueError("registry header not found")
    body = text[start:]
    for marker in STOP_MARKERS:
        idx = body.find(marker)
        if idx > 0:
            body = body[:idx]
    updated = None
    m = re.search(r"更新[:：]\s*([0-9]{4}-[0-9]{2}-[0-9]{2}[^\n（(]*)", body)
    if m:
        updated = m.group(1).strip()

    rows: list[dict] = []
    header_seen = False
    for line in body.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = _cells(line)
        if not cells:
            continue
        if all(set(c) <= set("-: ") for c in cells):
            header_seen = True
            continue
        if not header_seen:
            continue
        if len(cells) != len(COLUMNS):
            raise ValueError(f"row has {len(cells)} cells, expected {len(COLUMNS)}: {cells[0][:40]}")
        rows.append(dict(zip(COLUMNS, cells)))
    return {"source": "team/client-work/PLATFORMS.md", "updated": updated, "count": len(rows), "platforms": rows}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=str(DEFAULT_PATH))
    ap.add_argument("--json", dest="json_path")
    ap.add_argument("--tsv", action="store_true")
    ap.add_argument("--count", action="store_true")
    args = ap.parse_args(argv)

    text = Path(args.path).read_text(encoding="utf-8")
    try:
        data = parse_registry(text)
    except ValueError as e:
        print(f"REGISTRY_FAIL {e}", file=sys.stderr)
        return 2

    if args.count:
        print(data["count"])
    elif args.tsv:
        print("\t".join(COLUMNS))
        for r in data["platforms"]:
            print("\t".join(r[c].replace("\t", " ") for c in COLUMNS))
    else:
        out = json.dumps(data, ensure_ascii=False, indent=2)
        if args.json_path:
            Path(args.json_path).write_text(out + "\n", encoding="utf-8")
            print(f"wrote {args.json_path} ({data['count']} platforms, updated={data['updated']})")
        else:
            print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
