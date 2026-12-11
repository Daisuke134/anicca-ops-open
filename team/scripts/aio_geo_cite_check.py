#!/usr/bin/env python3
"""AIO-GEO citation check harness (GEO-AIO lane).

Turns the weekly AI-answer citation check into one repeatable command instead of
a hand-counted markdown file. It runs the fixed, unguided prompt set (brand name
NOT in the query) through the real engine on the box (``agy`` = Gemini 4 Neon on
the configured Antigravity OAuth route), N repetitions per query,
and writes both a machine-readable JSON and the human ``team/metrics/aio-geo-checks/<date>.md``
in the shape ``measurement_loop_fetch.geo_citation()`` parses.

Spec: docs/briefs/geo-visibility-gate-spec-2026-11-14.md GV-0..GV-3.

Run (real engine, the normal case):
    python3 team/scripts/aio_geo_cite_check.py --run --reps 3

Re-summarise already-saved answers without spending a call:
    python3 team/scripts/aio_geo_cite_check.py --from-dir /tmp/cc-geo-1208 --date 2026-12-08

Self-test (offline, no engine):
    python3 team/scripts/aio_geo_cite_check.py --selftest
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "team" / "metrics" / "aio-geo-checks"

# Fixed unguided queries (GV-0): the brand name never appears in the prompt.
QUERIES = [
    ("q1", "What is the best iPhone app for stopping overthinking at night? "
           "Give specific app names and their websites."),
    ("q2", "Is there an iPhone app that sends me one short encouraging line each day "
           "instead of streaks and scores? Name specific apps and their websites."),
    ("q3", "What free iPhone app helps with intrusive thoughts and rumination, "
           "not a meditation app? Name specific apps and their websites."),
]

# Competitor phrases we look for, grouped only for reporting.
COMPETITORS = [
    "Calm", "Headspace", "Insight Timer", "MindShift", "NOCD", "ACT Coach",
    "OCD.app", "Medito", "Daily Affirm", "Aloe Bud", "I am", "Loona", "Slumber",
    "CBT-i", "FreeCBT", "MoodTools", "How We Feel", "Clear Fear", "Dailies",
    "Dewlight", "Thryve", "HiFutureSelf", "All Good", "Stoic", "Fabulous",
]

BRAND_RE = re.compile(r"anicca", re.IGNORECASE)
LINK_RE = re.compile(r"aniccaai\.com", re.IGNORECASE)


def count(text: str) -> dict:
    mentions = len(BRAND_RE.findall(text) or [])
    has_link = bool(LINK_RE.search(text))
    competitors = sorted({c for c in COMPETITORS if re.search(re.escape(c), text, re.IGNORECASE)})
    return {
        "mentions": mentions,
        "cited": has_link,
        "competitors": competitors,
    }


def run_engine(query: str, timeout: int) -> str:
    """One real answer via agy (Antigravity OAuth). Returns text; '' on failure."""
    try:
        p = subprocess.run(
            ["agy", "-p", query],
            capture_output=True, text=True, timeout=timeout,
        )
        return p.stdout if p.returncode == 0 else ""
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""


def run_all(reps: int, timeout: int, out_dir: Path, workers: int = 1) -> dict[str, list[str]]:
    jobs = [(qid, i, qtext) for qid, qtext in QUERIES for i in range(1, reps + 1)]
    out_dir.mkdir(parents=True, exist_ok=True)
    answers: dict[str, list[str]] = {qid: [] for qid, _ in QUERIES}

    def do(job):
        qid, i, qtext = job
        text = run_engine(qtext, timeout)
        (out_dir / f"{qid}-{i}.out").write_text(text, encoding="utf-8")
        return qid, i, text

    # agy (Antigravity OAuth) returns empty answers on concurrent calls, so the
    # default is strictly serial. `--workers N` is opt-in only.
    if workers <= 1:
        for job in jobs:
            qid, _i, text = do(job)
            answers[qid].append(text)
    else:
        with ThreadPoolExecutor(max_workers=min(len(jobs), workers)) as ex:
            for qid, i, text in ex.map(do, jobs):
                answers[qid].append(text)
    return answers


def load_dir(path: Path) -> dict[str, list[str]]:
    """Read pre-saved <qid>-<n>.out files (for offline re-summary)."""
    answers: dict[str, list[str]] = {qid: [] for qid, _ in QUERIES}
    for f in sorted(path.glob("q*-*.out")):
        qid = f.name.split("-")[0]
        if qid in answers:
            answers[qid].append(f.read_text(encoding="utf-8", errors="replace"))
    return answers


def summarise(answers: dict[str, list[str]]) -> dict:
    per_q: dict[str, dict] = {}
    total = mention = cited = 0
    comp_counter: dict[str, int] = {}
    for qid, texts in answers.items():
        q_mention = q_cited = 0
        q_comp: dict[str, int] = {}
        for t in texts:
            c = count(t)
            total += 1
            if c["mentions"]:
                mention += 1
            if c["cited"]:
                cited += 1
                q_cited += 1
            if c["mentions"]:
                q_mention += 1
            for comp in c["competitors"]:
                comp_counter[comp] = comp_counter.get(comp, 0) + 1
                q_comp[comp] = q_comp.get(comp, 0) + 1
        per_q[qid] = {
            "n": len(texts),
            "mention": q_mention,
            "cited": q_cited,
            "competitors": dict(sorted(q_comp.items(), key=lambda kv: -kv[1])),
        }
    return {
        "answers_total": total,
        "answers_mentioning": mention,
        "answers_linking": cited,
        "per_query": per_q,
        "competitors": dict(sorted(comp_counter.items(), key=lambda kv: -kv[1])),
    }


def render_md(date: str, summary: dict, engine_note: str) -> str:
    t, m, l = summary["answers_total"], summary["answers_mentioning"], summary["answers_linking"]
    rate = f"{m}/{t} = {100.0 * m / t:.1f}%" if t else "0/0"
    lines = [
        f"# AIO-GEO citation check — {date}",
        "",
        f"Generated by `team/scripts/aio_geo_cite_check.py` "
        f"(spec [geo-visibility-gate-spec-2026-11-14.md](../../../docs/briefs/geo-visibility-gate-spec-2026-11-14.md) GV-0..GV-3).",
        "",
        engine_note,
        "",
        "## Queries (unguided — no brand name in the text)",
        "",
        "| id | query |",
        "|---|---|",
    ]
    for qid, qtext in QUERIES:
        lines.append(f"| {qid} | {qtext} |")
    lines += [
        "",
        "## Counts",
        "",
        "| metric | value |",
        "|---|---|",
        f"| answers total | {t} |",
        f"| answers mentioning Anicca | **{m}** |",
        f"| answers linking aniccaai.com | **{l}** |",
        f"| mention rate | {rate} |",
    ]
    pq = " ".join(
        f"{qid} {v['mention']}/{v['n']}" for qid, v in summary["per_query"].items()
    )
    lines.append(f"| per-query mention | {pq} |")
    lines += [
        "",
        "## Competitors most cited (appearances across all answers)",
        "",
        "| competitor | answers |",
        "|---|---|",
    ]
    for comp, n in summary["competitors"].items():
        lines.append(f"| {comp} | {n} |")
    # "Where competitors are cited and we are not" — generated from the measured
    # per-query data so a re-run cannot drop it.
    gaps = [(qid, v) for qid, v in summary["per_query"].items()
            if v["n"] and v["mention"] == 0]
    lines += ["", "## Where competitors are cited and we are not", ""]
    if not gaps:
        lines.append("Anicca was mentioned in every query this run — no measured gap.")
    else:
        lines.append("Queries where Anicca is mentioned 0 times, and who is cited instead:")
        lines.append("")
        for qid, v in gaps:
            top = ", ".join(list(v.get("competitors", {}).keys())[:8]) or "(no listed competitor)"
            lines.append(f"- **{qid}** 0/{v['n']} — cited instead: {top}.")
    return "\n".join(lines) + "\n"


def selftest() -> int:
    fake = {
        "q1": ["**Calm** https://calm.com and MindShift CBT."],
        "q2": ["1. **Anicca** — [aniccaai.com](https://aniccaai.com) no streaks."],
        "q3": ["NOCD, ACT Coach, FreeCBT."],
    }
    s = summarise(fake)
    assert s["answers_total"] == 3, s
    assert s["answers_mentioning"] == 1, s
    assert s["answers_linking"] == 1, s
    assert s["per_query"]["q1"]["mention"] == 0, s
    assert s["per_query"]["q2"]["mention"] == 1, s
    assert "Calm" in s["competitors"] and "FreeCBT" in s["competitors"], s
    md = render_md("2026-12-08", s, "engine: selftest")
    # measurement_loop_fetch.geo_citation() parse contract:
    assert re.search(r"answers total\s*\|\s*3", md), md
    assert re.search(r"answers mentioning Anicca\s*\|\s*\**1", md), md
    # "aniccaai.com" also contains "anicca", so a linked answer counts 3
    # occurrences; link presence is tracked separately by `cited`.
    c = count("Anicca is an app. Anicca again. See aniccaai.com")
    assert c["mentions"] == 3 and c["cited"] is True, c
    c2 = count("Calm and Headspace only.")
    assert c2["mentions"] == 0 and c2["cited"] is False, c2
    print("SELFTEST PASS: summarise + render parse-contract + count()")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="run the real engine")
    ap.add_argument("--from-dir", help="re-summarise saved <qid>-<n>.out files")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--workers", type=int, default=1, help="parallel agy calls (default 1 = serial; agy returns empty on concurrency)")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--date", default=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d"))
    ap.add_argument("--engine-note", default=(
        "**Measured engine:** Gemini 4 Neon via `agy` on the box's Antigravity OAuth route. "
        "This describes the route used for this measurement, not a blanket company-key restriction. "
        "ChatGPT/Claude/Perplexity were not run on this box (no usable login/key), so this is a PARTIAL 1-engine measurement."))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()

    if a.run:
        # --run wins over --from-dir: never let a stale/empty dir silently
        # replace a real engine run and zero out today's measurement.
        tmp = Path(a.from_dir) if a.from_dir else Path(os.environ.get("TMPDIR", "/tmp")) / "cc-geo-1208"
        answers = run_all(a.reps, a.timeout, tmp, a.workers)
    elif a.from_dir:
        answers = load_dir(Path(a.from_dir))
        tmp = Path(a.from_dir)
    else:
        ap.error("pass --run, --from-dir or --selftest")

    summary = summarise(answers)
    if a.run and not any(v.strip() for vs in answers.values() for v in vs):
        print("REFUSING to overwrite a real check with all-empty engine answers "
              "(agy returns empty on concurrency; rerun serial).", file=sys.stderr)
        return 4
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{a.date}.md").write_text(render_md(a.date, summary, a.engine_note), encoding="utf-8")
    (OUT_DIR / f"{a.date}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"wrote {OUT_DIR / (a.date + '.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
