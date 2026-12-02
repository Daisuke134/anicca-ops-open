#!/usr/bin/env python3
"""Regression test for T1201-0920-COLAB-GPU-BACKUP.

On 2026-12-01 the Colab hourly GPU ratchet (/workspace/colab-loop-wt) was switched
onto a backup/2026-12-01-colab-loop-wt branch by local_only_push.py because the
worktree was missing from LIVE. It then sat 232 commits behind origin/main with no
upstream: the loop's own `git pull --rebase origin main && git push` could not
fast-forward, so real GPU results (manager-v3-cand7 MAE 0.5335, manager-v4-cand8)
were written only to the stranded checkout. These tests pin that a live cron
worktree is never branch-switched by the backup pass.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load():
    spec = importlib.util.spec_from_file_location("local_only_push", HERE / "local_only_push.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_colab_hourly_cron_worktree_is_live():
    mod = _load()
    assert "/workspace/colab-loop-wt" in mod.LIVE
    assert mod.is_live("/workspace/colab-loop-wt") is True


def test_other_live_cron_worktrees_still_live():
    mod = _load()
    for path in ("/workspace/commandcode-cron-wt", "/workspace/gemini-cron-wt",
                 "/workspace/opencode-cron-wt", "/workspace/anicca-ops-main"):
        assert mod.is_live(path) is True, path


def test_unknown_worktree_is_not_live_so_it_gets_backed_up():
    mod = _load()
    assert mod.is_live("/workspace/some-scratch-wt") is False
