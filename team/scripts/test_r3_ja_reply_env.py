#!/usr/bin/env python3
"""Contract test for the R3 `anicca-env-ja-reply` verifier (T1127-1650-OC-R3-JA-REPLY-ENV).

Run: python3 team/scripts/test_r3_ja_reply_env.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
R3 = REPO / "team" / "data-lab" / "rl-envs" / "r3"
BUILD = R3 / "build_tasks_json.py"
VERIFY = R3 / "verify.py"


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    raise SystemExit(1)


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=120)


def main() -> int:
    r = run([str(BUILD)])
    if r.returncode != 0:
        fail(f"build failed: {r.stderr[-400:]}")

    data = json.loads((R3 / "tasks.json").read_text(encoding="utf-8"))
    if data["count"] != 50 or len(data["tasks"]) != 50:
        fail(f"expected 50 tasks, got {data['count']}")

    required_keys = {
        "task_id", "language", "channel", "register", "difficulty",
        "constraints", "required", "hardgates", "reference_reply",
        "pass_score", "min_required_elements",
        "situation", "role", "prompt", "constraints_note", "reference_style_note",
    }
    for t in data["tasks"]:
        if set(t) != required_keys:
            fail(f"schema drift on {t.get('task_id')}: {set(t) ^ required_keys}")
        if not t["required"]:
            fail(f"{t['task_id']}: no required elements")
        if not t["hardgates"]:
            fail(f"{t['task_id']}: no hardgates")
        ref = t["reference_reply"]
        if not ref:
            fail(f"{t['task_id']}: empty reference_reply")
        # no PII in the shipped spec
        import re
        if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", ref):
            fail(f"{t['task_id']}: reference has an email")
        if re.search(r"(?<!\d)0\d{1,4}-?\d{1,4}-?\d{3,4}(?!\d)", ref):
            fail(f"{t['task_id']}: reference has a phone number")

    # selftest + calibration must both pass on the gold set
    st = run([str(VERIFY), "selftest"])
    if st.returncode != 0:
        fail(f"selftest failed: {st.stdout}{st.stderr}")
    cal = run([str(VERIFY), "calibrate"])
    if cal.returncode != 0:
        fail(f"gold calibration did not pass 50/50: {cal.stdout[-500:]}")
    result = json.loads(cal.stdout)
    if result["pass_rate"] != 1.0:
        fail(f"gold pass_rate={result['pass_rate']} (expected 1.0)")

    # programmatic `verifiers` entry point must exist and return a dict with a reward
    sys.path.insert(0, str(R3))
    import verify as V  # noqa: E402
    good = V.score_reply("001", tasks_dict(data)["001"]["reference_reply"])
    if not isinstance(good, dict) or "reward" not in good or "passed" not in good:
        fail("score_reply() did not return {reward, passed, …}")
    if not good["passed"]:
        fail(f"score_reply() failed the gold reference for 001: {good['aggregate']}")
    bad = V.score_reply("001", "了解！😀 " + "あ" * 120)
    if bad["passed"]:
        fail("score_reply() passed an emoji + oversized reply")

    print("PASS: r3 ja-reply env — 50 tasks, schema stable, no PII, gold calibration 50/50 (100%), "
          "score_reply() reward/pass OK")
    return 0


def tasks_dict(data: dict) -> dict:
    return {t["task_id"]: t for t in data["tasks"]}


if __name__ == "__main__":
    raise SystemExit(main())
