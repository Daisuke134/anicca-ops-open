#!/usr/bin/env bash
# Load worker env without printing values. Usage: source team/scripts/load-worker-env.sh
# Source of truth: Daisuke134/anicca-ops secrets/credentials.sops.json (THE ONE FILE, SOPS+age), via team/scripts/secret.py.
# RULE SUBSCRIPTION-FIRST: Command Code runs on the GOAT plan CLI login (~/.commandcode/auth.json, entry "command-code"),
# never on COMMAND_CODE_API_KEY. If the login file is missing it is restored from the one file.
_ws="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/secret.py"
if [ -r "$_ws" ]; then
  _we=$(SECRETS_NO_SYNC=${SECRETS_NO_SYNC:-1} python3 "$_ws" get worker-env.sh 2>/dev/null) && eval "$_we"
  if [ ! -s "$HOME/.commandcode/auth.json" ]; then
    mkdir -p "$HOME/.commandcode" && ( umask 077; SECRETS_NO_SYNC=${SECRETS_NO_SYNC:-1} python3 "$_ws" get command-code > "$HOME/.commandcode/auth.json.tmp" 2>/dev/null ) \
      && mv -f "$HOME/.commandcode/auth.json.tmp" "$HOME/.commandcode/auth.json" || rm -f "$HOME/.commandcode/auth.json.tmp"
  fi
fi
[ -s "$HOME/.commandcode/auth.json" ] && unset COMMAND_CODE_API_KEY CMD_API_KEY
unset _ws _we
