#!/usr/bin/env python3
"""audio_gate.py — deterministic pre-publish audio gate for video files.

Rule (company standard, 2026-11-28): a video with no audio stream, or whose
mean_volume is at or below -91.0 dB (digital silence measures exactly
-91.0 dB with ffmpeg volumedetect), is SILENT and must never be published
or reserved for publication. Silent videos are prohibited; the winner
format (I am experience demos) is hook + music.

Usage:
    python3 audio_gate.py <file.mp4> [more.mp4 ...]
    python3 audio_gate.py --quiet <file.mp4> ...   # only failures printed

Exit code: 0 if every file passes, 1 if any file fails or cannot be probed.
Output per file: PASS|FAIL  mean_volume=<dB|NO_AUDIO_STREAM|-inf>  <path>
"""
import json
import re
import subprocess
import sys

SILENCE_THRESHOLD_DB = -91.0


def probe_audio_streams(path: str):
    """Return list of audio stream dicts, or None on probe error."""
    try:
        out = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "a",
                "-show_entries", "stream=index,codec_name",
                "-of", "json", path,
            ],
            capture_output=True, text=True, timeout=120,
        )
    except Exception:
        return None
    if out.returncode != 0:
        return None
    try:
        data = json.loads(out.stdout or "{}")
    except json.JSONDecodeError:
        return None
    return data.get("streams", [])


def mean_volume_db(path: str):
    """Return mean_volume in dB as float; float('-inf') for pure silence;
    None if measurement failed."""
    try:
        out = subprocess.run(
            ["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "/dev/null"],
            capture_output=True, text=True, timeout=600,
        )
    except Exception:
        return None
    text = out.stderr or ""
    m = re.search(r"mean_volume:\s*(-inf|-\d+(?:\.\d+)?|\d+(?:\.\d+)?)\s*dB", text)
    if not m:
        return None
    raw = m.group(1)
    if raw == "-inf":
        return float("-inf")
    return float(raw)


def check(path: str):
    """Return (ok: bool, detail: str)."""
    streams = probe_audio_streams(path)
    if streams is None:
        return False, "PROBE_ERROR"
    if len(streams) == 0:
        return False, "NO_AUDIO_STREAM"
    mean = mean_volume_db(path)
    if mean is None:
        return False, "MEASURE_ERROR"
    if mean == float("-inf"):
        return False, "mean_volume=-inf"
    if mean <= SILENCE_THRESHOLD_DB:
        return False, f"mean_volume={mean:.1f} dB"
    return True, f"mean_volume={mean:.1f} dB"


def main(argv):
    quiet = False
    files = []
    for a in argv[1:]:
        if a == "--quiet":
            quiet = True
        else:
            files.append(a)
    if not files:
        print("usage: audio_gate.py [--quiet] <file.mp4> [...]", file=sys.stderr)
        return 2
    all_ok = True
    for path in files:
        ok, detail = check(path)
        if not ok:
            all_ok = False
            print(f"FAIL {detail} | {path}")
        elif not quiet:
            print(f"PASS {detail} | {path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
