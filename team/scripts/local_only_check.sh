#!/usr/bin/env bash
# RULE NO-LOCAL-ONLY: list git checkouts under a root with work that exists only on this box.
# Read-only. Usage: team/scripts/local_only_check.sh [/workspace] [maxdepth]
root="${1:-/workspace}"; depth="${2:-3}"
printf '| repo | branch | unpushed commits | dirty files |\n|---|---|---|---|\n'
find "$root" -maxdepth "$depth" -name .git \( -type d -o -type f \) 2>/dev/null | while read -r g; do
  d=$(dirname "$g")
  br=$(git -C "$d" rev-parse --abbrev-ref HEAD 2>/dev/null) || continue
  if git -C "$d" rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
    ahead=$(git -C "$d" rev-list --count '@{u}..HEAD' 2>/dev/null)
  else
    ahead=$(git -C "$d" rev-list --count HEAD --not --remotes 2>/dev/null)
    [ "$ahead" != "0" ] && ahead="$ahead (no upstream)"
  fi
  dirty=$(git -C "$d" status --porcelain 2>/dev/null | wc -l)
  [ "$ahead" = "0" ] && [ "$dirty" = "0" ] && continue
  printf '| %s | %s | %s | %s |\n' "$d" "$br" "$ahead" "$dirty"
done
