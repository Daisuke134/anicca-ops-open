#!/usr/bin/env python3
"""stimulus_response_log.py - one shared Stimulus -> Response log for every outward stimulus.

T1212-1415-MMI-WIRE (成田さん t5086u/t5084u; vision doc team/state/MULTIMODAL-INTERVENTION-VISION.md
§2.1-2.4). Every outward stimulus writes one row to one shared JSONL, and the real response
opens / views / replies / wins is joined back like team/scripts/client_dialog_to_manager_data.py.

Real rows only. Zero-LLM, stdlib only, no network. Keys align with the ontology Stimulus and
Response object types (team/ontology/schema.json) so the same rows can become graph nodes:
  Stimulus: kind, lang, split, delivered, source, sent_at, being, channel
  Response: outcome, status, restraint_label, predicted_outcome, source, observed_at, blocker
Plus the WIRE fields this task names: id, modality, channel, being, text_or_asset, predicted,
sent_at, resolved_at, real_response.

Sources ingested (each real record cites its file/row):
  a) app push / in-app nudge
     team/metrics/NOTIF-OPENED.md  (PostHog readback: notification_sent vs notification_opened)
     Per-variant 7d send counts + 7d/24h opened counts. Granularity = aggregate (per-variant,
     because per-notification rows are not persisted in the repo; the open instrumentation only
     landed 2026-12-10, team/metrics/NOTIF-OPENED.md).
  b) comedy YouTube clips and live bits
     team/comedy/transcripts/*.md        -> kind=comedy_performance (delivered)
     team/comedy/L-LEAGUE-1218-RANKING.json -> kind=comedy_script_candidate (predicted heuristic panel)
  c) SNS posts (X / LinkedIn / IG / TikTok / Bluesky / Mastodon / others)
     team/marketing/X-METRICS.csv  -> one row per X post (canonical per-post X readback)
     marketing/POST-LOG.csv        -> one row per non-X platform post (X excluded to avoid a dup)

Outputs:
  team/data/stimulus-response-log.jsonl   one row per stimulus (schema below)
  team/data/STIMULUS-RESPONSE-LOG.md      counts per modality/channel/outcome, computed not typed

Commands:
  python3 team/scripts/stimulus_response_log.py build [--check]
  python3 team/scripts/stimulus_response_log.py --selftest
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "team/data"
OUT_JSONL = OUT_DIR / "stimulus-response-log.jsonl"
OUT_MD = OUT_DIR / "STIMULUS-RESPONSE-LOG.md"

X_METRICS = ROOT / "team/marketing/X-METRICS.csv"
POST_LOG = ROOT / "marketing/POST-LOG.csv"
NOTIF_MD = ROOT / "team/metrics/NOTIF-OPENED.md"
L_LEAGUE = ROOT / "team/comedy/L-LEAGUE-1218-RANKING.json"
TRANSCRIPTS = ROOT / "team/comedy/transcripts"

# a public, already-published post URL/asset is the stimulus ref; nothing personal is copied.
RE_YOUTUBE = re.compile(r"https?://(?:www\.)?(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{6,})")
RE_READ_AT = re.compile(r"read\s+(20\d{2}-\d{2}-\d{2})\s+(\d{1,2}:\d{2})?")
# rows that are test / e2e harness noise, never a real stimulus.
RE_TEST_TOPIC = re.compile(r"(?i)\b(api test|e2e live x\b|e2e check|ignore this|^test$|test post|\.test\b)")
# mask third-party handles and emails that can appear inside our own post copy (public policy, no PII).
RE_AT_HANDLE = re.compile(r"(?<![\w@])@[A-Za-z][A-Za-z0-9_]{1,}")
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def mask(text: str) -> str:
    t = RE_EMAIL.sub("<EMAIL>", text or "")
    return RE_AT_HANDLE.sub("<USER>", t)
NON_X_PLATFORMS = {"bluesky", "mastodon", "tiktok", "tiktok+ig", "instagram", "linkedin",
                   "tumblr", "nostr", "telegraph", "devto", "dev.to", "note", "directory"}
VIDEO_PLATFORMS = {"tiktok", "tiktok+ig", "youtube"}


def rid(channel: str, sent_at: str, ref: str, idx: int) -> str:
    h = hashlib.sha1(f"{channel}|{sent_at}|{ref}|{idx}".encode()).hexdigest()[:12]
    return "srl-" + h


def row(*, kind, modality, channel, being, text_or_asset, predicted, sent_at,
        resolved_at, real_response, outcome, status, granularity, source, blocker=None,
        lang=None, idx=0) -> dict:
    sid = rid(channel, str(sent_at), str(text_or_asset), idx)
    return {
        "id": sid,
        "stimulus_id": "stim:" + sid[4:],
        "kind": kind,
        "modality": modality,
        "channel": channel,
        "being": being,
        "lang": lang,
        "text_or_asset": text_or_asset,
        "predicted": predicted,
        "sent_at_jst": sent_at,
        "resolved_at_jst": resolved_at,
        "real_response": real_response,
        "outcome": outcome,
        "status": status,
        "granularity": granularity,
        "source": source,
        "blocker": blocker,
        # ontology Stimulus/Response crosswalk (team/ontology/schema.json) so a row is graph-ready:
        "delivered": status == "resolved",
        "observed_at": resolved_at,
        "predicted_outcome": (predicted or {}).get("predictor") if isinstance(predicted, dict) else None,
        "restraint_label": None,
    }


def _num(v):
    v = (v or "").strip()
    if v == "":
        return None
    try:
        return int(float(v))
    except ValueError:
        return None


def _add_hours(posted_at: str, age_h) -> str | None:
    if not posted_at or age_h is None:
        return None
    try:
        base = dt.datetime.strptime(posted_at, "%Y-%m-%d %H:%M")
        return (base + dt.timedelta(hours=float(age_h))).strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------- (c) SNS: X per-post
def ingest_x(rows: list, stats: dict) -> None:
    if not X_METRICS.exists():
        stats["blockers"].append("x-metrics-missing")
        return
    for i, r in enumerate(csv.DictReader(X_METRICS.open(encoding="utf-8"))):
        if not (r.get("post_id") or "").strip():
            continue  # profile snapshot, not a post
        account = (r.get("account") or "").strip()
        post_id = r["post_id"].strip()
        url = (r.get("url") or "").strip()
        posted = (r.get("posted_at_jst") or "").strip()
        age_h = _num(r.get("age_h"))
        resp = {k: _num(r.get(k)) for k in ("impressions", "likes", "replies", "reposts", "quotes", "bookmarks")}
        measured = resp["impressions"] is not None or any(
            resp[k] is not None for k in ("likes", "replies", "reposts"))
        rows.append(row(
            kind="sns_post", modality="text", channel=f"x:{account}",
            being=f"audience:x:{account}", lang=(r.get("lang") or None),
            text_or_asset=f"{url} | format={r.get('format','')} pillar={r.get('pillar','')}",
            predicted=None, sent_at=posted or (r.get("date_jst") or ""),
            resolved_at=_add_hours(posted, age_h), real_response=resp,
            outcome="measured" if measured else "not_measured",
            status="resolved" if measured else "disconnected",
            granularity="per_stimulus", source=f"team/marketing/X-METRICS.csv#{post_id}", idx=i,
        ))


# ---------------------------------------------------------------- (c) SNS: other platforms
def ingest_post_log(rows: list, stats: dict) -> None:
    if not POST_LOG.exists():
        stats["blockers"].append("post-log-missing")
        return
    with POST_LOG.open(encoding="utf-8") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        for i, raw in enumerate(rd):
            if len(raw) != len(header):
                stats["post_log_malformed"] += 1
                continue
            r = dict(zip(header, raw))
            plat = (r.get("platform") or "").strip()
            if plat not in NON_X_PLATFORMS and plat != "x":
                # x is ingested from X-METRICS (canonical per-post readback) to avoid a duplicate
                if plat not in VIDEO_PLATFORMS:
                    continue
            if plat == "x":
                continue
            topic = (r.get("topic") or "").strip()
            if RE_TEST_TOPIC.search(topic):
                stats["post_log_test_skipped"] += 1
                continue
            post_url = (r.get("post_url") or "").strip()
            if not post_url or post_url.upper() == "PENDING":
                stats["post_log_pending_skipped"] += 1
                continue
            resp = {k: _num(r.get(k)) for k in
                    ("impr_24h", "impr_72h", "likes", "reposts", "replies", "follows")}
            measured = any(v is not None for v in resp.values())
            verdict = (r.get("verdict") or "")
            resolved = None
            m = RE_READ_AT.search(verdict)
            if m:
                resolved = m.group(1) + (" " + m.group(2) if m.group(2) else "")
            rows.append(row(
                kind="sns_post",
                modality="video" if plat in VIDEO_PLATFORMS else "text",
                channel=f"{plat}:{(r.get('account') or '').strip()}",
                being=f"audience:{plat}", lang=None,
                text_or_asset=f"{post_url} | {mask(topic)}",
                predicted=None, sent_at=(r.get("date_jst") or "").strip(),
                resolved_at=resolved, real_response=resp if measured else None,
                outcome="measured" if measured else "not_measured",
                status="resolved" if measured else "disconnected",
                granularity="per_stimulus",
                source=f"marketing/POST-LOG.csv#{plat}#{post_url}", idx=i,
                blocker=None if measured else "sns-response-not-logged",
            ))


# ---------------------------------------------------------------- (b) comedy
def ingest_comedy(rows: list, stats: dict) -> None:
    if TRANSCRIPTS.exists():
        for i, p in enumerate(sorted(TRANSCRIPTS.glob("*.md"))):
            txt = p.read_text(encoding="utf-8", errors="replace")
            m = RE_YOUTUBE.search(txt)
            asset = f"youtube:{m.group(1)}" if m else str(p.relative_to(ROOT))
            rows.append(row(
                kind="comedy_performance", modality="stage", channel="youtube:comedy-live",
                being="audience:live-comedy", lang="ja",
                text_or_asset=asset + f" | transcript={p.name}",
                predicted=None, sent_at=None, resolved_at=None, real_response=None,
                outcome="not_measured", status="disconnected",
                granularity="per_stimulus", source=str(p.relative_to(ROOT)),
                blocker="comedy-response-unlogged",
            ))
    if L_LEAGUE.exists():
        doc = json.loads(L_LEAGUE.read_text(encoding="utf-8"))
        for i, c in enumerate(doc.get("ranking") or []):
            dims = c.get("dims") or {}
            rows.append(row(
                kind="comedy_script_candidate", modality="text", channel="comedy:script",
                being="audience:live-comedy", lang="ja",
                text_or_asset=f"{c.get('file','')} | {c.get('title','')}",
                predicted={
                    "audience_mean": c.get("audience_mean"),
                    "audience_std": c.get("audience_std"),
                    "overall": c.get("overall"),
                    "weak_beats": c.get("weak_beats"),
                    "dims": dims,
                    "predictor": "heuristic-persona-panel-v1",
                },
                sent_at=doc.get("generated_jst"), resolved_at=None, real_response=None,
                outcome="not_measured", status="disconnected",
                granularity="per_stimulus",
                source=f"team/comedy/L-LEAGUE-1218-RANKING.json#{c.get('file','')}", idx=i,
                blocker="comedy-response-unlogged",
            ))


# ---------------------------------------------------------------- (a) app push / nudge
def ingest_push(rows: list, stats: dict) -> None:
    if not NOTIF_MD.exists():
        stats["blockers"].append("notif-opened-missing")
        return
    txt = NOTIF_MD.read_text(encoding="utf-8", errors="replace")

    # 7d: "直近7日 notification_sent 813件・70人" and per-variant arm counts.
    m_sent = re.search(r"直近7日 notification_sent\s*(\d+)\s*件[・/]\s*(\d+)\s*人", txt)
    m_variant = re.search(r"variant`?\s*は\s*(\d+)種（([^）]+)）", txt)
    m_open7 = re.search(r"notification_opened`?\s*(\d+)\s*件/(\d+)\s*人", txt)
    if m_sent and m_variant:
        sent_7d, persons_7d = int(m_sent.group(1)), int(m_sent.group(2))
        opened_7d, opened_persons_7d = (int(m_open7.group(1)), int(m_open7.group(2))) if m_open7 else (None, None)
        for j, pair in enumerate(m_variant.group(2).split("/")):
            pm = re.match(r"\s*([a-z0-9_]+)\s+(\d+)", pair)
            if not pm:
                continue
            arm, n = pm.group(1), int(pm.group(2))
            rows.append(row(
                kind="app_push_variant", modality="push",
                channel="app-store:ios:push", being="app-users", lang=None,
                text_or_asset=f"notification arm={arm}",
                predicted=None, sent_at=None, resolved_at=None,
                real_response={"sent": n},
                outcome="partial", status="resolved", granularity="aggregate",
                source=f"team/metrics/NOTIF-OPENED.md#variant:{arm}",
                blocker="opened-not-attributed-per-variant", idx=j,
            ))
        rows.append(row(
            kind="app_push_summary", modality="push", channel="app-store:ios:push",
            being="app-users", lang=None, text_or_asset="notification_sent vs opened, 7d",
            predicted=None, sent_at=None, resolved_at=None,
            real_response={"sent": sent_7d, "sent_persons": persons_7d,
                           "opened": opened_7d, "opened_persons": opened_persons_7d,
                           "open_rate": (opened_7d / sent_7d) if opened_7d is not None and sent_7d else None},
            outcome="measured" if opened_7d is not None else "partial",
            status="resolved", granularity="aggregate",
            source="team/metrics/NOTIF-OPENED.md#7d-summary",
        ))

    # 24h table in the last measured section: "| notification_opened | 3 | 2 | ..."
    mo = re.findall(r"\|\s*notification_opened\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", txt)
    ms = re.findall(r"\|\s*notification_sent\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", txt)
    if mo and ms:
        o, op = int(mo[-1][0]), int(mo[-1][1])
        s, sp = int(ms[-1][0]), int(ms[-1][1])
        rows.append(row(
            kind="app_push_summary", modality="push", channel="app-store:ios:push",
            being="app-users", lang=None, text_or_asset="notification_sent vs opened, 24h",
            predicted=None, sent_at=None, resolved_at=None,
            real_response={"sent": s, "sent_persons": sp, "opened": o, "opened_persons": op,
                           "open_rate": (o / s) if s else None},
            outcome="measured", status="resolved", granularity="aggregate",
            source="team/metrics/NOTIF-OPENED.md#24h-summary",
        ))
    if not rows:
        stats["blockers"].append("notif-opened-unparsed")


# ---------------------------------------------------------------- build + write
def build() -> tuple[list, dict]:
    rows: list = []
    stats = collections.Counter()
    stats["blockers"] = []
    ingest_push(rows, stats)
    ingest_comedy(rows, stats)
    ingest_x(rows, stats)
    ingest_post_log(rows, stats)
    # dedupe by id in case two sources collide (should not)
    seen, uniq = set(), []
    for r in rows:
        if r["id"] in seen:
            stats["dup_ids"] += 1
            continue
        seen.add(r["id"])
        uniq.append(r)
    return uniq, stats


def write(rows: list, stats: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_JSONL.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    by_mod = collections.Counter(r["modality"] for r in rows)
    by_chan = collections.Counter(r["channel"] for r in rows)
    by_out = collections.Counter(r["outcome"] for r in rows)
    by_kind = collections.Counter(r["kind"] for r in rows)
    real = sum(1 for r in rows if r["real_response"] is not None)
    per_stim = sum(1 for r in rows if r["granularity"] == "per_stimulus")
    agg = len(rows) - per_stim
    blockers = sorted(set(stats["blockers"]))
    row_blockers = collections.Counter(r["blocker"] for r in rows if r.get("blocker"))
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    def tbl(c):
        return "\n".join(f"| {k} | {v} |" for k, v in c.most_common())
    md = f"""# STIMULUS-RESPONSE-LOG — one shared Stimulus -> Response log

Generated {now} JST by `python3 team/scripts/stimulus_response_log.py build` (zero-LLM, stdlib, no network).
Canonical data: `team/data/stimulus-response-log.jsonl` ({len(rows)} rows). Real rows only; counts are computed, never typed.

Task T1212-1415-MMI-WIRE (成田さん t5086u/t5084u; `team/state/MULTIMODAL-INTERVENTION-VISION.md` §2.1-2.4):
every outward stimulus writes one row, and the real response (opens, views, replies, wins) is joined back
after 48h / 14d like `team/scripts/client_dialog_to_manager_data.py`. Keys align with the ontology
Stimulus and Response object types so a row can become a graph node.

## Counts (all computed)

- rows: **{len(rows)}** — per_stimulus {per_stim} / aggregate {agg}
- rows with a joined real_response: **{real}**
- skipped: POST-LOG malformed {stats.get('post_log_malformed',0)}, test {stats.get('post_log_test_skipped',0)}, pending {stats.get('post_log_pending_skipped',0)}, dup ids {stats.get('dup_ids',0)}

### by modality
| modality | rows |
|---|---|
{tbl(by_mod)}

### by channel
| channel | rows |
|---|---|
{tbl(by_chan)}

### by outcome
| outcome | rows |
|---|---|
{tbl(by_out)}

### by kind
| kind | rows |
|---|---|
{tbl(by_kind)}

## Schema (one row = one stimulus, or one measured aggregate where per-item rows are not persisted)

```json
{{"id","stimulus_id","kind","modality","channel","being","lang","text_or_asset",
 "predicted":{{...}}|null,"sent_at_jst","resolved_at_jst",
 "real_response":{{...}}|null,"outcome","status","granularity","source","blocker":null|str,
 "delivered","observed_at","predicted_outcome","restraint_label"}}
```

The last four keys are the crosswalk to the ontology Stimulus/Response object types
(`delivered`, `observed_at`, `predicted_outcome`, `restraint_label`), so `build_ontology.py` can
turn a row into `Stimulus`/`Response` nodes without re-reading the source files.

- modality: text | video | stage | push (matches ontology Modality)
- channel: x:<account>, <platform>:<account>, app-store:ios:push, youtube:<videoId>, comedy:script
- being: audience cohort (privacy-safe), e.g. audience:x:diceai0, app-users, audience:live-comedy
- outcome: measured | partial | not_measured | pending
- status: resolved | pending | disconnected (enum:observation_status)
- granularity: per_stimulus (SNS posts, comedy bits) | aggregate (push, because per-notification rows are not persisted)
- blocker: names why a response is unmeasured, e.g. comedy-response-unlogged, opened-not-attributed-per-variant

## Open gaps (row-level blockers: why a response is unmeasured)
{tbl(row_blockers) if row_blockers else '- none'}
{'' if not blockers else chr(10) + 'Source parse blockers: ' + ', '.join(blockers)}

## Daily-loop hook (only after one end-to-end success, per acceptance)
NEXT-TASK: after one SNS post -> real response row is observed end-to-end (send, wait 48h, join back),
wire `stimulus_response_log.py build` into the daily loop. Do not run it on a cron before that first success.
"""
    OUT_MD.write_text(md, encoding="utf-8")
    print(json.dumps({
        "rows": len(rows), "per_stimulus": per_stim, "aggregate": agg,
        "real_response": real, "by_modality": dict(by_mod), "by_channel": dict(by_chan),
        "by_outcome": dict(by_out), "blockers": blockers,
    }, ensure_ascii=False))


def selftest() -> int:
    # posture filter accepts a real topic and rejects test/e2e noise, never a false positive on 'contest'.
    assert RE_TEST_TOPIC.search("test") and RE_TEST_TOPIC.search("API test")
    assert not RE_TEST_TOPIC.search("contest results")
    # youtube id extraction
    assert RE_YOUTUBE.search("https://youtu.be/I6N8FEWIlUc").group(1) == "I6N8FEWIlUc"
    assert RE_YOUTUBE.search("https://www.youtube.com/watch?v=5p3S97XmHY8").group(1) == "5p3S97XmHY8"
    # resolved_at arithmetic
    assert _add_hours("2026-12-11 13:16", 7.5) == "2026-12-11 20:46"
    assert _add_hours("", 1) is None
    # row shape carries the wire fields and a stable stimulus_id
    r = row(kind="sns_post", modality="text", channel="x:a", being="audience:x:a",
             text_or_asset="u", predicted=None, sent_at="2026-12-11", resolved_at=None,
             real_response={"likes": 1}, outcome="measured", status="resolved",
             granularity="per_stimulus", source="s#1")
    for k in ("id", "stimulus_id", "modality", "channel", "being", "predicted",
              "sent_at_jst", "resolved_at_jst", "real_response", "outcome", "status"):
        assert k in r, k
    assert r["stimulus_id"].startswith("stim:")
    print("stimulus_response_log selftest: PASS (9 checks)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="build", choices=["build"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    rows, stats = build()
    write(rows, stats)
    if a.check and not rows:
        print("0 real rows", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
