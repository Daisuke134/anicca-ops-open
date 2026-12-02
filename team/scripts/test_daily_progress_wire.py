"""Contract checks for T1201-1708-PROGRESS-WIRE (RULE GH-DAILY-PROGRESS).

Locks in the split 参謀 asked for:
  1. `worker_liveness.py --checkpoints` prints a **Daily progress files**
     section for `team/progress/<agent>/YYYY-MM-DD.md` (today's JST date).
  2. `--reassign-misses` reassigns a missed task CP but never opens a new
     inbox task because a daily progress file is missing.

Runs against a temporary tree, so the real inbox/ACTIVITY are untouched.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "team" / "scripts" / "worker_liveness.py"
JST = timezone(timedelta(hours=9))


def _make_tree() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="progress-wire-"))
    (tmp / "team" / "scripts").mkdir(parents=True)
    (tmp / "team" / "inbox").mkdir(parents=True)
    shutil.copy2(SCRIPT, tmp / "team" / "scripts" / "worker_liveness.py")
    (tmp / "team" / "ACTIVITY.md").write_text("# Activity\n", encoding="utf-8")
    # One open task with an already-due CP whose artifact is missing -> reassigns.
    (tmp / "team" / "inbox" / "command-code.md").write_text(
        "- [ ] @command-code TTEST-CP: do a thing | deadline: NOW\n"
        "- CP: 2026-12-01 00:01 JST | team/command-code/out/TEST-CP.md | brought evidence\n",
        encoding="utf-8",
    )
    (tmp / "team" / "inbox" / "codex.md").write_text(
        "- [ ] @codex TTEST-OTHER: other thing\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        cwd=tmp, check=True,
    )
    return tmp


def test_progress_section_names_todays_file() -> None:
    tmp = _make_tree()
    try:
        day = datetime.now(JST).strftime("%Y-%m-%d")
        out = subprocess.run(
            [sys.executable, str(tmp / "team" / "scripts" / "worker_liveness.py"), "--checkpoints"],
            cwd=tmp, capture_output=True, text=True, timeout=120,
        )
        assert out.returncode == 0, out.stderr
        assert "## Daily progress files (RULE GH-DAILY-PROGRESS)" in out.stdout
        assert f"`team/progress/command-code/{day}.md`" in out.stdout
        assert "| command-code |" in out.stdout and "MISSING" in out.stdout
        assert "| gemini |" in out.stdout and "COOLDOWN" in out.stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_reassign_misses_never_opens_a_progress_task() -> None:
    tmp = _make_tree()
    try:
        out = subprocess.run(
            [sys.executable, str(tmp / "team" / "scripts" / "worker_liveness.py"),
             "--checkpoints", "--reassign-misses"],
            cwd=tmp, capture_output=True, text=True, timeout=120,
        )
        assert out.returncode == 0, out.stderr
        assert "## Daily progress files" in out.stdout
        # The task CP miss still reassigns (the wire did not disable that)...
        codex_inbox = (tmp / "team" / "inbox" / "codex.md").read_text(encoding="utf-8")
        assert "TTEST-CP-MISS" in codex_inbox, codex_inbox
        # ...but no inbox anywhere gains a task for a missing progress file.
        for inbox in (tmp / "team" / "inbox").glob("*.md"):
            assert "team/progress/" not in inbox.read_text(encoding="utf-8"), inbox.name
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    for fn in sorted(k for k in dict(globals()) if k.startswith("test_")):
        globals()[fn]()
        print(f"ok {fn}")
    print("ALL PASS")
