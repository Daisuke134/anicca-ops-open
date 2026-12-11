#!/usr/bin/env python3
"""Monthly burn re-measurement: one machine-readable truth for money_balance.

Why this exists: team/COSTS.md, team/cfo/expenses.json, team/benchmark/agent-costs.csv
and the dated burn-audit CSVs disagreed for weeks (Oct snapshot $647.78 vs live
$309.46 vs register ~$188), and the burn number silently rotted for 9 days because
nothing measured it. This script makes the sum mechanical:

  * every row in expenses.json carries `burn_included` (true = part of the live
    monthly run-rate), so `monthly_burn_usd` is the sum of those rows, not a
    hand-typed number;
  * JPY rows are converted with one dated ECB rate (team/finance/fx-usdjpy.json)
    unless the row is provider-billed in USD;
  * a dated CSV is written per audit, and `--check` fails when expenses.json,
    the newest CSV, and the JSON sum disagree, or when the newest audit is stale.

Usage:
  python3 team/scripts/burn_audit.py --write [--date YYYY-MM-DD] [--fx-rate R]
  python3 team/scripts/burn_audit.py --check [--max-age-days 14]
  python3 team/scripts/burn_audit.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPENSES = ROOT / "team/cfo/expenses.json"
FX = ROOT / "team/finance/fx-usdjpy.json"
CFO = ROOT / "team/cfo"

COLUMNS = [
    "line_id", "category", "item", "plan_or_cycle", "native_amount", "native_currency",
    "monthly_usd", "fx_basis", "status", "verdict", "in_burn", "post_cut_monthly_usd",
    "owner", "next_charge_or_review", "evidence_status", "source_files", "notes",
]
TERMINAL_STATUS = {
    "cancelled", "cancelled_nonrenewing", "expired", "paused", "prepaid",
    "discontinued", "free_or_unknown",
}
RAILWAY_USD = "Railway"


def load_fx(path: Path = FX) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    if not d.get("rate") or not d.get("date"):
        raise SystemExit(f"burn_audit: {path} has no rate/date; refusing to guess FX")
    return d


def row_usd(row: dict, rate: float) -> float:
    """Monthly USD for one subscription row on the dated ECB rate."""
    if row.get("usd_basis", "").startswith("provider"):
        return round(float(row.get("usd_amount", row.get("monthly_usd") or 0)), 2)
    amount = row.get("amount")
    if amount in (None, ""):
        return 0.0
    amount = float(amount)
    if (row.get("currency") or "USD").upper() == "JPY":
        return round(amount / rate, 2)
    return round(amount, 2)


def included(row: dict) -> bool:
    flag = row.get("burn_included")
    if isinstance(flag, bool):
        return flag
    return row.get("status") not in TERMINAL_STATUS


def compute(rows: list[dict], rate: float) -> dict:
    live = 0.0
    post_cut = 0.0
    for r in rows:
        usd = row_usd(r, rate)
        if not included(r):
            continue
        live += usd
        if str(r.get("verdict", "")).lower().startswith("keep"):
            post_cut += usd
    railway = next((row_usd(r, rate) for r in rows if RAILWAY_USD in r.get("vendor", "")), 0.0)
    return {
        "live": round(live, 2),
        "post_cut": round(post_cut, 2),
        "post_cut_railway_13": round(post_cut - railway + 13.00, 2) if railway else round(post_cut, 2),
        "railway_usd": railway,
        "n_included": sum(1 for r in rows if included(r)),
    }


def audit_rows(rows: list[dict], rate: float) -> list[dict]:
    out = []
    for i, r in enumerate(rows, start=1):
        usd = row_usd(r, rate)
        inc = included(r)
        keep = str(r.get("verdict", "")).lower().startswith("keep")
        out.append({
            "line_id": f"L{i:02d}",
            "category": r.get("status", ""),
            "item": r.get("vendor", ""),
            "plan_or_cycle": r.get("billing_cycle", ""),
            "native_amount": r.get("amount", ""),
            "native_currency": r.get("currency", ""),
            "monthly_usd": f"{usd:.2f}",
            "fx_basis": r.get("usd_basis") or (
                f"JPY/ECB {rate}" if (r.get("currency") or "USD").upper() == "JPY" else "provider_billed_usd"
            ),
            "status": r.get("status", ""),
            "verdict": r.get("verdict", ""),
            "in_burn": 1 if inc else 0,
            "post_cut_monthly_usd": f"{usd:.2f}" if (inc and keep) else "0.00",
            "owner": r.get("owner", ""),
            "next_charge_or_review": r.get("billing_cycle", ""),
            "evidence_status": ((r.get("evidence") or {}).get("status") or ""),
            "source_files": r.get("source", ""),
            "notes": r.get("reason", ""),
        })
    return out


def write_audit(date: str, fx: dict, rate: float, rows: list[dict]) -> tuple[Path, dict]:
    totals = compute(rows, rate)
    csv_path = CFO / f"burn-audit-{date}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in audit_rows(rows, rate):
            w.writerow(r)

    doc = json.loads(EXPENSES.read_text(encoding="utf-8"))
    doc["as_of"] = f"{date} (burn re-measured by team/scripts/burn_audit.py from team/COSTS.md, expenses.json, team/benchmark/agent-costs.csv)"
    doc["usdjpy"] = rate
    doc["burn_fx"] = {"rate": rate, "date": fx.get("date"), "source": fx.get("source")}
    doc["burn_definition"] = (
        "Sum of `burn_included: true` subscription rows at one dated ECB rate "
        "(provider-billed USD rows use their invoice amount). A cycle already paid with a "
        "confirmed non-renewal is excluded; a line with no cancellation or expiry evidence stays in."
    )
    doc["monthly_burn_usd"] = totals["live"]
    doc["monthly_burn_post_cut_usd"] = totals["post_cut"]
    doc["monthly_burn_post_cut_est_railway_usd"] = totals["post_cut_railway_13"]
    EXPENSES.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return csv_path, totals


def newest_csv(directory: Path = CFO) -> Path | None:
    files = sorted(directory.glob("burn-audit-*.csv"))
    return files[-1] if files else None


def check(max_age_days: int = 14, directory: Path = CFO, expenses: Path = EXPENSES) -> list[str]:
    errs: list[str] = []
    doc = json.loads(expenses.read_text(encoding="utf-8"))
    rows = doc.get("subscriptions", [])
    rate = float(doc.get("usdjpy") or 0)
    if rate <= 0:
        return ["expenses.json has no usdjpy rate"]
    totals = compute(rows, rate)
    burn = float(doc.get("monthly_burn_usd") or 0)
    if abs(totals["live"] - burn) > 0.05:
        errs.append(
            f"expenses.json monthly_burn_usd {burn:.2f} != sum(burn_included) {totals['live']:.2f}"
        )
    for i, r in enumerate(rows, start=1):
        if not included(r):
            continue
        for field in ("owner", "verdict", "source"):
            if not r.get(field):
                errs.append(f"row {i} ({r.get('vendor')}) burn_included but has no {field}")

    latest = newest_csv(directory)
    if latest is None:
        errs.append("no team/cfo/burn-audit-*.csv exists")
        return errs
    try:
        day = dt.date.fromisoformat(latest.stem.replace("burn-audit-", ""))
    except ValueError:
        return errs + [f"{latest.name}: cannot parse audit date"]
    age = (dt.date.today() - day).days
    if age > max_age_days:
        errs.append(f"{latest.name} is {age} days old (> {max_age_days}); re-run burn_audit.py --write")

    with latest.open(encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (rd.fieldnames or [])]
        if missing:
            errs.append(f"{latest.name} missing columns: {missing}")
        else:
            csv_sum = sum(float(r["monthly_usd"] or 0) for r in rd if r.get("in_burn") == "1")
            if abs(csv_sum - burn) > 0.5:
                errs.append(f"{latest.name} in_burn sum {csv_sum:.2f} != expenses.json {burn:.2f}")
    return errs


def selftest() -> int:
    rows = [
        {"vendor": "A (JPY)", "amount": 16000, "currency": "JPY", "status": "active",
         "verdict": "keep", "owner": "x", "source": "s", "burn_included": True},
        {"vendor": "B (USD cut)", "amount": 40.0, "currency": "USD", "status": "active",
         "verdict": "cancel", "owner": "x", "source": "s", "burn_included": True},
        {"vendor": "Railway", "amount": 24.96, "currency": "USD", "status": "active",
         "verdict": "keep", "owner": "x", "source": "s", "burn_included": True},
        {"vendor": "C (ended)", "amount": 0, "currency": "USD", "status": "expired",
         "verdict": "cancelled", "owner": "x", "source": "s"},
    ]
    t = compute(rows, 160.0)
    ok = True
    def want(name, cond):
        nonlocal ok
        print(("OK   " if cond else "FAIL ") + name)
        ok = ok and cond
    want("JPY converted on dated rate (16000/160=100)", abs(row_usd(rows[0], 160.0) - 100.0) < 1e-9)
    want("live burn = 100 + 40 + 24.96", abs(t["live"] - 164.96) < 1e-9)
    want("post-cut keeps only verdict=keep", abs(t["post_cut"] - 124.96) < 1e-9)
    want("est railway $13 variant", abs(t["post_cut_railway_13"] - 113.00) < 1e-9)
    want("ended row excluded by status", not included(rows[3]))
    # sensitivity: a hand-typed burn that no longer matches the rows must be caught
    rows2 = json.loads(json.dumps(rows))
    rows2[0]["amount"] = 24000
    want("drift in a native amount changes the total", abs(compute(rows2, 160.0)["live"] - (164.96 + 50)) < 1e-9)
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="recompute expenses.json + write dated CSV")
    ap.add_argument("--check", action="store_true", help="fail on JSON/CSV drift or a stale audit")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--fx-rate", type=float)
    ap.add_argument("--max-age-days", type=int, default=14)
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.check:
        errs = check(args.max_age_days)
        for e in errs:
            print("FAIL " + e)
        if errs:
            return 1
        doc = json.loads(EXPENSES.read_text(encoding="utf-8"))
        t = compute(doc["subscriptions"], float(doc["usdjpy"]))
        print(f"RESULT burn_audit OK burn=${t['live']:.2f} post_cut=${t['post_cut']:.2f} "
              f"rows={t['n_included']} fx={doc['usdjpy']}")
        return 0
    if args.write:
        fx = load_fx()
        rate = args.fx_rate or float(fx["rate"])
        doc = json.loads(EXPENSES.read_text(encoding="utf-8"))
        path, t = write_audit(args.date, fx, rate, doc["subscriptions"])
        print(f"wrote {path.relative_to(ROOT)}")
        print(f"RESULT burn=${t['live']:.2f} post_cut=${t['post_cut']:.2f} "
              f"post_cut_railway13=${t['post_cut_railway_13']:.2f} rows={t['n_included']} fx={rate}")
        for r in audit_rows(doc["subscriptions"], rate):
            if r["in_burn"] == "1":
                print(f"| {r['line_id']} | {r['item']} | {r['plan_or_cycle']} | {r['native_amount']} {r['native_currency']} "
                      f"| **${r['monthly_usd']}** | {r['fx_basis']} | {r['verdict']} | {r['owner']} | {r['evidence_status']} |")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
