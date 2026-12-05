"""mg06_power.py — Simulation-based power for Qini (Radcliffe 2007).

Computes, for each candidate sample size n, a bootstrap distribution of the
Qini area (uplift area under the cumulative-response curve) under ordinary
resampling (observed signal) and under permuted treatment (null), then
derives the power to detect the observed uplift at the null's 95th
percentile.
"""

import argparse
import json
import random


def _qini(y, t, score):
    """Qini area (uplift AUC, Radcliffe 2007) for binary/continuous y.

    Sorts by score descending, then integrates the uplift curve
    (cumulative treated response proportion minus cumulative control
    response proportion) over the fraction of the population targeted.
    """
    n = len(y)
    if n == 0:
        return 0.0
    order = sorted(range(n), key=lambda i: -score[i])
    n_t = sum(t)
    n_c = n - n_t
    if n_t == 0 or n_c == 0:
        return 0.0
    cum_t = 0.0
    cum_c = 0.0
    area = 0.0
    prev_p = 0.0
    prev_u = 0.0
    for k, i in enumerate(order, start=1):
        if t[i]:
            cum_t += y[i]
        else:
            cum_c += y[i]
        p = k / n
        u = cum_t / n_t - cum_c / n_c
        area += 0.5 * (prev_u + u) * (p - prev_p)
        prev_p, prev_u = p, u
    return area


def _percentile(sorted_vals, q):
    """Linear-interpolation percentile of an already-sorted list."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def power_curve(y, t, ns, reps=200, seed=0, score=None):
    """Power curve of the Qini statistic at each sample size in `ns`.

    For each n, draws `reps` bootstrap resamples of size n from the data.
    `null_p95` is the 95th percentile of the Qini distribution under
    permuted treatment; `power` is the fraction of resampled Qini values
    exceeding that threshold; `qini_mean` is the mean resampled Qini.

    `score` optionally supplies the model score used for ranking; if None,
    input order is used.

    Returns {n: {"qini_mean": float, "null_p95": float, "power": float}}.
    """
    y = list(y)
    t = list(t)
    n_data = len(y)
    if len(t) != n_data:
        raise ValueError("y and t must have the same length")
    if score is None:
        score = list(range(n_data))
    else:
        score = list(score)
        if len(score) != n_data:
            raise ValueError("score must have the same length as y")
    rng = random.Random(seed)
    curve = {}
    for n in ns:
        m = max(1, min(int(n), n_data))
        obs = []
        null = []
        for _ in range(reps):
            idx = [rng.randrange(n_data) for _ in range(m)]
            by = [y[i] for i in idx]
            bt = [t[i] for i in idx]
            bs = [score[i] for i in idx]
            obs.append(_qini(by, bt, bs))
            # Permuted-treatment null: shuffle treatment labels within sample.
            pt = bt[:]
            rng.shuffle(pt)
            null.append(_qini(by, pt, bs))
        null_p95 = _percentile(sorted(null), 0.95)
        curve[m] = {
            "qini_mean": sum(obs) / len(obs),
            "null_p95": null_p95,
            "power": sum(1 for v in obs if v > null_p95) / len(obs),
        }
    return curve


def n_needed_80(curve):
    """Smallest n in `curve` whose power is >= 0.80, else None."""
    for n in sorted(curve):
        if curve[n]["power"] >= 0.80:
            return n
    return None


def _read_jsonl(path):
    rows = []
    with open(path, "r") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Simulation-based power analysis for Qini uplift (Radcliffe 2007)."
    )
    ap.add_argument("--input", required=True, help="JSONL file with fields y,t,score")
    ap.add_argument("--out", required=True, help="Output JSON path")
    ap.add_argument("--ns", default=None,
                    help="Comma-separated sample sizes (default: fractions of N)")
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    rows = _read_jsonl(args.input)
    if not rows:
        raise SystemExit("input file is empty")
    y = [float(r["y"]) for r in rows]
    t = [int(r["t"]) for r in rows]
    score = [float(r.get("score", i)) for i, r in enumerate(rows)]

    n_data = len(y)
    if args.ns:
        ns = [int(x) for x in args.ns.split(",") if x.strip()]
    else:
        ns = sorted({max(2, int(n_data * f)) for f in
                     (0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0)})

    curve = power_curve(y, t, ns, reps=args.reps, seed=args.seed, score=score)
    out = {
        "n": n_data,
        "reps": args.reps,
        "seed": args.seed,
        "curve": {str(k): v for k, v in curve.items()},
        "n_needed_80": n_needed_80(curve),
    }
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
