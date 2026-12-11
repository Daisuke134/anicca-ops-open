import csv
import datetime as dt
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("burn_audit", HERE / "burn_audit.py")
burn_audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(burn_audit)

ROOT = Path(__file__).resolve().parents[2]


def test_repo_json_and_csv_agree():
    """The committed expenses.json, the newest dated CSV and the row sum must agree.

    Freshness is deliberately not asserted here: a date-based assertion would turn
    red on its own after two weeks and read as a code regression. The stale-audit
    gate is `burn_audit.py --check` (daily money pass) and test_detects_stale_audit.
    """
    assert burn_audit.check(max_age_days=3650) == []


def test_detects_hand_typed_burn_drift(tmp_path):
    doc = json.loads((ROOT / "team/cfo/expenses.json").read_text(encoding="utf-8"))
    doc["monthly_burn_usd"] = round(float(doc["monthly_burn_usd"]) + 10, 2)
    exp = tmp_path / "expenses.json"
    exp.write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "burn-audit-2026-12-09.csv").write_text(
        ",".join(burn_audit.COLUMNS) + "\n", encoding="utf-8")
    errs = burn_audit.check(max_age_days=10_000, directory=tmp_path, expenses=exp)
    assert any("monthly_burn_usd" in e and "sum(burn_included)" in e for e in errs), errs


def test_detects_missing_owner_on_burned_row(tmp_path):
    doc = json.loads((ROOT / "team/cfo/expenses.json").read_text(encoding="utf-8"))
    for row in doc["subscriptions"]:
        if row.get("burn_included"):
            del row["owner"]
            break
    exp = tmp_path / "expenses.json"
    exp.write_text(json.dumps(doc), encoding="utf-8")
    errs = burn_audit.check(max_age_days=10_000, directory=tmp_path, expenses=exp)
    assert any("no owner" in e for e in errs), errs


def test_detects_stale_audit(tmp_path):
    doc = json.loads((ROOT / "team/cfo/expenses.json").read_text(encoding="utf-8"))
    exp = tmp_path / "expenses.json"
    exp.write_text(json.dumps(doc), encoding="utf-8")
    old = dt.date.today() - dt.timedelta(days=30)
    with (tmp_path / f"burn-audit-{old.isoformat()}.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=burn_audit.COLUMNS)
        w.writeheader()
    errs = burn_audit.check(max_age_days=14, directory=tmp_path, expenses=exp)
    assert any("days old" in e for e in errs), errs


def test_detects_csv_sum_mismatch(tmp_path):
    doc = json.loads((ROOT / "team/cfo/expenses.json").read_text(encoding="utf-8"))
    exp = tmp_path / "expenses.json"
    exp.write_text(json.dumps(doc), encoding="utf-8")
    with (tmp_path / "burn-audit-2026-12-09.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=burn_audit.COLUMNS)
        w.writeheader()
        row = {c: "" for c in burn_audit.COLUMNS}
        row.update({"item": "fake", "monthly_usd": "1.00", "in_burn": "1"})
        w.writerow(row)
    errs = burn_audit.check(max_age_days=10_000, directory=tmp_path, expenses=exp)
    assert any("in_burn sum" in e for e in errs), errs


def test_provider_basis_not_reconverted():
    row = {"amount": 3617, "currency": "JPY", "monthly_usd": 22.70,
           "usd_basis": "provider", "usd_amount": 22.70}
    assert burn_audit.row_usd(row, 161.05) == 22.70


def test_selftest_passes():
    assert burn_audit.selftest() == 0
