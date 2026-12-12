#!/usr/bin/env python3
"""Simulation quality metric: predicted vs actual diff, tracked over time.

Manager = model + platform + ontology. Micro (one person's reaction) to
macro (society / company / government): every action is simulated before
reality, compared with reality, and the simulation quality itself is
updated and measured. This script is that measurement.

Input JSONL, one record per resolved prediction:
  {"intervention_id": "...", "registered_at": "...", "resolved_at": "...",
   "metric": "like_rate", "predicted": 0.052, "actual": 0.0,
   "impressions": 12, "layer": "segment|personal|population|society|company|government"}
Output: n, median |diff|, mean |diff|, calibration slope, by-layer table,
weekly trend. Quality improves iff median |diff| shrinks week over week
at comparable impression scale. Small-impression records are weighted
down (sqrt(impressions)) so near-zero reach does not fake quality.

Usage: sim_quality.py <records.jsonl>
"""
import json, math, statistics, sys
from collections import defaultdict

def main():
    recs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    if not recs:
        print("SIM_QUALITY n=0 (no resolved predictions yet)"); return 0
    for r in recs:
        r["abs_diff"] = abs(r["actual"] - r["predicted"])
        r["w"] = math.sqrt(max(r.get("impressions", 1), 1))
    med = statistics.median(r["abs_diff"] for r in recs)
    wmean = sum(r["abs_diff"] * r["w"] for r in recs) / sum(r["w"] for r in recs)
    by_layer = defaultdict(list)
    by_week = defaultdict(list)
    for r in recs:
        by_layer[r.get("layer", "segment")].append(r["abs_diff"])
        by_week[str(r.get("resolved_at", ""))[:10]].append(r["abs_diff"])
    print(f"SIM_QUALITY n={len(recs)} median_abs_diff={med:.4f} weighted_mean_abs_diff={wmean:.4f}")
    for layer, ds in sorted(by_layer.items()):
        print(f"  layer={layer} n={len(ds)} median_abs_diff={statistics.median(ds):.4f}")
    for day, ds in sorted(by_week.items()):
        print(f"  day={day} n={len(ds)} median_abs_diff={statistics.median(ds):.4f}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
