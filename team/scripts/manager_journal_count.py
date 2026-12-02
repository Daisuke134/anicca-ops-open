#!/usr/bin/env python3
"""Read-only count of real Manager intervention logs (aggregates only, no PII).

Why: ManagerBench README says "real intervention cases: 0", but since the
2026-11-17 integration every production push goes through Manager
(apps/api/src/jobs/problemNudgeApnsSenderJob.js: managerPushDecision, no
catalogue fallback) and each decision carries assigned_probability. Whether the
journal is actually filling is unmeasured. This script measures it.

Winner format followed: logged contextual-bandit data is the tuple
(context x, action a, cost c, probability p) — Vowpal Wabbit "Logged Contextual
Bandit Example" (https://github.com/VowpalWabbit/vowpal_wabbit/wiki/Logged-Contextual-Bandit-Example).
We count how many rows have x+a+p, and how many also have an observed outcome c.

Usage (key holder; values never printed):
  python3 team/scripts/manager_journal_count.py --sqlite /private/cases.db
  DATABASE_URL=... python3 team/scripts/manager_journal_count.py --pg
Output: one JSON object of counts. Unknown is null, never 0.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def _valid_p(p):
    return isinstance(p, (int, float)) and not isinstance(p, bool) and 0 < p <= 1


def count_sqlite(path):
    """manager-product journal (models/manager/product/interventions.py `cases`)."""
    out = {"rows": 0, "with_managerbench_case": 0, "with_valid_propensity": 0,
           "with_in_window_observation": 0, "subjects": 0}
    subjects = set()
    with sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        for subject, body in db.execute("SELECT subject, body FROM cases"):
            out["rows"] += 1
            try:
                d = json.loads(body)
            except (TypeError, ValueError):
                continue
            case = d.get("managerbench_case")
            if case is None:
                continue
            out["with_managerbench_case"] += 1
            subjects.add(subject)
            p = case.get("assigned_probability", d.get("assigned_probability"))
            if _valid_p(p):
                out["with_valid_propensity"] += 1
            if any(o.get("in_window") for o in d.get("observations") or []):
                out["with_in_window_observation"] += 1
    out["subjects"] = len(subjects)
    return out


PG_SQL = """
SELECT json_build_object(
 'affirmation_rows', count(*),
 'manager_v1', count(*) FILTER (WHERE d->>'backend' = 'manager-v1'),
 'valid_propensity', count(*) FILTER (WHERE d->>'backend' = 'manager-v1'
     AND (d->>'assigned_probability') ~ '^[0-9.eE+-]+$'
     AND (d->>'assigned_probability')::float > 0 AND (d->>'assigned_probability')::float <= 1),
 'status_sent', count(*) FILTER (WHERE d->>'backend' = 'manager-v1' AND status = 'sent'),
 'profiles', count(DISTINCT profile_id) FILTER (WHERE d->>'backend' = 'manager-v1'),
 'first_day', min(delivery_day_local) FILTER (WHERE d->>'backend' = 'manager-v1'),
 'last_day', max(delivery_day_local) FILTER (WHERE d->>'backend' = 'manager-v1'),
 'last_7d_manager_v1', count(*) FILTER (WHERE d->>'backend' = 'manager-v1'
     AND created_at > now() - interval '7 days'))
FROM (SELECT profile_id, status, delivery_day_local, created_at,
        CASE WHEN message_detail ~ '^\\s*\\{' THEN message_detail::jsonb ELSE '{}'::jsonb END AS d
      FROM nudge_deliveries WHERE problem_type = 'affirmation') t;
"""


def count_pg():
    """API Postgres nudge_deliveries (message_detail = the Manager decision JSON)."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        return None
    r = subprocess.run(["psql", url, "-At", "-v", "ON_ERROR_STOP=1", "-c", PG_SQL],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return {"error": r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else "psql failed"}
    return json.loads(r.stdout.strip())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sqlite", help="path to manager-product cases.db (read-only)")
    ap.add_argument("--pg", action="store_true", help="count API nudge_deliveries via DATABASE_URL + psql")
    a = ap.parse_args(argv)
    report = {"probe": "manager_journal_count.py",
              "manager_journal_sqlite": count_sqlite(a.sqlite) if a.sqlite else None,
              "api_nudge_deliveries": count_pg() if a.pg else None}
    print(json.dumps(report, default=str, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
