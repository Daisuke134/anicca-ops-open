"""Contract checks for T1201-1000-CX-CHECKPOINT-WF.

Locks in the workflow/helper that moves 参謀 routine #12 to the box runner:
  1. `checkpoint_enforcer.py --dry-run` prints exactly one CHECKPOINT line in the
     routine's format (`PASS n / MISS n / REASSIGN n / PENDING n (...)`) and
     writes nothing.
  2. A real run appends the line to team/ACTIVITY.md and never rewrites existing
     lines (append-only).
  3. A due CP whose artifact is missing counts as MISS; an OK artifact counts PASS.

Runs against a temporary tree, so the real inbox/ACTIVITY are untouched.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "team" / "scripts"


def _make_tree() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="checkpoint-enforcer-"))
    (tmp / "team" / "scripts").mkdir(parents=True)
    (tmp / "team" / "inbox").mkdir(parents=True)
    (tmp / "team" / "command-code" / "out").mkdir(parents=True)
    for name in ("worker_liveness.py", "checkpoint_enforcer.py"):
        shutil.copy2(SCRIPTS / name, tmp / "team" / "scripts" / name)
    (tmp / "team" / "ACTIVITY.md").write_text("# Activity\n- existing line\n", encoding="utf-8")
    # One due CP with a real artifact (PASS) and one due CP with no artifact (MISS).
    (tmp / "team" / "command-code" / "out" / "OK.md").write_text("x" * 400, encoding="utf-8")
    (tmp / "team" / "inbox" / "command-code.md").write_text(
        "- [ ] @command-code TTEST-OK: good | deadline: NOW\n"
        "- CP: 2026-12-01 00:01 JST | team/command-code/out/OK.md | real content\n"
        "- [ ] @command-code TTEST-MISS: bad | deadline: NOW\n"
        "- CP: 2026-12-01 00:01 JST | team/command-code/out/NOPE.md | missing artifact\n",
        encoding="utf-8",
    )
    (tmp / "team" / "inbox" / "codex.md").write_text("- [ ] @codex TTEST-OTHER: other\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        cwd=tmp, check=True,
    )
    return tmp


def _run(tmp: Path, *args: str) -> str:
    out = subprocess.run(
        [sys.executable, str(tmp / "team" / "scripts" / "checkpoint_enforcer.py"), *args],
        cwd=tmp, capture_output=True, text=True, timeout=180,
    )
    assert out.returncode == 0, out.stderr
    return out.stdout


def test_dry_run_format_and_no_write() -> None:
    tmp = _make_tree()
    try:
        before = (tmp / "team" / "ACTIVITY.md").read_text(encoding="utf-8")
        out = _run(tmp, "--dry-run")
        line = out.strip().splitlines()[-1]
        assert "| CHECKPOINT | PASS " in line, line
        assert "/ MISS " in line and "/ REASSIGN " in line and "/ PENDING " in line, line
        assert "PASS 1 / MISS 1" in line, line
        after = (tmp / "team" / "ACTIVITY.md").read_text(encoding="utf-8")
        assert after == before, "dry-run must not write"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_real_run_appends_only() -> None:
    tmp = _make_tree()
    try:
        before = (tmp / "team" / "ACTIVITY.md").read_text(encoding="utf-8")
        out = _run(tmp, "--no-reassign")
        assert "| CHECKPOINT | PASS 1 / MISS 1" in out, out
        after = (tmp / "team" / "ACTIVITY.md").read_text(encoding="utf-8")
        assert after.startswith(before), "existing ACTIVITY lines must be preserved"
        assert "| CHECKPOINT |" in after.split(before)[-1], after
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    for fn in sorted(k for k in dict(globals()) if k.startswith("test_")):
        globals()[fn]()
        print(f"ok {fn}")
    print("ALL PASS")
