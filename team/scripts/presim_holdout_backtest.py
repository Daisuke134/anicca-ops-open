#!/usr/bin/env python3
"""presim_holdout_backtest.py — backtest the x_presim heuristic on the holdout set.

Runs the deterministic persona-panel heuristic (no network, no LLM) over
files/eval/manager/holdout-1202.jsonl, scores each prediction against the
real impression count, and compares MAE to the null baseline in
team/bench/holdout-1202-null.json.

Output: files/eval/presim/holdout-backtest-1204.json

Usage:
  python3 team/scripts/presim_holdout_backtest.py [--holdout P] [--null P] [--out P] [--account A]
"""
import argparse, datetime, json, math, os, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x_presim

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_HOLDOUT = os.path.join(ROOT, 'files/eval/manager/holdout-1202.jsonl')
DEFAULT_NULL = os.path.join(ROOT, 'team/bench/holdout-1202-null.json')
DEFAULT_OUT = os.path.join(ROOT, 'files/eval/presim/holdout-backtest-1204.json')
JST = datetime.timezone(datetime.timedelta(hours=9))


def load_holdout(path):
    """Load the holdout JSONL: one {"id","text","created_at","impressions"} per line."""
    rows = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def predict_impressions(text, account='diceai0'):
    """Heuristic pre-score for one post text — same math as x_presim.score, without logging."""
    text = text or ''
    base = x_presim.baseline(account)
    if x_presim._calib_fmt(text) == 'connect':
        cb = x_presim.connect_baseline(x_presim.LOG)
        if cb is not None:
            base = cb
    panel = x_presim.heuristic_panel(text)
    return float(x_presim.aggregate(panel, base, x_presim.feats(text)['lang'])['pred_impr'])


def _pairs(holdout_path, account):
    """(pred, actual) impression pairs for every holdout row with usable numbers."""
    pairs = []
    for r in load_holdout(holdout_path):
        if not isinstance(r, dict):
            continue
        try:
            act = float(r.get('impressions'))
        except (TypeError, ValueError):
            continue
        pred = predict_impressions(r.get('text'), account)
        if pred > 0 and act > 0:
            pairs.append((pred, act))
    return pairs


def backtest(holdout_path=DEFAULT_HOLDOUT, null_path=DEFAULT_NULL, account='diceai0'):
    """Score the heuristic over the holdout and compare to the null baseline. Returns the report dict."""
    null = json.load(open(null_path, encoding='utf-8'))
    pairs = _pairs(holdout_path, account)
    n = len(pairs)
    errs = [abs(math.log(p / a)) for p, a in pairs]
    mae = sum(abs(p - a) for p, a in pairs) / n if n else 0.0
    null_mae = null.get('null_mae')
    report = dict(
        generated=datetime.datetime.now(JST).strftime('%Y-%m-%d %H:%M JST'),
        holdout=os.path.basename(holdout_path),
        null=os.path.basename(null_path),
        account=account, backend='heuristic', model_version=x_presim.MODEL_VERSION,
        n=n,
        median_abs_ln_ratio=round(statistics.median(errs), 6) if n else 0.0,
        mean_abs_ln_ratio=round(statistics.mean(errs), 6) if n else 0.0,
        mae=round(mae, 4),
        null_mae=null_mae,
        null_mae_mean=null.get('null_mae_mean'),
        null_mae_median=null.get('null_mae_median'),
        mae_minus_null_mae=round(mae - float(null_mae), 4) if n and null_mae is not None else None,
        note='median/mean over |ln(pred_impr/actual_impressions)|; mae=mean |pred-actual| impressions; null from team/bench/holdout-1202-null.json.',
    )
    return report


def write_report(report, out_path):
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--holdout', default=DEFAULT_HOLDOUT)
    ap.add_argument('--null', default=DEFAULT_NULL)
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--account', default='diceai0')
    args = ap.parse_args(argv)
    report = backtest(args.holdout, args.null, args.account)
    write_report(report, args.out)
    print(json.dumps({k: report[k] for k in ('n', 'median_abs_ln_ratio', 'mean_abs_ln_ratio', 'mae', 'null_mae', 'mae_minus_null_mae')}))
    print(f'wrote {args.out}')
    return report


if __name__ == '__main__':
    main()
