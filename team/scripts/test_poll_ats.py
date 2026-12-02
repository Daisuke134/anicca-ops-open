#!/usr/bin/env python3
"""Contract test for team/scripts/poll_ats.py (offline, stdlib only).

Proves the parts that make the job-age number honest: the two board parsers read
the real timestamp field, dedupe is by (board,id), first_seen is stamped once, and
the median is computed on first_seen - created_at.

Run: python3 team/scripts/test_poll_ats.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poll_ats as p  # noqa: E402

LEVER = [
    {"id": "l1", "text": "JP Reviewer", "createdAt": 1700000000000,
     "categories": {"location": "Tokyo"}, "hostedUrl": "https://jobs.lever.co/x/l1"},
    {"id": "l2", "text": "NoTS", "hostedUrl": "https://jobs.lever.co/x/l2"},
]
GH = {"jobs": [
    {"id": 42, "title": "Rater", "first_published": "2026-11-30T10:00:00-05:00",
     "updated_at": "2026-12-01T00:00:00-05:00",
     "location": {"name": "Remote"}, "absolute_url": "https://gh/42"},
    {"id": 43, "title": "NoFirstPub", "updated_at": "2026-11-01T00:00:00-05:00",
     "location": {"name": "JP"}, "absolute_url": "https://gh/43"},
]}


def test_lever_parses_createdat_and_skips_missing():
    rows = p.parse_lever("weloglobal", LEVER)
    assert len(rows) == 1, rows
    assert rows[0]["id"] == "l1" and rows[0]["source"] == "lever"
    assert rows[0]["created_at"].startswith("2023-11-14")


def test_greenhouse_prefers_first_published():
    rows = p.parse_greenhouse("agency", GH)
    assert len(rows) == 2
    by = {r["id"]: r for r in rows}
    assert by["42"]["created_at"].startswith("2026-11-30T10:00")
    # falls back to updated_at when first_published is absent
    assert by["43"]["created_at"].startswith("2026-11-01")


def test_feed_dedupe_and_first_seen():
    with tempfile.TemporaryDirectory() as d:
        feed = Path(d) / "ats.jsonl"
        p.BOARDS[:] = [
            {"board": "b1", "kind": "lever"},
            {"board": "b2", "kind": "greenhouse"},
        ]
        fake = {"b1": LEVER, "b2": GH}

        def fake_fetch(board, kind):
            return p.parse_lever(board, fake[board]) if kind == "lever" \
                else p.parse_greenhouse(board, fake[board])

        p.fetch_board = fake_fetch  # type: ignore
        r1 = p.poll(feed)
        assert r1["new_rows"] == 3, r1  # 1 lever + 2 greenhouse
        rows = p.load_feed(feed)
        assert all("first_seen" in r for r in rows)
        first_seen = {r["id"]: r["first_seen"] for r in rows}
        r2 = p.poll(feed)  # second poll must add nothing
        assert r2["new_rows"] == 0, r2
        assert {r["id"]: r["first_seen"] for r in p.load_feed(feed)} == first_seen


def test_median_is_on_first_seen_minus_created():
    rows = [
        {"board": "b", "id": "1", "created_at": "2026-01-01T00:00:00+00:00",
         "first_seen": "2026-01-01T02:00:00+00:00"},  # 2h
        {"board": "b", "id": "2", "created_at": "2026-01-01T00:00:00+00:00",
         "first_seen": "2026-01-01T04:00:00+00:00"},  # 4h
        {"board": "b", "id": "3", "created_at": "2026-01-01T00:00:00+00:00",
         "first_seen": "2026-01-01T12:00:00+00:00"},  # 12h
    ]
    s = p.summarize(rows, now=p._parse_iso("2026-01-01T12:00:00+00:00"))
    assert s["n"] == 3
    assert s["median_age_hours"] == 4.0, s
    assert s["median_age_hours"] != s["mean_age_hours"]


def test_every_poll_records_a_tick_and_tick_stats_measures_interval():
    """The detection cadence must be measured, not estimated. Re-polling the same
    postings adds no first_seen rows, so without a per-poll tick log the 2.5-min
    half-interval could never be confirmed. Every successful poll ⇒ one tick."""
    with tempfile.TemporaryDirectory() as d:
        feed = Path(d) / "ats.jsonl"
        ticks = Path(d) / "ticks.jsonl"
        p.BOARDS[:] = [{"board": "b1", "kind": "lever"}]
        p.fetch_board = lambda board, kind: p.parse_lever(board, LEVER)  # type: ignore

        r1 = p.poll(feed, ticks=ticks)
        assert r1["new_rows"] == 1 and r1.get("tick_recorded"), r1
        r2 = p.poll(feed, ticks=ticks)   # idempotent for rows, but STILL a tick
        assert r2["new_rows"] == 0
        lines = p.load_ticks(ticks)
        assert len(lines) == 2, lines
        assert all("ts_epoch" in row for row in lines)

        # Two ticks 300 s apart ⇒ median gap 5.0 min ⇒ half-interval 2.5 min.
        ticks.write_text(
            json.dumps({"ts_epoch": 1_000_000.0}) + "\n"
            + json.dumps({"ts_epoch": 1_000_300.0}) + "\n", encoding="utf-8")
        t = p.tick_stats(ticks)
        assert t["ticks"] == 2
        assert t["median_gap_min"] == 5.0, t
        assert t["half_interval_min"] == 2.5, t


def main():
    test_lever_parses_createdat_and_skips_missing()
    test_greenhouse_prefers_first_published()
    test_feed_dedupe_and_first_seen()
    test_median_is_on_first_seen_minus_created()
    test_every_poll_records_a_tick_and_tick_stats_measures_interval()
    print("PASS test_poll_ats (5 tests)")


if __name__ == "__main__":
    main()
