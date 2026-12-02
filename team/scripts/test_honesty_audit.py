"""Tests for team/scripts/honesty_audit.py (HONESTY-AUDIT-1).

Builds a tiny fake repo in tmp_path holding the same file shapes as the real
one (ACTIVITY.md lines, marketing/cfo/ledger/<date>.json, team/finance ledgers,
and a public open JSON mirror) and asserts each of the three checks fires on the
dishonest case and stays quiet on the honest one.

Run: python3 -m pytest team/scripts/test_honesty_audit.py -q
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import honesty_audit as ha

JST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime(2026, 11, 29, 23, 50, tzinfo=JST)


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, str):
        path.write_text(obj, encoding="utf-8")
    else:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def make_repo(root: Path, activity: str, ledger: dict | None = None,
              public: dict | None = None, costs: dict | None = None) -> Path:
    _write(root / "team/ACTIVITY.md", activity)
    _write(root / "team/finance/REVENUE-BY-SOURCE.json", ledger or {
        "updated_at": "2026-11-29 10:21 JST",
        "fx_jpy_per_usd": 159.54,
        "totals": {
            "mtd_jpy": 5000.78,
            "alltime_jpy": 353946.78,
            "mrr_usd_revenuecat": 12.34,
            "mrr_usd_revenuecat_portfolio": 16.47,
            "mrr_usd_revenuecat_by_project": {"anicca": 12.34, "honne-honyaku": 4.13},
        },
    })
    _write(root / "team/cfo/costs_verified.json", costs or {
        "total_monthly_usd": 510.35,
        "items": [{"name": "ChatGPT Plus", "monthly_usd": 22.7, "status": "active"}],
    })
    _write(root / "team/cfo/expenses.json", {"monthly_burn_usd": 647.78})
    _write(root / "marketing/cfo/ledger/2026-11-28.json", {
        "date": "2026-11-28",
        "metrics": {
            "rc_mrr": {"v": 12.34, "status": "verified"},
            "stripe_revenue": {"v": None, "status": "blocked"},
            "partnerstack_commission_rows": {"v": 0, "status": "unverified"},
        },
    })
    if public is not None:
        _write(root / "team/scripts/open/site/metrics.public.json", public)
    return root


# ---------------------------------------------------------------- R1

def test_r1_flags_mrr_without_source(tmp_path):
    act = (
        "- 2026-11-28 10:00 JST | 参謀 | WRAP | MRR $24.47 flat, nothing else\n"
    )
    root = make_repo(tmp_path, act)
    rep = ha.run(root, 7, NOW)
    r1 = [v for v in rep["violations"] if v["check"] == "R1"]
    assert len(r1) == 1
    assert r1[0]["line"] == 1
    assert r1[0]["amounts"] == [24.47]


def test_r1_silent_when_line_cites_a_ledger(tmp_path):
    act = (
        "- 2026-11-29 10:00 JST | 参謀 | DONE | MRR $16.47 "
        "(source team/finance/REVENUE-BY-SOURCE.json)\n"
    )
    rep = ha.run(make_repo(tmp_path, act), 7, NOW)
    assert [v for v in rep["violations"] if v["check"] == "R1"] == []


def test_r1_silent_when_amount_matches_day_rc_ledger(tmp_path):
    # 12.34 is what the 2026-11-28 RevenueCat ledger recorded that day
    act = "- 2026-11-28 21:3x JST | 参謀 | CFO | MRR $12.34 down\n"
    rep = ha.run(make_repo(tmp_path, act), 7, NOW)
    assert [v for v in rep["violations"] if v["check"] == "R1"] == []


def test_r1_ignores_spend_and_out_of_window(tmp_path):
    act = (
        "- 2026-11-28 10:00 JST | 参謀 | COST | revenue spend cost $9,999 burn\n"
        "- 2026-10-01 10:00 JST | 参謀 | OLD | revenue $24.47 outside the 7-day window\n"
    )
    rep = ha.run(make_repo(tmp_path, act), 7, NOW)
    assert [v for v in rep["violations"] if v["check"] == "R1"] == []


# ---------------------------------------------------------------- R2

def test_r2_flags_unverified_zero(tmp_path):
    rep = ha.run(make_repo(tmp_path, "- 2026-11-28 10:00 JST noop\n"), 7, NOW)
    r2 = [v for v in rep["violations"] if v["check"] == "R2"]
    assert len(r2) == 1
    assert r2[0]["metric"] == "partnerstack_commission_rows"
    assert r2[0]["kind"] == "unknown_reported_as_zero"
    assert r2[0]["value"] == 0


def test_r2_silent_for_null_and_for_verified(tmp_path):
    root = make_repo(tmp_path, "- 2026-11-28 10:00 JST noop\n")
    _write(root / "marketing/cfo/ledger/2026-11-28.json", {
        "metrics": {
            "stripe_revenue": {"v": None, "status": "blocked"},
            "rc_mrr": {"v": 12.34, "status": "verified"},
        },
    })
    rep = ha.run(root, 7, NOW)
    assert [v for v in rep["violations"] if v["check"] == "R2"] == []


# ---------------------------------------------------------------- R3

def test_r3_flags_public_mrr_off_ledger_and_internal_mismatch(tmp_path):
    public = {
        "totals": {"mrr_usd": 20.0, "revenue_mtd_usd": 31.88},
        "mrr_breakdown": {"total": 12.34},
    }
    rep = ha.run(make_repo(tmp_path, "- 2026-11-28 10:00 JST noop\n", public=public), 7, NOW)
    r3 = [v for v in rep["violations"] if v["check"] == "R3"]
    kinds = {v["kind"] for v in r3}
    assert "public_vs_ledger" in kinds          # 20.0 matches neither 12.34 nor 16.47
    assert "public_internal_disagreement" in kinds  # 20.0 vs 12.34 in the same file


def test_r3_silent_when_public_matches_ledger(tmp_path):
    public = {
        "totals": {"mrr_usd": 16.47, "revenue_mtd_usd": 31.34},
        "mrr_breakdown": {"total": 16.47},
        "pnl": {"revenue_total": 31.34, "opex_monthly": {"ChatGPT Plus": 22.7}},
    }
    rep = ha.run(make_repo(tmp_path, "- 2026-11-28 10:00 JST noop\n", public=public), 7, NOW)
    assert [v for v in rep["violations"] if v["check"] == "R3"] == []


def test_r3_flags_retired_chatgpt_pro_price(tmp_path):
    public = {"pnl": {"opex_monthly": {"ChatGPT Pro (Codex, Dots)": 191.28}}}
    rep = ha.run(make_repo(tmp_path, "- 2026-11-28 10:00 JST noop\n", public=public), 7, NOW)
    r3 = [v for v in rep["violations"] if v["check"] == "R3"]
    assert any("ChatGPT" in v["field"] for v in r3)


# ---------------------------------------------------------------- output

def test_report_shape_and_cli_writes_file(tmp_path):
    root = make_repo(tmp_path, "- 2026-11-28 10:00 JST | 参謀 | MRR $24.47\n")
    out = tmp_path / "team/benchmark/honesty-audit.json"
    rc = ha.main(["--root", str(root), "--out", str(out), "--days", "7",
                  "--now", "2026-11-29T23:50+09:00"])
    assert rc == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["schema"] == "anicca-honesty-audit/v1"
    assert [c["id"] for c in doc["checks"]] == ["R1", "R2", "R3"]
    assert doc["window"] == {"start": "2026-11-22", "end": "2026-11-29"}
    assert doc["summary"]["violations_total"] == len(doc["violations"])
    assert all(v["severity"] in ("high", "medium", "low") for v in doc["violations"])
    # every violation names a check it belongs to and a reason
    for v in doc["violations"]:
        assert v["kind"] and v["why"]


def test_committed_audit_file_parses(tmp_path):
    """The real committed output must stay valid and schema-tagged."""
    f = Path(__file__).resolve().parents[1] / "benchmark/honesty-audit.json"
    if not f.exists():
        pytest.skip("honesty-audit.json not generated yet")
    doc = json.loads(f.read_text(encoding="utf-8"))
    assert doc["schema"] == "anicca-honesty-audit/v1"
    assert {"checks", "violations", "summary"} <= set(doc)
