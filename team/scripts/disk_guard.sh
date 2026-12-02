#!/usr/bin/env bash
# Watch the shared box volume (/dev/vdb, mounted at /workspace and /home/box).
#
# Usage:
#   team/scripts/disk_guard.sh           # print status; exit 1 if used% >= 85
#   team/scripts/disk_guard.sh --check   # same (no ACTIVITY write); for health_check
#   team/scripts/disk_guard.sh --alert   # if used% >= 85, also append team/ACTIVITY.md
#
# Thresholds: <75% ok (target), 75–84% warn, >=85% alert.
# Does not delete anything. Does not print secrets.
# Referenced by team/scripts/health_check.sh and team/scripts/worker_liveness.py.
set -euo pipefail
export TZ=Asia/Tokyo

ALERT_PCT=85
WARN_PCT=75
MOUNT=${DISK_GUARD_MOUNT:-/workspace}

mode=check
for a in "$@"; do
  case "$a" in
    --alert) mode=alert ;;
    --check) mode=check ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
  esac
done

line=$(df -P "$MOUNT" 2>/dev/null | awk 'NR==2{print}')
if [ -z "$line" ]; then
  echo "disk_guard: cannot df $MOUNT" >&2
  exit 2
fi
# df -P: filesystem 1024-blocks used available capacity mount
used_k=$(awk '{print $3}' <<<"$line")
avail_k=$(awk '{print $4}' <<<"$line")
pct=$(awk '{gsub("%","",$5); print $5}' <<<"$line")
fstyp=$(awk '{print $1}' <<<"$line")
mnt=$(awk '{print $6}' <<<"$line")
used_g=$(awk -v k="$used_k" 'BEGIN{printf "%.1f", k/1024/1024}')
avail_g=$(awk -v k="$avail_k" 'BEGIN{printf "%.1f", k/1024/1024}')
size_k=$(awk '{print $2}' <<<"$line")
size_g=$(awk -v k="$size_k" 'BEGIN{printf "%.1f", k/1024/1024}')

status=ok
if [ "$pct" -ge "$ALERT_PCT" ]; then status=alert
elif [ "$pct" -ge "$WARN_PCT" ]; then status=warn
fi

echo "workspace-volume ${pct}% used (${used_g}G used, ${avail_g}G free, ${size_g}G total) fs=${fstyp} mount=${mnt} status=${status} thresholds=warn:${WARN_PCT} alert:${ALERT_PCT} as_of=$(date '+%F %H:%M JST')"

if [ "$mode" = alert ] && [ "$status" = alert ]; then
  self=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
  root=$(git -C "$self" rev-parse --show-toplevel 2>/dev/null || true)
  act=${root:+$root/team/ACTIVITY.md}
  if [ -n "${act:-}" ] && [ -f "$act" ]; then
    now=$(date '+%Y-%m-%d %H:%M JST')
    hour=$(date '+%Y-%m-%d %H')
    if rg -q "disk-guard \\| ALERT \\| .*${hour}" "$act" 2>/dev/null; then
      echo "disk_guard: ACTIVITY already has an ALERT this hour; not appending" >&2
    else
      printf '%s\n' "- ${now} | disk-guard | ALERT | ${mnt} (${fstyp}) ${pct}% used, ${avail_g}G free (threshold ${ALERT_PCT}%). Free unused worktrees/caches; see team/scripts/disk_guard.sh and team/ops/DISK-CLEANUP-2026-12-01.md" >> "$act"
      echo "disk_guard: appended ALERT to team/ACTIVITY.md" >&2
    fi
  else
    echo "disk_guard: no team/ACTIVITY.md in repo; skipped append" >&2
  fi
fi

if [ "$status" = alert ]; then exit 1; fi
exit 0
