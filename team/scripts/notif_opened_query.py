#!/usr/bin/env python3
"""PostHog read for notification_opened / notification_sent by app version.

Reads project 327882 (Anicca, us.posthog.com) with a HogQL query and never prints
the key or any person id. Intended for T1211-2145-NOTIF-OPENED-1123-R2: the read
of notification_opened vs notification_sent for $app_version 1.12.3 over the last
24h, appended to team/metrics/NOTIF-OPENED.md.

Key resolution order (value never printed):
  1. `python3 team/scripts/secret.py get posthog-read` (canonical store; name posthog-personal refused by secret.py put guard PRIVATE_NAME_RE, T261212-0035)
  2. /dev/shm/anicca-secrets/macmini-home-.claude.json.t4-backup
  3. /dev/shm/anicca-secrets/macmini-home-.claude.json.t6-backup
The shm files are the `.claude.json` backups that carry the phx_ project-327882
read key; the t4 copy is fresh on the box. This mirrors team/scripts/ct_taps_per_post.py.

Usage:
  python3 team/scripts/notif_opened_query.py --check           # offline: print plan + key presence
  python3 team/scripts/notif_opened_query.py                   # run the real read
  python3 team/scripts/notif_opened_query.py --json            # machine-readable
  python3 team/scripts/notif_opened_query.py --markdown        # a NOTIF-OPENED.md section
  python3 team/scripts/notif_opened_query.py --selftest        # offline assertions
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECT = "327882"
HOGQL_URL = f"https://us.posthog.com/api/projects/{PROJECT}/query/"
SHM_KEY_FILES = (
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t4-backup",
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t6-backup",
)
PHX_RE = re.compile(r"(phx_[A-Za-z0-9]{8,})")
EVENTS = ("notification_opened", "notification_sent", "notification_received")
# Airship Mobile App Push Notification Benchmarks 2026: direct open rate 18-65%.
AIRSHIP_LOW, AIRSHIP_HIGH = 0.18, 0.65


def load_key() -> Tuple[Optional[str], str]:
    """Return (key, source). Never prints the value."""
    try:
        r = subprocess.run(
            [sys.executable, os.path.join(REPO, "team", "scripts", "secret.py"), "get", "posthog-read"],
            capture_output=True, text=True, timeout=25,
        )
        if r.returncode == 0 and r.stdout.strip():
            m = PHX_RE.search(r.stdout)
            if m:
                return m.group(1), "secret.py:posthog-read"
    except (OSError, subprocess.SubprocessError):
        pass
    for path in SHM_KEY_FILES:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                m = PHX_RE.search(fh.read())
        except OSError:
            continue
        if m:
            return m.group(1), "shm:" + os.path.basename(path)
    return None, "none"


def version_query(app_version: str, hours: int = 24) -> str:
    return (
        "SELECT event, count() AS n, countDistinct(person_id) AS persons, "
        "min(timestamp) AS t0, max(timestamp) AS t1 "
        "FROM events "
        f"WHERE event IN ('notification_opened','notification_sent','notification_received') "
        f"AND timestamp >= now() - interval {hours} hour "
        f"AND properties.$app_version = '{app_version}' "
        "GROUP BY event ORDER BY event"
    )


def all_versions_query(hours: int = 24) -> str:
    return (
        "SELECT event, count() AS n, countDistinct(person_id) AS persons, "
        "min(timestamp) AS t0, max(timestamp) AS t1 "
        "FROM events "
        f"WHERE event IN ('notification_opened','notification_sent','notification_received') "
        f"AND timestamp >= now() - interval {hours} hour "
        "GROUP BY event ORDER BY event"
    )


def version_breakdown_query(hours: int = 24) -> str:
    return (
        "SELECT event, properties.$app_version AS ver, count() AS n "
        "FROM events "
        f"WHERE event IN ('notification_opened','notification_sent','notification_received') "
        f"AND timestamp >= now() - interval {hours} hour "
        "GROUP BY event, ver ORDER BY event, n DESC LIMIT 100000"
    )


# Template identifier candidates, in preference order. `template_id` is the
# canonical field (anicca-products PR #1069) but is not yet on every event; fall
# back to the older `category`, then the scheduler arm `variant`.
TEMPLATE_FIELDS = ("template_id", "category", "variant")


def template_field_query(field: str, hours: int = 24) -> str:
    return (
        "SELECT count() AS n, "
        f"countIf(properties.{field} IS NOT NULL) AS nonnull "
        "FROM events "
        "WHERE event = 'notification_opened' "
        f"AND timestamp >= now() - interval {hours} hour"
    )


def template_query(field: str, hours: int = 24) -> str:
    return (
        f"SELECT properties.{field} AS tpl, event, count() AS n, "
        "countDistinct(person_id) AS persons "
        "FROM events "
        "WHERE event IN ('notification_opened','notification_sent') "
        f"AND timestamp >= now() - interval {hours} hour "
        "GROUP BY tpl, event ORDER BY event, n DESC LIMIT 100000"
    )


def hogql(key: str, sql: str) -> list:
    req = urllib.request.Request(
        HOGQL_URL,
        data=json.dumps({"query": {"kind": "HogQLQuery", "query": sql}}).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    doc = json.load(urllib.request.urlopen(req, timeout=90))
    if doc.get("error"):
        raise RuntimeError(f"HogQL error: {doc['error']}")
    return doc.get("results") or []


def _rows_to_map(rows: list) -> dict:
    out = {}
    for row in rows:
        out[row[0]] = {"n": row[1], "persons": row[2], "t0": row[3], "t1": row[4]}
    return out


def interpret(app_version: str, hours: int, version_rows: list, all_rows: list,
              breakdown: list, template_field: str = "",
              template_rows: Optional[list] = None) -> dict:
    vmap = _rows_to_map(version_rows)
    amap = _rows_to_map(all_rows)
    sent = amap.get("notification_sent", {}).get("n", 0)
    opened = amap.get("notification_opened", {}).get("n", 0)
    open_rate = (opened / sent) if sent else None

    vers_on_notif = {r[1] for r in breakdown}
    # $app_version is unattached when the only value is None
    version_unattached = (breakdown and vers_on_notif == {None})

    per_template: dict = {}
    for row in (template_rows or []):
        tpl, ev, n, persons = row
        name = "unattached" if tpl is None else str(tpl)
        d = per_template.setdefault(name, {"opened": 0, "opened_persons": 0,
                                           "sent": 0, "sent_persons": 0})
        if ev == "notification_opened":
            d["opened"] += n
            d["opened_persons"] += persons
        elif ev == "notification_sent":
            d["sent"] += n
            d["sent_persons"] += persons

    if version_rows:
        verdict = "VERSION_FILTERED"
    elif version_unattached:
        verdict = "VERSION_UNATTACHED"
    elif not all_rows:
        verdict = "NO_EVENTS_24H"
    else:
        verdict = "NO_EVENTS_FOR_VERSION"

    if open_rate is None:
        band = "UNDEFINED"
    elif open_rate < AIRSHIP_LOW:
        band = "BELOW_AIRSHIP_BAND"
    elif open_rate > AIRSHIP_HIGH:
        band = "ABOVE_AIRSHIP_BAND"
    else:
        band = "IN_AIRSHIP_BAND"

    return {
        "app_version": app_version,
        "hours": hours,
        "project": PROJECT,
        "verdict": verdict,
        "version_rows": vmap,
        "all_rows": amap,
        "version_values_on_notification_events": sorted(str(v) for v in vers_on_notif),
        "open_rate_send_level": open_rate,
        "open_rate_band": band,
        "airship_band": [AIRSHIP_LOW, AIRSHIP_HIGH],
        "template_field": template_field,
        "per_template": per_template,
    }


def render_markdown(res: dict) -> str:
    amap = res["all_rows"]
    vmap = res["version_rows"]
    lines = []
    lines.append(f"### {res['app_version']} 直近{res['hours']}h 通知ファネル (PostHog project {res['project']})")
    lines.append("")
    lines.append(f"- 判定: **{res['verdict']}**")
    if res["verdict"] == "VERSION_UNATTACHED":
        lines.append("- 注記: 通知イベントに `$app_version` が付いていない（値は None のみ）ため、"
                     "`1.12.3` 限定のフィルタは不可能。以下は全バージョン合算の実測。")
    lines.append("")
    lines.append("| event | 24h件数 | distinct persons | 期間 |")
    lines.append("|---|---|---|---|")
    for ev in EVENTS:
        if ev in amap:
            r = amap[ev]
            lines.append(f"| {ev} | {r['n']} | {r['persons']} | {r['t0']} → {r['t1']} |")
        elif ev in vmap:
            r = vmap[ev]
            lines.append(f"| {ev} | {r['n']} | {r['persons']} | {r['t0']} → {r['t1']} |")
    lines.append("")
    rate = res["open_rate_send_level"]
    if rate is not None:
        lines.append(
            f"- send-level open rate = opened/sent = {amap.get('notification_opened', {}).get('n', 0)}"
            f"/{amap.get('notification_sent', {}).get('n', 0)} = **{rate*100:.2f}%** "
            f"({res['open_rate_band']}; Airship 2026 band 18–65%)."
        )
    else:
        lines.append("- send-level open rate: 分母 0 で定義不能。")
    tfield = res.get("template_field")
    if tfield:
        pt = res.get("per_template") or {}
        lines.append("")
        lines.append(f"### per-template {res['hours']}h opened (field = `{tfield}`)")
        lines.append("")
        lines.append("| template | opened | opened persons | sent | sent persons |")
        lines.append("|---|---|---|---|---|")
        if pt:
            for tpl in sorted(pt, key=lambda k: (-pt[k]["opened"], k)):
                d = pt[tpl]
                lines.append(
                    f"| {tpl} | {d['opened']} | {d['opened_persons']} | "
                    f"{d['sent']} | {d['sent_persons']} |"
                )
        else:
            lines.append("| (no rows) | 0 | 0 | 0 | 0 |")
    lines.append("")
    lines.append("- read: `python3 team/scripts/notif_opened_query.py --markdown` (key/値を出さない)。")
    return "\n".join(lines)


def selftest() -> int:
    # query strings carry the right events and the version filter
    q = version_query("1.12.3", 24)
    assert "notification_opened" in q and "notification_sent" in q
    assert "properties.$app_version = '1.12.3'" in q
    assert "interval 24 hour" in q
    # key regex finds a phx_ token and never a shorter prefix
    assert PHX_RE.search("x --posthogApiKey\", \"phx_ABCDEF1234567890\"").group(1).startswith("phx_")
    assert PHX_RE.search("nothing here") is None
    # interpretation: version unattached when only None
    res = interpret("1.12.3", 24, [],
                    [["notification_sent", 136, 67, "a", "b"]],
                    [["notification_sent", None, 136]])
    assert res["verdict"] == "VERSION_UNATTACHED", res["verdict"]
    assert abs(res["open_rate_send_level"] - 0.0) < 1e-9
    # version present -> filtered verdict
    res2 = interpret("1.12.3", 24,
                     [["notification_sent", 10, 5, "a", "b"]],
                     [["notification_sent", 10, 5, "a", "b"]],
                     [["notification_sent", "1.12.3", 10]])
    assert res2["verdict"] == "VERSION_FILTERED", res2["verdict"]
    # no events at all
    res3 = interpret("1.12.3", 24, [], [], [])
    assert res3["verdict"] == "NO_EVENTS_24H", res3["verdict"]
    # template breakdown: opened/sent aggregated per template, unattached kept distinct
    res4 = interpret("1.12.3", 24, [], [["notification_sent", 10, 5, "a", "b"]], [],
                     template_field="category",
                     template_rows=[["AFFIRMATION", "notification_opened", 2, 2],
                                    [None, "notification_opened", 1, 1],
                                    ["AFFIRMATION", "notification_sent", 8, 6]])
    pt = res4["per_template"]
    assert pt["AFFIRMATION"] == {"opened": 2, "opened_persons": 2, "sent": 8, "sent_persons": 6}, pt
    assert pt["unattached"]["opened"] == 1, pt
    assert template_query("category", 24).count("properties.category") == 1
    assert TEMPLATE_FIELDS[0] == "template_id"
    # markdown renders the verdict line and the per-template table
    md = render_markdown(res)
    assert "VERSION_UNATTACHED" in md and "notification_sent" in md
    md4 = render_markdown(res4)
    assert "per-template" in md4 and "AFFIRMATION" in md4, md4
    print("notif_opened_query selftest: PASS (7 checks)")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--app-version", default="1.12.3")
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--check", "--dry-run", dest="check", action="store_true",
                    help="offline: print the query plan and key presence, 0 HTTP")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    key, source = load_key()
    if args.check:
        print(json.dumps({
            "key_present": bool(key),
            "key_source": source,
            "project": PROJECT,
            "app_version": args.app_version,
            "hours": args.hours,
            "queries": {
                "version": version_query(args.app_version, args.hours),
                "all_versions": all_versions_query(args.hours),
                "breakdown": version_breakdown_query(args.hours),
                "template_fields": list(TEMPLATE_FIELDS),
                "template_breakdown": template_query("category", args.hours),
            },
        }, indent=2))
        return 0

    if not key:
        print("BLOCKED: no PostHog read key (secret.py posthog-read and both shm backups empty). "
              "Key mint is the 参謀 browser rail; BLOCKERS.md PH-KEY-MISSING.", file=sys.stderr)
        return 3

    try:
        vrows = hogql(key, version_query(args.app_version, args.hours))
        arows = hogql(key, all_versions_query(args.hours))
        brow = hogql(key, version_breakdown_query(args.hours))
    except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError) as exc:
        print(f"BLOCKED: PostHog read failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 4

    # Pick the template field that actually carries data on opened events, in
    # preference order, then read the per-template breakdown for it.
    template_field = "template_id"
    for f in TEMPLATE_FIELDS:
        try:
            r = hogql(key, template_field_query(f, args.hours))
        except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError):
            continue
        if r and r[0][1]:
            template_field = f
            break
    try:
        trows = hogql(key, template_query(template_field, args.hours))
    except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError):
        trows = []

    res = interpret(args.app_version, args.hours, vrows, arows, brow,
                    template_field=template_field, template_rows=trows)
    if args.json:
        print(json.dumps(res, indent=2))
    elif args.markdown:
        print(render_markdown(res))
    else:
        print(render_markdown(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
