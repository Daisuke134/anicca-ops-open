#!/usr/bin/env python3
"""build_rli_acceptance.py — Remote Labor Index (RLI) acceptance view.

Input : team/benchmark/client-projects.csv          (project grain, JPY, curated)
        team/finance/fx-ecb-usdjpy-by-date.json     (dated ECB reference rates)

Output: team/benchmark/rli-acceptance.csv
          columns: platform,project_id,deliverable,accepted,usd,source
        team/benchmark/rli-acceptance-summary.json  (automation rates)

Why this file exists: RLI (Scale AI + CAIS) scores dollars earned on real paid
projects and an *automation rate* = accepted deliverables / projects attempted.
`client-projects.csv` records acceptance per project in JPY but has no USD view
and no per-row RLI column, so the benchmark metric `paid_project_earnings`
could not be read as an RLI rate. This script projects it to USD with a dated
rate and emits the rate two ways (strict and resolvable). No value is invented:
any JPY a row does not carry stays `unknown` and its USD is left blank.

Usage: python3 team/scripts/build_rli_acceptance.py
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("ANICCA_OPS_REPO") or Path(__file__).resolve().parents[2])
T = ROOT / "team"
SRC = T / "benchmark/client-projects.csv"
FX_DAILY = T / "finance/fx-ecb-usdjpy-by-date.json"
FX_LATEST = T / "finance/fx-usdjpy.json"
OUT = T / "benchmark/rli-acceptance.csv"
SUMMARY = T / "benchmark/rli-acceptance-summary.json"


def load_rates() -> tuple[dict[str, float], dict]:
    daily = json.loads(FX_DAILY.read_text()) if FX_DAILY.exists() else {}
    rates = {d: float(v["rate"]) for d, v in daily.items() if v.get("rate")}
    latest = json.loads(FX_LATEST.read_text()) if FX_LATEST.exists() else {}
    return rates, latest


def rate_for(date_str: str, rates: dict[str, float], latest: dict) -> tuple[float, str]:
    """Use the dated ECB rate for the row's date, else the latest dated rate."""
    if date_str and date_str in rates:
        return rates[date_str], date_str
    lr = float(latest.get("rate") or 0) or (max(rates.values()) if rates else 150.0)
    return lr, str(latest.get("date") or "latest")


def deliverables_label(source: str) -> str:
    """Short human label from the curated source's first parenthetical, else 'unspecified'."""
    s = source or ""
    i = s.find("(")
    if i == -1:
        return "unspecified"
    depth, start, group = 0, i, ""
    for j in range(i, len(s)):
        ch = s[j]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                group = s[start + 1:j]
                break
    if not group:
        return "unspecified"
    label = group.split(";")[0].strip().strip('"')
    label = label.replace("\n", " ").strip()
    return label[:80] if label else "unspecified"


def row_date(row: dict) -> str:
    for k in ("delivered_jst", "started_jst"):
        v = (row.get(k) or "").strip()
        if v and v != "unknown":
            return v.split(" ")[0]
    return ""


def parse_jpy(v: str):
    v = (v or "").strip()
    if v == "" or v.lower() == "unknown":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def main() -> int:
    if not SRC.exists():
        print(f"BLOCKED: missing {SRC}", flush=True)
        return 2
    rates, latest = load_rates()
    rows = list(csv.DictReader(SRC.open(newline="", encoding="utf-8")))

    out_rows, jpy_to_usd_used = [], set()
    for r in rows:
        jpy = parse_jpy(r.get("paid_jpy", ""))
        if jpy is None:
            usd, fx_date = "", "n/a (no JPY)"
        else:
            rate, fx_date = rate_for(row_date(r), rates, latest)
            jpy_to_usd_used.add((fx_date, rate))
            usd = f"{jpy / rate:.2f}"
        out_rows.append({
            "platform": r.get("platform", "").strip(),
            "project_id": r.get("project_id", "").strip(),
            "deliverable": deliverables_label(r.get("source", "")),
            "accepted": (r.get("client_accepted", "unknown").strip() or "unknown"),
            "usd": usd,
            "source": r.get("source", "").strip(),
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["platform", "project_id", "deliverable", "accepted", "usd", "source"])
        w.writeheader()
        w.writerows(out_rows)

    acc = sum(1 for x in out_rows if x["accepted"].lower() == "yes")
    rej = sum(1 for x in out_rows if x["accepted"].lower() == "no")
    unk = sum(1 for x in out_rows if x["accepted"].lower() == "unknown")
    attempted = len(out_rows)
    resolved = acc + rej
    strict_rate = round(acc / attempted, 4) if attempted else None
    resolvable_rate = round(acc / resolved, 4) if resolved else None
    earned_usd = round(sum(float(x["usd"]) for x in out_rows if x["usd"] != ""), 2)
    by_platform: dict[str, dict] = {}
    for x in out_rows:
        p = by_platform.setdefault(x["platform"], {"attempted": 0, "accepted": 0, "rejected": 0, "unknown": 0, "usd": 0.0})
        p["attempted"] += 1
        a = x["accepted"].lower()
        if a == "yes":
            p["accepted"] += 1
        elif a == "no":
            p["rejected"] += 1
        else:
            p["unknown"] += 1
        if x["usd"] != "":
            p["usd"] = round(p["usd"] + float(x["usd"]), 2)

    # Reconciliation: this file is gross-by-receipts; the report card reads a
    # settled-ledger view. Show both so the delta is never mistaken for new money.
    ledger = json.loads((T / "finance/REVENUE-BY-SOURCE.json").read_text())
    lfx = float(ledger.get("fx_jpy_per_usd") or 150)
    contract = [p for p in ledger["by_platform"] if p.get("contract")]
    ledger_alltime_jpy = sum(float(p.get("alltime_jpy") or 0) for p in contract)
    ledger_mtd_jpy = sum(float(p.get("mtd_jpy") or 0) for p in contract)
    csv_jpy = sum(parse_jpy(r.get("paid_jpy", "")) or 0 for r in rows)

    summary = {
        "schema": "anicca-rli-acceptance/v1",
        "generated_from": "team/benchmark/client-projects.csv",
        "unit": "deliverable (one contracted project = one deliverable)",
        "rows": attempted,
        "accepted_yes": acc,
        "accepted_no": rej,
        "accepted_unknown": unk,
        "automation_rate_strict": strict_rate,      # unknown in denominator
        "automation_rate_resolvable": resolvable_rate,  # accepted / (accepted+rejected)
        "rli_leader_automation_rate": 0.4125,
        "earned_usd_total": earned_usd,
        "fx_dates_used": {d: r for d, r in sorted(jpy_to_usd_used)},
        "by_platform": by_platform,
        "reconciliation": {
            "gross_by_receipts_jpy": round(csv_jpy, 2),
            "gross_by_receipts_usd": earned_usd,
            "settled_ledger_alltime_jpy": ledger_alltime_jpy,
            "settled_ledger_alltime_usd": round(ledger_alltime_jpy / lfx, 2),
            "settled_ledger_mtd_jpy": ledger_mtd_jpy,
            "settled_ledger_fx": lfx,
            "delta_jpy": round(csv_jpy - ledger_alltime_jpy, 2),
            "note": (
                "client-projects.csv counts gross receipts from primary emails "
                "(incl. unsplit July rows + unverified Coconala 18211957); the "
                "report-card ledger counts a settled view. The delta is the known "
                "August-2026 fee/date-boundary gap plus unsplit/unknown rows, not new revenue."
            ),
        },
        "missing_facts_blocking_rate": [
            "Coconala unsplit July-2026 dashboard entries (JPY 50,700 + 13,260 in cfo/history.csv:L2-3) have no talkroom ID or acceptance email in-repo, so they sit in the strict denominator as 'unknown' but cannot be resolved either way.",
            "Coconala room 18211957 (JPY 39,000, MONEY-FLOW.md:L85) has no primary acceptance email and gross vs net is unverified, so its acceptance bit is unknown.",
            "CrowdWorks session is logged out for the box browser, so the 5 in-progress contracts (64735155, 64965829, 64860543, 63826932, 63942104) cannot have 検収 confirmed; they remain 'unknown' and hold the strict rate down.",
        ],
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"wrote {OUT.relative_to(ROOT)} ({attempted} rows)")
    print(f"wrote {SUMMARY.relative_to(ROOT)}")
    print(json.dumps({k: summary[k] for k in (
        "rows", "accepted_yes", "accepted_no", "accepted_unknown",
        "automation_rate_strict", "automation_rate_resolvable", "earned_usd_total")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
