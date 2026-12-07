#!/usr/bin/env bash
# Contract test for `publish_team.sh --check` (T1208-0230-PUBLISH-TEAM-BOARD).
# The public /open/team board sat 43h stale because the box `scheduler` daemon that
# ran the 3-hourly publisher died 2026-11-06 and nothing measured staleness. The
# --check mode makes "the board is stale" a one-command signal (exit 1) for any
# health loop. This pins: FRESH on a recent built_at, STALE/exit 1 on an old one,
# and STALE/exit 1 when built_at is missing/unparseable (never a silent pass).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
P="$HERE/open/publish_team.sh"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail(){ echo "FAIL $*" >&2; exit 1; }

now_jst() { TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M JST'; }
old_jst() { TZ=Asia/Tokyo date -d '5 hours ago' '+%Y-%m-%d %H:%M JST' 2>/dev/null || TZ=Asia/Tokyo date -v-5H '+%Y-%m-%d %H:%M JST'; }

# 1. Fresh board (now) -> exit 0, prints FRESH
printf '{"built_at":"%s"}' "$(now_jst)" > "$TMP/fresh.json"
out=$(TEAM_BOARD_URL="file://$TMP/fresh.json" TEAM_BOARD_MAX_AGE_H=2 bash "$P" --check); rc=$?
[ "$rc" = 0 ] || fail "fresh should exit 0 (rc=$rc)"
printf '%s' "$out" | grep -q 'check FRESH' || fail "fresh should print FRESH: $out"
echo "PASS fresh-exit0"

# 2. Old board (5h ago) -> exit 1, prints STALE
printf '{"built_at":"%s"}' "$(old_jst)" > "$TMP/old.json"
set +e
out=$(TEAM_BOARD_URL="file://$TMP/old.json" TEAM_BOARD_MAX_AGE_H=2 bash "$P" --check); rc=$?
set -e
[ "$rc" = 1 ] || fail "stale should exit 1 (rc=$rc)"
printf '%s' "$out" | grep -q 'check STALE' || fail "stale should print STALE: $out"
echo "PASS stale-exit1"

# 3. Unparseable/missing built_at -> exit 1 (a broken board must not read as fresh)
printf '{"built_at":"not-a-date"}' > "$TMP/bad.json"
set +e
TEAM_BOARD_URL="file://$TMP/bad.json" bash "$P" --check >/dev/null 2>&1; rc=$?
set -e
[ "$rc" = 1 ] || fail "unparseable built_at should exit 1 (rc=$rc)"
echo "PASS unparseable-exit1"

# 4. Max-age threshold is honoured (0.5h-old board fails under max_h=0.1)
printf '{"built_at":"%s"}' "$(TZ=Asia/Tokyo date -d '1 hour ago' '+%Y-%m-%d %H:%M JST' 2>/dev/null || TZ=Asia/Tokyo date -v-1H '+%Y-%m-%d %H:%M JST')" > "$TMP/h1.json"
set +e
TEAM_BOARD_URL="file://$TMP/h1.json" TEAM_BOARD_MAX_AGE_H=0.1 bash "$P" --check >/dev/null 2>&1; rc=$?
set -e
[ "$rc" = 1 ] || fail "1h-old under max 0.1h should exit 1 (rc=$rc)"
echo "PASS threshold-honoured"

echo "ALL PASS: publish_team.sh --check"
