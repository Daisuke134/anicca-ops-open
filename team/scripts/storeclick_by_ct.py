#!/usr/bin/env python3
"""App Store link-click split by channel (ct) and by referrer, human vs nonhuman.

The 7-day truth is ~265-310 human `app_store_click` taps, but *which channel*
produced them was unknown: the only number anyone quoted was the total. This
script asks PostHog (project 327882, the Anicca iOS app) for the same event the
`/go` redirect fires and groups it two ways:

  * by ``properties.ct``      — the per-post / per-creative attribution slug,
  * by ``properties.referrer`` — the real traffic channel (X via t.co, Google
    organic, direct/none, mirrors, internal, ...),

always separating ``app_store_click`` (human) from ``app_store_click_nonhuman``
(bot/prefetch) so a channel is judged on humans, not on inflated raw totals.

Outputs, every run:
  * prints a per-ct table to stdout (the acceptance check),
  * writes ``team/metrics/STORECLICK-BY-CT.md`` (full report),
  * rewrites only the marker block inside ``team/funnel/FUNNEL.md`` (one row per
    ct) so hand-edits elsewhere in that file are preserved.

Per Superwall / Copia the operating rule is: measure per channel, then DOUBLE
the winner — so the report marks the top human channel/ct as the one to double.

Usage:
  python3 team/scripts/storeclick_by_ct.py                 # rolling 7d, write files
  python3 team/scripts/storeclick_by_ct.py --days 14
  python3 team/scripts/storeclick_by_ct.py --start 2026-11-29 --end 2026-12-05
  python3 team/scripts/storeclick_by_ct.py --json          # also dump machine JSON
  python3 team/scripts/storeclick_by_ct.py --no-write      # print table only

Never prints secrets: the phx_ read key is read from the decrypted secret store
at /dev/shm/anicca-secrets/ (same key file `ct_taps_per_post.py` uses).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_OUT = os.path.join(REPO, "team", "metrics", "STORECLICK-BY-CT.md")
DEFAULT_FUNNEL = os.path.join(REPO, "team", "funnel", "FUNNEL.md")
POSTHOG_KEY_FILES = (
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t4-backup",
    "/dev/shm/anicca-secrets/macmini-home-.claude.json.t6-backup",
)
PROJECT = "327882"
HOGQL_URL = f"https://us.posthog.com/api/projects/{PROJECT}/query/"

BEGIN = "<!-- STORECLICK-BY-CT:BEGIN (auto; python3 team/scripts/storeclick_by_ct.py) -->"
END = "<!-- STORECLICK-BY-CT:END -->"


def load_posthog_key() -> str:
    for path in POSTHOG_KEY_FILES:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        m = re.search(r'--posthogApiKey"\s*,\s*"(phx_[A-Za-z0-9]+)"', text)
        if m:
            return m.group(1)
    raise SystemExit("BLOCKED: no PostHog read key (phx_) on this box")


def hogql(key: str, sql: str):
    req = urllib.request.Request(
        HOGQL_URL,
        data=json.dumps({"query": {"kind": "HogQLQuery", "query": sql}}).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    d = json.load(urllib.request.urlopen(req, timeout=90))
    if d.get("error"):
        raise SystemExit(f"HogQL error: {d['error']}")
    return d.get("results") or []


# HogQL caps an unqualified GROUP BY at 100 rows by default. app_store_click_nonhuman
# has >100 distinct ct values, so a bare GROUP BY silently drops the tail and the
# per-ct sum (604) disagreed with the per-referrer sum (698) — the 2026-12-05 Q
# audit. Every aggregate must state a LIMIT high enough to return all groups.
GROUP_LIMIT = 100000


def window_clause(start_utc: str, end_utc: str) -> str:
    return (
        f"timestamp >= toDateTime('{start_utc}') "
        f"AND timestamp <= toDateTime('{end_utc}')"
    )


def total_count(key: str, event: str, where: str) -> int:
    """Authoritative, ungrouped event count for the window (no GROUP BY limit)."""
    sql = f"SELECT count() FROM events WHERE event = '{event}' AND {where}"
    rows = hogql(key, sql)
    return int(rows[0][0]) if rows else 0


def fetch_counts(key: str, prop: str, where: str):
    """Return {group_value: human, group_value: nonhuman} for one property."""
    human: dict = defaultdict(int)
    nonhuman: dict = defaultdict(int)
    sql_h = (
        f"SELECT properties.{prop} AS g, count() AS c FROM events "
        f"WHERE event = 'app_store_click' AND {where} "
        f"GROUP BY g ORDER BY c DESC LIMIT {GROUP_LIMIT}"
    )
    sql_n = (
        f"SELECT properties.{prop} AS g, count() AS c FROM events "
        f"WHERE event = 'app_store_click_nonhuman' AND {where} "
        f"GROUP BY g ORDER BY c DESC LIMIT {GROUP_LIMIT}"
    )
    for g, c in hogql(key, sql_h):
        human[g] += int(c)
    for g, c in hogql(key, sql_n):
        nonhuman[g] += int(c)
    return human, nonhuman


def channel_of_referrer(ref) -> str:
    """Map a referrer URL to a human-readable traffic channel (no invention:
    only the patterns we have actually seen are named; the rest fall through)."""
    if ref in (None, "", "null"):
        return "direct (no referrer)"
    r = str(ref).lower()
    if "t.co" in r:
        return "X (t.co)"
    if "google." in r:
        return "Google organic"
    if "aniccaai.com" in r:
        return "internal (aniccaai.com)"
    if "nitter" in r or "teapaw" in r:
        return "mirror / bot-thin"
    if "facebook" in r:
        return "Facebook"
    m = re.match(r"https?://([^/]+)/?", str(ref))
    return f"other ({m.group(1)})" if m else f"other ({ref})"


def creative_group(ct) -> str:
    """Light, explicitly-heuristic grouping of a ct slug by prefix. The
    authoritative split is the per-ct and per-referrer tables; this only helps
    a human scan. Unknown slugs return 'other'."""
    if ct in (None, "", "null"):
        return "(none)"
    c = str(ct)
    if c.startswith("x-diceai0-useful"):
        return "@diceai0 useful"
    if c.startswith("x-diceai0-connect") or c.startswith("connect-"):
        return "@diceai0 connect"
    if c.startswith("x-diceai0-reply"):
        return "@diceai0 reply-back"
    if c.startswith("x-diceai0-"):
        return "@diceai0 other"
    if c.startswith("seo-"):
        return "SEO"
    if c.startswith("art-"):
        return "art"
    if c.startswith("demo-"):
        return "demo"
    if c.startswith("ugc_"):
        return "UGC"
    if c.startswith("progress-"):
        return "progress"
    if c.startswith("useful-"):
        return "useful"
    if re.match(r"^day\d", c):
        return "day-N series"
    if c.startswith("mp-"):
        return "mp- series"
    return "other"


def build(key: str, start_utc: str, end_utc: str):
    where = window_clause(start_utc, end_utc)
    h_ct, n_ct = fetch_counts(key, "ct", where)
    h_ref, n_ref = fetch_counts(key, "referrer", where)
    ct_keys = sorted(
        set(h_ct) | set(n_ct), key=lambda k: (-h_ct.get(k, 0), str(k))
    )
    ref_keys = sorted(
        set(h_ref) | set(n_ref), key=lambda k: (-h_ref.get(k, 0), str(k))
    )
    # Authoritative totals come from ungrouped count() so a truncated GROUP BY can
    # never define the headline number.
    total_h = total_count(key, "app_store_click", where)
    total_n = total_count(key, "app_store_click_nonhuman", where)
    # Reconciliation: every grouped view must sum to the authoritative total. If a
    # group is still dropped (a future HogQL cap, a new property shape) this raises
    # instead of shipping an internally inconsistent report.
    recon = {
        "ct_human": sum(h_ct.values()),
        "ct_nonhuman": sum(n_ct.values()),
        "ref_human": sum(h_ref.values()),
        "ref_nonhuman": sum(n_ref.values()),
    }
    for label, got, want in (
        ("ct human", recon["ct_human"], total_h),
        ("ct nonhuman", recon["ct_nonhuman"], total_n),
        ("referrer human", recon["ref_human"], total_h),
        ("referrer nonhuman", recon["ref_nonhuman"], total_n),
    ):
        if got != want:
            raise SystemExit(
                f"HogQL reconciliation FAILED: {label} groups sum to {got} but the "
                f"ungrouped count is {want}. A GROUP BY row limit is dropping groups; "
                f"raise GROUP_LIMIT (currently {GROUP_LIMIT})."
            )
    return {
        "total_human": total_h,
        "total_nonhuman": total_n,
        "reconciles": True,
        "by_ct": [
            {
                "ct": k if k not in (None, "null") else "(none)",
                "human": h_ct.get(k, 0),
                "nonhuman": n_ct.get(k, 0),
                "group": creative_group(k),
            }
            for k in ct_keys
        ],
        "by_referrer": [
            {
                "referrer": k if k not in (None, "null") else "(none)",
                "channel": channel_of_referrer(k),
                "human": h_ref.get(k, 0),
                "nonhuman": n_ref.get(k, 0),
            }
            for k in ref_keys
        ],
    }


def channel_totals(by_referrer):
    agg: dict = defaultdict(lambda: {"human": 0, "nonhuman": 0})
    for r in by_referrer:
        agg[r["channel"]]["human"] += r["human"]
        agg[r["channel"]]["nonhuman"] += r["nonhuman"]
    return sorted(agg.items(), key=lambda kv: -kv[1]["human"])


def pct(x: int, total: int) -> str:
    return f"{100.0 * x / total:.1f}%" if total else "0.0%"


def render_stdout(data, start_jst, end_jst):
    lines = []
    lines.append(f"window {start_jst} .. {end_jst} JST")
    lines.append(
        f"human app_store_click={data['total_human']}  "
        f"nonhuman={data['total_nonhuman']}"
    )
    lines.append("")
    header = f"{'ct':44s} {'group':20s} {'human':>6s} {'nonhuman':>8s} {'%ofhum':>7s}"
    lines.append(header)
    lines.append("-" * len(header))
    th = data["total_human"]
    for r in data["by_ct"]:
        lines.append(
            f"{r['ct'][:44]:44s} {r['group'][:20]:20s} "
            f"{r['human']:>6d} {r['nonhuman']:>8d} {pct(r['human'], th):>7s}"
        )
    lines.append("")
    lines.append("channel (from referrer):")
    for ch, v in channel_totals(data["by_referrer"]):
        lines.append(
            f"  {ch:24s} human={v['human']:>5d}  nonhuman={v['nonhuman']:>5d}  "
            f"{pct(v['human'], data['total_human'])} of humans"
        )
    return "\n".join(lines)


def top_ct(data):
    return data["by_ct"][0] if data["by_ct"] else None


def top_channel(data):
    chs = channel_totals(data["by_referrer"])
    return chs[0] if chs else ("(none)", {"human": 0, "nonhuman": 0})


UNATTRIBUTED = "direct (no referrer)"


def top_attributable_channel(data):
    """Top channel that is actually attributable to a traffic source. 'direct (no
    referrer)' is real but cannot be doubled on purpose (no channel to buy/repeat),
    so it is never the doubling recommendation — Q audit 2026-12-05."""
    for ch, v in channel_totals(data["by_referrer"]):
        if ch != UNATTRIBUTED:
            return ch, v
    return "(none attributable)", {"human": 0, "nonhuman": 0}


def render_report_md(data, start_jst, end_jst, days_label):
    tc = top_ct(data)
    tch, tcv = top_channel(data)
    tach, tacv = top_attributable_channel(data)
    out = []
    out.append("# App Store clicks by channel (ct / referrer) — human vs nonhuman")
    out.append("")
    out.append(
        "Generated by `python3 team/scripts/storeclick_by_ct.py` "
        "(PostHog project 327882, events `app_store_click%`, `source='web_redirect'`)."
    )
    out.append("")
    out.append(f"- Window: **{start_jst} .. {end_jst} JST** ({days_label})")
    out.append(f"- **Human taps: {data['total_human']}** · nonhuman/bot: {data['total_nonhuman']}")
    out.append(
        f"- Reconciliation: ✅ every grouped view sums to the ungrouped count "
        f"(ct human/nonhuman = {sum(r['human'] for r in data['by_ct'])}/"
        f"{sum(r['nonhuman'] for r in data['by_ct'])}, "
        f"referrer human/nonhuman = {sum(r['human'] for r in data['by_referrer'])}/"
        f"{sum(r['nonhuman'] for r in data['by_referrer'])}; GROUP_LIMIT={GROUP_LIMIT})."
    )
    out.append(
        f"- Winner to DOUBLE (Superwall/Copia: measure per channel, then double the winner): "
        f"ct **`{tc['ct']}`** ({tc['human']} human) · attributable channel "
        f"**{tach}** ({tacv['human']} human)."
        if tc
        else "- Winner to DOUBLE: no human clicks in window."
    )
    out.append(
        f"- Top channel overall is **{tch}** ({tcv['human']} human), but 'direct (no "
        f"referrer)' has no source to repeat, so the doubling target is the top "
        f"*attributable* channel above."
        if tch == UNATTRIBUTED and tc
        else ""
    )
    out.append("")
    out.append("## Per-channel (from referrer)")
    out.append("")
    out.append("| channel | human | nonhuman | % of humans |")
    out.append("|---|---:|---:|---:|")
    for ch, v in channel_totals(data["by_referrer"]):
        out.append(f"| {ch} | {v['human']} | {v['nonhuman']} | {pct(v['human'], data['total_human'])} |")
    out.append("")
    out.append("## Per-ct (creative slug)")
    out.append("")
    out.append("| ct | group (heuristic) | human | nonhuman | % of humans |")
    out.append("|---|---|---:|---:|---:|")
    for r in data["by_ct"]:
        mark = " ⬅ DOUBLE" if tc and r["ct"] == tc["ct"] else ""
        out.append(
            f"| `{r['ct']}`{mark} | {r['group']} | {r['human']} | {r['nonhuman']} | {pct(r['human'], data['total_human'])} |"
        )
    out.append("")
    out.append("## Raw referrers")
    out.append("")
    out.append("| referrer | channel | human | nonhuman |")
    out.append("|---|---|---:|---:|")
    for r in data["by_referrer"]:
        out.append(f"| `{r['referrer']}` | {r['channel']} | {r['human']} | {r['nonhuman']} |")
    out.append("")
    out.append("## Read")
    out.append("")
    out.append(
        "- `nonhuman` (`app_store_click_nonhuman`) is bot/prefetch; never fold it into "
        "a channel's human count — it overstates reach ~2-3x here "
        f"({data['total_nonhuman']} vs {data['total_human']} human in this window)."
    )
    out.append(
        "- 'direct (no referrer)' can hide in-app / pasted links; treat it as a "
        "real-but-unattributed bucket, not organic by default."
    )
    out.append(
        "- Creative group is a prefix heuristic only; the per-ct and per-referrer "
        "tables are the measured truth."
    )
    out.append("")
    out.append(f"```\n{render_stdout(data, start_jst, end_jst)}\n```")
    out.append("")
    return "\n".join(out)


def render_funnel_block(data, start_jst, end_jst):
    tc = top_ct(data)
    lines = [BEGIN]
    lines.append("")
    lines.append(f"### App Store click funnel by ct — {start_jst} .. {end_jst} JST (auto)")
    lines.append("")
    lines.append(
        "Rule (Superwall/Copia): **measure per channel, then double the winner.** "
        "Human = `app_store_click`; `nonhuman` = bot/prefetch, shown but never counted as a tap."
    )
    lines.append("")
    lines.append("| ct | group | human | nonhuman | % of humans | next action |")
    lines.append("|---|---|---:|---:|---:|---|")
    for r in data["by_ct"]:
        if tc and r["ct"] == tc["ct"]:
            action = "**DOUBLE** (top human)"
        elif r["human"] == 0:
            action = "stop / 0 human"
        else:
            action = "keep"
        lines.append(
            f"| `{r['ct']}` | {r['group']} | {r['human']} | {r['nonhuman']} | "
            f"{pct(r['human'], data['total_human'])} | {action} |"
        )
    tch, tcv = top_channel(data)
    tach, tacv = top_attributable_channel(data)
    lines.append("")
    lines.append(
        f"Human total **{data['total_human']}** · nonhuman {data['total_nonhuman']} · "
        f"top channel **{tch}** ({tcv['human']} human) · double the top *attributable* "
        f"channel **{tach}** ({tacv['human']} human)."
    )
    lines.append("")
    lines.append(END)
    return "\n".join(lines)


def write_funnel(path: str, block: str):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if BEGIN in text and END in text:
            pre = text.split(BEGIN)[0]
            post = text.split(END, 1)[1]
            new = pre + block + post
        else:
            new = text.rstrip() + "\n\n" + block + "\n"
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        new = (
            "# FUNNEL — app-store click funnel (per channel / per ct)\n\n"
            "Owner: 参謀. Auto-maintained block below is rewritten by "
            "`python3 team/scripts/storeclick_by_ct.py`; text outside the markers is safe to edit.\n\n"
            + block
            + "\n"
        )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7, help="rolling window in days (default 7)")
    ap.add_argument("--start", default="", help="YYYY-MM-DD JST (overrides --days)")
    ap.add_argument("--end", default="", help="YYYY-MM-DD JST (overrides --days)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--funnel", default=DEFAULT_FUNNEL)
    ap.add_argument("--json", action="store_true", help="also print machine JSON")
    ap.add_argument("--no-write", action="store_true", help="print table only, write nothing")
    a = ap.parse_args(argv[1:])

    now = datetime.now(timezone.utc)
    if a.start and a.end:
        start = datetime.fromisoformat(a.start + "T00:00:00+09:00").astimezone(timezone.utc)
        end = datetime.fromisoformat(a.end + "T23:59:59+09:00").astimezone(timezone.utc)
        days_label = f"explicit {a.start}..{a.end}"
    else:
        start = now - timedelta(days=a.days)
        end = now
        days_label = f"rolling {a.days}d"
    start_utc = start.strftime("%Y-%m-%d %H:%M:%S")
    end_utc = end.strftime("%Y-%m-%d %H:%M:%S")
    start_jst = start.astimezone(JST).strftime("%Y-%m-%d %H:%M")
    end_jst = end.astimezone(JST).strftime("%Y-%m-%d %H:%M")

    key = load_posthog_key()
    data = build(key, start_utc, end_utc)
    data["window"] = {"start_jst": start_jst, "end_jst": end_jst, "label": days_label}

    print(render_stdout(data, start_jst, end_jst))

    if a.json:
        print("\n--- JSON ---")
        print(json.dumps(data, indent=1))

    if not a.no_write:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(render_report_md(data, start_jst, end_jst, days_label))
        write_funnel(a.funnel, render_funnel_block(data, start_jst, end_jst))
        print(f"\nWROTE {os.path.relpath(a.out, REPO)}")
        print(f"UPDATED {os.path.relpath(a.funnel, REPO)} (marker block)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
