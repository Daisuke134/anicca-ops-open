#!/usr/bin/env bash
# gh-preflight.sh — check GitHub auth for Daisuke134/anicca-ops. Never prints secret values.
# Usage: bash /workspace/team/scripts/gh-preflight.sh
# Exit: 0 PASS · 1 FAIL (401/403/expired/missing/bad extraction) · 2 unexpected error
set -euo pipefail
REPO=${GH_PREFLIGHT_REPO:-Daisuke134/anicca-ops}
TOKEN_FILE=${GH_TOKEN_FILE:-$(SECRETS_NO_SYNC=1 bash "$(cd "$(dirname "$0")" && git rev-parse --show-toplevel)/team/scripts/secrets_pull.sh" macmini-openai-symphony-github 2>/dev/null)}  # RULE ONE-SECRET-STORE: decrypted from anicca-ops/secrets

fail(){ echo "gh-preflight: FAIL  $*" >&2; exit 1; }
err(){ echo "gh-preflight: FAIL  $*" >&2; exit 2; }

if [ ! -r "$TOKEN_FILE" ]; then
  fail "token file missing or unreadable: $TOKEN_FILE  — do not retry this path. Switch to the cursor-github MCP connector or another working path this run."
fi

# The file is JSON with a "token" field (or a raw single-line token). Never use $(cat FILE) as the token.
T=$(python3 -c '
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
raw=p.read_text().strip()
if raw.startswith("{"):
    v=json.loads(raw).get("token","")
    if not v:
        sys.stderr.write("gh-preflight: FAIL  JSON has no token field\n")
        sys.exit(1)
    print(v)
elif raw.startswith("gh") or raw.startswith("github_pat_"):
    print(raw.splitlines()[0])
else:
    sys.stderr.write("gh-preflight: FAIL  file is not JSON.token and not a raw token (do not cat this file into Authorization)\n")
    sys.exit(1)
' "$TOKEN_FILE") || fail "could not extract token from $TOKEN_FILE (file is JSON; use the token field, never cat the file). Do not retry this file."

body=$(mktemp)
trap 'rm -f "$body"' EXIT
# header via env in curl, not printed
code=$(curl -sS -m 20 -o "$body" -w "%{http_code}"   -H "Authorization: token ${T}"   -H "User-Agent: anicca-gh-preflight"   -H "Accept: application/vnd.github+json"   "https://api.github.com/repos/${REPO}" || true)

# drop any chance of token in shell history of this var
unset T

case "$code" in
  200)
    echo "gh-preflight: PASS  http=200 repo=${REPO}  (extracted JSON token field from ${TOKEN_FILE})"
    exit 0
    ;;
  401|403)
    fail "http=${code} auth error for ${REPO} using ${TOKEN_FILE}. Token expired, revoked, or this path is wrong. Do NOT retry the same file. Switch this run to the cursor-github MCP connector (agents) or the Mac mini gh path (team/ops-mirror, marketing/repo_push_macmini.py). Record the switch in team/ACCESS-INDEX.md (paths only, no values)."
    ;;
  000|"")
    err "no HTTP status (network?). Not an auth pass. Retry once only if the network is the suspect; do not treat this as success."
    ;;
  *)
    fail "http=${code} for ${REPO}. Not a pass. Do not report success."
    ;;
esac
