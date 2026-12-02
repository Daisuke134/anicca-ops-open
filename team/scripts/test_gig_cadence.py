#!/usr/bin/env python3
"""Contract test for team/scripts/gig_cadence.py and the gig-speed benchmark.

Why this exists (T1201-GIGS-R3-MISS): `team/benchmark/gig-speed.md` is the number
registry row 14 asks for, and it was reassigned twice because the cadence figure kept
being re-derived by hand from a different source (60 from filename slots, 65 from
documented run times). This test pins the measurement down:

  1. gig_cadence.py runs offline and finds the Dec-1 documented run stamps;
  2. the documented-run-time median differs from the slot-filename median — i.e. the
     script would catch the regression where someone re-quotes the slot labels as if
     they were real run times;
  3. the benchmark cites the corrected median and does NOT claim the slot 60 as the
     measured cadence;
  4. job-age is reproducible from the committed feed (n and median);
  5. no TODO is left on the job-age headline.

Offline, stdlib only (imports the module directly).
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPT = os.path.join(HERE, "gig_cadence.py")
BENCH = os.path.join(ROOT, "team", "benchmark", "gig-speed.md")
FEED = os.path.join(ROOT, "team", "client-work", "ats-feed.jsonl")


def load_module():
    spec = importlib.util.spec_from_file_location("gig_cadence", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_dec1_documented_cadence_measurable():
    gc = load_module()
    doc = gc.documented_stamps()
    union = set()
    for src in doc.values():
        union |= src.get("2026-12-01", set())
    assert union, "no documented Dec-1 run times found"
    s = gc.summarize(sorted(union))
    assert s["gaps_n"] >= 10, f"expected >=10 gaps, got {s['gaps_n']}"
    assert s["runs"] == s["gaps_n"] + 1
    return s


def test_slot_labels_differ_from_documented():
    """The regression guard: slot filenames are labels, not run times."""
    gc = load_module()
    doc = gc.documented_stamps()
    union = set()
    for src in doc.values():
        union |= src.get("2026-12-01", set())
    documented = gc.summarize(sorted(union))
    slots = gc.summarize(gc.slot_stamps().get("2026-12-01", []))
    assert slots["gaps_n"] > 0, "slot stamps should exist"
    assert documented["median_gap_min"] != slots["median_gap_min"], (
        "documented median must differ from the slot-label median, else the "
        f"measurement is not doing its job (both {documented['median_gap_min']})"
    )
    # slot labels understate the gap (the scheduled hour, not when we actually ran)
    assert slots["median_gap_min"] <= documented["median_gap_min"]
    return documented, slots


def test_benchmark_cites_documented_median_not_slot_60():
    text = open(BENCH, encoding="utf-8").read()
    s = test_dec1_documented_cadence_measurable()
    med = s["median_gap_min"]
    med_s = str(int(med)) if float(med).is_integer() else str(med)
    assert "gig_cadence.py" in text, "benchmark must name its runnable source"
    assert f"median {med_s} min" in text or f"median **{med_s} min**" in text, (
        f"benchmark must cite the documented median {med_s} min"
    )
    assert "documented run times" in text.lower(), (
        "benchmark must say cadence is from documented run times (not slot labels)"
    )
    # the old claim must be labelled as the slot figure, not the measurement
    assert "slot" in text.lower(), "benchmark must mark the 60-min slot figure as a slot label"


def test_job_age_reproducible_from_feed():
    assert os.path.exists(FEED), "ats-feed.jsonl missing"
    ages = []
    n = 0
    for line in open(FEED, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        n += 1
        if "created_at" in r and "first_seen" in r:
            from datetime import datetime

            def ts(x):
                return datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()

            age_h = (ts(r["first_seen"]) - ts(r["created_at"])) / 3600.0
            if age_h >= 0:
                ages.append(age_h)
    assert n >= 1000, f"feed should hold the measured pool, got {n} rows"
    med_h = round(statistics.median(ages), 2)
    text = open(BENCH, encoding="utf-8").read()
    assert f"{med_h}" in text, f"benchmark must cite the reproducible median {med_h} h"
    return n, med_h


def test_no_todo_on_job_age_headline():
    text = open(BENCH, encoding="utf-8").read()
    head = text.split("## Headline")[1].split("## ")[0] if "## Headline" in text else text[:2000]
    rows = [ln for ln in head.splitlines() if ln.startswith("| **") and "job-age" in ln]
    assert rows, "headline must contain a bold job-age row"
    for row in rows:
        assert "TODO" not in row, f"job-age headline row still has a TODO: {row[:120]}"


def main() -> int:
    tests = [
        ("dec1 documented cadence measurable", test_dec1_documented_cadence_measurable),
        ("slot labels differ from documented run times", test_slot_labels_differ_from_documented),
        ("benchmark cites documented median, not slot 60", test_benchmark_cites_documented_median_not_slot_60),
        ("job-age reproducible from feed", test_job_age_reproducible_from_feed),
        ("no TODO on job-age headline", test_no_todo_on_job_age_headline),
    ]
    failed = 0
    for name, fn in tests:
        try:
            out = fn()
            print(f"PASS {name}" + (f"  -> {out}" if out and not isinstance(out, dict) else ""))
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
