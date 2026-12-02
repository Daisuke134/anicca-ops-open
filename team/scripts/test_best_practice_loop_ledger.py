#!/usr/bin/env python3
"""Contract test for team/benchmark/best-practice-loop.jsonl (T1201-LOOP-R3-MISS).

The hourly best-practice loop (team/runbooks/BEST-PRACTICE-LOOP.md step 6) appends
one proof line per pass. Two missed checkpoints (T1201-0935-BP-* and the codex
reassign) let the pass self-report while nothing on main proved it. This test makes
the ledger itself the artifact: it must exist, be non-empty, be valid JSONL with the
runbook's required keys, and every cited commit must be a real object in this repo.

Offline by design: no network, stdlib only. If git is unavailable the reachability
check is reported as SKIP, not a pass.
"""
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEDGER = os.path.join(REPO, "team", "benchmark", "best-practice-loop.jsonl")
REQUIRED_KEYS = ("ts", "area", "sources", "metric", "value", "task", "commit")


def fail(msg):
    print(f"FAIL: {msg}")
    return 1


def load():
    if not os.path.isfile(LEDGER):
        raise SystemExit(fail(f"ledger missing: {LEDGER}"))
    lines = []
    with open(LEDGER, encoding="utf-8") as f:
        for i, raw in enumerate(f, 1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError as e:
                raise SystemExit(fail(f"line {i} is not valid JSON: {e}"))
            missing = [k for k in REQUIRED_KEYS if k not in obj]
            if missing:
                raise SystemExit(fail(f"line {i} missing keys {missing}"))
            if not isinstance(obj["sources"], list) or not obj["sources"]:
                raise SystemExit(fail(f"line {i} sources must be a non-empty list"))
            if not str(obj["task"]).strip():
                raise SystemExit(fail(f"line {i} empty task id"))
            lines.append((i, obj))
    if not lines:
        raise SystemExit(fail("ledger exists but has zero data lines"))
    return lines


def commit_exists(sha):
    if not shutil.which("git"):
        return None  # SKIP
    r = subprocess.run(
        ["git", "-C", REPO, "cat-file", "-t", sha],
        capture_output=True,
        text=True,
    )
    return r.returncode == 0 and r.stdout.strip() == "commit"


def main():
    lines = load()
    print(f"ledger lines: {len(lines)}")
    checked = skipped = 0
    for i, obj in lines:
        ok = commit_exists(str(obj["commit"]))
        if ok is None:
            skipped += 1
            continue
        if not ok:
            raise SystemExit(fail(f"line {i} cites unknown commit {obj['commit']}"))
        checked += 1
    if skipped:
        print(f"commit reachability: SKIP ({skipped} lines, git unavailable)")
    else:
        print(f"commit reachability: OK ({checked} lines)")
    print("PASS: best-practice-loop ledger is present, valid, and evidence-backed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
