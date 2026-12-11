#!/usr/bin/env python3
"""build_rli_acceptance.py -- Remote Labor Index (RLI) acceptance builder and drift check.

Input : team/benchmark/client-projects.csv          (project grain, JPY, curated)
        team/finance/fx-ecb-usdjpy-by-date.json     (dated ECB reference rates)
        team/finance/fx-usdjpy.json                 (latest dated ECB fallback)
        team/finance/REVENUE-BY-SOURCE.json         (settled contract ledger)

Output: team/benchmark/rli-acceptance.csv
          columns: platform,project_id,deliverable,accepted,usd,source
        team/benchmark/rli-acceptance-summary.json  (automation rates + dynamic blockers)

Usage:
  python3 team/scripts/build_rli_acceptance.py             # regenerate CSV + summary JSON
  python3 team/scripts/build_rli_acceptance.py --check     # fail closed on schema or drift
  python3 team/scripts/build_rli_acceptance.py --selftest  # prove validator sensitivity offline

Exit codes: 0 ok, 1 validation/drift failure, 2 missing required input file.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import tempfile
from pathlib import Path

REQUIRED_SRC_COLS = (
    "platform",
    "project_id",
    "started_jst",
    "delivered_jst",
    "client_accepted",
    "paid_jpy",
    "source",
)
OUT_COLS = ("platform", "project_id", "deliverable", "accepted", "usd", "source")
VALID_ACCEPTED = {"yes", "no", "unknown"}
REPO_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])((?:team|files|marketing|docs|scripts)/[A-Za-z0-9_./-]+)(?::L\d+(?:-\d+)?(?:,L\d+(?:-\d+)?)*)?"
)


def default_repo_root() -> Path:
    return Path(os.environ.get("ANICCA_OPS_REPO") or Path(__file__).resolve().parents[2])


def load_fx_tables(repo: Path) -> tuple[dict[str, float], dict]:
    fx_daily = repo / "team/finance/fx-ecb-usdjpy-by-date.json"
    fx_latest = repo / "team/finance/fx-usdjpy.json"
    daily = json.loads(fx_daily.read_text(encoding="utf-8")) if fx_daily.exists() else {}
    rates = {d: float(v["rate"]) for d, v in daily.items() if v.get("rate")}
    latest = json.loads(fx_latest.read_text(encoding="utf-8")) if fx_latest.exists() else {}
    return rates, latest


DATE_IN_SRC_RE = re.compile(r"\b(202[5-9]-\d{2}-\d{2})\b")


def fx_rate_for_date(date_str: str, rates: dict[str, float], latest: dict) -> tuple[float, str]:
    """Use dated ECB rate for date_str, else nearest prior dated ECB rate, else latest fallback."""
    if date_str and date_str in rates:
        return rates[date_str], date_str
    if date_str and rates:
        prior = [d for d in rates if d <= date_str]
        if prior:
            best = max(prior)
            return rates[best], best
    lr = float(latest.get("rate") or 0) or (max(rates.values()) if rates else 150.0)
    return lr, str(latest.get("date") or "latest")


def parse_deliverable_label(source: str) -> str:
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
                group = s[start + 1 : j]
                break
    if not group:
        return "unspecified"
    label = group.split(";")[0].strip().strip('"').replace("\n", " ").strip()
    return label[:80] if label else "unspecified"


def extract_row_date(row: dict) -> str:
    for k in ("delivered_jst", "started_jst"):
        v = (row.get(k) or "").strip()
        if v and v != "unknown":
            return v.split(" ")[0]
    src = row.get("source") or ""
    paren_idx = src.find("(")
    search_text = src[paren_idx:] if paren_idx != -1 else src
    match = DATE_IN_SRC_RE.search(search_text)
    return match.group(1) if match else ""


def parse_paid_jpy(v: str) -> float | None:
    v = (v or "").strip()
    if v == "" or v.lower() == "unknown":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def validate_source_rows(rows: list[dict], fieldnames: list[str] | None, repo: Path) -> list[str]:
    """Check schema, enums, numeric JPY, duplicate project IDs, and cited file existence."""
    errors: list[str] = []
    if not fieldnames or tuple(fieldnames) != REQUIRED_SRC_COLS:
        errors.append(f"client-projects.csv header mismatch: got {fieldnames}, expected {list(REQUIRED_SRC_COLS)}")
        return errors
    if not rows:
        errors.append("client-projects.csv has 0 data rows")
        return errors

    seen_ids: dict[tuple[str, str], int] = {}
    for idx, r in enumerate(rows, start=2):
        plat = (r.get("platform") or "").strip()
        pid = (r.get("project_id") or "").strip()
        acc = (r.get("client_accepted") or "").strip().lower()
        jpy_raw = (r.get("paid_jpy") or "").strip()
        src = (r.get("source") or "").strip()

        if not plat:
            errors.append(f"row {idx}: empty platform")
        if not pid:
            errors.append(f"row {idx}: empty project_id")
        if acc not in VALID_ACCEPTED:
            errors.append(f"row {idx} ({plat}/{pid}): invalid client_accepted={acc!r}")
        if jpy_raw.lower() != "unknown":
            parsed_jpy = parse_paid_jpy(jpy_raw)
            if parsed_jpy is None or parsed_jpy < 0:
                errors.append(f"row {idx} ({plat}/{pid}): invalid paid_jpy={jpy_raw!r}")
        if not src:
            errors.append(f"row {idx} ({plat}/{pid}): empty source")

        if plat and pid and pid.lower() != "unknown":
            key = (plat, pid)
            if key in seen_ids:
                errors.append(f"row {idx}: duplicate (platform, project_id)={key} (first at row {seen_ids[key]})")
            else:
                seen_ids[key] = idx

        cited = REPO_PATH_RE.findall(src)
        if not cited:
            errors.append(f"row {idx} ({plat}/{pid}): source cites no repo path")
        for raw_path in cited:
            clean_path = raw_path.rstrip(".,;)")
            if not (repo / clean_path).exists():
                errors.append(f"row {idx} ({plat}/{pid}): cited source path missing: {clean_path}")

    return errors


def build_unknown_clusters(out_rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Derive unknown-acceptance clusters directly from the current rows."""
    grouped: dict[str, dict] = {}
    for x in out_rows:
        if x["accepted"].lower() != "unknown":
            continue
        plat = x["platform"]
        g = grouped.setdefault(
            plat,
            {"platform": plat, "unknown_count": 0, "project_ids": [], "unverified_usd": 0.0, "unsplit_count": 0},
        )
        g["unknown_count"] += 1
        pid = x["project_id"]
        if pid.lower() == "unknown":
            g["unsplit_count"] += 1
        else:
            g["project_ids"].append(pid)
        if x["usd"] != "":
            g["unverified_usd"] = round(g["unverified_usd"] + float(x["usd"]), 2)

    clusters: list[dict] = []
    for g in grouped.values():
        parts = []
        if g["project_ids"]:
            parts.append("IDs " + ", ".join(g["project_ids"]))
        if g["unsplit_count"]:
            parts.append(f"{g['unsplit_count']} unsplit dashboard row(s)")
        id_desc = "; ".join(parts) if parts else "no IDs"
        usd_note = f", ${g['unverified_usd']:.2f} unverified USD" if g["unverified_usd"] > 0 else ""
        summary = (
            f"{g['platform']}: {g['unknown_count']} unknown row(s) ({id_desc}{usd_note}) "
            f"lack primary acceptance or rejection confirmation in-repo."
        )
        clusters.append({
            "platform": g["platform"],
            "unknown_count": g["unknown_count"],
            "project_ids": g["project_ids"],
            "unsplit_count": g["unsplit_count"],
            "unverified_usd": g["unverified_usd"],
            "summary": summary,
        })

    clusters.sort(key=lambda c: (-c["unknown_count"], -c["unverified_usd"], c["platform"]))
    top3 = [c["summary"] for c in clusters[:3]]
    return clusters, top3


def render_rli_artifacts(repo: Path) -> tuple[str, dict, list[str]]:
    """Build CSV text and summary dict in memory, plus any validation errors."""
    src_path = repo / "team/benchmark/client-projects.csv"
    ledger_path = repo / "team/finance/REVENUE-BY-SOURCE.json"

    with src_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames) if reader.fieldnames else None

    errors = validate_source_rows(rows, fieldnames, repo)
    if errors:
        return "", {}, errors

    rates, latest = load_fx_tables(repo)
    out_rows: list[dict] = []
    jpy_to_usd_used: set[tuple[str, float]] = set()
    accepted_jpy = 0.0
    unverified_paid_jpy = 0.0

    for r in rows:
        acc_val = (r.get("client_accepted") or "unknown").strip().lower()
        jpy = parse_paid_jpy(r.get("paid_jpy", ""))
        if jpy is None:
            usd = ""
        elif jpy == 0:
            usd = "0.00"
        else:
            rate, fx_date = fx_rate_for_date(extract_row_date(r), rates, latest)
            jpy_to_usd_used.add((fx_date, rate))
            usd = f"{jpy / rate:.2f}"
            if acc_val == "yes":
                accepted_jpy += jpy
            elif jpy > 0:
                unverified_paid_jpy += jpy
        out_rows.append({
            "platform": r.get("platform", "").strip(),
            "project_id": r.get("project_id", "").strip(),
            "deliverable": parse_deliverable_label(r.get("source", "")),
            "accepted": acc_val,
            "usd": usd,
            "source": r.get("source", "").strip(),
        })

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(OUT_COLS), lineterminator="\n")
    writer.writeheader()
    writer.writerows(out_rows)
    csv_text = buf.getvalue()

    acc = sum(1 for x in out_rows if x["accepted"] == "yes")
    rej = sum(1 for x in out_rows if x["accepted"] == "no")
    unk = sum(1 for x in out_rows if x["accepted"] == "unknown")
    attempted = len(out_rows)
    resolved = acc + rej
    strict_rate = round(acc / attempted, 4) if attempted else None
    resolvable_rate = round(acc / resolved, 4) if resolved else None
    earned_usd_accepted = round(
        sum(float(x["usd"]) for x in out_rows if x["accepted"] == "yes" and x["usd"] != ""), 2
    )
    paid_usd_unverified = round(
        sum(float(x["usd"]) for x in out_rows if x["accepted"] != "yes" and x["usd"] != ""), 2
    )
    earned_usd_total = round(earned_usd_accepted + paid_usd_unverified, 2)

    by_platform: dict[str, dict] = {}
    for x in out_rows:
        p = by_platform.setdefault(
            x["platform"],
            {"attempted": 0, "accepted": 0, "rejected": 0, "unknown": 0, "usd_accepted": 0.0, "usd": 0.0},
        )
        p["attempted"] += 1
        a = x["accepted"]
        if a == "yes":
            p["accepted"] += 1
        elif a == "no":
            p["rejected"] += 1
        else:
            p["unknown"] += 1
        if x["usd"] != "":
            val = float(x["usd"])
            p["usd"] = round(p["usd"] + val, 2)
            if a == "yes":
                p["usd_accepted"] = round(p["usd_accepted"] + val, 2)

    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    lfx = float(ledger.get("fx_jpy_per_usd") or 150)
    contract = [p for p in ledger["by_platform"] if p.get("contract")]
    ledger_by_name = {p["name"]: p for p in ledger["by_platform"]}
    ledger_alltime_jpy = sum(float(p.get("alltime_jpy") or 0) for p in contract)
    ledger_mtd_jpy = sum(float(p.get("mtd_jpy") or 0) for p in contract)
    ledger_measured = [p["name"] for p in contract if p.get("mtd_jpy") is not None]
    csv_jpy = sum(parse_paid_jpy(r.get("paid_jpy", "")) or 0.0 for r in rows)

    accepted_jpy_by_platform: dict[str, float] = {}
    for r in rows:
        if (r.get("client_accepted") or "").strip().lower() == "yes":
            amt = parse_paid_jpy(r.get("paid_jpy", ""))
            if amt and amt > 0:
                plat = (r.get("platform") or "").strip()
                accepted_jpy_by_platform[plat] = round(accepted_jpy_by_platform.get(plat, 0.0) + amt, 2)

    unwired_accepted: list[dict] = []
    for plat, acc_plat_jpy in sorted(accepted_jpy_by_platform.items()):
        entry = ledger_by_name.get(plat)
        if entry is None or entry.get("alltime_jpy") is None or entry.get("mtd_jpy") is None:
            unwired_accepted.append({
                "platform": plat,
                "accepted_jpy": acc_plat_jpy,
                "ledger_alltime_jpy": None if entry is None else entry.get("alltime_jpy"),
                "ledger_mtd_jpy": None if entry is None else entry.get("mtd_jpy"),
            })

    if unwired_accepted:
        unwired_desc = ", ".join(f"{u['platform']} (JPY {u['accepted_jpy']:g})" for u in unwired_accepted)
        delta_note = (
            "The delta vs settled_ledger_alltime_jpy reflects the Coconala gross-vs-net/date-boundary gap "
            f"plus unwired accepted payouts in REVENUE-BY-SOURCE.json: {unwired_desc}."
        )
    else:
        delta_note = (
            "All platforms with accepted RLI payouts are wired into REVENUE-BY-SOURCE.json; "
            "the remaining delta vs settled_ledger_alltime_jpy reflects Coconala gross-vs-net "
            "and August-2026 date-boundary differences."
        )

    clusters_all, missing_top3 = build_unknown_clusters(out_rows)

    summary = {
        "schema": "anicca-rli-acceptance/v2",
        "generated_from": "team/benchmark/client-projects.csv",
        "unit": "deliverable (one contracted project = one deliverable)",
        "rows": attempted,
        "accepted_yes": acc,
        "accepted_no": rej,
        "accepted_unknown": unk,
        "automation_rate_strict": strict_rate,
        "automation_rate_resolvable": resolvable_rate,
        "rli_leader_automation_rate": 0.4125,
        "earned_usd_accepted": earned_usd_accepted,
        "paid_usd_unverified": paid_usd_unverified,
        "earned_usd_total": earned_usd_total,
        "fx_dates_used": {d: r for d, r in sorted(jpy_to_usd_used)},
        "by_platform": by_platform,
        "reconciliation": {
            "accepted_only_jpy": round(accepted_jpy, 2),
            "unverified_paid_jpy": round(unverified_paid_jpy, 2),
            "gross_by_receipts_jpy": round(csv_jpy, 2),
            "gross_by_receipts_usd": earned_usd_total,
            "settled_ledger_alltime_jpy": ledger_alltime_jpy,
            "settled_ledger_alltime_usd": round(ledger_alltime_jpy / lfx, 2),
            "settled_ledger_mtd_jpy": ledger_mtd_jpy,
            "settled_ledger_fx": lfx,
            "contract_platforms_measured": len(ledger_measured),
            "contract_platforms_measured_names": ledger_measured,
            "contract_platforms_total": len(contract),
            "unwired_accepted_platforms": unwired_accepted,
            "delta_jpy": round(csv_jpy - ledger_alltime_jpy, 2),
            "note": (
                "earned_usd_accepted counts strictly accepted deliverables (RLI rule); "
                "paid_usd_unverified counts dashboard totals lacking project-level acceptance proof "
                "(unsplit July Coconala rows + unverified room 18211957). "
                + delta_note
            ),
        },
        "missing_facts_blocking_rate": missing_top3,
        "unknown_clusters_all": clusters_all,
    }
    return csv_text, summary, []


def check_revenue_ledger_csv_sync(repo: Path) -> list[str]:
    """Verify REVENUE-BY-SOURCE.csv uses LF and agrees with measured contract platforms in JSON."""
    ledger_json = repo / "team/finance/REVENUE-BY-SOURCE.json"
    ledger_csv = repo / "team/finance/REVENUE-BY-SOURCE.csv"
    issues: list[str] = []

    if not ledger_csv.exists():
        return [f"missing required ledger CSV: {ledger_csv.relative_to(repo)}"]

    raw_bytes = ledger_csv.read_bytes()
    crlf_count = raw_bytes.count(b"\r\n")
    if crlf_count:
        issues.append(
            f"CRLF line endings in {ledger_csv.relative_to(repo)} ({crlf_count} lines; expected LF from build_revenue_ledger.py)"
        )

    ledger = json.loads(ledger_json.read_text(encoding="utf-8"))
    with ledger_csv.open(newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))

    csv_alltime_by_plat: dict[str, float] = {}
    stale_not_connected: set[tuple[str, str]] = set()
    for r in csv_rows:
        plat = (r.get("platform") or "").strip()
        prod = (r.get("product") or "").strip()
        status = (r.get("status") or "").strip()
        amt_raw = (r.get("amount_jpy") or "").strip()
        if amt_raw:
            try:
                amt = float(amt_raw)
            except ValueError:
                issues.append(f"non-numeric amount_jpy in {ledger_csv.relative_to(repo)} for {plat}: {amt_raw!r}")
                continue
            if not status.startswith("ordered"):
                csv_alltime_by_plat[plat] = round(csv_alltime_by_plat.get(plat, 0.0) + amt, 2)
        elif status.startswith("not connected"):
            stale_not_connected.add((plat, prod))

    for entry in ledger.get("by_platform", []):
        if not entry.get("contract"):
            continue
        plat = str(entry.get("name") or "").strip()
        json_alltime = entry.get("alltime_jpy")
        if json_alltime is None:
            continue
        csv_total = round(csv_alltime_by_plat.get(plat, 0.0), 2)
        if abs(csv_total - float(json_alltime)) > 0.01:
            issues.append(
                f"drift between REVENUE-BY-SOURCE.csv and REVENUE-BY-SOURCE.json for contract platform "
                f"{plat}: csv_alltime_jpy={csv_total} != json_alltime_jpy={json_alltime}"
            )
        if float(json_alltime) > 0 and (plat, f"{plat} contract work") in stale_not_connected:
            issues.append(
                f"stale 'not connected' row in {ledger_csv.relative_to(repo)} for measured contract platform {plat}"
            )

    return issues


def check_peer_comparison_sync(repo: Path, summary: dict) -> list[str]:
    """Fail closed if peer-comparison.json still claims RLI acceptance is UNMEASURED when rows exist."""
    peer_path = repo / "team/benchmark/peer-comparison.json"
    if not peer_path.exists() or int(summary.get("rows") or 0) <= 0:
        return []
    try:
        data = json.loads(peer_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid JSON in {peer_path.relative_to(repo)}: {exc}"]
    issues: list[str] = []
    for area in data.get("areas", []):
        if area.get("our_metric") == "paid_project_earnings":
            verdict = str(area.get("verdict") or "")
            if verdict.strip().upper().startswith("UNMEASURED") or "no automation rate yet" in verdict.lower():
                issues.append(
                    f"stale Paid client work verdict in {peer_path.relative_to(repo)}: claims UNMEASURED while "
                    f"rli-acceptance-summary.json has {summary['rows']} rows ({summary['accepted_yes']} accepted)"
                )
    return issues


def check_rli_sync(repo: Path) -> tuple[bool, list[str]]:
    """Verify source CSV integrity and exact sync with rli-acceptance.csv + summary JSON + ledger CSV + peer comparison."""
    src_path = repo / "team/benchmark/client-projects.csv"
    ledger_path = repo / "team/finance/REVENUE-BY-SOURCE.json"
    out_csv = repo / "team/benchmark/rli-acceptance.csv"
    out_summary = repo / "team/benchmark/rli-acceptance-summary.json"

    for p in (src_path, ledger_path):
        if not p.exists():
            return False, [f"missing required input: {p.relative_to(repo)}"]

    csv_text, summary, errors = render_rli_artifacts(repo)
    if errors:
        return False, errors

    issues: list[str] = []
    issues.extend(check_revenue_ledger_csv_sync(repo))
    issues.extend(check_peer_comparison_sync(repo, summary))
    expected_summary_text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"

    if not out_csv.exists():
        issues.append(f"missing output: {out_csv.relative_to(repo)}")
    else:
        actual_csv = out_csv.read_text(encoding="utf-8").replace("\r\n", "\n")
        if actual_csv != csv_text:
            issues.append(
                f"drift in {out_csv.relative_to(repo)}: committed CSV does not match build_rli_acceptance.py output"
            )

    if not out_summary.exists():
        issues.append(f"missing output: {out_summary.relative_to(repo)}")
    else:
        actual_summary = out_summary.read_text(encoding="utf-8").replace("\r\n", "\n")
        if actual_summary != expected_summary_text:
            issues.append(
                f"drift in {out_summary.relative_to(repo)}: committed summary JSON does not match build_rli_acceptance.py output"
            )

    return len(issues) == 0, issues


def run_selftest() -> int:
    """Prove sensitivity offline: valid build passes, every defect class fails closed."""
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        (repo / "team/benchmark").mkdir(parents=True)
        (repo / "team/finance").mkdir(parents=True)
        (repo / "team/evidence.md").write_text("ok\n", encoding="utf-8")
        (repo / "team/finance/fx-ecb-usdjpy-by-date.json").write_text(
            json.dumps({"2026-11-22": {"rate": 160.0}}), encoding="utf-8"
        )
        (repo / "team/finance/fx-usdjpy.json").write_text(
            json.dumps({"rate": 160.0, "date": "2026-12-04"}), encoding="utf-8"
        )
        (repo / "team/finance/REVENUE-BY-SOURCE.json").write_text(
            json.dumps({
                "fx_jpy_per_usd": 160.0,
                "by_platform": [
                    {"name": "CrowdWorks", "contract": True, "mtd_jpy": 0, "alltime_jpy": 1600},
                    {"name": "Lancers", "contract": True, "mtd_jpy": None, "alltime_jpy": None},
                ],
            }),
            encoding="utf-8",
        )
        ledger_csv_path = repo / "team/finance/REVENUE-BY-SOURCE.csv"
        clean_ledger_csv = (
            "date,platform,product,amount_jpy,amount_orig,currency,status,source\n"
            "2026-11-22,CrowdWorks,CrowdWorks contract work,1600,1600,JPY,検収済み・入金予定,team/evidence.md:L1\n"
        )
        ledger_csv_path.write_text(clean_ledger_csv, encoding="utf-8", newline="\n")

        src_csv = repo / "team/benchmark/client-projects.csv"
        base_rows = (
            "platform,project_id,started_jst,delivered_jst,client_accepted,paid_jpy,source\n"
            "CrowdWorks,101,2026-11-20,2026-11-22,yes,1600,team/evidence.md:L1 (Task A; settled)\n"
            "Lancers,202,2026-11-21,unknown,unknown,3200,team/evidence.md:L1 (Task B; unverified)\n"
        )
        src_csv.write_text(base_rows, encoding="utf-8")

        csv_text, summary, errs = render_rli_artifacts(repo)
        assert not errs, f"unexpected build errors: {errs}"
        assert summary["earned_usd_accepted"] == 10.0, summary
        assert summary["paid_usd_unverified"] == 20.0, summary
        assert summary["earned_usd_total"] == 30.0, summary
        assert any("202" in s for s in summary["missing_facts_blocking_rate"]), summary

        (repo / "team/benchmark/rli-acceptance.csv").write_text(csv_text, encoding="utf-8")
        (repo / "team/benchmark/rli-acceptance-summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        ok, issues = check_rli_sync(repo)
        assert ok and not issues, f"clean check failed: {issues}"

        # Defect 1: drifted CSV (manual USD edit)
        (repo / "team/benchmark/rli-acceptance.csv").write_text(
            csv_text.replace("10.00", "9.99"), encoding="utf-8"
        )
        ok, issues = check_rli_sync(repo)
        assert not ok and any("rli-acceptance.csv" in i for i in issues), issues
        (repo / "team/benchmark/rli-acceptance.csv").write_text(csv_text, encoding="utf-8")

        # Defect 2: stale summary JSON
        stale = dict(summary, accepted_yes=99)
        (repo / "team/benchmark/rli-acceptance-summary.json").write_text(
            json.dumps(stale, indent=2) + "\n", encoding="utf-8"
        )
        ok, issues = check_rli_sync(repo)
        assert not ok and any("rli-acceptance-summary.json" in i for i in issues), issues

        # Defect 3: invalid client_accepted enum
        src_csv.write_text(base_rows.replace(",yes,", ",maybe,"), encoding="utf-8")
        ok, issues = check_rli_sync(repo)
        assert not ok and any("invalid client_accepted" in i for i in issues), issues

        # Defect 4: duplicate (platform, project_id)
        src_csv.write_text(
            base_rows + "CrowdWorks,101,2026-11-22,2026-11-22,yes,160,team/evidence.md:L1 (Dup)\n",
            encoding="utf-8",
        )
        ok, issues = check_rli_sync(repo)
        assert not ok and any("duplicate" in i for i in issues), issues

        # Defect 5: missing cited source path
        src_csv.write_text(base_rows.replace("team/evidence.md", "team/no-such-file.md"), encoding="utf-8")
        ok, issues = check_rli_sync(repo)
        assert not ok and any("missing" in i for i in issues), issues
        src_csv.write_text(base_rows, encoding="utf-8")
        (repo / "team/benchmark/rli-acceptance-summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        # Defect 6: CRLF line endings in REVENUE-BY-SOURCE.csv
        ledger_csv_path.write_bytes(clean_ledger_csv.replace("\n", "\r\n").encode("utf-8"))
        ok, issues = check_rli_sync(repo)
        assert not ok and any("CRLF" in i for i in issues), issues

        # Defect 7: REVENUE-BY-SOURCE.csv missing CrowdWorks payout present in REVENUE-BY-SOURCE.json
        ledger_csv_path.write_text(
            "date,platform,product,amount_jpy,amount_orig,currency,status,source\n"
            "2026-12-07,CrowdWorks,CrowdWorks contract work,,,JPY,not connected: stale,team/evidence.md:L1\n",
            encoding="utf-8",
            newline="\n",
        )
        ok, issues = check_rli_sync(repo)
        assert not ok and any("CrowdWorks" in i and "drift" in i for i in issues), issues
        assert any("not connected" in i for i in issues), issues
        ledger_csv_path.write_text(clean_ledger_csv, encoding="utf-8", newline="\n")

        # Defect 8: stale UNMEASURED verdict in peer-comparison.json
        peer_path = repo / "team/benchmark/peer-comparison.json"
        peer_path.write_text(
            json.dumps({"areas": [{"our_metric": "paid_project_earnings", "verdict": "UNMEASURED: no automation rate yet"}]}),
            encoding="utf-8",
        )
        ok, issues = check_rli_sync(repo)
        assert not ok and any("peer-comparison.json" in i for i in issues), issues
        peer_path.unlink()

        # Resolution dynamics: flipping Lancers 202 to yes removes it from missing_facts_blocking_rate
        # and flags Lancers in unwired_accepted_platforms until wired into REVENUE-BY-SOURCE.json
        src_csv.write_text(base_rows.replace(",unknown,3200,", ",yes,3200,"), encoding="utf-8")
        _, summary2, errs2 = render_rli_artifacts(repo)
        assert not errs2 and summary2["accepted_unknown"] == 0, summary2
        assert summary2["earned_usd_accepted"] == 30.0 and summary2["paid_usd_unverified"] == 0.0, summary2
        assert summary2["missing_facts_blocking_rate"] == [], summary2
        assert [u["platform"] for u in summary2["reconciliation"]["unwired_accepted_platforms"]] == ["Lancers"], summary2

    print("SELFTEST PASS: 11/11 checks (clean sync, CSV drift, summary drift, bad enum, duplicate ID, missing source, ledger CSV CRLF, ledger CSV/JSON mismatch, stale peer verdict, dynamic blocker drop, unwired ledger detection)")
    return 0


def parse_cli() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Build or verify RLI acceptance artifacts.")
    ap.add_argument("--check", action="store_true", help="Verify schema and zero drift (no writes).")
    ap.add_argument("--selftest", action="store_true", help="Run offline sensitivity self-test.")
    ap.add_argument("--repo", type=Path, default=None, help="Override repo root path.")
    return ap.parse_args()


def main() -> int:
    args = parse_cli()
    if args.selftest:
        return run_selftest()

    repo = args.repo or default_repo_root()
    src_path = repo / "team/benchmark/client-projects.csv"
    ledger_path = repo / "team/finance/REVENUE-BY-SOURCE.json"

    if args.check:
        if not src_path.exists() or not ledger_path.exists():
            print(f"BLOCKED: missing required input under {repo}", flush=True)
            return 2
        ok, issues = check_rli_sync(repo)
        if not ok:
            for item in issues:
                print(f"FAIL: {item}", flush=True)
            return 1
        print("OK: client-projects.csv, rli-acceptance.csv, and rli-acceptance-summary.json are valid and in sync")
        return 0

    if not src_path.exists():
        print(f"BLOCKED: missing {src_path}", flush=True)
        return 2
    if not ledger_path.exists():
        print(f"BLOCKED: missing {ledger_path}", flush=True)
        return 2

    csv_text, summary, errors = render_rli_artifacts(repo)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", flush=True)
        return 1

    out_csv = repo / "team/benchmark/rli-acceptance.csv"
    out_summary = repo / "team/benchmark/rli-acceptance-summary.json"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_csv.write_text(csv_text, encoding="utf-8")
    out_summary.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"wrote {out_csv.relative_to(repo)} ({summary['rows']} rows)")
    print(f"wrote {out_summary.relative_to(repo)}")
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "rows",
                    "accepted_yes",
                    "accepted_no",
                    "accepted_unknown",
                    "automation_rate_strict",
                    "automation_rate_resolvable",
                    "earned_usd_accepted",
                    "paid_usd_unverified",
                    "earned_usd_total",
                )
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
