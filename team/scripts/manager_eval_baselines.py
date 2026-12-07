#!/usr/bin/env python3
"""Manager evaluation baselines (Issue #1507).

Recomputes, from the Twin-2K-500 experiment CSV (780 rows), every candidate
definition that could explain the numbers quoted in #1507 / #1385
(model 70.6 / 69.4, population mode 53.1, self history 77.3), so the
definition difference is settled by re-execution, not by argument.

Definitions computed:
  - raw exact accuracy: model / self_history / population_mode (in-sample)
  - population_mode leave-one-out (mode excludes the target row, and a
    variant excluding the target person entirely)
  - chance-corrected accuracy per row: (correct - 1/n_options) / (1 - 1/n_options), averaged
  - normalized-by-self (Park et al. style): accuracy / self_history accuracy
  - per-n_options breakdown

Usage: python3 team/scripts/manager_eval_baselines.py [results.csv]
Data: files/research-evidence/twin2k-qwen3-8b-run1/results.csv
Cost: $0 (standard library only). Real-user nudge data is NOT used here;
results on real users remain unverified until #1503/#1505 land.
"""
import csv, json, sys
from collections import Counter, defaultdict

def mode_of(vals):
    return Counter(vals).most_common(1)[0][0]

def main(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    n = len(rows)
    by_qid = defaultdict(list)
    for i, r in enumerate(rows):
        by_qid[r["qid"]].append(i)

    def actual(r): return int(r["w4_answer"])
    def correct(pred_fn):
        return sum(1 for r in rows if pred_fn(r) == actual(r))

    in_sample_mode = {q: mode_of([actual(rows[j]) for j in idxs]) for q, idxs in by_qid.items()}

    raw = {
        "model": correct(lambda r: int(r["model_pred"])),
        "self_history": correct(lambda r: int(r["w13_answer"])),
        "population_mode_in_sample": correct(lambda r: in_sample_mode[r["qid"]]),
    }
    loo = 0
    loo_person = 0
    for i, r in enumerate(rows):
        others_row = [actual(rows[j]) for j in by_qid[r["qid"]] if j != i]
        loo += mode_of(others_row) == actual(r)
        others_person = [actual(rows[j]) for j in by_qid[r["qid"]] if rows[j]["person_idx"] != r["person_idx"]]
        loo_person += mode_of(others_person) == actual(r)

    def chance_corrected(pred_fn):
        vals = []
        for r in rows:
            ch = 1.0 / int(r["n_options"])
            vals.append(((1.0 if pred_fn(r) == actual(r) else 0.0) - ch) / (1.0 - ch))
        return round(100.0 * sum(vals) / n, 1)

    pct = lambda c: round(100.0 * c / n, 1)
    out = {
        "rows": n,
        "raw_accuracy_pct": {k: pct(v) for k, v in raw.items()},
        "raw_correct": raw,
        "population_mode_loo_pct": pct(loo),
        "population_mode_excl_person_pct": pct(loo_person),
        "chance_corrected_pct": {
            "model": chance_corrected(lambda r: int(r["model_pred"])),
            "self_history": chance_corrected(lambda r: int(r["w13_answer"])),
            "population_mode_in_sample": chance_corrected(lambda r: in_sample_mode[r["qid"]]),
        },
        "normalized_by_self_pct": {
            "model": round(100.0 * raw["model"] / raw["self_history"], 1),
            "population_mode_in_sample": round(100.0 * raw["population_mode_in_sample"] / raw["self_history"], 1),
            "population_mode_loo": round(100.0 * loo / raw["self_history"], 1),
        },
        "per_n_options": {},
        "cost_usd": 0.0,
    }
    for k in sorted({r["n_options"] for r in rows}, key=int):
        sub = [r for r in rows if r["n_options"] == k]
        m = sum(1 for r in sub if int(r["model_pred"]) == actual(r))
        s = sum(1 for r in sub if int(r["w13_answer"]) == actual(r))
        p = sum(1 for r in sub if in_sample_mode[r["qid"]] == actual(r))
        out["per_n_options"][k] = {"rows": len(sub),
                                   "model_pct": round(100.0 * m / len(sub), 1),
                                   "self_history_pct": round(100.0 * s / len(sub), 1),
                                   "population_mode_pct": round(100.0 * p / len(sub), 1),
                                   "uniform_chance_pct": round(100.0 / int(k), 1)}
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         "files/research-evidence/twin2k-qwen3-8b-run1/results.csv")
