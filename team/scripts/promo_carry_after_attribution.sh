#!/usr/bin/env bash
# Promo-carry watch after an attribution-daily growth read (anicca-ops#1314,
# T1207-1045-PROMO-CARRY). zero-LLM, detect-only: it never writes App Store
# Connect (参謀 is the single ASC writer). On a carry regression (a promo text
# shipped within the last 14 days that a new live version dropped and did not
# re-ship) it appends one team/BLOCKERS.md row and exits 1.
#
# Call this at the end of the growth loop's attribution-daily step, or from the
# box cron line in team/state/box-worker-crontab.txt. Usage:
#   bash team/scripts/promo_carry_after_attribution.sh [repo-root]
set -uo pipefail
ROOT="${1:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$ROOT" || exit 2
exec python3 team/scripts/promo_carry_check.py \
  --root "$ROOT" \
  --blockers-file team/BLOCKERS.md
