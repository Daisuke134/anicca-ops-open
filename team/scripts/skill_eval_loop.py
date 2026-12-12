#!/usr/bin/env python3
"""skill_eval_loop.py - Skills Evaluated on Loop / Self-Improving Skills ledger (RULE SKILLS-DRIVEN).

Every agent logs the OUTCOME of every real skill execution; the report names which skills to rewrite.
Complements team/scripts/skill_eval.py (lint, golden cases, ablation: runbook team/runbooks/SKILL-EVAL-LOOP.md);
this ledger is the simple outcome side that any agent can append to in one line.

  python3 team/scripts/skill_eval_loop.py record --skill cold-email --agent grok-bot --task T1212-... \
      --outcome success|partial|fail --metric-name reply_rate --metric-value 0.12 --lesson "what to change"
  python3 team/scripts/skill_eval_loop.py report [--days 14] [--json]
  python3 team/scripts/skill_eval_loop.py --selftest

Ledger: team/data/skill-eval-log.jsonl (append-only; fields skill_slug, agent_id, task_id, outcome,
metric_name, metric_value, lesson, ts). Never put prompts, tokens, passwords or personal addresses in lesson.
Report flags: NEEDS_IMPROVEMENT = uses in window and success_rate < 0.7 (partial counts 0.5);
UNUSED = 0 uses in the window (delete, merge or push it into the daily loop). Exit 1 if any NEEDS_IMPROVEMENT.
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "team" / "data" / "skill-eval-log.jsonl"
SKILLS = ROOT / "team" / "skills"
JST = timezone(timedelta(hours=9))
OUTCOMES = {"success": 1.0, "partial": 0.5, "fail": 0.0}
THRESHOLD = 0.7


def now_iso() -> str:
    return datetime.now(JST).isoformat(timespec="seconds")


def known_slugs(skills_dir: Path = SKILLS) -> list[str]:
    if not skills_dir.is_dir():
        return []
    return sorted(d.name for d in skills_dir.iterdir() if (d / "SKILL.md").is_file())


def read_rows(ledger: Path) -> list[dict]:
    rows: list[dict] = []
    if ledger.is_file():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def record(ledger: Path, slugs: list[str], skill: str, agent: str, task: str, outcome: str, metric_name: str,
           metric_value: float | None, lesson: str, allow_unknown: bool = False, ts: str | None = None) -> dict:
    if outcome not in OUTCOMES:
        raise ValueError("outcome must be one of %s" % sorted(OUTCOMES))
    if not allow_unknown and skill not in slugs:
        raise ValueError("unknown skill %r (not in team/skills); create it first or pass --allow-unknown" % skill)
    row = {"skill_slug": skill, "agent_id": agent, "task_id": task, "outcome": outcome, "metric_name": metric_name,
           "metric_value": metric_value, "lesson": lesson, "ts": ts or now_iso()}
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def aggregate(rows: list[dict], slugs: list[str], days: int, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(JST)
    cutoff = now - timedelta(days=days)
    out = []
    for slug in sorted(set(slugs) | {r["skill_slug"] for r in rows}):
        mine = [r for r in rows if r["skill_slug"] == slug]
        win = [r for r in mine if datetime.fromisoformat(r["ts"]) >= cutoff]
        rate = (sum(OUTCOMES[r["outcome"]] for r in win) / len(win)) if win else None
        metrics: dict[str, list[float]] = {}
        for r in win:
            if isinstance(r.get("metric_value"), (int, float)) and r.get("metric_name"):
                metrics.setdefault(r["metric_name"], []).append(float(r["metric_value"]))
        flag = "UNUSED" if not win else ("NEEDS_IMPROVEMENT" if rate is not None and rate < THRESHOLD else "OK")
        out.append({"skill": slug, "uses_total": len(mine), "uses_window": len(win), "success_rate": rate,
                    "avg_metric": {k: round(sum(v) / len(v), 4) for k, v in metrics.items()}, "flag": flag,
                    "agents": sorted({r["agent_id"] for r in win}),
                    "recent_lessons": [r["lesson"] for r in win if r["outcome"] != "success" and r.get("lesson")][-3:]})
    return out


def render(agg: list[dict], days: int) -> str:
    n = {f: sum(1 for a in agg if a["flag"] == f) for f in ("OK", "NEEDS_IMPROVEMENT", "UNUSED")}
    lines = ["skill eval report (window %dd): %d skills | OK=%d NEEDS_IMPROVEMENT=%d UNUSED=%d" % (days, len(agg), n["OK"], n["NEEDS_IMPROVEMENT"], n["UNUSED"])]
    for a in agg:
        if a["flag"] == "UNUSED":
            continue
        sr = "n/a" if a["success_rate"] is None else "%.2f" % a["success_rate"]
        lines.append("  %-18s %-34s uses=%d success_rate=%s metrics=%s agents=%s" % (a["flag"], a["skill"], a["uses_window"], sr, a["avg_metric"] or "-", ",".join(a["agents"])))
        for les in a["recent_lessons"]:
            lines.append("      lesson: " + les)
    unused = [a["skill"] for a in agg if a["flag"] == "UNUSED"]
    if unused:
        lines.append("  UNUSED (%d, 0 uses in %dd): %s" % (len(unused), days, ", ".join(unused)))
    return "\n".join(lines)


def selftest() -> int:
    ok = True

    def check(c: bool, m: str) -> None:
        nonlocal ok
        print(("PASS " if c else "FAIL ") + m)
        ok = ok and c

    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / "l.jsonl"
        slugs = ["a", "b", "c", "d"]
        now = datetime.now(JST)
        old = (now - timedelta(days=30)).isoformat(timespec="seconds")
        for o, v in (("success", 1.0), ("success", 0.9), ("fail", 0.0)):
            record(led, slugs, "a", "x", "t", o, "m", v, "l-" + o)
        record(led, slugs, "b", "y", "t", "success", "m", 1.0, "")
        record(led, slugs, "d", "y", "t", "fail", "m", None, "old", ts=old)
        try:
            record(led, slugs, "zzz", "x", "t", "success", "m", 1.0, "")
            check(False, "unknown skill rejected")
        except ValueError:
            check(True, "unknown skill rejected")
        try:
            record(led, slugs, "a", "x", "t", "great", "m", 1.0, "")
            check(False, "bad outcome rejected")
        except ValueError:
            check(True, "bad outcome rejected")
        agg = {a["skill"]: a for a in aggregate(read_rows(led), slugs, 14)}
        check(agg["a"]["flag"] == "NEEDS_IMPROVEMENT" and abs(agg["a"]["success_rate"] - 2 / 3) < 1e-9, "a: 2/3 < 0.7 -> NEEDS_IMPROVEMENT")
        check(agg["b"]["flag"] == "OK" and agg["b"]["success_rate"] == 1.0, "b: OK")
        check(agg["c"]["flag"] == "UNUSED" and agg["d"]["flag"] == "UNUSED", "c never used / d only outside window -> UNUSED")
        check(agg["a"]["avg_metric"] == {"m": 0.6333}, "avg metric %s" % agg["a"]["avg_metric"])
        check("NEEDS_IMPROVEMENT" in render(list(agg.values()), 14) and "lesson: l-fail" in render(list(agg.values()), 14), "report text names failing skill + lesson")
    print("selftest OK" if ok else "selftest FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--ledger", default=str(LEDGER))
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("record")
    r.add_argument("--skill", required=True)
    r.add_argument("--agent", required=True)
    r.add_argument("--task", required=True)
    r.add_argument("--outcome", required=True, choices=sorted(OUTCOMES))
    r.add_argument("--metric-name", default="")
    r.add_argument("--metric-value", type=float, default=None)
    r.add_argument("--lesson", default="")
    r.add_argument("--allow-unknown", action="store_true")
    p = sub.add_parser("report")
    p.add_argument("--days", type=int, default=14)
    p.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    ledger = Path(a.ledger)
    if a.cmd == "record":
        try:
            row = record(ledger, known_slugs(), a.skill, a.agent, a.task, a.outcome, a.metric_name, a.metric_value, a.lesson, a.allow_unknown)
        except ValueError as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(row, ensure_ascii=False))
        return 0
    if a.cmd == "report":
        agg = aggregate(read_rows(ledger), known_slugs(), a.days)
        print(json.dumps(agg, ensure_ascii=False, indent=1) if a.json else render(agg, a.days))
        return 1 if any(x["flag"] == "NEEDS_IMPROVEMENT" for x in agg) else 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
