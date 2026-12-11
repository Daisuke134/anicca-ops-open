#!/usr/bin/env python3
"""Refresh aniccaai.com/open data.json from the box.

Why this exists (T1211-1430-DASH-OPEN-REFRESH): the rich data.json the /open page renders
(apps_breakdown, social_accounts, self_vs_winner, rankings, store_funnel, ...) is built by a
pipeline OUTSIDE anicca-ops that is currently dead, and the GitHub Actions `open-metrics`
workflow is billing-blocked. So the public data.json froze at its last external build while
metrics.json kept updating. This refreshes what the box CAN verify without inventing numbers —
the top-level `updated_at` and the verified MRR (total + split, re-read from a freshly built
metrics.json) — and carries every rich section forward untouched (each already carries its own
measured_at / note date). It never regenerates revenue/cost/GP or the app/social sections that
the dead pipeline owned; those stay at their last full build and are named in `box_refresh`.

Refuses (exit 1) rather than stamp a fresh time over unknown data:
  * `month` is not the current JST month (the T1207-0935 month-guard defect),
  * MRR is missing, or metrics `mrr_breakdown.total` and `totals.mrr_usd` disagree,
  * the merged JSON contains a secret-like string.

Usage:
  refresh_open_data.py --data LIVE.json --metrics METRICS.json --out OUT.json
Env:
  OPEN_ALLOW_STALE_MONTH=1   deliberate backfill across a month boundary
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

JST = dt.timezone(dt.timedelta(hours=9))
SECRET_RE = re.compile(r'sk_live|rk_live|refresh_token|client_secret|BEGIN [A-Z ]*PRIVATE KEY')
FORBIDDEN_MONTH_ENV = 'OPEN_ALLOW_STALE_MONTH'


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _die(msg):
    print(f'refresh_open_data: REFUSED — {msg}', file=sys.stderr)
    raise SystemExit(1)


def _load(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception as e:
        _die(f'cannot read {path}: {type(e).__name__}')


def resolve_mrr(metrics):
    """Return (total, split) from a freshly built metrics.json, failing closed on missing/drift."""
    mb = metrics.get('mrr_breakdown') or {}
    totals = metrics.get('totals') or {}
    cand = mb.get('total') if _num(mb.get('total')) else None
    tot = totals.get('mrr_usd') if _num(totals.get('mrr_usd')) else None
    if cand is not None and tot is not None and abs(cand - tot) > 0.05:
        _die(f'MRR drift: mrr_breakdown.total={cand} vs totals.mrr_usd={tot}')
    total = cand if cand is not None else tot
    if total is None:
        _die('MRR not measured in metrics (no mrr_breakdown.total or totals.mrr_usd)')
    split = {
        'revenuecat': mb.get('revenuecat'),
        'capafy': mb.get('capafy'),
        'stripe': mb.get('stripe'),
        'stripe_active_subscriptions': mb.get('stripe_active_subscriptions'),
        'total': round(float(total), 2),
        'method': mb.get('method') or (totals.get('mrr_method') if isinstance(totals, dict) else None),
    }
    return round(float(total), 2), split


def refresh(data, metrics, now=None):
    now = now or dt.datetime.now(JST)
    cur = now.strftime('%Y-%m')
    month = data.get('month')
    if (not month or str(month)[:7] != cur) and os.environ.get(FORBIDDEN_MONTH_ENV) != '1':
        _die(f'data.json month={month} but today is {cur} (stale period)')
    mrr_total, mrr_split = resolve_mrr(metrics)
    old_updated = data.get('updated_at')
    stamp = now.strftime('%Y-%m-%d %H:%M JST')

    data['updated_at'] = stamp
    if metrics.get('updated_at'):
        data['source_updated_at'] = metrics['updated_at']

    # KPIs: only the verified MRR number is refreshed; keep every other KPI as the last full build.
    kpis = data.get('kpis')
    if isinstance(kpis, list):
        for k in kpis:
            if isinstance(k, dict) and k.get('key') == 'mrr':
                k['usd'] = mrr_total
                k.setdefault('label', 'MRR')

    summary = data.setdefault('summary', {})
    summary['mrr_split'] = mrr_split

    rich_keys = sorted(
        k for k in data
        if k in ('apps_breakdown', 'social_accounts', 'self_vs_winner', 'rankings',
                 'app_funnels', 'app_store_analytics', 'product_analytics', 'store_funnel',
                 'wallet_outlook', 'one_flesh', 'naive', 'handoffs'))
    data['box_refresh'] = {
        'at': stamp,
        'by': 'box refresh_open_data.py (T1211-1430-DASH-OPEN-REFRESH)',
        'mrr_usd': mrr_total,
        'mrr_source': f"metrics.json {metrics.get('updated_at') or ''} mrr_breakdown".strip(),
        'preserved_rich_sections': rich_keys,
        'note': ('updated_at + MRR re-verified on the box; revenue/cost/GP and the '
                 'app/social/winner sections are carried from the last full build '
                 f'({old_updated}) because their external builder is offline.'),
    }
    data['coverage_status_1line'] = (
        f'Status: {stamp} box refresh; MRR ${mrr_total:,.2f} verified from metrics '
        f'{metrics.get("updated_at") or ""}; revenue/cost/GP and app/social sections carried '
        f'from the last full build {old_updated}.')
    data['daily_change_1line'] = (
        f'latest: box refresh {stamp} — MRR re-verified ${mrr_total:,.2f}; other sections from '
        f'last full build {old_updated}.')
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data', required=True, help='current public data.json (rich base to preserve)')
    ap.add_argument('--metrics', required=True, help='freshly built metrics.json (MRR source)')
    ap.add_argument('--out', required=True, help='output data.json path')
    a = ap.parse_args(argv)
    data = _load(a.data)
    metrics = _load(a.metrics)
    if not isinstance(data, dict) or not isinstance(metrics, dict):
        _die('inputs must be JSON objects')
    out = refresh(data, metrics)
    blob = json.dumps(out, ensure_ascii=False)
    m = SECRET_RE.search(blob)
    if m:
        _die(f'secret-like string in output: {m.group(0)}')
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"refresh_open_data: wrote {a.out} updated_at={out['updated_at']} mrr=${out['summary']['mrr_split']['total']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
