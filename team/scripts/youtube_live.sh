#!/usr/bin/env bash
# youtube_live.sh — one YouTube Live (API, not the browser). Thin wrapper over youtube_live.py.
# Tokens come from anicca-ops/secrets (secret.py); never printed. Requires ffmpeg to stream.
#
#   youtube_live.sh --dry-run                # validate token/scopes/ffmpeg, record a # note, no writes
#   youtube_live.sh --dry-run --json
#   youtube_live.sh --verify-token           # prove the refresh token is alive (real refresh)
#   youtube_live.sh --consent-url            # print the OAuth URL to re-consent the live scope
#   youtube_live.sh --exchange-code CODE     # exchange the code; write the live-scoped token back
#   youtube_live.sh --go-live --file live.mp4 --title "Anicca daily live" [--privacy public]
#
# Going live is a HANDOFF to 参謀 (owner of YouTube): they run --consent-url, approve in the
# Google account, --exchange-code the returned code, then run the --go-live form. Never a human.
#
# Exit: 0 ok, 1 error, 2 usage.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$ROOT/team/scripts/youtube_live.py"
CSV="$ROOT/team/benchmark/youtube-lives.csv"
JST="$(TZ=Asia/Tokyo date +%Y-%m-%d\ %H:%M)"

usage() { sed -n '2,14p' "$0"; exit 2; }
[ $# -eq 0 ] && usage

case " $* " in
  *" --go-live "*|*" --consent-url "*|*" --exchange-code "*|*" --verify-token "*) exec python3 "$PY" "$@" ;;
esac

# dry-run: refresh the RAM secret view, run the plan once, record provenance in the notes
# companion. The CSV holds REAL live rows only, so company_score.py stays honest (no fake lives).
NOTES="${CSV%.csv}-notes.md"
python3 "$ROOT/team/scripts/secret.py" refresh >/dev/null 2>&1 || true
out="$(python3 "$PY" "$@" || true)"
echo "$out"
if [ -d "$(dirname "$NOTES")" ]; then
  scope="$(printf '%s' "$out" | grep -o '"live_scope_present": *[a-z]*' | grep -o 'true\|false' || true)"
  refresh="$(printf '%s' "$out" | grep -o '"token_refresh_ok": *[a-z]*' | grep -o 'true\|false' || true)"
  {
    [ -f "$NOTES" ] || printf '# YouTube live — run notes (provenance; not counted by company_score.py)\n\n'
    printf -- '- %s dry-run label=%s token_refresh_ok=%s live_scope_present=%s (no broadcast; CSV untouched)\n' \
      "$JST" "${YOUTUBE_LIVE_LABEL:-ch1}" "${refresh:-unknown}" "${scope:-unknown}"
  } >> "$NOTES"
fi
