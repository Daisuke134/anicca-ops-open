#!/usr/bin/env python3
"""Contract test for team/scripts/direct/youtube_live_refill.py — run:
   python3 -m pytest team/scripts/direct/test_youtube_live_refill.py -q

Pins the invariants the `youtube_live` metric (30 lives/30d) depends on for queue continuity:

  1. It tops the queue up to a rolling `target_days` horizon from today, one item per JST day,
     so the lane never runs dry once the fixed 30-day block is consumed.
  2. It fills interior gaps (a missing day between today and an existing future day).
  3. Idempotent: a second run adds nothing.
  4. It never mutates an existing item (a `done` item keeps every field) and never duplicates
     an id.
  5. Every new item streams one of our own rendered assets from the pool; an empty pool is a
     hard block (exit 1) with no write.
  6. --dry-run (default) writes nothing.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import youtube_live_refill as r  # noqa: E402


def _assets(tmp_path):
    d = tmp_path / "assets"
    d.mkdir()
    for n in ("A.mp4", "B.mp4", "C.mp4"):
        (d / n).write_bytes(b"x")
    return d


def _queue(tmp_path, items):
    p = tmp_path / "q.json"
    p.write_text(json.dumps({"note": "n", "min_runway_days": 7, "items": items}), encoding="utf-8")
    return p


def _item(day, status="queued", **extra):
    return {"id": f"live-{day.replace('-', '')}", "platform": "youtube",
            "account": "@x", "due_jst": f"{day} 08:00", "file": "assets/youtube/A.mp4",
            "title": "t", "desc": "d", "duration": 900, "privacy": "public",
            "status": status, **extra}


def test_fills_rolling_horizon_from_today(tmp_path):
    today = dt.date(2026, 12, 11)
    added, end = r.plan_refill([], ["assets/youtube/A.mp4"], today, 5)
    days = [i["due_jst"][:10] for i in added]
    assert days == ["2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15"]
    assert end.isoformat() == "2026-12-15"
    assert len({i["id"] for i in added}) == 5  # unique ids


def test_fills_interior_gap(tmp_path):
    today = dt.date(2026, 12, 11)
    items = [_item("2026-12-11"), _item("2026-12-13")]
    added, _ = r.plan_refill(items, ["assets/youtube/A.mp4"], today, 3)
    assert [i["due_jst"][:10] for i in added] == ["2026-12-12"]


def test_does_not_re_add_covered_days(tmp_path):
    today = dt.date(2026, 12, 11)
    items = [_item(d) for d in ("2026-12-11", "2026-12-12", "2026-12-13")]
    added, _ = r.plan_refill(items, ["assets/youtube/A.mp4"], today, 3)
    assert added == []


def test_never_mutates_existing_done_item(tmp_path):
    today = dt.date(2026, 12, 11)
    done = _item("2026-12-10", status="done", url="https://youtu.be/z", live_date_jst="2026-12-10")
    snapshot = json.loads(json.dumps(done))
    items = [done]
    added, _ = r.plan_refill(items, ["assets/youtube/A.mp4"], today, 2)
    assert done == snapshot  # plan_refill is pure: existing item untouched
    assert all(i["id"] != done["id"] for i in added)


def test_assets_come_from_pool_and_vary(tmp_path):
    today = dt.date(2026, 12, 11)
    pool = ["assets/youtube/A.mp4", "assets/youtube/B.mp4"]
    added, _ = r.plan_refill([], pool, today, 6)
    assert all(i["file"] in pool for i in added)
    assert len({i["file"] for i in added}) == 2  # rotated across days


def test_main_dry_run_writes_nothing(tmp_path, capsys):
    q = _queue(tmp_path, [])
    before = q.read_text()
    rc = r.main(["--queue", str(q), "--assets-dir", str(_assets(tmp_path)),
                 "--target-days", "3", "--today", "2026-12-11"])
    assert rc == 0
    assert q.read_text() == before
    assert "RESULT youtube_live_refill" in capsys.readouterr().out


def test_main_write_is_idempotent(tmp_path):
    q = _queue(tmp_path, [])
    assets = str(_assets(tmp_path))
    rc = r.main(["--queue", str(q), "--assets-dir", assets, "--target-days", "4",
                 "--today", "2026-12-11", "--write"])
    assert rc == 0
    data = json.loads(q.read_text())
    assert len(data["items"]) == 4
    # second run adds nothing
    rc2 = r.main(["--queue", str(q), "--assets-dir", assets, "--target-days", "4",
                  "--today", "2026-12-11", "--write"])
    assert rc2 == 0
    assert len(json.loads(q.read_text())["items"]) == 4


def test_empty_asset_pool_blocks_and_does_not_write(tmp_path, capsys):
    q = _queue(tmp_path, [])
    empty = tmp_path / "empty"
    empty.mkdir()
    before = q.read_text()
    rc = r.main(["--queue", str(q), "--assets-dir", str(empty), "--target-days", "3",
                 "--today", "2026-12-11", "--write"])
    assert rc == 1
    assert q.read_text() == before
    assert "BLOCKED" in capsys.readouterr().out
