#!/usr/bin/env python3
"""Contract test for team/scripts/direct/youtube_live_daily.py — run:
   python3 -m pytest team/scripts/direct/test_youtube_live_daily.py -q

Pins the invariants the `youtube_live` metric (target 30 lives/30d) depends on:

  1. Day-idempotency: a channel that already has a CSV row for today is READY/skip, never a
     second broadcast; the CSV is the ledger company_score.py counts.
  2. One named blocker, in order: dead token before queue runway before "no item".
  3. A dead refresh token blocks --go-live with rc=3 and no broadcast attempt (no fake live).
  4. The ffmpeg argv loops a SHORT source (`-stream_loop -1`) and caps it at `-t <duration>`
     — without it our 15 s assets end the ingest in 15 s while the runner waits the full
     duration, a broadcast that reads as live but is not.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import youtube_live_daily as d  # noqa: E402
import youtube_live as yl  # noqa: E402

HEADER = "date_jst,platform,channel,url,peak_viewers,duration_min\n"


def _csv(tmp_path, rows=()):
    p = tmp_path / "lives.csv"
    p.write_text(HEADER + "".join(rows), encoding="utf-8")
    return p


def _queue(tmp_path, items):
    import json
    p = tmp_path / "q.json"
    p.write_text(json.dumps({"items": items}), encoding="utf-8")
    return p


def _items(days, status="queued"):
    return [{"id": f"d{n}", "file": "x.mp4", "title": "t",
             "due_jst": f"2026-12-{n:02d} 08:00", "status": status} for n in days]


LIVE = {"present": True, "refresh_ok": True, "live_scope_present": True}
DEAD = {"present": True, "refresh_ok": False, "live_scope_present": True}


def test_pick_item_skips_done_and_picks_earliest(tmp_path):
    import datetime as dt
    items = _items([10, 11, 12], status="done") + _items([11]) + _items([12])
    item, why = d.pick_item(items, dt.date(2026, 12, 12))
    assert why == "ok" and item["due_jst"].startswith("2026-12-11")


def test_pick_item_none_when_nothing_due(tmp_path):
    import datetime as dt
    item, why = d.pick_item(_items([13]), dt.date(2026, 12, 11))
    assert item is None and why == "no_item_today"


def test_channel_live_dates_is_per_channel(tmp_path):
    p = _csv(tmp_path, ["2026-12-10 08:00,youtube,ch1,https://youtu.be/a,,\n",
                        "2026-12-10 09:00,youtube,ch2,https://youtu.be/b,,\n"])
    assert d.channel_live_dates("ch1", p) == {"2026-12-10"}
    assert d.channel_live_dates("ch2", p) == {"2026-12-10"}
    assert d.channel_live_dates("ch3", p) == set()


def test_runway_stops_at_first_gap(tmp_path):
    import datetime as dt
    items = _items([11, 12, 13, 15])  # gap at 14
    assert d.runway_days(items, dt.date(2026, 12, 11)) == 3


def test_dead_token_blocker_wins_over_queue(tmp_path):
    q = _queue(tmp_path, _items([11])[:1])  # runway 1 < 7
    c = _csv(tmp_path)
    import datetime as dt
    r = d.readiness("ch1", q, c, today=dt.date(2026, 12, 11), token=DEAD, ffmpeg_present=True)
    assert r["verdict"] == "BLOCKED" and "dead" in r["one_blocker"], r


def test_ready_when_all_gates_pass(tmp_path):
    import datetime as dt
    q = _queue(tmp_path, _items(range(11, 20)))
    c = _csv(tmp_path)
    r = d.readiness("ch1", q, c, today=dt.date(2026, 12, 11), token=LIVE, ffmpeg_present=True)
    assert r["verdict"] == "READY" and r["one_blocker"] is None and r["runway_days"] == 9, r


def test_already_live_today_is_ready_even_with_short_runway(tmp_path):
    import datetime as dt
    q = _queue(tmp_path, [])
    c = _csv(tmp_path, ["2026-12-11 08:00,youtube,ch1,https://youtu.be/a,,\n"])
    r = d.readiness("ch1", q, c, today=dt.date(2026, 12, 11), token=DEAD, ffmpeg_present=True)
    assert r["already_live_today"] and r["verdict"] == "READY", r


def test_ffmpeg_cmd_loops_short_source_and_caps_duration():
    cmd = yl.ffmpeg_cmd("in.mp4", "rtmp://x/y", 900)
    assert cmd[cmd.index("-stream_loop") + 1] == "-1"
    assert cmd[cmd.index("-t") + 1] == "900"
    assert cmd[-1] == "rtmp://x/y"


def test_dry_run_writes_nothing(tmp_path, capsys):
    q = _queue(tmp_path, _items(range(11, 20)))
    c = _csv(tmp_path)
    before = c.read_text()
    rc = d.main(["--dry-run", "--queue", str(q), "--csv", str(c)])
    assert rc == 0
    assert c.read_text() == before
    assert "PLAN" in capsys.readouterr().out


def test_mark_done_advances_queue_and_keeps_others(tmp_path):
    import json
    items = [{"id": "d11", "file": "x.mp4", "title": "t", "due_jst": "2026-12-11 08:00"},
             {"id": "d12", "file": "x.mp4", "title": "t", "due_jst": "2026-12-12 08:00"}]
    q = _queue(tmp_path, items)
    hit = d.mark_done("d11", url="https://youtu.be/aaa", path=q)
    assert hit["status"] == "done" and hit["url"] == "https://youtu.be/aaa"
    data = json.loads(q.read_text())
    # the live day is done; the next day stays queued and untouched
    assert data["items"][0]["status"] == "done"
    assert data["items"][1].get("status") in (None, "queued")
    # a completed day makes the picker advance to the next un-done day
    import datetime as dt
    item, why = d.pick_item(data["items"], dt.date(2026, 12, 12))
    assert item["id"] == "d12" and why == "ok"


def test_go_live_refuses_dead_token_and_never_streams(tmp_path, monkeypatch):
    q = _queue(tmp_path, _items(range(11, 20)))
    c = _csv(tmp_path)
    monkeypatch.setattr(d, "token_state", lambda label, offline=False: dict(DEAD))
    monkeypatch.setattr(d, "today_jst", lambda now=None: __import__("datetime").date(2026, 12, 11))

    def boom(*a, **k):
        raise AssertionError("run_live must not run with a dead token")
    monkeypatch.setattr(d, "run_live", boom)
    rc = d.main(["--go-live", "--queue", str(q), "--csv", str(c)])
    assert rc == 3
    assert c.read_text() == HEADER
