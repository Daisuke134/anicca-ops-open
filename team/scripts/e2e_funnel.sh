#!/usr/bin/env bash
# Anicca public-funnel E2E (e2e.com framework), locator-only, $0.
#
# Why this script exists: this box runs with NODE_ENV=production, so a plain
# `npm ci` silently omits devDependencies and leaves no node_modules — the
# first measured run wasted a cycle on exactly that. `--include=dev` forces
# them in. Nothing here calls a model, needs a login, or spends money.
#
# Usage: bash team/scripts/e2e_funnel.sh [--skip-install]
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../e2e/anicca-funnel" && pwd)"
cd "$DIR"

if [[ "${1:-}" != "--skip-install" ]]; then
  npm ci --include=dev --no-audit --no-fund
fi

if ! npx --no-install e2e --version >/dev/null 2>&1; then
  echo "e2e CLI not found after install; run: npm ci --include=dev" >&2
  exit 2
fi

npx e2e doctor || true
exec npx e2e run "$@"
