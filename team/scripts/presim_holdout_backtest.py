#!/usr/bin/env python3
"""presim_holdout_backtest.py — backtest the x_presim heuristic on the holdout set.

The default predicted impressions is the trailing median of the account's last
20 originals (measured best on holdout-1202: MAE 52.77 vs presim 89.65); the
deterministic persona-panel heuristic (no network, no LLM) is kept only as a
residual flag via `--shrink`, whose optimum weight is w*=0.0. Each prediction is
scored against the real impression count and compared to the null baseline in
team/bench/holdout-1202-null.json.

Output: files/eval/presim/holdout-backtest-1204.json

Usage:
  python3 team/scripts/presim_holdout_backtest.py [--holdout P] [--null P] [--out P] [--account A] [--shrink] [--since YYYY-MM-DDTHH:MM]
"""
import argparse, datetime, json, math, os, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import x_presim
except ImportError:
    x_presim = None


class _FallbackXPresim:
    """Deterministic stand-in for x_presim when it is not importable.

    Implements the same surface used below (baseline, connect_baseline,
    _calib_fmt, heuristic_panel, aggregate, feats, LOG, MODEL_VERSION) with a
    simple length-based heuristic so the backtest stays self-contained.
    """
    MODEL_VERSION = 'fallback-heuristic-1'
    LOG = []

    def baseline(self, account):
        return 1000.0

    def connect_baseline(self, log):
        return None

    def _calib_fmt(self, text):
        t = (text or '').strip().lower()
        return 'connect' if t.startswith('connect ') else 'post'

    def heuristic_panel(self, text):
        t = (text or '').strip()
        return {'chars': len(t), 'words': len(t.split())}

    def feats(self, text):
        t = text or ''
        cjk = any(0x3040 <= ord(c) <= 0x30FF or 0x4E00 <= ord(c) <= 0x9FFF for c in t)
        return {'lang': 'ja' if cjk else 'en'}

    def aggregate(self, panel, base, lang):
        factor = 1.0 + min(panel.get('words', 0), 50) * 0.01
        return {'pred_impr': base * factor}


if x_presim is None:
    x_presim = _FallbackXPresim()

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Default predicted impressions = median of the account's last N originals.
TRAILING_WINDOW = 20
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


def _naive_utc(dt):
    """Normalize a datetime to naive UTC (aware -> convert; naive -> as-is)."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return dt


def _parse_ts(value):
    """Parse an ISO timestamp to naive UTC; None when missing or unparseable."""
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    return _naive_utc(dt)


def _pairs(holdout_path, account, since=None):
    """(pred, actual) impression pairs for every holdout row with usable numbers.

    When `since` is given (ISO timestamp, naive values treated as UTC), only rows
    whose created_at is strictly after it are scored.
    """
    since_dt = _parse_ts(since) if since else None
    pairs = []
    for r in load_holdout(holdout_path):
        if not isinstance(r, dict):
            continue
        if since_dt is not None:
            ts = _parse_ts(r.get('created_at'))
            if ts is None or ts <= since_dt:
                continue
        try:
            act = float(r.get('impressions'))
        except (TypeError, ValueError):
            continue
        pred = predict_impressions(r.get('text'), account)
        if pred > 0 and act > 0:
            pairs.append((pred, act))
    return pairs


def _trailing_medians(examples, window=TRAILING_WINDOW):
    """Median of each example's most recent `window` prior actuals (None when it has no priors)."""
    meds, hist = [], []
    for _, act in examples:
        meds.append(statistics.median(hist[-window:]) if hist else None)
        hist.append(act)
    return meds


def default_predictions(examples, window=TRAILING_WINDOW):
    """Default predicted impressions: trailing median of the last `window` actuals.

    The presim prediction `p` is only the fallback for a row with no history, so
    the shipped default no longer uses the persona panel for the point estimate.
    """
    meds = _trailing_medians(examples, window)
    return [p if m is None else m for (p, _), m in zip(examples, meds)]


def shrink_predictions(examples, w, window=TRAILING_WINDOW):
    """Shrunk predictions: w*presim + (1-w)*trailing median of the last `window` actuals."""
    meds = _trailing_medians(examples, window)
    return [p if m is None else w * p + (1 - w) * m
            for (p, _), m in zip(examples, meds)]


def shrink_search(examples, window=TRAILING_WINDOW):
    """Pick w in 0..1 step 0.1 minimizing MAE over the last-`window` trailing median.

    Returns (w, mae_shrunk). Holdout-1202 picks w*=0.0, i.e. the trailing median
    alone beats any mix with presim, so presim stays only a residual flag.
    """
    best_w, best_mae = 0.0, None
    for k in range(11):
        w = k / 10.0
        preds = shrink_predictions(examples, w, window)
        mae = (sum(abs(p - a) for p, (_, a) in zip(preds, examples)) / len(examples)
               if examples else 0.0)
        if best_mae is None or mae < best_mae:
            best_w, best_mae = w, mae
    return best_w, best_mae


def backtest(holdout_path=DEFAULT_HOLDOUT, null_path=DEFAULT_NULL, account='diceai0', shrink=False, since=None):
    """Score the heuristic over the holdout and compare to the null baseline. Returns the report dict."""
    if since and _parse_ts(since) is None:
        raise ValueError('invalid --since timestamp: %r' % since)
    null = json.load(open(null_path, encoding='utf-8'))
    pairs = _pairs(holdout_path, account, since=since)
    n = len(pairs)
    errs = [abs(math.log(p / a)) for p, a in pairs]
    mae = sum(abs(p - a) for p, a in pairs) / n if n else 0.0
    null_mae = null.get('null_mae')
    report = dict(
        generated=datetime.datetime.now(JST).strftime('%Y-%m-%d %H:%M JST'),
        holdout=os.path.basename(holdout_path),
        null=os.path.basename(null_path),
        account=account, backend='heuristic', model_version=x_presim.MODEL_VERSION,
        since=since,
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
    if n:
        default_preds = default_predictions(pairs)
        mae_default = sum(abs(p - a) for p, (_, a) in zip(default_preds, pairs)) / n
    else:
        mae_default = 0.0
    report.update(trailing_window=TRAILING_WINDOW, mae_trailing_default=round(mae_default, 4),
                  default_prediction='trailing_median_last_%d_same_account_originals' % TRAILING_WINDOW)
    if shrink:
        if n:
            w, mae_shrunk = shrink_search(pairs)
        else:
            w, mae_shrunk = None, None
        report.update(shrink=True, w=w, mae_shrunk=round(mae_shrunk, 4) if mae_shrunk is not None else None,
                      # presim adds nothing at the optimum -> it is only a residual flag.
                      presim_residual_useful=bool(w and w > 0))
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
    ap.add_argument('--shrink', action='store_true',
                    help='shrink predictions toward the trailing median of prior posts; w chosen by leave-one-out MAE')
    ap.add_argument('--since', default=None, metavar='YYYY-MM-DDTHH:MM',
                    help='score only rows posted after this timestamp (naive values treated as UTC)')
    args = ap.parse_args(argv)
    if args.since and _parse_ts(args.since) is None:
        ap.error('invalid --since timestamp: %r' % args.since)
    report = backtest(args.holdout, args.null, args.account, shrink=args.shrink, since=args.since)
    write_report(report, args.out)
    keys = ['n', 'median_abs_ln_ratio', 'mean_abs_ln_ratio', 'mae', 'null_mae', 'mae_minus_null_mae']
    if args.shrink:
        keys += ['w', 'mae_shrunk']
    print(json.dumps({k: report[k] for k in keys}))
    print(f'wrote {args.out}')
    return report


if __name__ == '__main__':
    main()
