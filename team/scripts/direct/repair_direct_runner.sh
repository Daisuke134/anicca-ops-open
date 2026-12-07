#!/usr/bin/env bash
# repair_direct_runner.sh - rejoin the box cron's direct-slot checkout onto origin/main.
#
# Why (T1207-1023-TAKEOVER-YOUTUBE): the YouTube cron is
#   */5 * * * * cd /workspace/direct-runner-wt && slot_runner.py
# and slot_runner's first git command is `git pull -q --rebase --autostash origin main`.
# The checkout was left on branch `direct-runner` (0 unique commits, 7,500+ behind) with
# 300+ uncommitted/conflicted paths from a 2026-11-30 backup pass that branch-switched a
# live cron checkout (same failure class as T1201-0920-COLAB-GPU-BACKUP). The pull aborts
# before any publish, so the lane died silently from 12-02 to 12-07 with Studio still
# signed in. `local_only_push.py` now lists this path in LIVE so it cannot be stranded
# again; this script repairs the current residue.
#
# The checkout is a LINKED worktree of the primary repo where branch `main` is already
# checked out, so it cannot `git checkout main`. It detaches HEAD at origin/main instead
# (the same shape /workspace/posting-wt and /workspace/lane-wt run in), which is what the
# cron's `git pull --rebase origin main` is happy to advance.
#
# It REFUSES to discard unique work: if the checkout has commits not on origin/main it
# prints the divergence and exits 3. Stray uncommitted work is preserved by the
# local_only backup pass (backup/* branches); this script only fast-forwards. It never
# pushes and never touches the queue/ACTIVITY.
#
# Usage: bash team/scripts/direct/repair_direct_runner.sh [CHECKOUT_PATH] [--dry-run]
set -euo pipefail

WT="/workspace/direct-runner-wt"
DRY=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    *) WT="$a" ;;
  esac
done
[ -e "$WT/.git" ] || { echo "no git checkout at $WT" >&2; exit 2; }

cd "$WT"
git fetch -q origin main
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
AHEAD="$(git rev-list --count origin/main..HEAD)"
DIRTY="$(git status --porcelain | wc -l | tr -d ' ')"
echo "before: head=$(git rev-parse --short HEAD) branch=$BRANCH ahead=$AHEAD dirty=$DIRTY"

if [ "$AHEAD" != "0" ]; then
  echo "REFUSING: checkout has $AHEAD commit(s) not on origin/main. Preserve them first (backup/*, PR) before repairing." >&2
  git log --oneline origin/main..HEAD | head -20 >&2
  exit 3
fi

if [ "$DRY" = "1" ]; then
  echo "DRY: would detach HEAD at origin/main, reset --hard, clean -fd on $WT"
  exit 0
fi

git checkout -q --detach origin/main
git reset -q --hard origin/main
git clean -qfd
echo "after: head=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD) behind=$(git rev-list --count HEAD..origin/main) dirty=$(git status --porcelain | wc -l | tr -d ' ')"
