#!/usr/bin/env python3
"""Contract test for the public sample pack (T1127-1650-OC-SAMPLE-PACK).

Checks every SKU card (D1 D2 D3 D4 D5 S1 R1 R2 R3) has a sample file, each is <= 10 rows,
each row carries `sample: true`, placeholder SKUs carry only PLACEHOLDER values, S1 rows
are `synthetic: true`, R3 rows are structural-only (no free text), the manifest resolves,
and the secret-scan gate exits 0.

Run: python3 team/scripts/test_sample_pack.py
"""
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SAMPLES = REPO / "team" / "data-lab" / "samples"
CARDS = REPO / "team" / "data-lab" / "cards"
MANIFEST = SAMPLES / "SAMPLE-PACK-MANIFEST.json"
SKUS = ["D1", "D2", "D3", "D4", "D5", "S1", "R1", "R2", "R3"]
PLACEHOLDER = "PLACEHOLDER"
# R3 carries free text in its source tasks; its public sample must stay structural-only.
R3_FORBIDDEN_KEYS = {"situation", "prompt", "reference_reply", "role", "required",
                     "hardgates", "constraints", "constraints_note", "reference_style_note"}


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    raise SystemExit(1)


def rows(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    if not MANIFEST.is_file():
        fail("manifest missing")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if set(manifest) != set(SKUS):
        fail(f"manifest SKU set drift: {set(manifest) ^ set(SKUS)}")

    for sku in SKUS:
        entry = manifest[sku]
        path = REPO / entry["path"]
        if not path.is_file():
            fail(f"{sku}: sample file missing at {entry['path']}")
        data = rows(path)
        if not data:
            fail(f"{sku}: sample empty")
        if len(data) > 10:
            fail(f"{sku}: {len(data)} rows > 10-row public limit")
        for r in data:
            if r.get("sample") is not True:
                fail(f"{sku}: row not watermarked sample=true: {list(r)[:4]}")

        if entry["kind"] == "placeholder":
            for r in data:
                bad = {k: v for k, v in r.items() if v != PLACEHOLDER and k not in ("sample", "placeholder", "sku")}
                if bad:
                    fail(f"{sku}: placeholder row has a non-PLACEHOLDER value: {list(bad)}")
        elif entry["kind"] == "synthetic":
            for r in data:
                if r.get("synthetic") is not True:
                    fail(f"{sku}: synthetic sample leaked a non-synthetic row")
        elif entry["kind"] == "structural":
            for r in data:
                leaked = set(r) & R3_FORBIDDEN_KEYS
                if leaked:
                    fail(f"{sku}: structural sample leaked free-text keys: {sorted(leaked)}")

        card = CARDS / f"{sku}.md"
        if not card.is_file():
            fail(f"{sku}: card missing at {card.relative_to(REPO)}")
        if "## Sample (free tier)" not in card.read_text(encoding="utf-8"):
            fail(f"{sku}: card is not wired to a sample (no '## Sample (free tier)')")

    scan = subprocess.run(
        [str(REPO / "team" / "scripts" / "data_lab_secret_scan.sh"), str(SAMPLES)],
        capture_output=True, text=True,
    )
    if scan.returncode != 0:
        fail(f"secret-scan gate failed (exit {scan.returncode}): {scan.stdout.strip()[-300:]}")

    print(f"PASS: {len(SKUS)} SKUs, sample<=10 rows, synthetic/placeholder rules hold, "
          "manifest resolves, cards wired, secret-scan 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
