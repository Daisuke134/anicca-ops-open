"""agent_loop must not log BLOCKED when the engine's work is already on HEAD.

T261212-0835-LOOP-FALSE-BLOCKED (報連相 08:3x JST): agent_loop logged BLOCKED
"patch applied nothing to the index" for T1212-0640-X402-WALLET although the files
were already in commit 42c5afe47. The engine diffed against an older origin/main;
another worker committed the same change before this tick's sync, so applying the
patch staged nothing. That is DONE (work is on main), not BLOCKED.

Also pinned here: an out file that carries `HANDOFF @sanbou` must leave one OPEN row
on team/BLOCKERS.md, so outward work handed to 参謀's rail is visible on the board.

These use real git repositories because the thing under test is git apply behaviour.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402

DELIVERABLE = "team/command-code/out/T1212-0640-X402-WALLET.md"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True)


def _commit(repo: Path, msg: str) -> None:
    _git(repo, "add", "-A")
    r = _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)
    assert r.returncode == 0, r.stderr


def _init(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    (repo / "team/bench").mkdir(parents=True)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 1\n")
    _commit(repo, "base")
    return repo


def _engine(repo: Path) -> None:
    (repo / DELIVERABLE).parent.mkdir(parents=True, exist_ok=True)
    (repo / DELIVERABLE).write_text("# X402-WALLET\n\nReal work.\n\nProof: x\n")
    (repo / "team/bench/engine.py").write_text("def f():\n    return 2\n")


def _capture_patch(repo: Path) -> Path:
    """Capture the engine's diff (what guard_and_collect returns), then restore base."""
    _engine(repo)
    _git(repo, "add", "-A")
    diff = _git(repo, "diff", "--cached", "--binary").stdout
    assert diff.strip(), "engine produced no change"
    _git(repo, "reset", "-q", "--hard", "HEAD")
    _git(repo, "clean", "-qfd")
    pf = repo.parent / "engine.patch"
    pf.write_text(diff)
    return pf


def test_already_applied_patch_is_done_not_blocked(tmp_path):
    """The measured false BLOCKED: patch lands nothing because HEAD already has it."""
    repo = _init(tmp_path)
    pf = _capture_patch(repo)

    # A concurrent worker committed the identical change first (42c5afe47 analogue).
    _engine(repo)
    _commit(repo, "concurrent landing of the same change")
    assert not _git(repo, "diff", "--cached", "--name-only").stdout.strip()

    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert ok, err
    assert err == ""
    assert any("already present in HEAD" in n for n in notes), notes
    assert not _git(repo, "ls-files", "--unmerged").stdout.strip()
    assert (repo / "team/bench/engine.py").read_text() == "def f():\n    return 2\n"


def test_not_already_applied_patch_still_blocks(tmp_path):
    """The guard must not rescue a genuine no-op: nothing applied, nothing to reverse."""
    repo = _init(tmp_path)
    pf = tmp_path / "noop.patch"
    pf.write_text(
        "diff --git a/team/metrics/missing.csv b/team/metrics/missing.csv\n"
        "--- a/team/metrics/missing.csv\n"
        "+++ b/team/metrics/missing.csv\n"
        "@@ -95,1 +95,2 @@\n"
        " context-that-is-not-there\n"
        "+added line\n"
    )
    assert A.patch_already_applied(repo, pf) is False
    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert not ok, (ok, notes)
    assert "nothing" in err or "no conflicts" in err, err


def test_handoff_sanbou_appends_blockers_open_row(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/BLOCKERS.md").write_text(
        "# BLOCKERS\n\n"
        "| opened JST | who | blocked on | tried | status | answer / owner |\n"
        "|---|---|---|---|---|---|\n"
    )
    deliv = repo / DELIVERABLE
    deliv.parent.mkdir(parents=True, exist_ok=True)
    deliv.write_text("# X402\n\nwork\n\nHANDOFF @sanbou: deploy the worker\n\nProof: x\n")

    added = A.ensure_handoff_blocker_row(repo, DELIVERABLE, "T1212-0640-X402-WALLET", "command-code@box")
    assert added
    body = (repo / "team/BLOCKERS.md").read_text()
    assert "`T1212-0640-X402-WALLET`" in body
    assert "HANDOFF @sanbou" in body
    assert "OPEN" in body


def test_handoff_row_is_idempotent(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/BLOCKERS.md").write_text("# BLOCKERS\n")
    deliv = repo / DELIVERABLE
    deliv.parent.mkdir(parents=True, exist_ok=True)
    deliv.write_text("HANDOFF @sanbou: x\n")

    assert A.ensure_handoff_blocker_row(repo, DELIVERABLE, "T1-X", "cc") is True
    assert A.ensure_handoff_blocker_row(repo, DELIVERABLE, "T1-X", "cc") is False
    body = (repo / "team/BLOCKERS.md").read_text()
    assert body.count("`T1-X`") == 1


def test_no_handoff_writes_no_row(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/BLOCKERS.md").write_text("# BLOCKERS\n")
    deliv = repo / DELIVERABLE
    deliv.parent.mkdir(parents=True, exist_ok=True)
    deliv.write_text("# X\n\nnothing outward here\n\nProof: x\n")

    assert A.ensure_handoff_blocker_row(repo, DELIVERABLE, "T1-Y", "cc") is False
    assert (repo / "team/BLOCKERS.md").read_text() == "# BLOCKERS\n"
