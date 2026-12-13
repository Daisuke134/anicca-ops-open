#!/usr/bin/env bash
# Daily /open v2 refresh (spec team/OPEN-PAGE-V2.md). Build fails (exit 1, nothing published) if any displayed row has no source
# or if snapshot JSON contains a forbidden label. The products repository owns the public HTML template.
# Public metrics.json is the rich build_open_metrics.py snapshot (same schema as aniccaai.com/open),
# published by publish_open_repo.sh over HTTPS from this box. Thin v2 JSON is kept locally and is
# not allowed to overwrite the rich public files.
set -euo pipefail
# MRR source chain: build_revenue_ledger.py reads $ANICCA_ROOT/marketing/cfo/ledger (default /workspace).
# Keep the /workspace/marketing view alive so the ledger RC read resolves on this box (fails closed if missing).
[ -e /workspace/marketing ] || ln -sfn /workspace/anicca-ops/marketing /workspace/marketing
D=/workspace/team/scripts/open; S=$D/site; mkdir -p $S
python3 /workspace/team/metrics/collect_all.py >/tmp/collect_all.log 2>&1 || { rc=$?; echo "collect_all.py failed (exit=$rc); refusing to publish stale metrics; log=/tmp/collect_all.log" >&2; exit "$rc"; }  # refreshes metrics/snapshots/latest.json (MRR + M8 newsletter subscribers)
python3 /workspace/team/scripts/newsletter_metrics_daily.py --activity >>/tmp/collect_all.log 2>&1 || echo "newsletter_metrics_daily.py: M8 line skipped (see /tmp/collect_all.log)" >&2  # daily ACTIVITY line for M8
python3 /workspace/team/finance/build_revenue_ledger.py >/tmp/build_revenue_ledger.log 2>&1 || { rc=$?; echo "build_revenue_ledger.py failed (exit=$rc); refusing to publish stale revenue; log=/tmp/build_revenue_ledger.log" >&2; exit "$rc"; }  # refreshes finance/REVENUE-BY-SOURCE.*
python3 $D/build_open_v2.py $S
if [ -f "$S/store_funnel.json" ]; then
  python3 $D/validate_funnel_monotonic.py "$S/store_funnel.json"
  python3 $D/validate_funnel_integrity.py "$S/store_funnel.json"
fi
# Rich public metrics (loops/charts/businesses). Reuse the live RevenueCat/Stripe
# sidecars when a fresh collector export is not present, so a box publish can
# proceed without GitHub Actions or Postiz.
RC_CHARTS=${OPEN_REVENUECAT_CHARTS:-$S/revenuecat-charts.json}
if [ -z "${OPEN_REVENUECAT_CHARTS:-}" ] && [ ! -f "$RC_CHARTS" ] && [ -f /tmp/revenuecat-charts-live.json ]; then
  RC_CHARTS=/tmp/revenuecat-charts-live.json
fi
ST_METRICS=${OPEN_STRIPE_METRICS:-}
if [ -z "${ST_METRICS}" ] && [ -f /tmp/stripe-metrics-live.json ]; then
  ST_METRICS=/tmp/stripe-metrics-live.json
fi
export OPEN_REVENUECAT_CHARTS=$RC_CHARTS
[ -n "$ST_METRICS" ] && export OPEN_STRIPE_METRICS=$ST_METRICS
python3 $D/build_open_metrics.py $S/metrics.public.json
# Stage the rich metrics snapshot. The rich public data.json (apps/social/winner sections) is built
# by a pipeline outside anicca-ops that is currently dead, and GitHub Actions open-metrics is
# billing-blocked, so it froze at its last external build. Refresh what the box can verify —
# updated_at + the verified MRR — while carrying the rich sections forward, then publish it too
# (T1211-1430-DASH-OPEN-REFRESH). Best-effort: a failed data.json refresh never blocks metrics.
PUB=$S/public; mkdir -p "$PUB"
cp -f $S/metrics.public.json $PUB/metrics.json
if curl -fsS --max-time 25 https://aniccaai.com/open/data.json -o "$PUB/live-data.json" 2>/dev/null; then
  python3 "$D/refresh_open_data.py" --data "$PUB/live-data.json" --metrics "$S/metrics.public.json" --out "$PUB/data.json" \
    || { echo "refresh_open_data.py refused; publishing metrics only" >&2; rm -f "$PUB/data.json"; }
else
  echo "refresh_open_data.py: could not fetch live data.json; publishing metrics only" >&2
fi
rm -f "$PUB/live-data.json"
# T1213-1615: add the real, consented suffering-reduction counts (strictly excluding
# is_synthetic=true, aggregated server-side by /api/manager/decision-records/summary, #9906).
# Fail-soft: if the endpoint is not deployed/unreachable the section is written as
# "unavailable" with counts=null — never a fabricated number — so this never blocks the publish.
if [ -f "$PUB/data.json" ]; then
  python3 "$D/refresh_open_decision_records.py" --data "$PUB/data.json" --out "$PUB/data.json.dr" \
    && mv -f "$PUB/data.json.dr" "$PUB/data.json" \
    || { echo "refresh_open_decision_records.py skipped (non-fatal)" >&2; rm -f "$PUB/data.json.dr"; }
fi
bash $D/publish_open_repo.sh $PUB/metrics.json   # publishes metrics.json (+ refreshed data.json when present); products repo owns the public UI (Netlify deploy action)
