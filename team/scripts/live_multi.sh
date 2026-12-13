#!/usr/bin/env bash
# live_multi.sh - one ffmpeg RTMP fan-out for the daily live queue (T1213-1130-LIVE-RTMP-MULTI).
# Thin wrapper over live_multi.py. Feeds team/distribution/live-queue.json to Twitch / Kick /
# TwitCasting / own Cloudflare Stream. Stream keys come from the ONE store via secret.py; never printed.
#
#   live_multi.sh --dry-run                      # print the ffmpeg plan per platform, 0 network
#   live_multi.sh --go                           # stream to every platform that has a key
#   live_multi.sh --go --platforms twitch,kick   # subset
#   live_multi.sh --test-sink srt://127.0.0.1:9000 --duration 5 --go   # local proof
#
# Going publicly live needs the platform stream key in the store first:
#   python3 team/scripts/secret.py set twitch stream_key -        (value on stdin)
#   python3 team/scripts/secret.py set kick stream_key -          (+ rtmp_url from Creator Dashboard)
#   python3 team/scripts/secret.py set twitcasting stream_key -   (+ rtmp_url from Get RTMP Url API)
#   python3 team/scripts/secret.py set cloudflare-stream stream_key -  (+ rtmp_url from the live input)
# Whoever holds the platform account runs the --go form. Never a human step per RULE NO-HUMAN-DELIVERY.
#
# Exit: 0 ok, 2 usage, 3 no stream key, 4 a platform failed, 5 item/media missing.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
exec python3 "$ROOT/team/scripts/live_multi.py" "$@"
