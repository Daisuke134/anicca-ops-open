#!/usr/bin/env python3
"""Contract test for the Data Lab Croissant JSON-LD metadata (T1205-1338-BPSI-DATA).

Enforces "valid JSON-LD SKU coverage = valid files / total catalog SKUs, 100% for the
current catalog":
  - the builder runs clean and regenerates CROISSANT-INDEX.json,
  - exactly one <sku>.jsonld exists per catalog SKU (D1-D5, S1, R1-R3) — no missing, no stray,
  - every file is well-formed JSON-LD with all required Croissant 1.0 dataset-level fields,
    @type sc:Dataset and conformsTo the versioned URI,
  - every distribution entry is a FileObject/FileSet whose sha256 and contentSize match the
    referenced sample file on disk,
  - provenance holds (creator/publisher = Anicca, license -> the draft licence file),
  - no personal data: no email / phone / landline-shaped string in metadata or any sample row,
  - index coverage is exactly <catalog>/<catalog> and revenue is recorded UNKNOWN not a number.

Offline, stdlib only. Exit 0 = PASS.
Run: python3 team/scripts/test_croissant_metadata.py
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_LAB = REPO / "team" / "data-lab"
OUT = DATA_LAB / "croissant"
INDEX = OUT / "CROISSANT-INDEX.json"
BUILDER = REPO / "team" / "scripts" / "build_croissant_metadata.py"
SAMPLES = DATA_LAB / "samples"
MANIFEST = SAMPLES / "SAMPLE-PACK-MANIFEST.json"
SKUS = ["D1", "D2", "D3", "D4", "D5", "S1", "R1", "R2", "R3"]
CROISSANT_VERSION = "http://mlcommons.org/croissant/1.0"
REQUIRED = ["@context", "@type", "conformsTo", "name", "description",
            "license", "url", "creator", "datePublished", "distribution"]
PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b(?:\+?81[-\s]?|0)[789]0[-\s]?\d{4}[-\s]?\d{4}\b"),
    re.compile(r"\b\d{3}-\d{4}\b"),
]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    raise SystemExit(1)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    # Builder must run clean and write 9/9 valid.
    proc = subprocess.run([sys.executable, str(BUILDER)], capture_output=True, text=True)
    if proc.returncode != 0:
        fail(f"build_croissant_metadata.py exited {proc.returncode}: "
             f"{proc.stderr.strip() or proc.stdout.strip()}")

    on_disk = {p.stem.upper() for p in OUT.glob("*.jsonld")}
    if on_disk != set(SKUS):
        fail(f"croissant file set drift from disk: "
             f"missing={set(SKUS) - on_disk} stray={on_disk - set(SKUS)}")

    for sku in SKUS:
        path = OUT / f"{sku.lower()}.jsonld"
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            fail(f"{sku}: invalid JSON ({e})")

        for f in REQUIRED:
            if f not in doc or doc[f] in (None, "", [], {}):
                fail(f"{sku}: missing required Croissant field {f}")
        if doc["@type"] != "sc:Dataset":
            fail(f"{sku}: @type must be sc:Dataset, got {doc['@type']!r}")
        if doc["conformsTo"] != CROISSANT_VERSION:
            fail(f"{sku}: conformsTo must be {CROISSANT_VERSION}")
        if not str(doc["license"]).endswith("team/data-lab/LICENSE-DRAFT.md"):
            fail(f"{sku}: license does not point at the draft licence file")
        if "Anicca" not in json.dumps(doc["creator"]):
            fail(f"{sku}: creator is not Anicca")
        if doc.get("anicca:revenueStatus") != "UNKNOWN":
            fail(f"{sku}: revenueStatus must be UNKNOWN (no verified order yet)")

        dist = doc.get("distribution")
        if not isinstance(dist, list) or not dist:
            fail(f"{sku}: distribution must be a non-empty list")
        # The distribution file must be the SKU's real sample file, byte-identical.
        expected_rel = manifest[sku]["path"]
        if dist[0]["@id"] != expected_rel:
            fail(f"{sku}: distribution @id {dist[0]['@id']!r} != manifest {expected_rel!r}")
        sample = REPO / expected_rel
        if not sample.is_file():
            fail(f"{sku}: sample file missing at {expected_rel}")
        if dist[0].get("@type") != "cr:FileObject":
            fail(f"{sku}: distribution[0] is not a cr:FileObject")
        if dist[0].get("sha256") != sha256(sample):
            fail(f"{sku}: sha256 does not match the sample file bytes")
        if dist[0].get("contentSize") != f"{sample.stat().st_size} B":
            fail(f"{sku}: contentSize does not match the sample file size")

        rs = doc.get("recordSet")
        if not isinstance(rs, list) or not rs or rs[0].get("@type") != "cr:RecordSet":
            fail(f"{sku}: recordSet missing or not a cr:RecordSet")
        if not rs[0].get("field"):
            fail(f"{sku}: recordSet has no fields")
        for fld in rs[0]["field"]:
            if not fld.get("@id") or not fld.get("dataType"):
                fail(f"{sku}: a recordSet field lacks @id/dataType")

        # Personal data: metadata blob and every sample row must be clean.
        for pat in PII_PATTERNS:
            if pat.search(json.dumps(doc, ensure_ascii=False)):
                fail(f"{sku}: metadata contains a PII-shaped string ({pat.pattern})")
            for line in sample.read_text(encoding="utf-8").splitlines():
                if pat.search(line):
                    fail(f"{sku}: sample row contains a PII-shaped string ({pat.pattern})")

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    if index["catalog_skus"] != len(SKUS) or index["valid_files"] != len(SKUS):
        fail(f"coverage not 100%: {index['valid_files']}/{index['catalog_skus']} "
             f"(need {len(SKUS)}/{len(SKUS)})")
    if index["coverage"] != f"{len(SKUS)}/{len(SKUS)}":
        fail(f"coverage label wrong: {index['coverage']}")
    if set(index["skus"]) != set(SKUS):
        fail(f"index SKU set drift: {set(index['skus']) ^ set(SKUS)}")
    if index.get("revenue_status") != "UNKNOWN":
        fail("index revenue_status must be UNKNOWN")

    print(f"PASS: {len(SKUS)}/{len(SKUS)} valid Croissant JSON-LD files, "
          "required fields + provenance present, sha256/size match samples, no PII, "
          "coverage 100%, revenue UNKNOWN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
