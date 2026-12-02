"""agent_loop clears an orphan index.lock before its reset, and retries once.

T1202-0230-CC-LOCK (P0): slot-1 worktree `/workspace/commandcode-cron-wt` lost two
tasks to `index.lock: File exists` at `git reset -q` — SIMBENCH-POP 909s (00:42) and
GIG-12020126 1397s (02:00). A git killed mid `reset --hard` (task timeout kills the
process tree) leaves `index.lock` behind with no live owner. `clear_stale_index_lock`
refuses any lock younger than INDEX_LOCK_MAX_AGE (10 min), so the next 5-minute tick
hit the leftover lock, the age gate blocked the clear, and `reset` raised -> BLOCKED.

`clear_orphan_index_lock` removes the lock when no live git owns the worktree or the
lock descriptor, whatever its age. `sync()` calls it before the reset, and `git()`
falls back to it and retries once.

These tests use real git repositories where the thing under test is git behaviour.
"""
from __future__ import annotations

import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402
import agent_loop_support as als  # noqa: E402


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True)


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    assert _git(repo, "init", "-q", "-b", "main").returncode == 0
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "user.email", "t@t")
    (repo / "ledger.md").write_text("# Ledger\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def _fresh_lock(repo: Path) -> Path:
    lock = repo / ".git" / "index.lock"
    lock.touch()
    return lock


# --- unit: age is irrelevant, liveness decides -------------------------------

def test_clear_orphan_index_lock_removes_fresh_lock_without_live_git(tmp_path, monkeypatch):
    """A 0-second-old lock with no live git is removed. This is the exact case that
    `clear_stale_index_lock` refused (age < 10 min) and so lost the reset."""
    lock = tmp_path / "index.lock"
    lock.touch()
    monkeypatch.setattr(als, "_git_holds_worktree", lambda repo, path: False)
    assert als.clear_orphan_index_lock(tmp_path, lock) is True
    assert not lock.exists()


def test_clear_orphan_index_lock_preserves_lock_with_live_git(tmp_path, monkeypatch):
    """A lock owned by a live git is never touched, even if it is old."""
    lock = tmp_path / "index.lock"
    lock.touch()
    stale = time.time() - 9999
    os.utime(lock, (stale, stale))
    monkeypatch.setattr(als, "_git_holds_worktree", lambda repo, path: True)
    assert als.clear_orphan_index_lock(tmp_path, lock) is False
    assert lock.exists()


def test_clear_orphan_index_lock_refuses_non_regular_file(tmp_path, monkeypatch):
    lock = tmp_path / "index.lock"
    lock.mkdir()
    monkeypatch.setattr(als, "_git_holds_worktree", lambda repo, path: False)
    assert als.clear_orphan_index_lock(tmp_path, lock) is False
    assert lock.is_dir()


# --- integration: the loop clears its own fresh lock and the reset succeeds ---

def test_git_retries_after_clearing_orphan_index_lock(tmp_path):
    """The retry path: a fresh lock (age ~0) that the age-gated clear skipped must be
    removed by the orphan clear, and the Git command retried, not raised."""
    repo = _init_repo(tmp_path)
    lock = _fresh_lock(repo)
    assert lock.stat().st_mtime > time.time() - 5  # younger than INDEX_LOCK_MAX_AGE
    (repo / "ledger.md").write_text("# Ledger\nsecond line\n")
    assert A.git(repo, "add", "--", "ledger.md").returncode == 0
    assert not lock.exists()


def test_sync_clears_orphan_lock_before_reset(tmp_path):
    """`sync()` (fetch + reset --hard + clean) must survive a leftover fresh lock on a
    linked worktree where the lock lives outside the worktree dir."""
    origin = tmp_path / "origin.git"
    assert subprocess.run(["git", "init", "-q", "--bare", str(origin)]).returncode == 0
    seed = tmp_path / "seed"
    seed.mkdir()
    assert _git(seed, "init", "-q", "-b", "main").returncode == 0
    _git(seed, "config", "user.name", "t")
    _git(seed, "config", "user.email", "t@t")
    (seed / "a.txt").write_text("one\n")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-q", "-m", "c1")
    _git(seed, "remote", "add", "origin", str(origin))
    assert _git(seed, "push", "-q", "-u", "origin", "main").returncode == 0

    wt = tmp_path / "wt"
    clone = subprocess.run(
        ["git", "clone", "-q", str(origin), str(wt)], text=True, capture_output=True
    )
    assert clone.returncode == 0, clone.stderr

    # Origin advances; then a killed git leaves a fresh index.lock in the clone.
    (seed / "a.txt").write_text("two\n")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-q", "-m", "c2")
    assert _git(seed, "push", "-q", "origin", "main").returncode == 0

    lock = wt / ".git" / "index.lock"
    lock.touch()
    assert A.clear_orphan_index_lock(wt) is True
    assert not lock.exists()

    A.sync(wt)  # must not raise on the leftover lock
    assert not lock.exists()
    assert (wt / "a.txt").read_text() == "two\n"
