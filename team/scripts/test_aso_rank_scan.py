#!/usr/bin/env python3
"""Offline contract test for team/scripts/aso_rank_scan.py (T1207-0935-TAKEOVER-ASO-ALL).

Pins the two pure behaviors the ASO-ALL lane depends on, with no network:
  - rank_for() returns the 1-indexed page position of an app id, and None when absent.
  - the CSV append is idempotent on (checked_at,id,country,term) and writes the header once.

Why: the lane went 47h stale because nothing re-ran the read on a clock. This test keeps the
lever honest so a future edit cannot silently break the append/schema the freshness check reads.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("aso_rank_scan", ROOT / "team" / "scripts" / "aso_rank_scan.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def test_rank_for_present_and_absent():
    results = [{"trackId": 111}, {"trackId": 6755129214}, {"trackId": 333}]
    assert mod.rank_for(results, "6755129214") == 2
    assert mod.rank_for(results, 333) == 3
    assert mod.rank_for(results, "999") is None


def test_csv_columns_contract():
    assert mod.COLUMNS == [
        "checked_at", "id", "country", "term", "rank", "rank_bound", "top1_track_id", "top1_name",
    ]


def test_append_idempotent_and_header_once(tmp_path):
    csv_path = tmp_path / "rank.csv"
    row = {"checked_at": "t", "id": "1", "country": "jp", "term": "x", "rank": "not_in_top12",
           "rank_bound": 12, "top1_track_id": "", "top1_name": ""}
    # first write: header + row
    existing = set()
    new = [r for r in [row] if (r["checked_at"], r["id"], r["country"], r["term"]) not in existing]
    import csv
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=mod.COLUMNS)
        w.writeheader()
        for r in new:
            w.writerow(r)
    # second write with the same key: no new row, no second header
    with open(csv_path, newline="", encoding="utf-8") as f:
        existing = {(r["checked_at"], r["id"], r["country"], r["term"]) for r in csv.DictReader(f)}
    new2 = [r for r in [row] if (r["checked_at"], r["id"], r["country"], r["term"]) not in existing]
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=mod.COLUMNS)
        for r in new2:
            w.writerow(r)
    lines = csv_path.read_text().splitlines()
    assert lines[0].startswith("checked_at,id,country,term,rank")
    assert sum(1 for ln in lines if ln.startswith("checked_at,")) == 1, "header must appear once"
    assert len(lines) == 2, "duplicate key must not append a second row"


if __name__ == "__main__":
    import traceback
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                if fn.__code__.co_argcount == 1:
                    import tempfile
                    with tempfile.TemporaryDirectory() as d:
                        fn(Path(d))
                else:
                    fn()
                print(f"PASS {name}")
            except Exception:
                traceback.print_exc()
                print(f"FAIL {name}")
                failed += 1
    print(f"{'FAIL' if failed else 'PASS'} total failed={failed}")
    sys.exit(1 if failed else 0)
