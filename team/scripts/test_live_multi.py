#!/usr/bin/env python3
"""Offline contract tests for live_multi.py (T1213-1130-LIVE-RTMP-MULTI).

Run: python3 -m pytest team/scripts/test_live_multi.py -q
No network, no ffmpeg process, no secret reads.
"""
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "live_multi", Path(__file__).resolve().parent / "live_multi.py"
)
lm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lm)


def q(*items):
    return {"items": list(items)}


def test_pick_item_earliest_queued():
    queue = q(
        {"id": "b", "status": "queued", "due_jst": "2026-12-12 08:00"},
        {"id": "a", "status": "queued", "due_jst": "2026-12-10 08:00"},
        {"id": "c", "status": "done", "due_jst": "2026-12-09 08:00"},
    )
    assert lm.pick_item(queue)["id"] == "a"


def test_pick_item_by_id():
    queue = q({"id": "x", "status": "done"}, {"id": "y", "status": "queued"})
    assert lm.pick_item(queue, "x")["id"] == "x"


def test_pick_item_missing_raises():
    with pytest.raises(SystemExit):
        lm.pick_item(q({"id": "a", "status": "queued"}), "nope")


def test_pick_item_none_queued_raises():
    with pytest.raises(SystemExit):
        lm.pick_item(q({"id": "a", "status": "done"}))


def test_resolve_url_twitch_default():
    url = lm.resolve_url("twitch", "live_ABC", None)
    assert url == "rtmp://live.twitch.tv/app/live_ABC"


def test_resolve_url_cloudflare_default():
    url = lm.resolve_url("cloudflare", "KEY", None)
    assert url == "rtmps://live.cloudflare.com:443/live/KEY"


def test_resolve_url_explicit_rtmp_url_no_trailing_slash():
    url = lm.resolve_url("twitcasting", "k", "rtmp://example.tv/app")
    assert url == "rtmp://example.tv/app/k"


def test_resolve_url_twitcasting_without_key_base_is_none():
    assert lm.resolve_url("twitcasting", "k", None) is None


def test_muxer_for_schemes():
    assert lm.muxer_for("srt://127.0.0.1:9000") == "mpegts"
    assert lm.muxer_for("rtmp://live.twitch.tv/app/x") == "flv"
    assert lm.muxer_for("rtmps://live.cloudflare.com/live/x") == "flv"


def test_build_cmd_has_loop_duration_and_flv():
    cmd = lm.build_ffmpeg_cmd("m.mp4", "rtmp://h/app/k", "standard", 5, "flv")
    assert "-stream_loop" in cmd and cmd[cmd.index("-stream_loop") + 1] == "-1"
    assert cmd[cmd.index("-t") + 1] == "5"
    assert cmd[cmd.index("-f") + 1] == "flv"
    assert cmd[-1] == "rtmp://h/app/k"
    assert "-re" in cmd


def test_low_profile_is_lower_bitrate_than_standard():
    std = lm.PROFILES["standard"]
    low = lm.PROFILES["low"]
    assert std[std.index("-b:v") + 1] == "2500k"
    assert low[low.index("-b:v") + 1] == "800k"


def test_mask_hides_stream_key():
    cmd = lm.build_ffmpeg_cmd("m.mp4", "rtmp://live.twitch.tv/app/SECRETKEY123", "standard", 5, "flv")
    masked = lm.mask_cmd(cmd)
    assert "SECRETKEY123" not in " ".join(masked)
    assert masked[-1] == "rtmp://live.twitch.tv/app/***"


def test_media_path_is_repo_relative():
    item = {"file": "assets/youtube/YT-DEC09-AM.mp4"}
    p = lm.media_path(item)
    assert p.is_absolute() and p.name == "YT-DEC09-AM.mp4"


def test_dry_run_never_spawns(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("dry-run must not spawn ffmpeg")
    monkeypatch.setattr(lm.subprocess, "Popen", boom)
    monkeypatch.setattr(lm.subprocess, "call", boom)
    rc = lm.main(["--dry-run", "--platforms", "twitch,kick"])
    assert rc == 0
