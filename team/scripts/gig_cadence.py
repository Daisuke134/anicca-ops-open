#!/usr/bin/env python3
"""Measure the gig-scout detection cadence from committed, human-written run times.

Why this exists (T1201-GIGS-R3-MISS): `team/benchmark/gig-speed.md` quotes the scout
cadence as "median 60 min" — the number registry row 14 asks for. That figure was
derived from the *filenames* of `team/command-code/out/*GIG*.md`. Filenames are task
**slot labels**, not run times: measured 2026-12-02, `T1201-0830-GIG-SCOUT.md` says
"When: 2026-12-01 09:35 JST (slot 08:30, ran after)", and `GIG-1201-1424.md` actually
ran 2026-12-02 07:1x. A slot-label cadence is therefore a floor, not a measurement of
how fast we see a posting.

This script measures cadence from the run times the runs themselves recorded, in two
independent committed sources, and prints how far the slot labels differ:

  1. deliverable header — `**When:** 2026-12-01 09:35 JST`, `run (2026-12-01 03:50 JST)`,
     `Run window: 2026-12-02 07:1x`, ...
  2. `team/client-work/GIG-SCOUTS.md` run section headers — `## Added 2026-12-01 09:46 JST`

Cadence = gaps between consecutive distinct run times inside one JST day.
Detection lag ≈ cadence / 2 (a uniform random posting falls mid-interval).

Usage:
    python3 team/scripts/gig_cadence.py [--day 2026-12-01] [--json]

Exit codes: 0 ok (>=2 run stamps), 3 nothing measurable for the requested day.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics

OUT_GLOB = "team/command-code/out/*GIG*.md"
SCOUTS_REL = "team/client-work/GIG-SCOUTS.md"

# Names that are gig-scout runs. Excludes the benchmark/regression GIG tasks
# (T1201-0935-BP-GIGS-*, T1201-1435-BP-GIGS-R3, T1202-0430-GIG-RC8) whose files
# are not scout runs and would pollute the cadence.
RE_SCOUT_NAME = re.compile(r"^(T12\d{2}-\d{4}-GIG|GIG-12\d{4}(-\d{4})?\.md$)")

# Slot stamps in filenames (labels, kept only to show the divergence).
RE_SLOT = (
    # T1201-0830-GIG-SCOUT.md -> day 1201, 08:30
    re.compile(r"^T(12\d{2})-(\d{2})(\d{2})-GIG"),
    # GIG-1201-1132.md
    re.compile(r"^GIG-(12\d{2})-(\d{2})(\d{2})\.md$"),
    # GIG-12012232.md
    re.compile(r"^GIG-(12\d{2})(\d{2})(\d{2})\.md$"),
)

# Documented run times inside a deliverable header (first ~1500 chars).
HEADER_PATTERNS = (
    re.compile(r"\*\*When:\*\*\s*(20\d{2}-\d{2}-\d{2})\s+(\d{2}):(\d{2})"),
    re.compile(r"run\s*\((\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})x?"),
    re.compile(r"run\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})x?"),
    re.compile(r"\((20\d{2}-\d{2}-\d{2})\s+(\d{2}):(\d{2})\s*JST\)"),
    re.compile(r"Run window:\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})x?"),
    re.compile(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}):(\d{2})x?\s*JST"),
)
# Run section headers in GIG-SCOUTS.md.
RE_SCOUTS_HDR = re.compile(
    r"^#+\s*(?:Added\s+)?(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})x?\s*JST", re.M
)


def _day(md: str) -> str:
    """'1201' (MMDD) -> '2026-12-01'. Every stamped GIG run is 2026."""
    return f"2026-{md[:2]}-{md[2:4]}"


def _scout_files() -> list[str]:
    out = []
    for path in sorted(glob.glob(OUT_GLOB)):
        name = os.path.basename(path)
        if "-BP-" in name or "RC8" in name:
            continue
        if RE_SCOUT_NAME.match(name):
            out.append(path)
    return out


def slot_stamps() -> dict[str, list[int]]:
    """{day: [minutes]} from filenames — SLOT LABELS, not run times."""
    by_day: dict[str, set[int]] = {}
    for path in _scout_files():
        name = os.path.basename(path)
        for rx in RE_SLOT:
            m = rx.match(name)
            if m:
                by_day.setdefault(_day(m.group(1)), set()).add(
                    int(m.group(2)) * 60 + int(m.group(3))
                )
                break
    return {d: sorted(v) for d, v in by_day.items()}


def documented_stamps() -> dict[str, dict[str, set[int]]]:
    """{source: {day: {minutes}}} from run times the runs recorded."""
    deliverable: dict[str, set[int]] = {}
    for path in _scout_files():
        head = open(path, encoding="utf-8", errors="replace").read()[:1500]
        for rx in HEADER_PATTERNS:
            m = rx.search(head)
            if m:
                d, h, mi = m.groups()
                deliverable.setdefault(d, set()).add(int(h) * 60 + int(mi))
                break

    scouts: dict[str, set[int]] = {}
    if os.path.exists(SCOUTS_REL):
        text = open(SCOUTS_REL, encoding="utf-8").read()
        for m in RE_SCOUTS_HDR.finditer(text):
            y, mo, d, h, mi = m.groups()
            scouts.setdefault(f"{y}-{mo}-{d}", set()).add(int(h) * 60 + int(mi))

    return {"deliverable_headers": deliverable, "scouts_md_headers": scouts}


def summarize(mins: list[int]) -> dict:
    g = [b - a for a, b in zip(mins, mins[1:])]
    if not g:
        return {"runs": len(mins), "gaps_n": 0}
    return {
        "runs": len(mins),
        "first": f"{mins[0] // 60:02d}:{mins[0] % 60:02d}",
        "last": f"{mins[-1] // 60:02d}:{mins[-1] % 60:02d}",
        "times": [f"{m // 60:02d}:{m % 60:02d}" for m in mins],
        "gaps_n": len(g),
        "gaps_min": g,
        "median_gap_min": statistics.median(g),
        "mean_gap_min": round(statistics.fmean(g), 1),
        "min_gap_min": min(g),
        "max_gap_min": max(g),
        "detection_lag_half_interval_min": statistics.median(g) / 2,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Measure gig-scout detection cadence")
    ap.add_argument("--day", default="2026-12-01", help="YYYY-MM-DD (JST)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    doc = documented_stamps()
    union: set[int] = set()
    for src in doc.values():
        union |= src.get(a.day, set())
    primary = summarize(sorted(union))
    if primary.get("gaps_n", 0) == 0:
        print(f"no documented run times for {a.day} (need >=2)", flush=True)
        return 3

    slots = slot_stamps().get(a.day, [])
    slot_sum = summarize(slots)
    per_source = {
        name: summarize(sorted(vals.get(a.day, []))) for name, vals in doc.items()
    }

    payload = {
        "day": a.day,
        "measure": "consecutive documented run times (union of two committed sources)",
        "primary": primary,
        "by_source": per_source,
        "slot_labels_only": slot_sum,
        "slot_labels_are_not_run_times": True,
    }
    if a.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"day {a.day} — gig-scout detection cadence (documented run times)")
    print(f"  runs {primary['runs']}  {primary['first']} -> {primary['last']}")
    print(f"  times {' '.join(primary['times'])}")
    print(f"  gaps  {primary['gaps_min']}")
    print(
        f"  n={primary['gaps_n']}  median={primary['median_gap_min']} min"
        f"  mean={primary['mean_gap_min']}  min={primary['min_gap_min']}"
        f"  max={primary['max_gap_min']}"
    )
    print(
        f"  -> detection lag (half-interval) "
        f"{primary['detection_lag_half_interval_min']:.1f} min"
    )
    for name, s in per_source.items():
        if s.get("gaps_n"):
            print(
                f"  [{name}] n={s['gaps_n']} median={s['median_gap_min']} min"
                f" max={s['max_gap_min']}"
            )
    if slot_sum.get("gaps_n"):
        print(
            f"  [slot filenames — NOT run times] n={slot_sum['gaps_n']}"
            f" median={slot_sum['median_gap_min']} min"
            f"  (understates: a slot label is the scheduled hour, not when we ran)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
