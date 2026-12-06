#!/usr/bin/env python3
"""sweep_worktrees.py — one-shot reclaim of dead per-task scratch git worktrees.

Reuses agent_loop.sweep_scratch_worktrees(), the same gated sweep that now runs at the
end of every agent_loop tick (T1206-1430-DISK-90). A candidate is removed only when it
is a LINKED worktree (a `.git` file, never a main checkout or full clone), clean, has 0
commits not reachable from a remote, is older than --min-age-h, has no live process cwd
inside it, and is not referenced by crontab/systemd.

Usage:
  sweep_worktrees.py                 # apply (roots: /tmp /workspace)
  sweep_worktrees.py --dry-run       # report only
  sweep_worktrees.py --min-age-h 2 --root /tmp
Refuse --min-age-h < 1 (a live task can look idle for minutes). Never prints secrets.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--min-age-h", type=float, default=A.WORKTREE_TTL_H)
    ap.add_argument("--root", action="append", default=None,
                    help="scan root (repeatable); default /tmp /workspace")
    a = ap.parse_args()
    if a.min_age_h < 1:
        print("refusing --min-age-h < 1 (a live task can look idle for minutes)", file=sys.stderr)
        return 2
    roots = tuple(a.root) if a.root else A.WORKTREE_SCAN_ROOTS
    removed = A.sweep_scratch_worktrees(min_age_h=a.min_age_h, dry_run=a.dry_run, roots=roots)
    for line in removed:
        print(line)
    print(f"RESULT {'would_remove' if a.dry_run else 'removed'}={len(removed)} roots={' '.join(roots)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
