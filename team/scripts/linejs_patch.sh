#!/usr/bin/env bash
# Pin the box linejs QR/PIN retry patch (see team/line/ACCESS.md).
# Stock linejs dies after ~1 attempt (QR status=410); we need maxCount=6, intervalSec=25.
# Idempotent: safe to re-run after any `npm i -g @evex-dev/linejs-cli` upgrade.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PATTERN='checkQrCodeVerified\|checkPinCodeVerified'
if [ -z "${LINEJS_DIST:-}" ]; then
  if command -v npm >/dev/null 2>&1; then
    LINEJS_DIST="$(npm root -g)/@evex-dev/linejs-cli/node_modules/@evex-dev/linejs/dist"
  else
    LINEJS_DIST="$HOME/.local/lib/node_modules/@evex-dev/linejs-cli/node_modules/@evex-dev/linejs/dist"
  fi
fi
DIST="$LINEJS_DIST"

base="$(ls "$DIST"/base-*.mjs 2>/dev/null | head -1 || true)"
if [ -z "$base" ]; then
  echo "linejs_patch: no base-*.mjs under $DIST (is @evex-dev/linejs-cli installed?)" >&2
  exit 2
fi
[ -f "$base.orig" ] || cp "$base" "$base.orig"

# Replace the two defaults only on the lines that still carry the stock values.
sed -i -E 's/(async checkQrCodeVerified\(qrcode, maxCount = )1(, intervalSec = )30/\16\225/; s/(async checkPinCodeVerified\(qrcode, maxCount = )1(, intervalSec = )30/\16\225/' "$base"

echo "linejs_patch: patched $base"
grep -aoE '(checkQrCodeVerified|checkPinCodeVerified)\(qrcode, maxCount = [0-9]+, intervalSec = [0-9]+' "$base"
