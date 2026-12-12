#!/usr/bin/env python3
"""Notification report: sent/opened per template_id and 7-day repeat-open rate.

Produces two measurements from notification events:
  1. notification_sent vs notification_opened per template (`template_id`,
     falling back to `category`, then `variant`, then `unattached`).
  2. the 7-day repeat-open rate per distinct_id: the share of openers who
     opened on two or more distinct UTC days whose date difference is less
     than --repeat-days (default 7). A single person opening five times on one
     day is not a repeat opener; two sessions on different days are.

Input is either a local event export (JSON array, JSONL, or {"events": [...]})
or a live read of PostHog project 327882 with the same key resolution as
team/scripts/notif_opened_query.py. A key and a distinct_id are never printed.
Only aggregate counts leave the process.

Usage:
  python3 team/scripts/notif_template_report.py --input events.jsonl --markdown
  python3 team/scripts/notif_template_report.py --live --hours 168 --json
  python3 team/scripts/notif_template_report.py --check           # offline plan, 0 HTTP
  python3 team/scripts/notif_template_report.py --selftest        # offline assertions
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

EVENT_SENT = "notification_sent"
EVENT_OPENED = "notification_opened"
TEMPLATE_FIELDS = ("template_id", "category", "variant")
UNATTACHED = "unattached"
DEFAULT_REPEAT_DAYS = 7
DEFAULT_HOURS = 168  # 7 days

HERE = os.path.dirname(os.path.abspath(__file__))


# --------------------------------------------------------------------------- #
# parsing helpers
# --------------------------------------------------------------------------- #
def parse_ts(value) -> datetime:
    """Parse an ISO-8601 string or epoch number into an aware UTC datetime."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"unparseable timestamp: {value!r}")
    raw = value.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def template_value(props: dict, field: str) -> str:
    """Resolve the template key, keeping a missing value explicit."""
    if not isinstance(props, dict):
        return UNATTACHED
    v = props.get(field)
    if v is None or (isinstance(v, str) and not v.strip()):
        return UNATTACHED
    return str(v)


def _distinct_id(ev: dict):
    for key in ("distinct_id", "distinctId", "person_id"):
        v = ev.get(key)
        if v is not None and str(v).strip():
            return str(v)
    return None


def normalize_event(ev: dict) -> Optional[Tuple[str, Optional[str], datetime, dict]]:
    """Return (event, distinct_id, ts, properties) or None for irrelevant rows."""
    if not isinstance(ev, dict):
        return None
    name = ev.get("event")
    if name not in (EVENT_SENT, EVENT_OPENED):
        return None
    try:
        ts = parse_ts(ev.get("timestamp", ev.get("time")))
    except (ValueError, TypeError):
        return None
    props = ev.get("properties") or {}
    if not isinstance(props, dict):
        props = {}
    return name, _distinct_id(ev), ts, props


def detect_field(events: Iterable[dict]) -> str:
    """Pick the template field with real data, preferring sent+opened coverage.

    Order is template_id, category, variant. A field carried on both event
    types wins; failing that, the first field carried on either event; failing
    that, template_id so the "unattached" gap stays visible instead of silent.
    """
    present = {f: {"sent": False, "opened": False} for f in TEMPLATE_FIELDS}
    for ev in events:
        norm = normalize_event(ev)
        if not norm:
            continue
        name, _, _, props = norm
        for f in TEMPLATE_FIELDS:
            if template_value(props, f) != UNATTACHED:
                present[f]["opened" if name == EVENT_OPENED else "sent"] = True
    for f in TEMPLATE_FIELDS:
        if present[f]["sent"] and present[f]["opened"]:
            return f
    for f in TEMPLATE_FIELDS:
        if present[f]["sent"] or present[f]["opened"]:
            return f
    return "template_id"


def events_to_rows(events: Iterable[dict], field: str) -> List[Tuple[str, str, Optional[str], date, int]]:
    """Flatten raw events into one weighted (event, template, distinct_id, day, 1) row each."""
    rows: List[Tuple[str, str, Optional[str], date, int]] = []
    for ev in events:
        norm = normalize_event(ev)
        if not norm:
            continue
        name, did, ts, props = norm
        rows.append((name, template_value(props, field), did, ts.date(), 1))
    return rows


# --------------------------------------------------------------------------- #
# aggregation
# --------------------------------------------------------------------------- #
def is_repeat(days: Set[date], window_days: int) -> bool:
    """True when two distinct opening days sit inside one window_days window."""
    if len(days) < 2:
        return False
    ordered = sorted(days)
    for i in range(len(ordered)):
        for j in range(i + 1, len(ordered)):
            if (ordered[j] - ordered[i]).days < window_days:
                return True
    return False


def _rate(num: int, den: int) -> Optional[float]:
    return (num / den) if den else None


def _blank_template() -> dict:
    return {
        "sent": 0,
        "opened": 0,
        "sent_ids": set(),
        "opened_ids": set(),
        "open_days": defaultdict(set),
    }


def build_report(
    rows: Iterable[Tuple[str, str, Optional[str], date, int]],
    template_field: str,
    repeat_days: int = DEFAULT_REPEAT_DAYS,
    window_hours: Optional[int] = None,
) -> dict:
    """Aggregate weighted rows into the report dict. No person id is returned.

    A row is (event, template, distinct_id, day, weight). The weight is the
    event count for that group, so a live HogQL `count()` row and a single
    local event (weight 1) aggregate the same way.
    """
    per: Dict[str, dict] = defaultdict(_blank_template)
    all_open_days: Dict[str, Set[date]] = defaultdict(set)
    sent_ids: Set[str] = set()
    opened_ids: Set[str] = set()
    totals = {"sent": 0, "opened": 0}

    for name, tpl, did, day, weight in rows:
        n = int(weight or 0)
        if n <= 0:
            continue
        bucket = per[tpl]
        if name == EVENT_SENT:
            totals["sent"] += n
            bucket["sent"] += n
            if did is not None:
                bucket["sent_ids"].add(did)
                sent_ids.add(did)
        elif name == EVENT_OPENED:
            totals["opened"] += n
            bucket["opened"] += n
            if did is not None:
                bucket["opened_ids"].add(did)
                opened_ids.add(did)
                bucket["open_days"][did].add(day)
                all_open_days[did].add(day)

    def finish(bucket: dict) -> dict:
        sent_p = len(bucket["sent_ids"])
        opened_p = len(bucket["opened_ids"])
        openers = len(bucket["open_days"])
        repeat = sum(1 for days in bucket["open_days"].values()
                     if is_repeat(days, repeat_days))
        return {
            "sent": bucket["sent"],
            "opened": bucket["opened"],
            "open_rate_send": _rate(bucket["opened"], bucket["sent"]),
            "sent_persons": sent_p,
            "opened_persons": opened_p,
            "open_rate_person": _rate(opened_p, sent_p),
            "openers": openers,
            "repeat_openers": repeat,
            "repeat_open_rate": _rate(repeat, openers),
        }

    per_template = {tpl: finish(b) for tpl, b in per.items()}

    openers = len(all_open_days)
    repeat_openers = sum(1 for days in all_open_days.values()
                         if is_repeat(days, repeat_days))
    sent_p = len(sent_ids)
    opened_p = len(opened_ids)

    gaps: List[str] = []
    if template_field != "template_id":
        gaps.append(
            f"template_id is not instrumented on these events; the reported "
            f"template dimension is `{template_field}`."
        )
    unattached_sent = per.get(UNATTACHED, {}).get("sent", 0)
    unattached_opened = per.get(UNATTACHED, {}).get("opened", 0)
    if unattached_sent or unattached_opened:
        gaps.append(
            f"{unattached_sent} sent and {unattached_opened} opened events carry "
            f"no `{template_field}` value (shown as `{UNATTACHED}`)."
        )

    return {
        "template_field": template_field,
        "repeat_window_days": repeat_days,
        "window_hours": window_hours,
        "totals": {
            "sent": totals["sent"],
            "opened": totals["opened"],
            "open_rate_send": _rate(totals["opened"], totals["sent"]),
            "sent_persons": sent_p,
            "opened_persons": opened_p,
            "open_rate_person": _rate(opened_p, sent_p),
        },
        "repeat_open": {
            "window_days": repeat_days,
            "openers": openers,
            "repeat_openers": repeat_openers,
            "repeat_open_rate": _rate(repeat_openers, openers),
        },
        "per_template": dict(sorted(
            per_template.items(),
            key=lambda kv: (-kv[1]["opened"], -kv[1]["sent"], kv[0]),
        )),
        "gaps": gaps,
    }


# --------------------------------------------------------------------------- #
# rendering
# --------------------------------------------------------------------------- #
def _pct(v: Optional[float]) -> str:
    return "n/a" if v is None else f"{v * 100:.2f}%"


def render_markdown(report: dict) -> str:
    t = report["totals"]
    r = report["repeat_open"]
    window = report.get("window_hours")
    window_txt = f"last {window}h" if window else "all supplied events"
    lines = [
        f"### notifications per template (`{report['template_field']}`, {window_txt})",
        "",
        f"- sent = {t['sent']}, opened = {t['opened']}, "
        f"send-level open rate = **{_pct(t['open_rate_send'])}**.",
        f"- persons sent = {t['sent_persons']}, persons opened = {t['opened_persons']}, "
        f"person-level open rate = {_pct(t['open_rate_person'])}.",
        f"- {r['window_days']}-day repeat-open: {r['repeat_openers']}/{r['openers']} openers "
        f"= **{_pct(r['repeat_open_rate'])}** opened on two or more distinct UTC days "
        f"at most {r['window_days'] - 1} days apart.",
        "",
        f"| template | sent | opened | open rate (send) | sent persons | opened persons "
        f"| repeat openers | repeat rate |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for tpl, d in report["per_template"].items():
        lines.append(
            f"| {tpl} | {d['sent']} | {d['opened']} | {_pct(d['open_rate_send'])} | "
            f"{d['sent_persons']} | {d['opened_persons']} | "
            f"{d['repeat_openers']} | {_pct(d['repeat_open_rate'])} |"
        )
    for gap in report["gaps"]:
        lines.append("")
        lines.append(f"- gap: {gap}")
    lines.append("")
    lines.append(
        "- read: `python3 team/scripts/notif_template_report.py --live` "
        "(no key and no person id are printed)."
    )
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# input: local export
# --------------------------------------------------------------------------- #
def load_events(path: str) -> List[dict]:
    """Load a JSON array, a JSON dict with `events`/`results`, a single event, or JSONL."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    stripped = text.lstrip()
    if not stripped:
        return []
    if stripped[0] == "[":
        doc = json.loads(stripped)
        if isinstance(doc, list):
            return doc
        raise ValueError("JSON array expected at the top level")
    if stripped[0] == "{":
        try:
            doc = json.loads(stripped)
        except json.JSONDecodeError:
            doc = None  # more than one object on separate lines: JSONL
        if isinstance(doc, dict):
            for key in ("events", "results"):
                if isinstance(doc.get(key), list):
                    return doc[key]
            if doc.get("event"):
                return [doc]
            raise ValueError("JSON object is not an event or an events container")
    events = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            events.append(json.loads(line))
    return events


# --------------------------------------------------------------------------- #
# input: live PostHog (reuses notif_opened_query key + HogQL helpers)
# --------------------------------------------------------------------------- #
def _load_query_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "notif_opened_query", os.path.join(HERE, "notif_opened_query.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FIELD_PROBE = """
SELECT countIf(event='notification_sent' AND properties.{field} IS NOT NULL) AS sent_nonnull,
       countIf(event='notification_opened' AND properties.{field} IS NOT NULL) AS opened_nonnull
FROM events
WHERE event IN ('notification_sent','notification_opened')
  AND timestamp >= now() - interval {hours} hour
"""


def grouped_query(field: str, hours: int) -> str:
    return (
        f"SELECT event, properties.{field} AS tpl, distinct_id AS did, "
        "toDate(timestamp) AS d, count() AS n "
        "FROM events "
        "WHERE event IN ('notification_sent','notification_opened') "
        f"AND timestamp >= now() - interval {hours} hour "
        "GROUP BY event, tpl, did, d LIMIT 100000"
    )


def pick_field_live(hogql, hours: int) -> str:
    sent_cov, opened_cov = {}, {}
    for f in TEMPLATE_FIELDS:
        row = hogql(FIELD_PROBE.format(field=f, hours=hours))[0]
        sent_cov[f] = int(row[0] or 0)
        opened_cov[f] = int(row[1] or 0)
    for f in TEMPLATE_FIELDS:
        if sent_cov[f] and opened_cov[f]:
            return f
    for f in TEMPLATE_FIELDS:
        if sent_cov[f] or opened_cov[f]:
            return f
    return "template_id"


def rows_from_hogql(results: list) -> List[Tuple[str, str, Optional[str], date, int]]:
    rows = []
    for ev, tpl, did, day, n in results:
        count = int(n or 0)
        if count <= 0:
            continue
        rows.append((
            str(ev),
            UNATTACHED if tpl is None else str(tpl),
            None if did is None else str(did),
            date.fromisoformat(str(day)[:10]),
            count,
        ))
    return rows


# --------------------------------------------------------------------------- #
# selftest
# --------------------------------------------------------------------------- #
def selftest() -> int:
    assert parse_ts("2026-12-10T23:00:00Z").date() == date(2026, 12, 10)
    assert parse_ts(0).year == 1970
    # repeat boundary: 6 days apart repeats, 7 days apart does not
    assert is_repeat({date(2026, 1, 1), date(2026, 1, 7)}, 7)
    assert not is_repeat({date(2026, 1, 1), date(2026, 1, 8)}, 7)
    assert not is_repeat({date(2026, 1, 1)}, 7)

    events = [
        {"event": "notification_sent", "distinct_id": "a",
         "timestamp": "2026-01-01T10:00:00Z", "properties": {"variant": "breathing"}},
        {"event": "notification_sent", "distinct_id": "a",
         "timestamp": "2026-01-02T10:00:00Z", "properties": {"variant": "breathing"}},
        {"event": "notification_opened", "distinct_id": "a",
         "timestamp": "2026-01-01T10:05:00Z", "properties": {"variant": "breathing"}},
        {"event": "notification_opened", "distinct_id": "a",
         "timestamp": "2026-01-04T10:05:00Z", "properties": {"variant": "breathing"}},
        {"event": "notification_sent", "distinct_id": "b",
         "timestamp": "2026-01-03T10:00:00Z", "properties": {"variant": "humor"}},
        {"event": "notification_opened", "distinct_id": "b",
         "timestamp": "2026-01-03T10:05:00Z", "properties": {"variant": "humor"}},
        {"event": "notification_open", "distinct_id": "b",
         "timestamp": "2026-01-03T10:06:00Z", "properties": {"variant": "humor"}},
    ]
    field = detect_field(events)
    assert field == "variant", field
    rows = events_to_rows(events, field)
    rep = build_report(rows, field)
    assert rep["totals"]["sent"] == 3 and rep["totals"]["opened"] == 3, rep["totals"]
    assert abs(rep["totals"]["open_rate_send"] - 1.0) < 1e-9
    assert rep["repeat_open"]["openers"] == 2, rep["repeat_open"]
    assert rep["repeat_open"]["repeat_openers"] == 1, rep["repeat_open"]
    assert abs(rep["repeat_open"]["repeat_open_rate"] - 0.5) < 1e-9
    breathing = rep["per_template"]["breathing"]
    assert breathing["sent"] == 2 and breathing["opened"] == 2, breathing
    assert breathing["repeat_openers"] == 1
    md = render_markdown(rep)
    assert "repeat-open" in md and "breathing" in md and "50.00%" in md, md
    # markdown carries no distinct_id
    for did in ("| a |", "| b |", "distinct_id-a"):
        assert did not in md
    print("notif_template_report selftest: PASS (18 checks)")
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--input", help="local event export (JSON array/JSONL/{\"events\":[]})")
    src.add_argument("--live", action="store_true", help="read PostHog project 327882")
    ap.add_argument("--hours", type=int, default=DEFAULT_HOURS,
                    help="live window in hours (default 168 = 7 days)")
    ap.add_argument("--repeat-days", type=int, default=DEFAULT_REPEAT_DAYS,
                    help="repeat-open window in days (default 7)")
    ap.add_argument("--template-field", default="auto",
                    choices=("auto",) + TEMPLATE_FIELDS)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--check", "--dry-run", dest="check", action="store_true",
                    help="offline: print the plan and key presence, 0 HTTP")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.check:
        here = os.path.dirname(os.path.abspath(__file__))
        storage = None
        try:
            storage = _load_query_module()
            key, source = storage.load_key()
        except Exception as exc:  # noqa: BLE001 - plan must print even if the helper breaks
            key, source = None, f"helper error: {type(exc).__name__}"
        print(json.dumps({
            "key_present": bool(key),
            "key_source": source,
            "live": bool(args.live),
            "input": args.input,
            "hours": args.hours,
            "repeat_days": args.repeat_days,
            "template_field": args.template_field,
            "queries": {
                "field_probe": FIELD_PROBE.format(field="{template_id|category|variant}",
                                                  hours=args.hours),
                "grouped": grouped_query(args.template_field if args.template_field != "auto"
                                         else "template_id", args.hours),
            },
            "script_dir": here,
        }, indent=2))
        return 0

    window_hours = args.hours if args.live else None

    if args.input:
        try:
            events = load_events(args.input)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"BLOCKED: cannot read input: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        field = args.template_field
        if field == "auto":
            field = detect_field(events)
        report = build_report(events_to_rows(events, field), field,
                              repeat_days=args.repeat_days, window_hours=window_hours)
    elif args.live:
        try:
            storage = _load_query_module()
        except Exception as exc:  # noqa: BLE001
            print(f"BLOCKED: cannot load notif_opened_query helper: {exc}", file=sys.stderr)
            return 4
        key, source = storage.load_key()
        if not key:
            print("BLOCKED: no PostHog read key (secret.py posthog-read and the shm "
                  "backups are empty). Key mint is the 参謀 browser rail.", file=sys.stderr)
            return 3
        try:
            field = args.template_field
            if field == "auto":
                field = pick_field_live(lambda sql: storage.hogql(key, sql), args.hours)
            results = storage.hogql(key, grouped_query(field, args.hours))
        except Exception as exc:  # noqa: BLE001 - network/HTTP/HogQL errors
            print(f"BLOCKED: PostHog read failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 4
        report = build_report(rows_from_hogql(results), field,
                              repeat_days=args.repeat_days, window_hours=window_hours)
    else:
        print("BLOCKED: choose --input FILE or --live (see --help).", file=sys.stderr)
        return 2

    print(json.dumps(report, indent=2) if args.json else render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
