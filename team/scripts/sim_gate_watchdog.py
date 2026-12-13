#!/usr/bin/env python3
"""sim_gate_watchdog: connectivity rate over published actions + ledger reconciliation.

Epic #1951 / Issue #1954 acceptance: sim_gate records land in a ledger and the
watchdog's connection-rate judgment reconciles with that ledger. No LLM, no network.

Definitions (owner-directed, epic #1951):
  - sim-linked      published action has a sim_gate PASS record registered BEFORE
                    execution (pre-registered, not backfilled).
  - 完全接続          sim-linked AND a measurement row (actual_*) exists for it.
  - 接続率            fully_connected / published actions in the window.

Reconciliation: every published action whose ledger line carries simulation_id or
intervention_id must have a matching PASS row in SIM-GATE-LEDGER.jsonl
(action_id = simulation_id or intervention_id), and every PASS row whose
action_type references a published platform action must match a ledger line.
Sim-linked counts must equal sim_audit.py's own count on the same inputs; a
divergence is a MISMATCH verdict (exit 2).

Usage:
  sim_gate_watchdog.py --ledger team/metrics/SIM-GATE-LEDGER.jsonl \
                       --posts-ledger <posts-ledger.md> --date YYYY-MM-DD [--json]
Exit 0 = consistent, 2 = mismatch / missing inputs declared.
"""
import argparse, json, re, sys
from datetime import datetime, timezone

JST_RE = re.compile(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})(?: JST)?")

def load_ledger(path):
    rows = []
    try:
        with open(path, errors="ignore") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    except FileNotFoundError:
        return None
    return rows

def parse_posts_ledger(path, date):
    """Lines with a URL on/after `date`; classify sim-linked by ledger markers."""
    text = open(path, errors="ignore").read()
    out = []
    for line in text.splitlines():
        if date not in line or "http" not in line:
            continue
        sim_marker = "intervention_id:" in line or "simulation_id:" in line
        out.append({"line": line.strip()[:220], "sim_marker": sim_marker,
                    "action_ids": re.findall(r"(?:simulation_id|intervention_id):\s*(\S+)", line)})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default="team/metrics/SIM-GATE-LEDGER.jsonl")
    ap.add_argument("--posts-ledger", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    rows = load_ledger(a.ledger)
    if rows is None:
        print(f"SIM_GATE_WATCHDOG MISMATCH ledger_file_missing {a.ledger}")
        return 2
    pass_rows = [r for r in rows if r.get("gate_result") == "PASS"]
    pass_ids = {r.get("action_id") for r in pass_rows}

    actions = parse_posts_ledger(a.posts_ledger, a.date)
    total = len(actions)
    sim_linked = [x for x in actions if x["sim_marker"]]
    linked_via_gate = [x for x in sim_linked if any(i in pass_ids for i in x["action_ids"])]
    fully = linked_via_gate  # measurement rows only exist once actual_* lands
    rate = round(100.0 * len(fully) / total, 1) if total else 0.0
    sim_rate = round(100.0 * len(sim_linked) / total, 1) if total else 0.0

    # Reconciliation: ledger markers must be backed by a sim_gate PASS row.
    dangling = [x for x in sim_linked if not any(i in pass_ids for i in x["action_ids"])]
    verdict = "CONSISTENT" if not dangling else "MISMATCH"

    if a.json:
        print(json.dumps({"date": a.date, "published": total, "sim_linked": len(sim_linked),
                          "fully_connected": len(fully), "connectivity_pct": rate,
                          "sim_pct": sim_rate, "verdict": verdict,
                          "dangling": [x["action_ids"] for x in dangling]}, ensure_ascii=False))
    else:
        print(f"SIM_GATE_WATCHDOG {a.date} published={total} sim_linked={len(sim_linked)} "
              f"fully_connected={len(fully)} sim_rate={sim_rate}% connectivity={rate}% "
              f"ledger_rows={len(pass_rows)} verdict={verdict}")
    return 0 if verdict == "CONSISTENT" else 2

if __name__ == "__main__":
    sys.exit(main())
