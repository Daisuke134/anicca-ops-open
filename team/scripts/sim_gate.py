#!/usr/bin/env python3
"""Simulation-before-reality gate (2026-12-12 owner directive).

Every external action (post, email, application, price change, submission,
publication, contract) must carry a simulation record created BEFORE execution:
>=2 alternatives, twin/segment reaction, pre-registered prediction.
No record = not done. Emergency repairs use the simplified form, never skip.

Usage:
  sim_gate.py check <record.json> [--execute-at ISO8601]
Record JSON fields:
  action_id, action_type, alternatives[{id,description}], chosen_id,
  twin_reactions[{segment,likes,dislikes,reason}],
  prediction{metric,range,probability}, registered_at (ISO8601),
  intervention_id (optional)
Exit 0 = PASS, 2 = FAIL with reasons on stdout.
"""
import json, sys
from datetime import datetime

def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def check(rec, execute_at=None):
    errs = []
    for f in ("action_id", "action_type", "alternatives", "chosen_id",
              "twin_reactions", "prediction", "registered_at"):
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
    try:
        reg = parse_ts(rec["registered_at"])
        if execute_at and reg >= parse_ts(execute_at):
            errs.append("registered_at_not_before_execution")
    except Exception:
        errs.append("registered_at_unparseable")
    return errs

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
    print("SIM_GATE PASS", rec["action_id"]); return 0

if __name__ == "__main__":
    sys.exit(main())
