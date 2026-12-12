#!/usr/bin/env python3
"""presim_pooled_w.py — pooled fine-grid shrink-weight sweep for the presim point estimate.

The shipped `presim_holdout_backtest.py --shrink` optimises the shrink weight `w`
on ONE holdout with a coarse step-0.1 grid (so it can only ever return 0.0/0.1/0.2…).
This pools several holdout cohorts and accepts the explicit fine grid the eval spec
asks for ({0,0.05,0.1,0.15,0.2,0.3}), then reports the argmin over the pooled MAE of
`(1-w)*trailing_median + w*presim`.

It reuses the backtest primitives (`_pairs`, `shrink_predictions`) verbatim so the
two tools cannot drift apart, and it is read-only and offline once the holdout files
exist (no network, no LLM).

Usage:
  python3 team/scripts/presim_pooled_w.py \
      --holdout files/eval/manager/holdout-1207.jsonl \
      --holdout files/eval/manager/holdout-1211.jsonl \
      --grid 0,0.05,0.1,0.15,0.2,0.3
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presim_holdout_backtest as pb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_HOLDOUTS = [
    os.path.join(ROOT, 'files/eval/manager/holdout-1207.jsonl'),
    os.path.join(ROOT, 'files/eval/manager/holdout-1211.jsonl'),
]
DEFAULT_GRID = [0.0, 0.05, 0.1, 0.15, 0.2, 0.3]


def _mae(pairs, w):
    preds = pb.shrink_predictions(pairs, w)
    return sum(abs(p - a) for p, (_, a) in zip(preds, pairs))


def pooled_sweep(holdout_paths, grid=None, account='diceai0'):
    """Pooled MAE per shrink weight across every cohort, plus the argmin.

    Returns {n, grid, pooled_mae{w:mae}, argmin, argmin_mae, cohorts{name:n},
    per_cohort{name:{w:mae}}}.
    """
    grid = list(grid if grid is not None else DEFAULT_GRID)
    cohorts = [(os.path.basename(p), pb._pairs(p, account)) for p in holdout_paths]
    n = sum(len(pairs) for _, pairs in cohorts)
    pooled_mae = {}
    for w in grid:
        errs = sum(_mae(pairs, w) for _, pairs in cohorts)
        pooled_mae[w] = round(errs / n, 4) if n else 0.0
    argmin = min(grid, key=lambda w: pooled_mae[w]) if grid else None
    per_cohort = {
        name: {w: (round(_mae(pairs, w) / len(pairs), 4) if pairs else 0.0) for w in grid}
        for name, pairs in cohorts
    }
    return dict(n=n, grid=grid, pooled_mae=pooled_mae, argmin=argmin,
                argmin_mae=pooled_mae[argmin] if argmin is not None else None,
                cohorts={name: len(pairs) for name, pairs in cohorts},
                per_cohort=per_cohort)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--holdout', action='append', dest='holdouts', default=None,
                    help='repeatable; default = holdout-1207 + holdout-1211')
    ap.add_argument('--grid', default=','.join(str(g) for g in DEFAULT_GRID))
    ap.add_argument('--account', default='diceai0')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    holdouts = args.holdouts or list(DEFAULT_HOLDOUTS)
    grid = [float(x) for x in args.grid.split(',') if x.strip()]
    res = pooled_sweep(holdouts, grid, args.account)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return res
    print(f"cohorts: {res['cohorts']}  n={res['n']}")
    print(f"{'SHRINK_W':>9} {'pooled_MAE':>12}")
    for w in res['grid']:
        mark = '  <- ARGMIN' if w == res['argmin'] else ''
        print(f"{w:>9.2f} {res['pooled_mae'][w]:>12.4f}{mark}")
    for name, maes in res['per_cohort'].items():
        print(f"  {name}: " + '  '.join(f'w={w}:{maes[w]}' for w in res['grid']))
    print(f"ARGMIN w={res['argmin']}  pooled_mae={res['argmin_mae']}")
    return res


if __name__ == '__main__':
    main()
