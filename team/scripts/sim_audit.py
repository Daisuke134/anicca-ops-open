#!/usr/bin/env python3
"""Detect external actions without a pre-registered simulation record.

Scans posts-ledger entries for a date; an entry with a public URL but no
intervention_id / sim record reference is reported as INCOMPLETE
(simulation-before-reality, owner 2026-12-12 20:59/21:11).
Exit 0 = all simulated, 2 = incomplete actions found.
Usage: sim_audit.py <posts-ledger.md> <YYYY-MM-DD>
"""
import re, sys

def main():
    path, date = sys.argv[1], sys.argv[2]
    text = open(path, errors="ignore").read()
    lines = [l for l in text.splitlines() if date in l and "http" in l]
    bad = [l for l in lines if "intervention_id" not in l and "sim" not in l.lower()]
    print(f"SIM_AUDIT {date} url_entries={len(lines)} without_sim_record={len(bad)}")
    for l in bad[:20]:
        print("INCOMPLETE", l[:220])
    return 2 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
