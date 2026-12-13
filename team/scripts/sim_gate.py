#!/usr/bin/env python3
"""Simulation-before-reality gate (2026-12-12 owner directive).

Every external action (post, email, application, price change, submission,
publication, contract) must carry a simulation record created BEFORE execution:
>=2 alternatives, twin/segment reaction, pre-registered prediction.
No record = not done. Emergency repairs use the simplified form, never skip.

Usage:
  sim_gate.py check <record.json> [--execute-at ISO8601] [--ledger PATH] [--no-ledger]

Ledger landing (Issue #1954): on PASS the record is appended (append-only JSONL)
to team/metrics/SIM-GATE-LEDGER.jsonl by default. FAIL records are not landed.
Duplicate action_id PASS rows are not appended twice. The watchdog
(sim_gate_watchdog.py) reads the same ledger so its connectivity judgment and
this ledger always reconcile against one source.
Record JSON fields:
  action_id, action_type, alternatives[{id,description}], chosen_id,
  twin_reactions[{segment,likes,dislikes,reason}],
  prediction{metric,range,probability}, registered_at (ISO8601),
  intervention_id (required, Issue #1953 FAIL-CLOSED: no intervention_id
  or no prediction probability in [0,1] = FAIL, never publish/reserve)
Exit 0 = PASS, 2 = FAIL with reasons on stdout.
"""
import json, os, sys
import datetime as dt
from datetime import datetime, timezone

def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def check(rec, execute_at=None):
    errs = []
    for f in ("action_id", "action_type", "alternatives", "chosen_id",
              "twin_reactions", "prediction", "registered_at",
              "intervention_id"):
        if not rec.get(f):
            errs.append(f"missing:{f}")
    alts = rec.get("alternatives") or []
    if len(alts) < 2:
        errs.append("alternatives<2")
    if alts and rec.get("chosen_id") not in [a.get("id") for a in alts]:
        errs.append("chosen_id_not_in_alternatives")
    if not (rec.get("twin_reactions") or []):
        errs.append("twin_reactions_empty")
    pred = rec.get("prediction") or {}
    if not pred.get("metric") or not pred.get("range"):
        errs.append("prediction_incomplete")
    if "probability" not in pred:
        errs.append("prediction_probability_missing")
    elif (isinstance(pred["probability"], bool)
          or not isinstance(pred["probability"], (int, float))
          or not 0 <= pred["probability"] <= 1):
        errs.append("prediction_probability_invalid")
    try:
        reg = parse_ts(rec["registered_at"])
        if execute_at and reg >= parse_ts(execute_at):
            errs.append("registered_at_not_before_execution")
    except Exception:
        errs.append("registered_at_unparseable")
    return errs

DEFAULT_LEDGER = os.path.join(os.path.dirname(__file__), "..", "metrics",
                              "SIM-GATE-LEDGER.jsonl")

def ledger_path(argv):
    if "--no-ledger" in argv:
        return None
    if "--ledger" in argv:
        return argv[argv.index("--ledger") + 1]
    return DEFAULT_LEDGER

def ledger_has(action_id, path):
    if not path or not os.path.exists(path):
        return False
    with open(path, errors="ignore") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            if row.get("action_id") == action_id and row.get("gate_result") == "PASS":
                return True
    return False

def land(rec, path):
    if not path:
        return None
    if ledger_has(rec["action_id"], path):
        return "dup"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    row = dict(rec)
    row["gate_result"] = "PASS"
    row["landed_at"] = datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with open(path, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return "appended"

def main():
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        print(__doc__); return 2
    rec = json.load(open(sys.argv[2]))
    execute_at = None
    if "--execute-at" in sys.argv:
        execute_at = sys.argv[sys.argv.index("--execute-at") + 1]
    errs = check(rec, execute_at)
    if errs:
        print("SIM_GATE FAIL", ",".join(errs)); return 2
    path = ledger_path(sys.argv)
    outcome = land(rec, path)
    print("SIM_GATE PASS", rec["action_id"], f"ledger:{outcome}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
