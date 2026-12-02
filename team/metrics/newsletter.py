#!/usr/bin/env python3
"""newsletter.py - read the live newsletter-subscriber count (STRATEGY M8).

Source (public, no secret): GET
https://aniccaai.com/.netlify/functions/lm-newsletter-signup?action=count
-> {"ok": true, "count": N}

Kept pure so it can be unit-tested with a local stub server and reused by
collect_all.py, build_open_metrics.py and newsletter_metrics_daily.py.
"""
import json
import os
import urllib.request

COUNT_URL = os.environ.get(
    'NEWSLETTER_COUNT_URL',
    'https://aniccaai.com/.netlify/functions/lm-newsletter-signup?action=count',
)
METRIC_ID = 'M8'


def fetch_count(url=None, timeout=20):
    """Return the integer subscriber count, or raise ValueError/URLError."""
    url = url or COUNT_URL
    req = urllib.request.Request(url, headers={'User-Agent': 'anicca-newsletter-metrics'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return parse_count(json.load(resp))


def parse_count(payload):
    """Validate the endpoint payload and return the integer count."""
    if not isinstance(payload, dict):
        raise ValueError('newsletter count payload is not an object')
    if payload.get('ok') is not True:
        raise ValueError(f"newsletter count ok!={payload.get('ok')!r}")
    count = payload.get('count')
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError(f'newsletter count is not a non-negative int: {count!r}')
    return count


def delta(current, previous):
    """Signed change, or None when either side is unknown."""
    if current is None or previous is None:
        return None
    return current - previous
