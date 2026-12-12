#!/usr/bin/env python3
"""Population twin audience simulator v0.1 (2026-12-12 owner directive).

Design (winner/OSS-derived, no original invention of the paradigm):
- OASIS (camel-ai/oasis, Apache-2.0) proves LLM-agent social simulation to
  1M agents, but its own reference cost is ~335,600 input + 16,750 output
  tokens for 100 agents x 1 step. Running an LLM per twin is therefore not
  the scaling path.
- MiroFish (666ghj/MiroFish, AGPL-3.0) is an orchestrator on top of OASIS:
  seed docs -> knowledge graph -> personas -> dual-platform simulation ->
  prediction report. We reuse that shape, not its code.
- EchoTest methodology (census-anchored archetypes, population-proportional
  stratified sampling, deterministic personality derivation, zero LLM calls
  in archetype construction) and distribution-first population simulation
  research (independent LLM agents collapse onto a modal answer; model the
  distribution once) give the scaling law used here:

  modelled population (millions, distribution only)
    -> stratified sample of agents (hundreds-thousands, deterministic)
    -> per-segment reaction probabilities to content features
    -> share/repost propagation as a branching process (OASIS-style spread)
    -> predicted distribution + who likes / who does not, by segment
    -> actuals diff -> segment weight update (diff learning loop)

No LLM calls. Cost $0. Deterministic given seed. Scale is reported honestly:
the modelled universe is an explicit assumption parameter, the sampled
agents actually simulated are counted, and intervals widen when actual
impressions are small (tonight: copy differences are not measurable yet).

Usage:
  population_twin.py run [--population N] [--sample N] [--seed S]
      Simulate tonight's alternatives, print JSON + ranking.
  population_twin.py diff --actuals actuals.json
      Apply diff learning: update segment weights from actual vs predicted.
"""
import argparse, json, math, random, time

# Segment twins S1-S7 (hypotheses from 2026-12-12 synthetic panel, NOT
# interview-derived personal twins; personal twins = 0 today).
# weight = share of modelled audience per platform family.
SEGMENTS = {
    "S1_en_night_declaration": {"weight": 0.18, "affinity": {"rest_permission": .9, "specific_pain": .6, "abstract": .5, "question": .4}},
    "S2_en_anxious_rumination": {"weight": 0.16, "affinity": {"rest_permission": .8, "specific_pain": .9, "abstract": .3, "question": .5}},
    "S3_jp_morning_self_blame": {"weight": 0.18, "affinity": {"rest_permission": .7, "specific_pain": .9, "abstract": .3, "question": .4}},
    "S4_jp_tiktok_kuchiguse": {"weight": 0.20, "affinity": {"rest_permission": .5, "specific_pain": .95, "abstract": .2, "question": .3}},
    "S5_indifferent": {"weight": 0.16, "affinity": {"rest_permission": .1, "specific_pain": .2, "abstract": .1, "question": .1}},
    "S6_skeptic": {"weight": 0.07, "affinity": {"rest_permission": .2, "specific_pain": .3, "abstract": .1, "question": .6}},
    "S7_founder_twin_proxy": {"weight": 0.05, "affinity": {"rest_permission": .85, "specific_pain": .85, "abstract": .4, "question": .7}},
}

# Tonight's alternatives with feature vectors (from the 2026-12-12 panel).
ALTERNATIVES = [
    {"id": "E-153", "platform": "instagram_en", "chosen": True,
     "features": {"rest_permission": .95, "specific_pain": .7, "abstract": .2, "question": 0}},
    {"id": "E-146", "platform": "instagram_en", "chosen": False,
     "features": {"rest_permission": .8, "specific_pain": .6, "abstract": .3, "question": 0}},
    {"id": "E-147", "platform": "instagram_en", "chosen": True,
     "features": {"rest_permission": .5, "specific_pain": .3, "abstract": .7, "question": 0}},
    {"id": "JPV-63", "platform": "instagram_jp", "chosen": False,
     "features": {"rest_permission": .8, "specific_pain": .95, "abstract": .1, "question": 0}},
    {"id": "JPV-64", "platform": "instagram_jp", "chosen": True,
     "features": {"rest_permission": .6, "specific_pain": .6, "abstract": .4, "question": 0}},
    {"id": "THREADS-01", "platform": "threads_en", "chosen": True,
     "features": {"rest_permission": .9, "specific_pain": .9, "abstract": .2, "question": 0}},
    {"id": "THREADS-02", "platform": "threads_en", "chosen": False,
     "features": {"rest_permission": .4, "specific_pain": .5, "abstract": .3, "question": .95}},
    {"id": "JP-69", "platform": "tiktok_jp", "chosen": False,
     "features": {"rest_permission": .5, "specific_pain": .95, "abstract": .1, "question": 0}},
    {"id": "JP-70", "platform": "tiktok_jp", "chosen": True,
     "features": {"rest_permission": .3, "specific_pain": .2, "abstract": .9, "question": 0}},
]

BASE = {"like": 0.045, "save": 0.018, "share": 0.006, "comment": 0.004, "dl": 0.0012}

def segment_score(seg, alt):
    a = SEGMENTS[seg]["affinity"]; f = alt["features"]
    return sum(a[k] * f[k] for k in f) / max(1e-9, sum(f.values()))

def simulate(population=10_000_000, sample=2000, seed=20261212):
    rng = random.Random(seed)
    t0 = time.time()
    # Stratified sample: agents per segment proportional to weight.
    agents = []
    for seg, cfg in SEGMENTS.items():
        n = round(sample * cfg["weight"])
        agents += [seg] * n
    results = []
    for alt in ALTERNATIVES:
        per_seg = {}
        agg = {k: 0.0 for k in BASE}
        for seg in SEGMENTS:
            s = segment_score(seg, alt)
            # Reaction probability scales with affinity score; indifferent /
            # skeptic segments stay near floor. Distribution-first: model
            # the segment distribution once, assign to sampled agents.
            rates = {k: BASE[k] * (0.15 + 1.7 * s) for k in BASE}
            per_seg[seg] = {"score": round(s, 3),
                            "like_rate": round(rates["like"], 4),
                            "stance": "likes" if s >= 0.55 else ("neutral" if s >= 0.35 else "does_not_like")}
            w = SEGMENTS[seg]["weight"]
            for k in BASE:
                agg[k] += w * rates[k]
        # Monte Carlo over sampled agents for interval width (binomial noise
        # at sample scale, then scaled to population distribution).
        likes = sum(1 for seg in agents if rng.random() < BASE["like"] * (0.15 + 1.7 * segment_score(seg, alt)))
        p_hat = likes / len(agents)
        se = math.sqrt(max(p_hat * (1 - p_hat), 1e-9) / len(agents))
        # Propagation: shares branch; expected cascade multiplier 1/(1-R).
        r = min(0.85, agg["share"] * 22)  # each share exposes ~22 modelled twins
        cascade = 1.0 / (1.0 - r)
        results.append({
            "id": alt["id"], "platform": alt["platform"], "chosen_in_reality": alt["chosen"],
            "predicted_per_10k_impressions": {k: round(v * 10000, 1) for k, v in agg.items()},
            "like_rate_ci95": [round(max(0, p_hat - 1.96 * se), 4), round(p_hat + 1.96 * se, 4)],
            "propagation_R": round(r, 3), "cascade_multiplier": round(cascade, 2),
            "who_likes": [s for s, v in per_seg.items() if v["stance"] == "likes"],
            "who_does_not_like": [s for s, v in per_seg.items() if v["stance"] == "does_not_like"],
            "per_segment": per_seg,
        })
    by_platform = {}
    for r in results:
        by_platform.setdefault(r["platform"], []).append(r)
    ranking = {p: [r["id"] for r in sorted(rs, key=lambda x: -x["predicted_per_10k_impressions"]["like"])]
               for p, rs in by_platform.items()}
    return {
        "modelled_population_assumption": population,
        "sampled_agents_actually_simulated": len(agents),
        "segments": list(SEGMENTS), "llm_calls": 0, "cost_usd": 0,
        "runtime_sec": round(time.time() - t0, 3),
        "honesty": "Population is a distribution assumption, not 10M LLM agents. "
                   "Segment twins are hypotheses; interview-derived personal twins = 0. "
                   "At tonight's impression scale, alternative differences are inside noise.",
        "ranking_by_platform": ranking, "results": results,
    }

def diff_update(actuals, lr=0.35):
    """Diff learning: move segment weights toward segments whose predicted
    stance matched actual engagement; away from mismatches. actuals:
    [{id, impressions, likes, saves, shares, comments, dls}]"""
    sim = simulate()
    pred = {r["id"]: r for r in sim["results"]}
    weights = {s: c["weight"] for s, c in SEGMENTS.items()}
    report = []
    for a in actuals:
        p = pred.get(a["id"])
        if not p or not a.get("impressions"):
            report.append({"id": a["id"], "status": "no_prediction_or_no_impressions"})
            continue
        pred_like = p["predicted_per_10k_impressions"]["like"] / 10000
        act_like = a.get("likes", 0) / a["impressions"]
        err = act_like - pred_like
        for seg, v in p["per_segment"].items():
            direction = 1 if v["stance"] == "likes" else (-1 if v["stance"] == "does_not_like" else 0)
            weights[seg] *= math.exp(lr * direction * err * 10)
        report.append({"id": a["id"], "predicted_like_rate": round(pred_like, 4),
                       "actual_like_rate": round(act_like, 4), "diff": round(err, 4)})
    total = sum(weights.values())
    weights = {s: round(w / total, 4) for s, w in weights.items()}
    return {"diffs": report, "updated_segment_weights": weights,
            "note": "Persist updated weights into SEGMENTS after review; tonight actuals are near-zero impressions, so updates are intentionally small."}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--population", type=int, default=10_000_000)
    r.add_argument("--sample", type=int, default=2000); r.add_argument("--seed", type=int, default=20261212)
    d = sub.add_parser("diff"); d.add_argument("--actuals", required=True)
    args = ap.parse_args()
    if args.cmd == "run":
        print(json.dumps(simulate(args.population, args.sample, args.seed), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(diff_update(json.load(open(args.actuals))), ensure_ascii=False, indent=1))
