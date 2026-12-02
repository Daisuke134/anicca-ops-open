#!/usr/bin/env python3
"""Build the public 10-row / 5-minute sample pack for every SKU card
(T1127-1650-OC-SAMPLE-PACK).

Rules (from team/strategy/DATA-LAB-PLAN-2026-11-27.md §3/§4):
- One public sample per SKU: at most 10 rows, format demo only, never a usable dataset.
- Use only redacted or `synthetic: true` rows.
- If a SKU has no inventory yet, write a schema-only sample: column names + 10 rows
  whose every value is the literal "PLACEHOLDER". No invented facts or numbers.

Sources used (all already in this repo):
- D4 real first-party, redacted -> team/data-lab/d4/anicca-agent-company-trajectories-v0.jsonl
- S1 synthetic -> team/data-lab/samples/s1-jev-maxuse-2026-11-26-persisted-12.jsonl
- D1, D2, D3, D5, R1, R2 have no measured inventory -> schema-only placeholders.

Run: python3 team/scripts/build_sample_pack.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_LAB = REPO / "team" / "data-lab"
SAMPLES = DATA_LAB / "samples"
D4_PKG = DATA_LAB / "d4" / "anicca-agent-company-trajectories-v0.jsonl"
S1_SRC = SAMPLES / "s1-jev-maxuse-2026-11-26-persisted-12.jsonl"

MAX_ROWS = 10
PLACEHOLDER = "PLACEHOLDER"

# Schema (column names only) for SKUs with no measured inventory yet.
SCHEMAS = {
    "D1": [
        "audio_path", "transcript", "utterances", "duration_s", "recorded_at",
        "recorder", "language", "speaker_count", "redacted", "license",
    ],
    "D2": [
        "context_line", "reply_text", "channel", "latency_s", "redacted", "license",
    ],
    "D3": [
        "prompt", "task_label", "conversation_id_hash", "ts", "language",
        "redacted", "license",
    ],
    "D5": [
        "capture_path", "events", "narration", "duration_s", "apps",
        "redaction_log", "license",
    ],
    "R1": [
        "task_id", "language", "persona_ref", "state", "incoming_message",
        "candidate_reply", "candidate_delay_s", "required", "hardgates",
        "pass_score", "verifier", "synthetic",
    ],
    "R2": [
        "task_id", "inbox_task", "repo_edit", "commit", "activity_log",
        "form_flow", "deterministic_checks",
    ],
}


def placeholder_rows(sku: str) -> list[dict]:
    row = {key: PLACEHOLDER for key in SCHEMAS[sku]}
    row["sample"] = True
    row["placeholder"] = True
    row["sku"] = sku
    return [dict(row) for _ in range(MAX_ROWS)]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for row in rows[:MAX_ROWS]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    SAMPLES.mkdir(parents=True, exist_ok=True)
    written = []

    for sku in SCHEMAS:
        out = SAMPLES / f"{sku.lower()}-sample-10.jsonl"
        write_jsonl(out, placeholder_rows(sku))
        written.append((sku, out.name, "placeholder"))

    d4_rows = [json.loads(l) for l in D4_PKG.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not d4_rows:
        raise SystemExit("D4 package is empty; cannot build a real sample")
    d4_out = SAMPLES / "d4-sample-10.jsonl"
    write_jsonl(d4_out, [{**r, "sample": True} for r in d4_rows[:MAX_ROWS]])
    written.append(("D4", d4_out.name, "real-redacted"))

    s1_rows = [json.loads(l) for l in S1_SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not s1_rows:
        raise SystemExit("S1 source sample is empty")
    for row in s1_rows:
        if row.get("synthetic") is not True:
            raise SystemExit("S1 row without synthetic=true; refusing to publish")
    s1_out = SAMPLES / "s1-sample-10.jsonl"
    write_jsonl(s1_out, [{**r, "sample": True} for r in s1_rows[:MAX_ROWS]])
    written.append(("S1", s1_out.name, "synthetic"))

    # R3 has real inventory but free-text rows; its public sample is structural-only,
    # built by build_r3_sample.py from tasks.json (kept separate so no free text leaks).
    r3_out = SAMPLES / "r3-sample-10.jsonl"
    if r3_out.is_file():
        written.append(("R3", r3_out.name, "structural"))

    for sku, name, kind in written:
        print(f"{sku}\t{name}\t{kind}")

    manifest = {
        sku: {
            "path": str(path.relative_to(REPO)),
            "kind": kind,
            "rows": MAX_ROWS,
            "sample": True,
        }
        for sku, path, kind in ((s, SAMPLES / f"{s.lower()}-sample-10.jsonl", k) for s, _, k in written)
    }
    (SAMPLES / "SAMPLE-PACK-MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"manifest\t{SAMPLES / 'SAMPLE-PACK-MANIFEST.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
