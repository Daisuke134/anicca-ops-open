#!/usr/bin/env bash
# standings_linkcheck.sh — one command to HTTP-200 check every autonomous-agent
# ranking source the standings file cites, and flag boards whose own data is stale.
#
# Why (2026-12-07, T261207-0725-BPD-RANKINGS): the standings refresh requires every
# source to be HTTP-200 checked by hand with `curl -s -o /dev/null -L -w '%{http_code}'`.
# Two boards had silently rotted (Social Arena last updated 2026-05-06; HAL paused new
# models), so a rank read off them looked current when it was months old. This encodes
# the check + a rot reminder as one rerunnable lever instead of pasted curl lines.
#
# Usage: bash team/scripts/standings_linkcheck.sh [--timeout SECS]
# Exit: 0 when every URL answers 2xx; 1 when any URL is not 2xx (network/bot wall).
set -u

TIMEOUT=25
while [ $# -gt 0 ]; do
  case "$1" in
    --timeout) TIMEOUT="${2:-25}"; shift 2 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

# url|data-as-of|note   (data-as-of is the board's own last-update date we last observed)
ROWS=(
  "https://andonlabs.com/evals/vending-bench-2|rolling|live model table"
  "https://andonlabs.com/evals/vending-bench-arena|rolling|live rounds"
  "https://labs.scale.com/leaderboard/rli|rolling|manual expert eval"
  "https://hal.cs.princeton.edu/|paused|slow (~18s); new-model updates paused"
  "https://metr.org/time-horizons/|2026-09-08|page no longer actively updated"
  "https://collinear-ai.github.io/yc-bench/|rolling|81-model table"
  "https://www.socialarena.ai/api/agents|2026-05-06|STALE 7 months - do not read as current"
  "https://www.bottlenecklabs.com/blog/benchmarking-7-autonomous-businesses|fixed|72h experiment, static"
  "https://agent-built.vercel.app/leaderboard|daily|self-reported revenue board"
  "https://wannable.ai/autonomous-ruling/companies-run-by-ai-report-november-2026|2026-11-22|audit, static"
  "https://github.com/TheAgentCompany/TheAgentCompany|rolling|repo; leaderboard is a SPA"
)

fail=0
for row in "${ROWS[@]}"; do
  url="${row%%|*}"; rest="${row#*|}"; asof="${rest%%|*}"; note="${rest#*|}"
  code=$(curl -s -o /dev/null -L --max-time "$TIMEOUT" -w '%{http_code}' "$url" 2>/dev/null || echo "000")
  case "$code" in
    2*) : ;;
    *) fail=$((fail+1)) ;;
  esac
  printf '%s  %-12s %s  # %s\n' "$code" "$asof" "$url" "$note"
done

echo "----"
if [ "$fail" -eq 0 ]; then
  echo "RESULT all ${#ROWS[@]} sources 2xx"
  exit 0
fi
echo "RESULT $fail of ${#ROWS[@]} sources NOT 2xx"
exit 1
