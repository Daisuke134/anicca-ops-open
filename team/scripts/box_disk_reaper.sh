#!/usr/bin/env bash
# box_disk_reaper.sh — daily, idempotent, safe disk reaper for the shared agent box.
# Best practice (git-scm maintenance/worktree docs, CI-runner cleanup guides):
#   1. never delete anything with unpushed commits / uncommitted real work / recent activity
#   2. git worktree prune + git gc --auto (cheap, bounded) instead of ad-hoc deletes
#   3. only clear regenerable caches (npm/pip/uv, old /tmp, age-limited browser caches)
#   4. never touch secrets, browser login state (cookies/Login Data/Local Storage), or protected repos
#   5. act only above a usage threshold; log before/after; support DRY_RUN=1
# Cron: 15 4 * * * flock -n /tmp/box-disk-reaper.lock bash /workspace/anicca-ops-main/team/scripts/box_disk_reaper.sh >> /tmp/box-disk-reaper.log 2>&1
# Env: DRY_RUN=1 (report only)  STALE_HOURS=24  THRESHOLD=70  ROOT=/workspace  MAIN_REPO=/workspace/anicca-ops-main
set -u
ROOT="${ROOT:-/workspace}"; MAIN_REPO="${MAIN_REPO:-$ROOT/anicca-ops-main}"
STALE_HOURS="${STALE_HOURS:-24}"; THRESHOLD="${THRESHOLD:-70}"; DRY_RUN="${DRY_RUN:-0}"
export PATH="/home/box/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
log(){ echo "[$(date '+%F %T %Z')] $*"; }
pct(){ df --output=pcent "$ROOT" | tail -1 | tr -dc '0-9'; }
avail_gb(){ df -BG --output=avail "$ROOT" | tail -1 | tr -dc '0-9'; }
act(){ if [ "$DRY_RUN" = 1 ]; then log "DRY-RUN: $*"; else "$@"; fi; }

# never removed, ever (secrets, shared main checkouts)
PROTECT=" anicca-ops-main anicca-ops-secrets .secrets .git "
cron_txt="$(crontab -l 2>/dev/null | grep -v '^[[:space:]]*#' || true)"

log "=== start: $(df -h "$ROOT" | tail -1 | awk '{print "used="$3" avail="$4" use="$5}') dry=$DRY_RUN stale=${STALE_HOURS}h threshold=${THRESHOLD}%"
BEFORE_GB=$(avail_gb)

# ---- 1. stale worktrees / duplicate clones: remove only if provably safe ----
is_safe(){  # $1=dir ; echoes reason on failure, returns 1
  local d="$1" real; real="$(readlink -f "$d")"
  [ "$real" = "$d" ] || { echo "symlink-target"; return 1; }
  [ -e "$d/.git" ] || { echo "not-git"; return 1; }
  [ -e "$d/.reaper-keep" ] && { echo "keep-marker"; return 1; }
  echo "$cron_txt" | grep -qF -- "$d" && { echo "in-crontab"; return 1; }
  pgrep -af -- "$d" 2>/dev/null | grep -v "box_disk_reaper" | grep -q . && { echo "process-uses-it"; return 1; }
  for p in $(pgrep -u "$(id -u)" 2>/dev/null); do [ "$(readlink /proc/$p/cwd 2>/dev/null)" = "$d" ] && { echo "process-cwd"; return 1; }; done
  git -C "$d" rev-parse HEAD >/dev/null 2>&1 || { echo "no-HEAD(manual-review)"; return 1; }
  # activity = newest of the git admin files (checkout mtimes are meaningless: box restores/checkouts reset them)
  local gd newest=0 f m now; gd="$(git -C "$d" rev-parse --absolute-git-dir 2>/dev/null)"; now=$(date +%s)
  for f in "$gd/logs/HEAD" "$gd/FETCH_HEAD" "$gd/HEAD"; do m=$(stat -c %Y "$f" 2>/dev/null || echo 0); [ "$m" -gt "$newest" ] && newest=$m; done
  [ $(( (now-newest)/3600 )) -lt "$STALE_HOURS" ] && { echo "active<STALE_HOURS(last-git-activity $(( (now-newest)/3600 ))h ago)"; return 1; }
  [ -z "$(git -C "$d" stash list 2>/dev/null)" ] || { echo "has-stash"; return 1; }
  # only plain deletions (' D'/'D ') tolerated: restorable from HEAD. Any M/A/??/UU = real work.
  [ -z "$(git --no-optional-locks -C "$d" status --porcelain 2>/dev/null | grep -v -E '^( D|D ) ' | head -1)" ] || { echo "uncommitted-work"; return 1; }
  # no commit reachable from HEAD or any local branch that is not on a remote
  [ -z "$(git -C "$d" rev-list -n1 HEAD --not --remotes 2>/dev/null)" ] || { echo "unpushed-HEAD"; return 1; }
  [ -z "$(git -C "$d" rev-list -n1 --branches --not --remotes 2>/dev/null)" ] || { echo "unpushed-branch"; return 1; }
  return 0
}
for g in "$ROOT"/*/.git "$ROOT"/.[!.]*/.git; do
  [ -e "$g" ] || continue
  d="$(dirname "$g")"; name="$(basename "$d")"
  case "$PROTECT" in *" $name "*) continue;; esac
  [ "$d" = "$MAIN_REPO" ] && continue
  if why="$(is_safe "$d")"; then
    sz=$(du -sm "$d" 2>/dev/null | cut -f1); common=""
    if [ -f "$d/.git" ]; then common="$(git -C "$d" rev-parse --git-common-dir 2>/dev/null)"; case "$common" in /*) ;; *) common="$d/$common";; esac; fi
    log "REMOVE $d (${sz}MB, $( [ -f "$d/.git" ] && echo worktree || echo clone ))"
    act rm -rf -- "$d"
    [ -n "$common" ] && [ -d "$common" ] && act git --git-dir="$common" worktree prune
  else
    log "KEEP   $d ($why)"
  fi
done
act git -C "$MAIN_REPO" worktree prune
[ -d "$ROOT/.git" ] && act git -C "$ROOT" worktree prune

# ---- 2. bounded git maintenance on the main repo ----
act git -C "$MAIN_REPO" gc --auto --quiet

# ---- 3. regenerable caches, only above THRESHOLD ----
if [ "$(pct)" -ge "$THRESHOLD" ]; then
  log "usage $(pct)% >= ${THRESHOLD}%: clearing regenerable caches"
  act npm cache clean --force >/dev/null 2>&1
  act pip cache purge >/dev/null 2>&1
  act uv cache prune >/dev/null 2>&1
  act find /home/box/.cache/pip /home/box/.cache/matplotlib /home/box/.cache/fontconfig -type f -mtime +7 -delete 2>/dev/null
  # browser HTTP/code/GPU caches only (never cookies/Login Data/Local Storage), files untouched >2d
  for prof in /home/box/chrome-profile/Fork-*/Default /home/box/chrome-profile/Default; do
    for c in Cache "Code Cache" GPUCache "Service Worker/CacheStorage" DawnGraphiteCache DawnWebGPUCache; do
      [ -d "$prof/$c" ] && act find "$prof/$c" -type f -mtime +2 -delete 2>/dev/null
    done
  done
  # old scratch in /tmp (root fs): top-level entries untouched >3 days, skipping sockets/locks/agent state
  find /tmp -mindepth 1 -maxdepth 1 -user "$(id -un)" -mtime +3 \
    ! -name '.X11-unix' ! -name '.ICE-unix' ! -name 'com.agilebits*' ! -name 'chrome*' ! -name 'ssh-*' \
    ! -name '*.lock' ! -name '*.sock' ! -name 'box-disk-reaper*' ! -name 'offsite-*' ! -name 'commandcode-*' 2>/dev/null \
    | while read -r f; do act rm -rf -- "$f"; done
  # runaway logs: keep last 20MB of any >100MB log
  find "$ROOT/logs" -maxdepth 1 -type f -size +100M 2>/dev/null | while read -r f; do act bash -c "tail -c 20M '$f' > '$f.tmp' && cat '$f.tmp' > '$f' && rm -f '$f.tmp'"; done
else
  log "usage $(pct)% < ${THRESHOLD}%: cache cleanup skipped"
fi

AFTER_GB=$(avail_gb)
log "=== done: $(df -h "$ROOT" | tail -1 | awk '{print "used="$3" avail="$4" use="$5}') freed~$((AFTER_GB-BEFORE_GB))GB (dry=$DRY_RUN)"
