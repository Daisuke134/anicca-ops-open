#!/usr/bin/env python3
"""hourly_improve.py — one deterministic, cron-able pass over the four hourly improvement lanes.

Lanes (runbook: team/runbooks/HOURLY-IMPROVEMENT-LOOP.md):
  model        team/bench/colab/LEDGER.jsonl + CHAMPION.json   (GPU post-training ratchet)
  eval         team/benchmark/latest.json + files/eval/managerbench/baseline-*.json
  product      team/product/sim-product/ (intervention simulation product)
  publication  files/research-book-master.md + files/autonomous-company-book.md
               + files/research-master-deck/master-deck.md

The script judges state only. It never trains, never edits a grader or held-out set,
never sends/posts/buys, and writes nothing unless --apply is given.

Usage:
  python3 team/scripts/hourly_improve.py --dry-run          # print, write nothing
  python3 team/scripts/hourly_improve.py --apply            # append ledger + next-task hints
  python3 team/scripts/hourly_improve.py --apply --json     # same, machine output

Exit: 0 all lanes OK/DEGRADED-SOURCED, 1 some lane STALE/FAILED/REGRESSION, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(os.environ.get("ANICCA_OPS_REPO") or Path(__file__).resolve().parents[2])

MODEL_STALE_H = 2.0      # hourly cadence lane
EVAL_STALE_H = 30.0      # eval re-run is daily
PRODUCT_STALE_H = 24.0
PUBLICATION_STALE_H = 24.0

LEDGER_OUT = ROOT / "team/benchmark/hourly-improve.jsonl"

BAD = {"STALE", "FAILED", "REGRESSION", "BLOCKED"}


def now_jst() -> datetime:
    return datetime.now(JST)


def load_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return d if isinstance(d, dict) else {}


def jsonl(p: Path) -> list[dict]:
    out: list[dict] = []
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def parse_jst(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.strip().removesuffix("JST").strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[: len(fmt)], fmt).replace(tzinfo=JST)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(JST)
    except ValueError:
        return None


def age_h(ts: datetime | None, now: datetime) -> float | None:
    return None if ts is None else (now - ts).total_seconds() / 3600.0


def last_git_commit(path: Path) -> datetime | None:
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cI", "--", str(path)],
            cwd=ROOT, capture_output=True, text=True, timeout=20, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0 or not out.stdout.strip():
        return None
    try:
        return datetime.fromisoformat(out.stdout.strip()).astimezone(JST)
    except ValueError:
        return None


def lane_model(now: datetime) -> dict:
    champ = load_json(ROOT / "team/bench/colab/CHAMPION.json")
    rows = jsonl(ROOT / "team/bench/colab/LEDGER.jsonl")
    lane = {"lane": "model", "source": "team/bench/colab/LEDGER.jsonl", "champion": champ.get("name")}
    if not rows:
        lane.update(status="UNMEASURED", detail="LEDGER.jsonl missing or empty", next_action="run one GPU cycle per runbook §1")
        return lane
    last = rows[-1]
    ts = parse_jst(last.get("ts_jst"))
    a = age_h(ts, now)
    lane.update(
        last_status=last.get("status"),
        last_ts=last.get("ts_jst"),
        last_candidate=last.get("candidate"),
        age_h=None if a is None else round(a, 2),
        champion_mae=champ.get("eval_mae_log1p"),
    )
    if last.get("status") != "KEPT":
        lane.update(status="FAILED", detail=f"last cycle {last.get('status')} ({last.get('candidate')})",
                    next_action="read team/bench/colab/runs/*/job.log and reconcile; do not bump a version")
        return lane
    rec = last.get("receipt") or {}
    mae = rec.get("eval_mae_log1p")
    lane["last_mae"] = mae
    champ_mae = champ.get("eval_mae_log1p")
    if isinstance(mae, (int, float)) and isinstance(champ_mae, (int, float)) and mae > champ_mae + 1e-9:
        lane.update(status="REGRESSION", detail=f"kept row MAE {mae} worse than champion {champ_mae}",
                    next_action="revert promotion, keep champion bytes")
        return lane
    if a is None or a > MODEL_STALE_H:
        lane.update(status="STALE", detail=f"no ledger line in {MODEL_STALE_H}h",
                    next_action="queue next candidate from the LADDER in hourly_loop.py")
        return lane
    lane.update(status="OK", detail="last GPU cycle KEPT and within cadence", next_action="append next LADDER idea")
    return lane


def lane_eval(now: datetime) -> dict:
    latest = load_json(ROOT / "team/benchmark/latest.json")
    base = sorted((ROOT / "files/eval/managerbench").glob("baseline-*.json")) if (ROOT / "files/eval/managerbench").is_dir() else []
    lane = {"lane": "eval", "source": "team/benchmark/latest.json", "frozen_baselines": [p.name for p in base]}
    ts = parse_jst(latest.get("generated_at"))
    a = age_h(ts, now)
    lane.update(overall=latest.get("overall"), generated_at=latest.get("generated_at"),
                age_h=None if a is None else round(a, 2))
    if not latest:
        lane.update(status="UNMEASURED", detail="latest.json missing", next_action="run the daily company-score job")
        return lane
    if not base:
        lane.update(status="UNMEASURED", detail="no frozen ManagerBench baseline receipt", next_action="pin a baseline receipt before re-running")
        return lane
    if a is None or a > EVAL_STALE_H:
        lane.update(status="STALE", detail=f"no eval re-run in {EVAL_STALE_H}h", next_action="re-run replay + record receipt")
        return lane
    lane.update(status="OK", detail="eval receipt within cadence", next_action="record one new receipt row")
    return lane


def lane_product(now: datetime) -> dict:
    root = ROOT / "team/product/sim-product"
    lane = {"lane": "product", "source": "team/product/sim-product/"}
    if not root.is_dir():
        lane.update(status="UNMEASURED", detail="sim-product tree missing", next_action="restore the skeleton from MISSION-SIMULATION.md")
        return lane
    tests = list(root.rglob("test_*.py"))
    ts = last_git_commit(root)
    a = age_h(ts, now)
    lane.update(age_h=None if a is None else round(a, 2), tests=len(tests),
                last_change_jst=ts.strftime("%Y-%m-%d %H:%M JST") if ts else None)
    if not tests:
        lane.update(status="UNMEASURED", detail="no test file in the product tree", next_action="add a tested increment, not an untested one")
        return lane
    if a is None or a > PRODUCT_STALE_H:
        lane.update(status="STALE", detail=f"no product change in {PRODUCT_STALE_H}h", next_action="ship one tested increment (stage → code → test)")
        return lane
    lane.update(status="OK", detail="tested increment inside cadence", next_action="continue to the next stage in sim/stages/")
    return lane


def lane_publication(now: datetime, champion_mae: float | None) -> dict:
    docs = {
        "book": ROOT / "files/research-book-master.md",
        "company_book": ROOT / "files/autonomous-company-book.md",
        "deck": ROOT / "files/research-master-deck/master-deck.md",
    }
    needle = f"{champion_mae}" if champion_mae is not None else None
    lane = {"lane": "publication", "source": "book + deck", "numbers_expected": needle}
    missing, ages = [], {}
    for k, p in docs.items():
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            missing.append(f"{k}:missing")
            continue
        if needle and needle not in txt:
            missing.append(k)
        ts = last_git_commit(p)
        ages[k] = None if ts is None else round(age_h(ts, now), 2)
    lane["age_h"] = ages
    lane["missing_champion_number"] = missing
    if missing:
        lane.update(status="STALE", detail=f"verified champion number {needle} not in {', '.join(missing)}",
                    next_action="append the receipt number (no invented numbers) to the named docs")
        return lane
    if any(v is None or v > PUBLICATION_STALE_H for v in ages.values()):
        lane.update(status="STALE", detail=f"no publication update in {PUBLICATION_STALE_H}h",
                    next_action="append this cycle's verified numbers or write UNMEASURED")
        return lane
    lane.update(status="OK", detail="book and deck carry the current verified number", next_action="next section")
    return lane


def lane_xresearch(now: datetime) -> dict:
    """Related loop (owner runbook X-RESEARCH-LOOP.md). Judged here, not re-run."""
    digest = ROOT / f"team/research/X-DIGEST-{now:%Y-%m-%d}.md"
    lane = {"lane": "x-research", "source": str(digest.relative_to(ROOT)), "related_runbook": "team/runbooks/X-RESEARCH-LOOP.md"}
    if digest.is_file() and digest.stat().st_size > 0:
        lane.update(status="OK", detail="today's digest exists", next_action="append the next HH:00 section")
    else:
        lane.update(status="STALE", detail="no digest section for today", next_action="run one X-RESEARCH pass")
    return lane


def judge(now: datetime) -> list[dict]:
    model = lane_model(now)
    lanes = [model, lane_eval(now), lane_product(now), lane_publication(now, model.get("champion_mae")), lane_xresearch(now)]
    return lanes


def render(lanes: list[dict], now: datetime) -> str:
    out = [f"HOURLY-IMPROVE pass {now:%Y-%m-%d %H:%M JST}"]
    out.append("")
    out.append("| lane | status | age_h | detail | next_action |")
    out.append("|---|---|---|---|---|")
    for l in lanes:
        out.append(f"| {l['lane']} | **{l['status']}** | {l.get('age_h') if l.get('age_h') is not None else '-'} | "
                   f"{l['detail']} | {l['next_action']} |")
    bad = [l["lane"] for l in lanes if l["status"] in BAD]
    out += ["", f"lanes OK: {sum(1 for l in lanes if l['status'] == 'OK')}/{len(lanes)}; "
                f"needs action: {', '.join(bad) if bad else 'none'}"]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="judge the four hourly improvement lanes")
    ap.add_argument("--apply", action="store_true", help="append one row to team/benchmark/hourly-improve.jsonl")
    ap.add_argument("--dry-run", action="store_true", help="print only (default behaviour)")
    ap.add_argument("--json", action="store_true", help="print machine JSON")
    a = ap.parse_args()

    now = now_jst()
    lanes = judge(now)
    payload = {
        "schema": "anicca-hourly-improve/v1",
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S JST"),
        "runbook": "team/runbooks/HOURLY-IMPROVEMENT-LOOP.md",
        "lanes": lanes,
        "needs_action": [l["lane"] for l in lanes if l["status"] in BAD],
    }

    if a.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(render(lanes, now))

    if a.apply and not a.dry_run:
        LEDGER_OUT.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER_OUT.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        print(f"appended {LEDGER_OUT.relative_to(ROOT)}", file=sys.stderr)

    return 1 if payload["needs_action"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
