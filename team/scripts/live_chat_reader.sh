#!/usr/bin/env bash
# live_chat_reader.sh - loop that appends live-chat messages to team/state/live-chat-log.jsonl.
# Thin wrapper over live_chat_reader.py. Reads Twitch (stdlib IRC anon), TwitCasting (HTTP
# comment API), Kick (best-effort, needs app token + websocket-client).
#
#   live_chat_reader.sh --selftest
#   live_chat_reader.sh --twitch-channel anicca --loop --interval 5
#   live_chat_reader.sh --once --twitcasting-movie-id 123456789
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
exec python3 "$ROOT/team/scripts/live_chat_reader.py" "$@"
