#!/usr/bin/env python3
"""Loader for public behavioral datasets catalogued in
docs/company-state/PUBLIC-BEHAVIOR-DATASETS.md (Issue #1908).

Fetches dataset metadata (license, gated, revision sha) and a small real
sample via the Hugging Face datasets-server rows API, normalizes each row
to the shared stimulus-response schema, and writes a manifest with
sha256 checksums. No bulk download: full pulls are a separate, explicit
step so licenses are re-checked at pull time.

Schema per row:
  {source_dataset, source_row_idx, stimulus, response, context, license}

Usage:
  python3 public_behavior_datasets.py --sample 20 --out /tmp/pbd-sample
"""
import argparse
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

DATASETS = [
    # (hf_id, config, split, stimulus_field, response_field, context_fields)
    ("marcelbinz/Psych-101", "default", "train", "text", None, ["experiment", "participant"]),
    ("LLM-Digital-Twin/Twin-2K-500", "full_persona", "data", "persona_text", "persona_summary", ["pid"]),
    ("LLM-Digital-Twin/Twin-2K-500-Mega-Study", "default", "accuracy_nudges", None, None, []),
]

# Licenses that forbid training or redistribution: never load, only catalog.
EXCLUDED_LICENSE_MARKERS = ("-nd", "-nc", "no-derivatives", "noncommercial")


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "anicca-public-behavior-datasets/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def license_of(meta):
    lic = (meta.get("cardData") or {}).get("license")
    if isinstance(lic, list):
        lic = ",".join(lic)
    return lic or "unknown"


def license_allows_training(lic):
    low = lic.lower()
    return low != "unknown" and not any(m in low for m in EXCLUDED_LICENSE_MARKERS)


def normalize(hf_id, lic, row_idx, row, stimulus_field, response_field, context_fields):
    stimulus = row.get(stimulus_field) if stimulus_field else None
    if stimulus is None:  # fall back to first string field, named in context
        for key, value in row.items():
            if isinstance(value, str) and value:
                stimulus, stimulus_field = value, key
                break
    return {
        "source_dataset": hf_id,
        "source_row_idx": row_idx,
        "stimulus": (stimulus or "")[:2000],
        "stimulus_field": stimulus_field,
        "response": (row.get(response_field) or "")[:2000] if response_field else None,
        "context": {k: row.get(k) for k in context_fields},
        "license": lic,
    }


def fetch_sample(hf_id, config, split, n):
    q = urllib.parse.urlencode(
        {"dataset": hf_id, "config": config, "split": split, "offset": 0, "length": n})
    data = _get(f"https://datasets-server.huggingface.co/rows?{q}")
    return data.get("rows") or [], data.get("num_rows_total")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--out", default="/tmp/pbd-sample")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for hf_id, config, split, stim, resp, ctx in DATASETS:
        meta = _get(f"https://huggingface.co/api/datasets/{hf_id}")
        lic = license_of(meta)
        entry = {"dataset": hf_id, "config": config, "split": split, "license": lic,
                 "gated": meta.get("gated"), "revision_sha": meta.get("sha"),
                 "training_allowed": license_allows_training(lic)}
        if not entry["training_allowed"]:
            entry["skipped"] = "license forbids training/redistribution or unknown"
            manifest.append(entry)
            continue
        rows, total = fetch_sample(hf_id, config, split, args.sample)
        normalized = [normalize(hf_id, lic, r["row_idx"], r["row"], stim, resp, ctx) for r in rows]
        name = hf_id.replace("/", "__") + ".sample.jsonl"
        blob = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in normalized).encode()
        (out / name).write_bytes(blob)
        entry.update({"num_rows_total": total, "sample_rows": len(normalized),
                      "sample_file": name, "sample_sha256": hashlib.sha256(blob).hexdigest()})
        manifest.append(entry)
        print(f"{hf_id}: license={lic} total={total} sample={len(normalized)} sha256={entry['sample_sha256'][:16]}")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"manifest: {out / 'manifest.json'}")


if __name__ == "__main__":
    main()
