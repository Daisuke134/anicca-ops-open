#!/usr/bin/env bash
# Ask the Anicca company brain (brain/ in anicca-ops) a question.
# Engine: GBrain (github.com/garrytan/gbrain, MIT, keyless PGLite, free).
# Fallback when GBrain cannot be installed: ripgrep over brain/.
# Usage: team/scripts/brain_query.sh "what is Anicca, numbers for a pitch" [--limit N]
#        team/scripts/brain_query.sh --sync        # re-import brain/ only
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
BRAIN_DIR="$REPO/brain"
export GBRAIN_HOME="${GBRAIN_HOME:-$HOME/.anicca-brain}"
export PATH="$HOME/.bun/bin:$PATH"
LIMIT=8
Q=""
SYNC_ONLY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --limit) LIMIT="$2"; shift 2;;
    --sync) SYNC_ONLY=1; shift;;
    *) Q="${Q:+$Q }$1"; shift;;
  esac
done

have_gbrain() {
  command -v gbrain >/dev/null 2>&1 && return 0
  command -v bun >/dev/null 2>&1 || return 1
  bun install -g github:garrytan/gbrain#stable >/dev/null 2>&1 || return 1
  command -v gbrain >/dev/null 2>&1
}

if have_gbrain; then
  mkdir -p "$GBRAIN_HOME"
  if [ ! -f "$GBRAIN_HOME/.gbrain/config.json" ]; then
    gbrain init --pglite --no-embedding --non-interactive >/dev/null 2>&1 || gbrain init --pglite --non-interactive >/dev/null 2>&1
  fi
  gbrain import "$BRAIN_DIR" --no-embed --allow-noncanonical-root >/dev/null 2>&1 || gbrain import "$BRAIN_DIR" --no-embed >/dev/null
  [ "$SYNC_ONLY" = 1 ] && { echo "brain synced into GBrain at $GBRAIN_HOME"; exit 0; }
  [ -n "$Q" ] || { echo "usage: $0 \"question\"" >&2; exit 64; }
  echo "# brain answer (GBrain keyword search over brain/, GBRAIN_HOME=$GBRAIN_HOME)"
  OUT="$(gbrain query "$Q" --limit "$LIMIT" --snippet-chars 400 2>/dev/null || gbrain search "$Q")"
  echo "$OUT"
  TOP="$(echo "$OUT" | sed -n 's/^\[[0-9.]*\] \([^ ]*\) --.*/\1/p' | head -1)"
  if [ -n "$TOP" ]; then
    echo; echo "# top page: brain/$TOP.md (first 45 lines)"
    gbrain get "$TOP" 2>/dev/null | sed -n '1,45p'
  fi
else
  [ -n "$Q" ] || { echo "usage: $0 \"question\"" >&2; exit 64; }
  echo "# brain answer (fallback: ripgrep over brain/; install bun for GBrain)"
  PAT="$(echo "$Q" | tr -cs '[:alnum:]' '\n' | awk 'length>3' | paste -sd'|' -)"
  rg -i -n -m 3 --type md "${PAT:-$Q}" "$BRAIN_DIR" | head -n $((LIMIT*3))
fi
echo
echo "# start pages: brain/HOME.md -> brain/numbers/pitch-snapshot.md (numbers) -> brain/company/one-liner.md"
