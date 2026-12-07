#!/usr/bin/env python3
"""Stimulus -> twin response prediction pipeline (Issue #1506, v0 public-data run).

Input schema (JSON per case):
  person_profile: prior answers of the person (here: Twin-2K w13 answers, keyed by qid)
  stimulus: {type: comedy|skit|affirmation|manifestation|notification|survey_question,
             id: <qid or intervention_id>, n_options: int}
Output schema (JSON per case):
  predicted_response: chosen option index (int)
  predictor: which predictor produced it
  actual_response: ground truth when available (here: w4 answer), else null

Predictors implemented (no paid API, $0):
  - model: the experiment model's prediction already recorded in the CSV (model_pred)
  - self_history: the person's own prior answer to the same stimulus (w13_answer)
  - population_mode: most frequent actual response across all persons for that stimulus

Data: files/research-evidence/twin2k-qwen3-8b-run1/results.csv (780 rows).
Real nudge data from #1503/#1505 drops into the same schema once available:
person_profile <- interview/onboarding answers, stimulus.id <- intervention_id,
actual_response <- opened/app_opened outcome mapped to an option index.
"""
import csv, json, sys, time
from collections import Counter, defaultdict

def main(path):
    t0 = time.time()
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    mode_by_qid = {}
    by_qid = defaultdict(list)
    for r in rows:
        by_qid[r["qid"]].append(int(r["w4_answer"]))
    for qid, vals in by_qid.items():
        mode_by_qid[qid] = Counter(vals).most_common(1)[0][0]

    def predict(case, predictor):
        if predictor == "model":
            return int(case["model_pred"])
        if predictor == "self_history":
            return int(case["w13_answer"])
        if predictor == "population_mode":
            return mode_by_qid[case["qid"]]
        raise ValueError(predictor)

    results = {}
    for predictor in ("model", "self_history", "population_mode"):
        correct = sum(1 for r in rows if predict(r, predictor) == int(r["w4_answer"]))
        results[predictor] = {"n": len(rows), "correct": correct,
                              "accuracy_pct": round(100.0 * correct / len(rows), 1)}

    first = rows[0]
    example_in = {"person_profile": {"source": "Twin-2K w13 prior answers",
                                     "prior_answer_for_stimulus": int(first["w13_answer"])},
                  "stimulus": {"type": "survey_question", "id": first["qid"],
                               "n_options": int(first["n_options"])}}
    example_out = {"predicted_response": int(first["model_pred"]), "predictor": "model",
                   "actual_response": int(first["w4_answer"]),
                   "correct": int(first["model_pred"]) == int(first["w4_answer"])}
    elapsed = time.time() - t0
    print(json.dumps({"input_example": example_in, "output_example": example_out,
                      "accuracy_vs_actual": results,
                      "cost_usd": 0.0, "elapsed_sec": round(elapsed, 3),
                      "rows": len(rows)}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         "files/research-evidence/twin2k-qwen3-8b-run1/results.csv")
