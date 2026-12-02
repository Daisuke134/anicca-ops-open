#!/usr/bin/env bash
# Install the pinned LINE CLI used by the STUDIO CHERIE loop, on any machine.
# From a clone of Daisuke134/anicca-ops:  bash team/scripts/install_linejs.sh
# Pins: @evex-dev/linejs-cli@0.1.6 (pulls @evex-dev/linejs@3.6.12). Then applies
# team/scripts/linejs_patch.sh (QR/PIN retry). Idempotent.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CLI_VER="${LINEJS_CLI_VERSION:-0.1.6}"
PREFIX="${NPM_CONFIG_PREFIX:-$HOME/.local}"
export NPM_CONFIG_PREFIX="$PREFIX"
export PATH="$PREFIX/bin:$PATH"
if ! command -v npm >/dev/null 2>&1; then
  echo "install_linejs: npm is required" >&2
  exit 2
fi
npm i -g "@evex-dev/linejs-cli@${CLI_VER}"
# Patch looks up dist via npm root -g (override LINEJS_DIST if needed).
LINEJS_DIST="${LINEJS_DIST:-$(npm root -g)/@evex-dev/linejs-cli/node_modules/@evex-dev/linejs/dist}"
export LINEJS_DIST
bash "$ROOT/team/scripts/linejs_patch.sh"
echo "install_linejs: line=$(command -v line) version=$(line --version 2>/dev/null || echo unknown) (want ${CLI_VER})"
