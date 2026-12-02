#!/usr/bin/env python3
"""Contract test for the data-lab cards index (T1201-0935-BP-DATA-MISS-MISS).

Enforces the checkpoint claim "one card per SKU + scan exit code":
  - exactly the 9 SKU cards exist under team/data-lab/cards/ (no missing, no stray .md),
  - each card carries the seven Datasheets-for-Datasets sections,
  - CARDS-INDEX.json matches the files on disk (regenerated and compared), and
  - the recorded secret-scan exit code is 0 for both the cards dir and the data-lab dir.

Offline (gitleaks when installed, else the builtin fallback). Exit 0 = PASS.
Run: python3 team/scripts/test_data_lab_cards.py
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CARDS = REPO / "team" / "data-lab" / "cards"
INDEX = CARDS / "CARDS-INDEX.json"
BUILDER = REPO / "team" / "scripts" / "build_cards_index.py"
SKUS = ["D1", "D2", "D3", "D4", "D5", "S1", "R1", "R2", "R3"]
REQUIRED = ["Motivation", "Composition", "Collection", "Preprocessing",
            "Uses", "Distribution", "Maintenance"]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    raise SystemExit(1)


def main() -> int:
    on_disk = {p.stem for p in CARDS.glob("*.md")}
    if on_disk != set(SKUS):
        fail(f"SKU card set drift from disk: missing={set(SKUS) - on_disk} stray={on_disk - set(SKUS)}")

    for sku in SKUS:
        text = (CARDS / f"{sku}.md").read_text(encoding="utf-8")
        got = [l[3:].strip() for l in text.splitlines() if l.startswith("## ")]
        missing = [s for s in REQUIRED if s not in got]
        if missing:
            fail(f"{sku}: missing Datasheets sections {missing}")

    proc = subprocess.run([sys.executable, str(BUILDER)], capture_output=True, text=True)
    if proc.returncode != 0:
        fail(f"build_cards_index.py exited {proc.returncode}: {proc.stderr.strip()}")

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    if set(index["skus"]) != set(SKUS):
        fail(f"index SKU set drift: {set(index['skus']) ^ set(SKUS)}")
    for sku in SKUS:
        if index["skus"][sku]["missing_sections"]:
            fail(f"{sku}: index reports missing sections {index['skus'][sku]['missing_sections']}")

    for name, block in index["scan"].items():
        if block["exit_code"] != 0:
            fail(f"secret-scan [{name}] exit {block['exit_code']} — do not ship")

    inv = subprocess.run(
        [sys.executable, str(REPO / "team" / "scripts" / "data_lab_inventory.py"), "--check"],
        capture_output=True, text=True,
    )
    if inv.returncode != 0:
        fail(f"data-lab inventory drifted from INVENTORY.json: {inv.stdout.strip()}{inv.stderr.strip()}")

    print(f"PASS: {len(SKUS)} SKU cards, 7 Datasheets sections each, "
          f"index matches disk, scan exit codes = "
          f"{ {k: v['exit_code'] for k, v in index['scan'].items()} }, "
          f"inventory fresh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
