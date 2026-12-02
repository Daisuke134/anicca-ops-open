"""End-to-end test of the finish() failure path (T1201-2230-PATCH-REBASE).

The unit tests cover apply_engine_patch() in isolation. This one runs the real
finish() logic shape when the patch cannot be applied at all: a BLOCKED stub must be
committed AND the engine's diff must survive as <out>/<ID>.patch, so the work can be
recovered from GitHub instead of being lost on one box's logdir.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402
import agent_loop_support as als  # noqa: E402

TASK = "T1201-2132-MGR-EPOCHS3"
DELIVERABLE = f"team/command-code/out/{TASK}.md"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True)


def _commit(repo: Path, msg: str) -> None:
    _git(repo, "add", "-A")
    r = _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)
    assert r.returncode == 0, r.stderr


def test_broken_patch_keeps_diff_and_writes_blocked_stub(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "team").mkdir()
    (repo / "team/ACTIVITY.md").write_text("")
    (repo / "team/bench").mkdir()
    (repo / "team/bench/engine.py").write_text("def f():\n    return 1\n")
    _commit(repo, "base")

    # A patch that cannot apply and leaves no conflicts: same shape as the lost
    # CSV-RESCUE run.
    pf = tmp_path / "engine.patch"
    pf.write_text(
        "diff --git a/team/bench/engine.py b/team/bench/engine.py\n"
        "--- a/team/bench/engine.py\n"
        "+++ b/team/bench/engine.py\n"
        "@@ -50,1 +50,2 @@\n"
        " context-not-here\n"
        "+def g():\n+    return 2\n"
    )

    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert not ok, notes

    # finish()'s failure branch: clean, then keep the diff, then the BLOCKED stub.
    _git(repo, "reset", "-q", "--hard", "HEAD")
    _git(repo, "clean", "-qfd", "-e", ".worker-local")
    kept = A.keep_patch_in_repo(repo, pf, "team/command-code/out", TASK)
    assert kept == f"team/command-code/out/{TASK}.patch"
    assert (repo / kept).exists(), "git clean must not delete the kept patch"
    assert "return 2" in (repo / kept).read_text()

    A.write_blocked_stub(repo, DELIVERABLE, TASK, "commandcode", 0, err, "engine output")

    assert (repo / DELIVERABLE).exists()
    assert (repo / DELIVERABLE).read_text().startswith("# BLOCKED")
    good, qerr = als.quality_check(repo / DELIVERABLE)
    assert good, qerr

    _commit(repo, "BLOCKED with kept patch")
    tracked = _git(repo, "ls-files").stdout
    assert DELIVERABLE in tracked and f"team/command-code/out/{TASK}.patch" in tracked
