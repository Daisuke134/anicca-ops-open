#!/usr/bin/env python3
"""Build the public 10-row structural sample for the R3 ja-reply env
(T1127-1650-OC-R3-JA-REPLY-ENV).

R3 has real measured inventory (50 tasks), but its rows carry situation / prompt /
reference_reply free text. A public sample must not leak those, so this writes only
structural task metadata (task_id, channel, difficulty, pass bar, counts) with no
free text, watermarked `sample: true`. Same 10-row format-demo rule as the other SKUs.

Run: python3 team/scripts/build_r3_sample.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_LAB = REPO / "team" / "data-lab"
SAMPLES = DATA_LAB / "samples"
R3_TASKS = DATA_LAB / "rl-envs" / "r3" / "tasks.json"

MAX_ROWS = 10
OUT = SAMPLES / "r3-sample-10.jsonl"


def main() -> int:
    spec = json.loads(R3_TASKS.read_text(encoding="utf-8"))
    tasks = spec["tasks"] if isinstance(spec, dict) else spec
    if not tasks:
        raise SystemExit("R3 tasks.json is empty; cannot build a sample")

    rows = []
    for task in tasks[:MAX_ROWS]:
        rows.append({
            "task_id": task["task_id"],
            "language": task["language"],
            "channel": task["channel"],
            "difficulty": task["difficulty"],
            "pass_score": task["pass_score"],
            "min_required_elements": task["min_required_elements"],
            "required_count": len(task.get("required") or []),
            "hardgate_count": len(task.get("hardgates") or []),
            "sample": True,
        })

    SAMPLES.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"R3\t{OUT.name}\tstructural\t{len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
