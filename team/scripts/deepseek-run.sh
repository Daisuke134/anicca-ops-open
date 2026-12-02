#!/usr/bin/env bash
# deepseek-run.sh — run ONE bounded, NON-SECRET task on DeepSeek V4.1 Flash via the OpenCode free Zen tier.
# RULE DEEPSEEK-FLASH-LANE (成田さん t4765u-t4767u). No API key, no paid tokens, no Codex.
# Usage: team/scripts/deepseek-run.sh <task-file> <result-file> [total_budget_sec=600]
# Model: opencode/deepseek-v4.1-flash-free (override OC_MODEL only to another *-free model). Source: https://opencode.ai/docs/zen/
# Must use --format json: plain `opencode run` can hang without a TTY (measured 2026-12-02 17:1x JST).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; repo="$(cd "$here/../.." && pwd)"
task="${1:?task file}"; out="${2:?result file}"; tmo="${3:-${DS_TIMEOUT:-600}}"
model="${OC_MODEL:-opencode/deepseek-v4.1-flash-free}"
case "$model" in *-free) ;; *) echo "deepseek-run: only *-free models allowed (no pay-per-token)" >&2; exit 5;; esac
[ -r "$task" ] || { echo "deepseek-run: task file not readable: $task" >&2; exit 2; }
if grep -Eq '(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|AGE-SECRET-KEY-|password[[:space:]]*[:=])' "$task"; then
  echo "deepseek-run: task looks like it contains a secret; refusing" >&2; exit 4; fi
raw="$(mktemp)"; t0=$(date +%s)
wd="$(mktemp -d)"; cd "$wd"   # text-in/text-out worker: empty --dir (a 1.4G repo as --dir stalled opencode, measured)
# The free tier throttles: most calls end in "Free usage limit reached" and opencode then retries forever (measured 2026-12-02: ~1 success in 6 tries/30s).
# So: short per-attempt timeout, success = a "text" event, retry until the overall budget is spent.
status=FAIL; tries=0
while [ $(( $(date +%s) - t0 )) -lt "$tmo" ]; do
  tries=$((tries+1))
  PWD="$wd" timeout -k 3 "${DS_ATTEMPT_TIMEOUT:-60}" opencode run --dir "$wd" -m "$model" --format json "$(cat "$task")" >"$raw" 2>&1 </dev/null || true
  if python3 - "$raw" "$out" <<'PY'
import json,sys
parts=[]
for line in open(sys.argv[1],errors="replace"):
    try: o=json.loads(line)
    except Exception: continue
    if isinstance(o,dict) and o.get("type")=="text":
        t=(o.get("part") or {}).get("text")
        if isinstance(t,str) and t.strip(): parts.append(t)
if not parts: sys.exit(1)
open(sys.argv[2],"w").write("\n".join(parts).strip()+"\n")
PY
  then status=OK; break; fi
  sleep "${DS_RETRY_SLEEP:-15}"
done
secs=$(( $(date +%s) - t0 ))
mkdir -p "$repo/team/state"; log="$repo/team/state/deepseek-worker-log.md"
[ -f "$log" ] || printf '# DeepSeek V4.1 Flash (OpenCode free) worker log\n\n| time (JST) | agent | model | task | status | secs | tries |\n|---|---|---|---|---|---|---|\n' > "$log"
echo "| $(TZ=Asia/Tokyo date '+%F %H:%M') | ${DS_AGENT:-${AGENT_NAME:-unknown}} | $model | $(basename "$task") | $status | $secs | $tries |" >> "$log"
if [ "$status" != OK ]; then rm -rf "$raw" "$wd"; echo "deepseek-run: FAIL (free limit/timeout/no text) after ${secs}s / ${tries} tries" >&2; exit 1; fi
rm -rf "$raw" "$wd"; echo "deepseek-run: OK -> $out (${secs}s, ${tries} tries)"
