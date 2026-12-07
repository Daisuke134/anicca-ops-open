#!/usr/bin/env python3
"""Offline contract test for team/scripts/shortform_outliers.py (anicca-ops#1361).

Pins the pure parsing/scoring that the live yt-dlp scan depends on, so the outlier
definition cannot silently drift. No network: every case is a fixed yt-dlp-shaped string.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortform_outliers as so  # noqa: E402

NOW = dt.datetime(2026, 12, 7, 12, 0, tzinfo=so.JST)


def test_parse_flat_keeps_tiktok_ts_and_url_fields():
    rows = so.parse_flat(
        "7712059439997668641|1600000|1796554594|Daily affirmation 😌\n"
        "7711321416301415702|157000|1796468149|manifest\n"
    )
    assert len(rows) == 2
    assert rows[0]["views"] == 1600000.0
    assert rows[0]["ts"] == 1796554594.0
    assert rows[0]["title"].startswith("Daily affirmation")


def test_parse_flat_drops_na_views_and_blank_ids():
    rows = so.parse_flat("pG33ZbFjZCI|NA|NA|no views\n|1|2|x\n")
    assert len(rows) == 1 and rows[0]["views"] is None


def test_median_uses_only_real_views():
    rows = [{"views": v} for v in (10.0, 100.0, 20.0, None)]
    assert so.median_views(rows) == 20.0


def test_outlier_is_ratio_vs_same_creator_median():
    rows = [{"id": str(i), "views": 100.0, "ts": NOW.timestamp(), "title": "t"} for i in range(35)]
    rows.append({"id": "viral", "views": 1600000.0, "ts": NOW.timestamp(), "title": "big"})
    found = so.outliers(rows, ratio=10.0, window_days=14, now=NOW)
    assert [f["id"] for f in found] == ["viral"]
    assert found[0]["ratio"] == 16000.0


def test_window_excludes_old_posts():
    old = (NOW - dt.timedelta(days=40)).timestamp()
    rows = [
        {"id": "a", "views": 100.0, "ts": NOW.timestamp(), "title": "t"},
        {"id": "b", "views": 100.0, "ts": NOW.timestamp(), "title": "t"},
        {"id": "old", "views": 5000.0, "ts": old, "title": "t"},
    ]
    found = so.outliers(rows, ratio=10.0, window_days=14, now=NOW)
    assert found == []


def test_load_seeds_formats():
    tmp = Path(__file__).with_suffix(".seeds.tmp")
    tmp.write_text(
        "# comment\n@manifestinangel\ntiktok:@spiritual.mindshift\n"
        "yt:@SiddharthRise\nhttps://www.tiktok.com/@thegoddessmeka\nUCabc\n"
    )
    try:
        seeds = so.load_seeds(str(tmp))
    finally:
        tmp.unlink()
    assert ("tiktok", "@manifestinangel") in seeds
    assert ("tiktok", "@spiritual.mindshift") in seeds
    assert ("youtube", "@SiddharthRise") in seeds
    assert ("tiktok", "https://www.tiktok.com/@thegoddessmeka") in seeds
    assert ("youtube", "UCabc") in seeds


def test_date_formatters():
    assert so._fmt_ymd("20261202") == "2026-12-02"
    assert so._fmt_ymd("NA") is None
    # 1796554594 = 2026-12-06 10:56 UTC = 2026-12-06 19:56 JST
    assert so._fmt_epoch(1796554594.0) == "2026-12-06"
    assert so._fmt_epoch(None) is None


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {t.__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
