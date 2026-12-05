"""Tests for team/scripts/app_dedup.py — run: python3 -m pytest team/scripts/test_app_dedup.py -q"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import app_dedup  # noqa: E402

ROWS = [
    {
        "date": "2026-12-03",
        "platform": "Lancers",
        "agent": "pickle",
        "count": "1",
        "evidence": "job 5636606 kasai; https://www.lancers.jp/work/propose_finish/5636606",
        "kind": "apply",
        "row_id": "a-7c1d0e4f2211",
    },
    {
        "date": "2026-12-05",
        "platform": "Lancers",
        "agent": "pickle",
        "count": "1",
        "evidence": "onsite job 8856 Kurarebo; 188560 unrelated",
        "kind": "apply",
        "row_id": "a-lancers-8856-20261205",
    },
]


def _csv(tmp_path: Path) -> Path:
    p = tmp_path / "applications.csv"
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ROWS[0].keys()))
        w.writeheader()
        w.writerows(ROWS)
    return p


def test_duplicate_by_bare_id(tmp_path):
    assert app_dedup.main(["check", "5636606", "--csv", str(_csv(tmp_path))]) == 1


def test_duplicate_by_listing_url_with_other_path(tmp_path):
    # the earlier row stored .../propose_finish/5636606, not .../work/project/5636606
    assert app_dedup.main(["check", "https://www.lancers.jp/work/project/5636606?ref=top", "--csv", str(_csv(tmp_path))]) == 1


def test_clear_for_unseen_id(tmp_path):
    assert app_dedup.main(["check", "5700001", "--csv", str(_csv(tmp_path))]) == 0


def test_id_is_not_a_substring_match(tmp_path):
    # 8856 must not be satisfied by the 188560 in the same row
    assert app_dedup.main(["check", "88560", "--csv", str(_csv(tmp_path))]) == 0
    assert app_dedup.main(["check", "8856", "--csv", str(_csv(tmp_path))]) == 1


def test_unreadable_csv_is_error(tmp_path):
    assert app_dedup.main(["check", "1234", "--csv", str(tmp_path / "nope.csv")]) == 2
