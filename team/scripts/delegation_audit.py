#!/usr/bin/env python3
"""Delegation audit: run at the START of every wake (RULE DELEGATE-FIRST).

Prints, per worker: open / claimed / done in team/inbox/<w>.md, engine cooldown,
24h runs + input tokens from team/benchmark/agent-runs.jsonl, and a verdict:
  ROUTE-HERE  idle capacity, few open tasks -> give it work
  OVERLOADED  >20 open tasks -> stop adding, re-route or prune stale lines
  PARKED      cooldown active -> route to another engine
  HEAVY-RUNS  avg input tokens/run > 1M -> split tasks smaller
Read-only. Usage: python3 team/scripts/delegation_audit.py [--repo PATH]
"""
from __future__ import annotations
import argparse, json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
WORKERS = {  # inbox stem -> engine key in agent-runs.jsonl / engine-cooldown.json
    "command-code": "commandcode",
    "opencode": "opencode",
    "gemini": "gemini",
    "muse": None,
}


def counts(p: Path) -> tuple[int, int, int]:
    t = p.read_text(errors="ignore") if p.exists() else ""
    return (len(re.findall(r"^\s*[-*] \[ \]", t, re.M)),
            len(re.findall(r"^\s*[-*] \[~\]", t, re.M)),
            len(re.findall(r"^\s*[-*] \[x\]", t, re.M)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    repo = Path(ap.parse_args().repo)
    now = datetime.now(JST)
    cd = {}
    cdp = repo / "team/state/engine-cooldown.json"
    if cdp.exists():
        cd = json.loads(cdp.read_text())
    runs: dict[str, list[dict]] = {}
    rp = repo / "team/benchmark/agent-runs.jsonl"
    if rp.exists():
        for ln in rp.read_text(errors="ignore").splitlines():
            try:
                r = json.loads(ln)
                t = datetime.strptime(r["ts_jst"][:16], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
            except Exception:
                continue
            if now - t <= timedelta(hours=24):
                runs.setdefault(r.get("engine"), []).append(r)
    print(f"Delegation audit {now:%Y-%m-%d %H:%M} JST")
    print("| worker | open | claimed | done | cooldown until | runs 24h | avg input tok | verdict |")
    print("|---|---|---|---|---|---|---|---|")
    for w, eng in WORKERS.items():
        o, c, d = counts(repo / f"team/inbox/{w}.md")
        row = cd.get(eng or "", {})
        until = row.get("until_jst", "")
        parked = False
        if until:
            try:
                parked = datetime.strptime(until[:16], "%Y-%m-%d %H:%M").replace(tzinfo=JST) > now
            except ValueError:
                pass
        rr = runs.get(eng, []) if eng else []
        avg = int(sum(r.get("input_tokens") or 0 for r in rr) / len(rr)) if rr else 0
        v = []
        if parked:
            v.append("PARKED")
        if o > 20:
            v.append("OVERLOADED")
        if avg > 1_000_000:
            v.append("HEAVY-RUNS")
        if not v and o < 5:
            v.append("ROUTE-HERE")
        print(f"| {w} | {o} | {c} | {d} | {until if parked else '-'} | {len(rr) if eng else 'n/a'} | {avg or '-'} | {' '.join(v) or 'OK'} |")


if __name__ == "__main__":
    main()
