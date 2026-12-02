#!/usr/bin/env python3
"""WIP guarded slot runner for `anicca-dist-pub-tiktok` (Issue #1259). NOT wired into cron.

A copy of the slot_runner publish step with one change: before the provider (tt_api_post.py /
yt_studio_upload.py) is invoked, the pack must pass `presubmit_guard.verify_before_publish`
(exit 0 = PASS). Any other verdict is FAIL-CLOSED: the provider is never called and the item's
status stays `gate_blocked`.

This file is deliberately NOT referenced by any cron body or running job — it is a WIP patch
plus mock-E2E harness. `publish_fn` is injectable so tests can prove the provider is reached
only on PASS and is the *only* publisher (see test_presubmit_guard_wip.py).
"""
from __future__ import annotations
import datetime as dt, json, os
import presubmit_guard as guard

JST = dt.timezone(dt.timedelta(hours=9))


def _due(items, now):
    out = []
    for i in items:
        if i.get("status") != "queued":
            continue
        try:
            when = dt.datetime.strptime(i["due_jst"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
        except (KeyError, ValueError):
            continue
        if when <= now:
            out.append(i)
    return sorted(out, key=lambda i: i["due_jst"])


def dry_publish(config, item):
    """WIP default publisher: performs NO network/API call. Returns a fake receipt."""
    return {"published": False, "reason": "WIP dry-run: no provider call"}


def run(queue_path, now=None, config=None, runner=None, publish_fn=None):
    """Process at most one due item. Returns {item, decision, result, provider_called}."""
    now = now or dt.datetime.now(JST)
    cfg = dict(config or {})
    q = json.load(open(queue_path, encoding="utf-8"))
    due = _due(q.get("items", []), now)
    if not due:
        return {"item": None, "decision": None, "result": None, "provider_called": False}
    item = due[0]

    decision = guard.verify_before_publish(item, cfg, runner=runner)
    log_path = cfg.get("log")
    if log_path:
        guard.append_gate_log(log_path, decision)

    if not decision.ok:
        item["status"] = "gate_blocked"
        item["note"] = "%s gate %s (%s)" % (item.get("platform"), decision.verdict, decision.reason)
        return {"item": item, "decision": decision, "result": None, "provider_called": False}

    publish = publish_fn or dry_publish
    result = publish(cfg, item)
    return {"item": item, "decision": decision, "result": result, "provider_called": True}
