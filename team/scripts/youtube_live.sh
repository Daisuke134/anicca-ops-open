#!/usr/bin/env bash
# youtube_live.sh — one YouTube Live (API, not the browser). Thin wrapper over youtube_live.py.
# Tokens come from anicca-ops/secrets (secret.py); never printed. Requires ffmpeg to stream.
#
#   youtube_live.sh --dry-run                # validate token/scopes/ffmpeg, record a # note, no writes
#   youtube_live.sh --dry-run --json
#   youtube_live.sh --go-live --file live.mp4 --title "Anicca daily live" [--privacy public]
#
# Going live is a HANDOFF to 参謀 (owner of YouTube): they re-consent the OAuth token with the
# youtube scope, then run the --go-live form below. This script never asks a human to do it.
#
# Exit: 0 ok, 1 error, 2 usage.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$ROOT/team/scripts/youtube_live.py"
CSV="$ROOT/team/benchmark/youtube-lives.csv"
JST="$(TZ=Asia/Tokyo date +%Y-%m-%d\ %H:%M)"

usage() { sed -n '2,12p' "$0"; exit 2; }
[ $# -eq 0 ] && usage

case " $* " in
  *" --go-live "*) exec python3 "$PY" "$@" ;;          # real run: handoff output only
esac

# dry-run: refresh the RAM secret view, run the plan once, record provenance in the notes
# companion. The CSV holds REAL live rows only, so company_score.py stays honest (no fake lives).
NOTES="${CSV%.csv}-notes.md"
python3 "$ROOT/team/scripts/secret.py" refresh >/dev/null 2>&1 || true
out="$(python3 "$PY" "$@" || true)"
echo "$out"
if [ -d "$(dirname "$NOTES")" ]; then
  scope="$(printf '%s' "$out" | grep -o '"live_scope_present": *[a-z]*' | grep -o 'true\|false' || true)"
  {
    [ -f "$NOTES" ] || printf '# YouTube live — run notes (provenance; not counted by company_score.py)\n\n'
    printf -- '- %s dry-run label=%s live_scope_present=%s (no broadcast; CSV untouched)\n' \
      "$JST" "${YOUTUBE_LIVE_LABEL:-ch1}" "${scope:-unknown}"
  } >> "$NOTES"
fi
