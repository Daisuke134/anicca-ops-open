#!/usr/bin/env python3
"""Wire every SKU card to its public sample (T1127-1650-OC-SAMPLE-PACK).

Idempotent: inserts a `## Sample (free tier)` section before `## Maintenance` in each
card if missing, pointing at the sample file produced by build_sample_pack.py.
Run: python3 team/scripts/wire_sample_pack_cards.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CARDS = REPO / "team" / "data-lab" / "cards"
MANIFEST = REPO / "team" / "data-lab" / "samples" / "SAMPLE-PACK-MANIFEST.json"

KIND_TEXT = {
    "placeholder": "schema-only (10 rows, every value `PLACEHOLDER`; no measured inventory yet)",
    "real-redacted": "10 real first-party rows, structural fields only, no free-text (redacted)",
    "synthetic": "10 `synthetic: true` rows (generated, not human behaviour)",
}


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    changed = 0
    for sku, entry in manifest.items():
        card = CARDS / f"{sku}.md"
        if not card.is_file():
            raise SystemExit(f"card missing for {sku}: {card}")
        text = card.read_text(encoding="utf-8")
        if "## Sample (free tier)" in text:
            continue
        rel = "../samples/" + Path(entry["path"]).name
        section = (
            "## Sample (free tier)\n\n"
            f"Public 10-row sample: [`{rel}`]({rel}) — {KIND_TEXT[entry['kind']]}.\n"
            "Every row is watermarked `sample: true`; it is a format demo, not a usable "
            "dataset (≤ 10 rows, no full thread, no third-party text, no identifiers).\n"
            "Manifest: [SAMPLE-PACK-MANIFEST.json](../samples/SAMPLE-PACK-MANIFEST.json).\n\n"
        )
        if "## Maintenance\n" in text:
            text = text.replace("## Maintenance\n", section + "## Maintenance\n", 1)
        else:
            text = text.rstrip("\n") + "\n\n" + section
        card.write_text(text, encoding="utf-8")
        changed += 1
        print(f"wired {sku} -> {rel}")
    print(f"cards changed: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
