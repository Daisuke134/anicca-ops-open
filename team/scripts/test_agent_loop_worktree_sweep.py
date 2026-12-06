"""Contract test for T1206-1430-DISK-90: sweep_scratch_worktrees().

The /tmp disk fill came from ad-hoc `git worktree add` scratch checkouts that are
never removed. agent_loop now sweeps them at the end of each tick under a strict
gate. This pins the gate offline with a real temporary git repo + linked worktrees:

  1. a clean, fully-pushed, old, unopened linked worktree is REMOVED (and pruned).
  2. a dirty worktree is KEPT.
  3. an unpushed worktree is KEPT.
  4. a worktree younger than min_age_h is KEPT.
  5. a worktree with a live process cwd inside it is KEPT.
  6. a main checkout (its own .git dir, not a linked-worktree .git file) is never touched.
  7. dry_run reports WOULD-REMOVE and removes nothing.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True)


@pytest.fixture()
def repo(tmp_path):
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    _git(main, "config", "user.email", "t@t.t")
    _git(main, "config", "user.name", "t")
    (main / "f").write_text("x\n")
    _git(main, "add", "-A")
    _git(main, "commit", "-qm", "init")
    # A bare "remote" so --not --remotes can report 0 for pushed work.
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    _git(main, "remote", "add", "origin", str(origin))
    _git(main, "push", "-q", "origin", "main")
    return main


def _add_wt(main, wt: Path):
    _git(main, "worktree", "add", "-q", "--detach", str(wt), "origin/main")
    return wt


def _age(wt: Path, hours: float):
    t = time.time() - hours * 3600
    os.utime(wt / ".git", (t, t))


def test_removes_clean_pushed_old_worktree(repo, tmp_path):
    wt = _add_wt(repo, tmp_path / "scratch-a")
    _age(wt, 7)
    removed = A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert any(str(wt) in r for r in removed)
    assert not wt.exists()


def test_keeps_dirty(repo, tmp_path):
    wt = _add_wt(repo, tmp_path / "scratch-dirty")
    (wt / "f").write_text("changed\n")
    _age(wt, 7)
    A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert wt.exists()


def test_keeps_unpushed(repo, tmp_path):
    wt = _add_wt(repo, tmp_path / "scratch-unpushed")
    (wt / "g").write_text("y\n")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-qm", "local only")
    _age(wt, 7)
    A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert wt.exists()


def test_keeps_young(repo, tmp_path):
    wt = _add_wt(repo, tmp_path / "scratch-young")
    A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert wt.exists()


def test_keeps_live_cwd(repo, tmp_path, monkeypatch):
    wt = _add_wt(repo, tmp_path / "scratch-live")
    _age(wt, 7)
    real = os.path.realpath(wt)
    monkeypatch.setattr(A, "_live_cwds", lambda: {real})
    A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert wt.exists()


def test_never_touches_main_checkout(repo, tmp_path):
    _age(repo, 100)
    A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),))
    assert repo.exists()


def test_dry_run_reports_only(repo, tmp_path):
    wt = _add_wt(repo, tmp_path / "scratch-dry")
    _age(wt, 7)
    removed = A.sweep_scratch_worktrees(min_age_h=6, roots=(str(tmp_path),), dry_run=True)
    assert any("WOULD-REMOVE" in r and str(wt) in r for r in removed)
    assert wt.exists()
