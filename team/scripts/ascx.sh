#!/usr/bin/env bash
# asc CLI (asccli.sh) wrapper with Anicca's App Store Connect API key. Usage: ascx.sh apps list
set -a; . /dev/shm/anicca-secrets/asc.env >/dev/null 2>&1; set +a
export ASC_PRIVATE_KEY_PATH=/dev/shm/anicca-secrets/AuthKey_646Y27MJ8C.p8 ASC_BYPASS_KEYCHAIN=1
exec "${HOME}/.local/bin/asc" "$@"
