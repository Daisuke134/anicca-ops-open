#!/usr/bin/env bash
# publish_company_score.sh — compute the company scorecard and publish it to the
# open dashboard (aniccaai.com/open/company-score.json, repo anicca-products
# apps/landing/public/open/). Uses the GitHub contents API directly, so it works
# while GitHub Actions is blocked by billing. Token never printed.
set -euo pipefail
OPS=${ANICCA_OPS_REPO:-$(cd "$(dirname "$0")/../.." && pwd)}
TOKEN_FILE=${GH_TOKEN_FILE:-$(SECRETS_NO_SYNC=1 bash "$(cd "$(dirname "$0")" && git rev-parse --show-toplevel)/team/scripts/secrets_pull.sh" macmini-openai-symphony-github 2>/dev/null)}  # RULE ONE-SECRET-STORE: decrypted from anicca-ops/secrets
OUT=${1:-/tmp/company-score.json}
python3 "$OPS/team/scripts/company_score.py" --out "$OUT" >/dev/null
python3 - "$OUT" "$TOKEN_FILE" <<'PY'
import base64, json, os, sys, urllib.request, urllib.error
out, tf = sys.argv[1], sys.argv[2]
tok = os.environ.get("GH_TOKEN") or json.load(open(tf))["token"]
url = "https://api.github.com/repos/Daisuke134/anicca-products/contents/apps/landing/public/open/company-score.json"
h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "anicca-company-score"}
sha = None
try:
    with urllib.request.urlopen(urllib.request.Request(url + "?ref=main", headers=h), timeout=30) as r:
        sha = json.load(r)["sha"]
except urllib.error.HTTPError as e:
    if e.code != 404:
        sys.exit(f"get failed {e.code}")
data = open(out, "rb").read()
d = json.loads(data)
body = {"message": f"open: company-score {d['overall']} ({d['generated_at']})", "content": base64.b64encode(data).decode(), "branch": "main"}
if sha:
    body["sha"] = sha
req = urllib.request.Request(url, data=json.dumps(body).encode(), method="PUT", headers={**h, "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
        print(f"PUBLISHED overall={d['overall']} commit={res['commit']['sha'][:8]}")
except urllib.error.HTTPError as e:
    sys.exit(f"put failed {e.code} {e.read().decode()[:300].replace(tok,'***')}")
PY
