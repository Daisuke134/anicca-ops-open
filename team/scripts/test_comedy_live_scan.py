#!/usr/bin/env python3
"""Offline contract tests for team/scripts/comedy_live_scan.py.

Synthetic payloads only; no network. Proves the parser, the sale classifier,
the most-actionable-window selection, pagination, gap handling, NEW detection
idempotency, and the --fixture CLI path.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comedy_live_scan as c  # noqa: E402


def perf(pid, status, style="", start="20261105100000", end="20261214190000",
         name="SHOW", event_id=None, date="2026/12/14(<span>x</span>)"):
    return {
        "id": pid, "event_id": 9000 + pid if event_id is None else event_id, "name": name,
        "venue_name": "渋谷よしもと漫才劇場（東京都）",
        "performance_date": date, "open_start_time_text": "開場 20:45  開演 21:00",
        "performance_sales": [{
            "display_sales_status": status, "display_sales_style": style,
            "sales_start_datetime_raw": start, "sales_end_datetime_raw": end,
            "sales_name": "一般発売", "destination_url": f"https://ticket.fany.lol/reception/{pid}/1",
        }],
    }


PAYLOAD = {
    "load_count": 3,
    "performances": [
        perf(101, "先着発売中", "fany_icon__sold"),
        perf(102, "先着発売前", "fany_icon__beforeRelease"),
        perf(103, "抽選受付終了", "fany_icon__soldout"),
    ],
}


def test_strip_tags_and_date():
    assert c.strip_tags('2026/12/14(<span class="g-dayofweek">月</span>)') == "2026/12/14(月)"
    assert c.parse_perf_date('2026/12/14(<span class="g-dayofweek">月</span>)') == "2026-12-14"


def test_parse_dt_forms():
    assert c.parse_dt("20261105100000") == "2026-11-05 10:00"
    assert c.parse_dt('2026/11/05(<span class="g-dayofweek">木</span>) 10:00') == "2026-11-05 10:00"
    assert c.parse_dt("") == ""


def test_classify_maps_real_text():
    assert c.classify("先着発売中") == c.ON_SALE
    assert c.classify("抽選受付中") == c.ON_SALE
    assert c.classify("先着発売前") == c.NOT_YET
    assert c.classify("抽選受付前") == c.NOT_YET
    assert c.classify("抽選受付終了") == c.CLOSED
    assert c.classify("完売") == c.SOLD_OUT
    assert c.classify("", "fany_icon__soldout") == c.SOLD_OUT


def test_best_sale_prefers_on_sale():
    p = perf(200, "先着発売前", start="20261201000000")
    p["performance_sales"].append({
        "display_sales_status": "先着発売中", "display_sales_style": "",
        "sales_start_datetime_raw": "20261101000000", "sales_end_datetime_raw": "20261130000000",
        "destination_url": "https://ticket.fany.lol/reception/999/1"})
    recs = c.perf_records({"performances": [p]}, "令和ロマン")
    assert recs[0]["status"] == c.ON_SALE
    assert recs[0]["apply_url"].endswith("/999/1")
    assert recs[0]["n_windows"] == 2


def test_perf_records_fields():
    recs = c.perf_records(PAYLOAD, "ニューヨーク")
    assert [r["perf_id"] for r in recs] == [101, 102, 103]
    r0 = recs[0]
    assert r0["date"] == "2026-12-14"
    assert r0["status"] == c.ON_SALE
    assert r0["sale_start"] == "2026-11-05 10:00"
    assert r0["detail_url"] == "https://ticket.fany.lol/event/detail/9101"
    assert r0["act"] == "ニューヨーク"


def test_dedupe_keeps_first_act():
    a = c.perf_records(PAYLOAD, "令和ロマン")
    b = c.perf_records(PAYLOAD, "ニューヨーク")
    out = c.dedupe(a + b)
    assert len(out) == 3
    assert all(r["act"] == "令和ロマン" for r in out)


def test_mark_new_idempotent():
    recs = c.perf_records(PAYLOAD, "x")
    recs, seen = c.mark_new(recs, {})
    assert sum(1 for r in recs if r["new"]) == 3
    recs2 = c.perf_records(PAYLOAD, "x")
    recs2, seen = c.mark_new(recs2, seen)
    assert sum(1 for r in recs2 if r["new"]) == 0


def test_fetch_act_paginates(monkeypatch):
    pages = [
        {"load_count": 2, "performances": [perf(1, "先着発売中"), perf(2, "先着発売前")]},
        {"load_count": 1, "performances": [perf(3, "先着発売中")]},
    ]
    calls = {"n": 0}

    def fake(url):
        i = calls["n"]
        calls["n"] += 1
        return pages[i]

    recs, gaps = c.fetch_act("令和ロマン", max_pages=5, sleep=0, fetcher=fake)
    assert [r["perf_id"] for r in recs] == [1, 2, 3]
    assert calls["n"] == 2  # stopped after the short page, not max_pages
    assert gaps == []


def test_fetch_act_gap_is_not_fatal():
    def boom(url):
        raise TimeoutError("net down")

    recs, gaps = c.fetch_act("x", max_pages=2, sleep=0, fetcher=boom)
    assert recs == []
    assert len(gaps) == 1 and "TimeoutError" in gaps[0]


def test_render_markdown_has_result_counts():
    recs = c.perf_records(PAYLOAD, "a")
    recs, _ = c.mark_new(recs, {})
    md = c.render_markdown(recs, ["gap1"], ["a"], "2026-12-11 10:00")
    assert "performances=3" in md and "on_sale=1" in md and "new=3" in md
    assert "## Gaps" in md and "| NEW |" in md


def test_cli_fixture_no_write(tmp_path, capsys):
    fx = tmp_path / "f.json"
    fx.write_text(json.dumps(PAYLOAD), encoding="utf-8")
    st = tmp_path / "seen.json"
    rc = c.main(["--fixture", str(fx), "--no-write", "--state", str(st),
                 "--acts", "令和ロマン", "--now", "2026-12-11 10:00"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "RESULT acts=1 performances=3 on_sale=1 new=3" in out
    assert not st.exists()  # --no-write touched no state


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
