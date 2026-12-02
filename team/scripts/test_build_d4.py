#!/usr/bin/env python3
"""Contract test for the D4 trajectory builder (T1127-1650-OC-D4-TRAJECTORY-V0).

Checks: builder runs, schema is stable, no PII/free-text leaks, sample = first 10 rows,
and the secret-scan gate exits 0.
Run: python3 team/scripts/test_build_d4.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D4 = REPO / "team" / "data-lab" / "d4"
PKG = D4 / "anicca-agent-company-trajectories-v0.jsonl"
SAMPLE = D4 / "sample-10.jsonl"

FIELDS = {
    "task_id", "owner", "started_jst", "ended_jst", "outcome", "artifact_path",
    "engine", "runs", "exit_codes", "duration_s", "input_tokens", "output_tokens",
    "commit_sha", "commit_jst", "activity_events", "sources",
}
OUTCOMES = {"DONE", "FAIL", "STALL", "OPEN"}


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    raise SystemExit(1)


def main() -> int:
    subprocess.run([sys.executable, str(D4 / "build_d4.py")], check=True, capture_output=True)
    rows = [json.loads(l) for l in PKG.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rows:
        fail("package is empty")
    for r in rows:
        if set(r) != FIELDS:
            fail(f"schema drift on {r.get('task_id')}: {set(r) ^ FIELDS}")
        if r["outcome"] not in OUTCOMES:
            fail(f"bad outcome {r['outcome']}")
        if not r["task_id"]:
            fail("blank task_id")

    sample = [l for l in SAMPLE.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(sample) != 10 or sample != PKG.read_text(encoding="utf-8").splitlines()[:10]:
        fail("sample-10.jsonl is not exactly the first 10 package rows")

    text = PKG.read_text(encoding="utf-8")
    for rx, name in [
        (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "email"),
        (r"Bearer\s+[A-Za-z0-9._-]{10,}", "bearer"),
        (r"sk-[A-Za-z0-9]{16,}", "api key"),
        (r"https?://[^\"\s]*?(?:token|key|secret|password)=", "credential url"),
    ]:
        if re.search(rx, text):
            fail(f"{name} leak in package")

    scan = subprocess.run(
        [str(REPO / "team" / "scripts" / "data_lab_secret_scan.sh"), str(D4)],
        capture_output=True, text=True,
    )
    if scan.returncode != 0:
        fail(f"secret-scan gate failed rc={scan.returncode}: {scan.stdout}{scan.stderr}")

    print(f"PASS: {len(rows)} rows, schema stable, no PII, sample=10, secret-scan 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
