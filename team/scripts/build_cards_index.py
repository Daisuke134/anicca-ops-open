#!/usr/bin/env python3
"""Build the machine-checkable data-lab cards index (T1201-0935-BP-DATA-MISS-MISS).

Writes team/data-lab/cards/CARDS-INDEX.json: one row per SKU card with its measured
sections and free-tier sample, plus the real secret-scan result (engine, dir, findings,
exit code) produced by team/scripts/data_lab_secret_scan.sh.

"One card per SKU + scan exit code" becomes a file on disk rather than a self-report.
Idempotent. Exit 0 when every SKU card exists and the scan passes; non-zero otherwise.

Run: python3 team/scripts/build_cards_index.py
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CARDS = REPO / "team" / "data-lab" / "cards"
MANIFEST = REPO / "team" / "data-lab" / "samples" / "SAMPLE-PACK-MANIFEST.json"
SCAN = REPO / "team" / "scripts" / "data_lab_secret_scan.sh"
INDEX = CARDS / "CARDS-INDEX.json"

SKUS = ["D1", "D2", "D3", "D4", "D5", "S1", "R1", "R2", "R3"]
# The seven Datasheets for Datasets sections (https://arxiv.org/abs/1803.09010).
REQUIRED_SECTIONS = [
    "Motivation", "Composition", "Collection", "Preprocessing",
    "Uses", "Distribution", "Maintenance",
]


def sections(text: str) -> list[str]:
    return [l[3:].strip() for l in text.splitlines() if l.startswith("## ")]


def scan(target: str) -> dict:
    proc = subprocess.run(
        ["bash", str(SCAN), target],
        capture_output=True, text=True,
    )
    return {
        "dir": target,
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "",
    }


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows: dict[str, dict] = {}
    ok = True
    for sku in SKUS:
        card = CARDS / f"{sku}.md"
        if not card.is_file():
            print(f"MISSING card: {sku}", file=sys.stderr)
            ok = False
            continue
        text = card.read_text(encoding="utf-8")
        found = sections(text)
        missing = [s for s in REQUIRED_SECTIONS if s not in found]
        if missing:
            print(f"MISSING sections in {sku}: {missing}", file=sys.stderr)
            ok = False
        entry = manifest.get(sku, {})
        rows[sku] = {
            "card": str(card.relative_to(REPO)),
            "lines": len(text.splitlines()),
            "datasheet_sections": found,
            "missing_sections": missing,
            "sample": entry.get("path"),
            "sample_kind": entry.get("kind"),
        }

    scan_cards = scan("team/data-lab/cards/")
    scan_lab = scan("team/data-lab/")
    if scan_cards["exit_code"] != 0 or scan_lab["exit_code"] != 0:
        ok = False

    index = {
        "generated_by": "team/scripts/build_cards_index.py",
        "sku_count": len(rows),
        "required_sections": REQUIRED_SECTIONS,
        "scan": {"cards": scan_cards, "data_lab": scan_lab},
        "skus": rows,
    }
    INDEX.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {INDEX.relative_to(REPO)} — {len(rows)}/{len(SKUS)} SKUs, "
          f"cards-scan exit {scan_cards['exit_code']}, data-lab-scan exit {scan_lab['exit_code']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
