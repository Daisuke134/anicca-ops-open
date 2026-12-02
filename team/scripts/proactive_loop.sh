#!/usr/bin/env bash
# proactive_loop.sh — one shared runner for every teammate's OWN loop (RULE PROACTIVE-LOOP, 成田さん t4490u).
#
#   proactive_loop.sh gemini|opencode|command-code [--now]
#       Box CLI workers. Runs agent_loop.py for that engine in its own worktree:
#       pull -> inbox first -> if no open task, self-pick the weakest benchmark metric in its lane
#       (proactive_pick.py, team/config/proactive-lanes.json) -> CLAIM in ACTIVITY -> run -> DONE with proof -> push.
#       Quota errors set team/state/engine-cooldown.json and the loop backs off until the reset; it never dies.
#       --now forces one proactive self-pick this tick (manual trigger). Cron already runs agent_loop.py every 5 min.
#
#   proactive_loop.sh muse [--claim|--done <TASK-ID> <proof>]
#       Muse's VM. Pull; if team/inbox/muse.md has an open task from the last 3 days, print it (work the inbox first);
#       otherwise self-pick + CLAIM (commit+push as Muse) and print the task for Muse's agent to execute.
#       After shipping: proactive_loop.sh muse --done <TASK-ID> "<URL or commit SHA>".
set -euo pipefail
worker="${1:?usage: proactive_loop.sh <gemini|opencode|command-code|muse> [--now|--claim|--done ID PROOF]}"; shift || true
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"

case "$worker" in
  gemini|opencode|command-code)
    engine="$worker"; [[ "$worker" == "command-code" ]] && engine="commandcode"
    wt="${PROACTIVE_WT:-/workspace/${engine}-cron-wt}"
    extra=()
    [[ "${1:-}" == "--now" ]] && extra+=(--proactive-now)
    exec /usr/bin/python3 "$here/agent_loop.py" --engine "$engine" --repo "$wt" "${extra[@]}"
    ;;
  muse)
    cd "$repo"
    git pull -q --rebase --autostash origin main || true
    if [[ "${1:-}" == "--done" ]]; then
      exec python3 team/scripts/proactive_pick.py --worker muse --done "${2:?task id}" --proof "${3:?proof}" --push --author Muse
    fi
    if [[ "${1:-}" != "--claim" ]]; then
      cutoff=$(date -d '3 days ago' +%m%d 2>/dev/null || date -v-3d +%m%d)
      open=$(grep -nE '^\s*[-*] \[ \] @muse T[0-9]{4}' team/inbox/muse.md | awk -v c="$cutoff" '{ if (match($0, /T[0-9]{4}/)) { id=substr($0, RSTART+1, 4); if (id >= c) print } }' | tail -n 1 || true)
      if [[ -n "$open" ]]; then echo "INBOX-FIRST: $open"; exit 0; fi
    fi
    exec python3 team/scripts/proactive_pick.py --worker muse --claim --push --author Muse
    ;;
  pickle|pally) echo "RULE ROUTE-TO: never route to $worker" >&2; exit 2 ;;
  *) echo "unknown worker $worker" >&2; exit 2 ;;
esac
