#!/usr/bin/env bash
# merge_share_conflicts.sh — merge saved share.sh conflict copies back into the
# live file with an append-only union (see merge_append_only.py).
#
# share.sh used to save a local side copy as
#   team/shared/<bot>/conflicts/<relpath>.<YYYYMMDDTHHMMSS>
# whenever GitHub had newer lines than the bot's local copy. Those copies are
# now foldable: this script takes every saved copy for a bot at or after
# --since (default 20261201) and appends only the lines the live file lacks.
# Nothing is ever removed. Merged copies are moved to
#   team/shared/<bot>/conflicts/merged/
# so they are kept for history and never re-merged.
#
# Usage: merge_share_conflicts.sh <bot-slug> [--since YYYYMMDD] [--dry-run]
# Exit: 0 done (even if nothing to merge) · 1 usage.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
MERGER="$HERE/merge_append_only.py"
ROOT=$(cd "$HERE/../.." && pwd)

usage(){ echo 'usage: merge_share_conflicts.sh <bot-slug> [--since YYYYMMDD] [--dry-run]' >&2; exit 1; }
[ $# -ge 1 ] || usage
BOT=$1; shift
SINCE=20261201; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --since) [ $# -ge 2 ] || usage; SINCE=$2; shift 2;;
    --dry-run) DRY=1; shift;;
    *) usage;;
  esac
done

CDIR="$ROOT/team/shared/$BOT/conflicts"
[ -d "$CDIR" ] || { echo "no conflict dir: $CDIR (nothing to merge)"; exit 0; }

# Snapshots of an append-only file are cumulative, so the newest copy per
# relative path already contains every earlier one. Merge only the newest:
# its local-only lines are the whole delta, in chronological order.
declare -A newest
have=0
while IFS= read -r copy; do
  ts=${copy##*.}
  base=${copy%.*}
  [[ ${ts:0:8} =~ ^[0-9]{8}$ ]] || continue
  [[ ${ts:0:8} -ge $SINCE ]] || continue
  rel=${base#"$CDIR/"}
  newest["$rel"]="$copy"   # find|sort ascending -> last assignment is newest
  have=$((have+1))
done < <(find "$CDIR" -type f -not -path '*/merged/*' | sort)

if [ "$have" -eq 0 ]; then
  echo "nothing to merge for $BOT at/after $SINCE (all saved copies already folded)"
  exit 0
fi

merged=0; kept=0; skipped=0
while IFS= read -r rel; do
  copy=${newest[$rel]}
  live="$ROOT/$rel"
  # team/inbox/ is message traffic, not append-only work logs; never merge into it.
  case "$rel" in team/inbox/*|*/inbox/*) echo "SKIP (inbox) $rel"; skipped=$((skipped+1)); continue;; esac
  if [ ! -f "$live" ]; then
    echo "SKIP (no live file) $rel <- $copy"
    skipped=$((skipped+1))
    continue
  fi
  if python3 "$MERGER" --base "$live" --local "$copy" --check; then
    echo "OK   (already contained) $rel"
    kept=$((kept+1))
  elif [ "$DRY" = 1 ]; then
    echo "WOULD MERGE $rel <- $copy"
    merged=$((merged+1))
  else
    tmp="$live.merge.tmp"
    python3 "$MERGER" --base "$live" --local "$copy" --out "$tmp"
    mv "$tmp" "$live"
    echo "MERGED $rel <- $copy"
    merged=$((merged+1))
  fi
  if [ "$DRY" = 0 ]; then
    mdir="$CDIR/merged"; mkdir -p "$mdir"
    # Move every saved copy for this rel (all are contained in the newest).
    for c in "$CDIR/$rel".*; do [ -f "$c" ] && mv "$c" "$mdir/"; done
  fi
done < <(printf '%s\n' "${!newest[@]}" | sort)

echo "done: $merged merged, $kept already-contained, $skipped skipped"
exit 0
