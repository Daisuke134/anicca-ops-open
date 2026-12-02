#!/usr/bin/env bash
# RULE NO-LOCAL-ONLY: commit safe dirty work (no secrets) onto backup branches and
# push any HEAD that is not already on GitHub. Safe to run hourly (flocked).
# Usage: team/scripts/local_only_push.sh [/workspace] [maxdepth]
set -euo pipefail
ROOT="${1:-/workspace}"
DEPTH="${2:-4}"
DATE_TAG="${LOCAL_ONLY_DATE:-$(TZ=Asia/Tokyo date +%F)}"
LOG="${LOCAL_ONLY_LOG:-/workspace/logs/local-only-push.log}"
LOCK="${LOCAL_ONLY_LOCK:-/tmp/local-only-push.lock}"
mkdir -p "$(dirname "$LOG")"
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "local_only_push: another run holds $LOCK" | tee -a "$LOG"
  exit 0
fi
PY="$(cd "$(dirname "$0")" && pwd)/local_only_push.py"
exec /usr/bin/python3 "$PY" --root "$ROOT" --depth "$DEPTH" --date-tag "$DATE_TAG" --log "$LOG"
