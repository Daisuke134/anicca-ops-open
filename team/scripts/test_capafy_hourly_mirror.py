"""Offline contract test for capafy_hourly_mirror.py (T1205-1230-CAPAFY-HOURLY).

Verifies: CSV->.md column map, append-only gap fill, idempotency, since-launch carry marker,
and that a re-run against an already-current .md adds nothing.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "capafy_hourly_mirror.py"


def load_module():
    spec = importlib.util.spec_from_file_location("capafy_hourly_mirror", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


MD_HEAD = """# Capafy hourly metrics ledger

| ts UTC | exp7 | dv7 | cvr7 | ord7 | gross7 | gross30 | since_launch |
|---|---|---|---|---|---|---|---|
| 2026-12-04T10:44 | 25056 | 4154 | 0.05 | 2 | 19.98 | 79.92 | 171.78 |

## Earning agents (30d, latest snapshot)

- x
"""

CSV = """observed_at_utc,7d_exposure,7d_detail,7d_cvr_pct,7d_orders,7d_gross_usd,30d_orders,30d_gross_usd
2026-12-04T10:44:00.000Z,25056,4154,0.05,2,19.98,8,79.92
2026-12-04T12:47:39.000Z,25430,4340,0.05,2,19.98,8,79.92
2026-12-05T03:54:50.925Z,23244,5192,0.03,1,9.99,8,79.92
"""


def test_mirror_appends_gap_and_is_idempotent(tmp_path):
    mod = load_module()
    (tmp_path / "team/capafy-collector").mkdir(parents=True)
    (tmp_path / "team/ledgers").mkdir(parents=True)
    (tmp_path / "team/capafy-collector/ledger.csv").write_text(CSV)
    md = tmp_path / "team/ledgers/capafy-hourly.md"
    md.write_text(MD_HEAD)

    assert mod.mirror(tmp_path) == 0
    text = md.read_text()
    # two new rows (12:47 and 03:54 next day), old row kept
    assert "| 2026-12-04T12:47 | 25430 | 4340 | 0.05 | 2 | 19.98 | 79.92 | 171.78* |" in text
    assert "| 2026-12-05T03:54 | 23244 | 5192 | 0.03 | 1 | 9.99 | 79.92 | 171.78* |" in text
    assert "| 2026-12-04T10:44 | 25056 | 4154 | 0.05 | 2 | 19.98 | 79.92 | 171.78 |" in text
    # since-launch carried marker + footnote
    assert "* = since-launch" in text
    # rows stay in order, before the Earning agents section
    assert text.index("2026-12-05T03:54") < text.index("## Earning agents")

    # idempotent
    before = md.read_text()
    assert mod.mirror(tmp_path) == 0
    assert md.read_text() == before


def test_missing_csv_is_waiting(tmp_path):
    mod = load_module()
    (tmp_path / "team/ledgers").mkdir(parents=True)
    (tmp_path / "team/ledgers/capafy-hourly.md").write_text(MD_HEAD)
    assert mod.mirror(tmp_path) == 2
