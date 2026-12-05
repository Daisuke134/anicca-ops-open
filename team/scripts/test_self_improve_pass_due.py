#!/usr/bin/env python3
"""Offline contract test for self_improve_pass_due.py (stdlib only, no network).

Pins: header/separator rows are skipped (no fabricated timestamp), the newest
JST row drives the verdict, a gap larger than cadence+grace is DUE, a recent row
is OK, and a ledger with no timestamped data is UNKNOWN/DUE rather than a crash.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import self_improve_pass_due as m  # noqa: E402

JST = timezone(timedelta(hours=9))

LEDGER = """\
| pass | ts (JST) | area | source_url | gap | fix | status |
|---|---|---|---|---|---|---|
| 1 | 2026-12-01 20:32 | data | u | g | f | OWNED-ELSEWHERE |
| 1 | 2026-12-01 20:32 | model | u | g | f | OWNED-ELSEWHERE |
| KING-H | 2026-12-01 15:29 | intervention | u | g | f | APPLIED |
"""


def test_parse_skips_header_and_separator():
    rows = m.parse_rows(LEDGER)
    assert len(rows) == 3, rows
    assert all(isinstance(r[0], datetime) for r in rows)
    assert rows[0][1] == "data"
    assert any(a == "intervention" for _, a in rows)


def test_ok_when_recent():
    rows = m.parse_rows(LEDGER)
    now = datetime(2026, 12, 1, 21, 0, tzinfo=JST)  # 28 min after newest
    res = m.evaluate(rows, now)
    assert res["status"] == "OK", res
    assert res["newest_area"] == "data"
    assert res["age_hours"] < res["threshold_hours"]


def test_due_after_gap():
    rows = m.parse_rows(LEDGER)
    now = datetime(2026, 12, 5, 13, 32, tzinfo=JST)  # ~4 days later (T1201 reassign)
    res = m.evaluate(rows, now)
    assert res["status"] == "DUE", res
    assert res["due"] is True
    assert res["age_hours"] > 24


def test_unknown_when_no_rows():
    res = m.evaluate([], datetime(2026, 12, 5, 13, 32, tzinfo=JST))
    assert res["status"] == "UNKNOWN"
    assert res["due"] is True


def test_threshold_is_two_hours_plus_grace():
    assert m.CADENCE_H == 2.0
    assert m.GRACE_H == 0.5
    rows = m.parse_rows(LEDGER)
    # exactly at threshold -> still OK (strict greater-than for DUE)
    now = datetime(2026, 12, 1, 20, 32, tzinfo=JST) + timedelta(hours=m.CADENCE_H + m.GRACE_H)
    assert m.evaluate(rows, now)["status"] == "OK"


def test_cli_exit_codes(tmp_path):
    led = tmp_path / "LEDGER.md"
    led.write_text(LEDGER, encoding="utf-8")
    old = m.LEDGER
    m.LEDGER = led
    try:
        rc_ok = m.main(["--now", "2026-12-01T21:00:00+09:00"])
        rc_due = m.main(["--now", "2026-12-05T13:32:00+09:00"])
    finally:
        m.LEDGER = old
    assert rc_ok == 0, rc_ok
    assert rc_due == 1, rc_due


if __name__ == "__main__":
    import inspect

    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                if "tmp_path" in inspect.signature(fn).parameters:
                    import tempfile

                    with tempfile.TemporaryDirectory() as d:
                        fn(Path(d))
                else:
                    fn()
                print(f"PASS {name}")
            except AssertionError as e:
                fails += 1
                print(f"FAIL {name}: {e}")
    print("ALL PASS" if not fails else f"{fails} FAILED")
    raise SystemExit(1 if fails else 0)
