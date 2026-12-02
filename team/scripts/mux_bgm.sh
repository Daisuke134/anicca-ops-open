#!/bin/bash
# mux_bgm.sh — attach the standard BGM track to a video that has no music.
#
# Standard BGM: ~/workspace/video-editing/anicca-demo/public/bgm.mp3
# (the same track the DEMO-3..11 packs use; DEMO standard mean_volume ≈ -19.7 dB
# when it is the only track).
#
# Usage:
#   mux_bgm.sh <input.mp4> <output.mp4> [--under]
# Default mode: input has NO audio stream -> BGM becomes the audio track.
# --under mode: input has narration -> BGM is mixed underneath at low volume.
set -euo pipefail
IN="$1"
OUT="$2"
MODE="${3:-}"
BGM=~/workspace/video-editing/anicca-demo/public/bgm.mp3
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")
if [ "$MODE" = "--under" ]; then
  ffmpeg -y -v error -i "$IN" -stream_loop -1 -i "$BGM" \
    -filter_complex "[1:a]volume=0.12,afade=t=out:st=$(python3 -c "print(max(0,float('$DUR')-2))"):d=2[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=0[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -shortest "$OUT"
else
  ffmpeg -y -v error -i "$IN" -stream_loop -1 -i "$BGM" \
    -map 0:v -map 1:a -c:v copy -c:a aac -shortest "$OUT"
fi
echo "muxed: $OUT"
