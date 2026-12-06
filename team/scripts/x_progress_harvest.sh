#!/usr/bin/env bash
# x_progress_harvest.sh [hours=3]: collect the last N hours of company progress for @diceai0 posts.
# Writes marketing/x-progress-drafts/harvest/<YYYYMMDD-HH>.md (local /workspace/marketing and repo copy) and prints the local path.
# Read only. Never posts. Run it first in every @diceai0 posting run (08:00-01:00 JST), then post the top item that has a visual.
set -u
H="${1:-3}"
D="$(cd "$(dirname "$0")" && pwd)"
HARVEST_HOURS="$H" python3 "$D/x_progress_harvest.py" "$H"
