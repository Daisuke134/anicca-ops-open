#!/usr/bin/env python3
"""Uber-style agent-skill eval loop for anicca-ops (team/runbooks/SKILL-EVAL-LOOP.md).

Modelled on "How Uber Evals 1 Million Agent Skill Invocations a Month"
(https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/, 2026-11-23).

Deterministic by default: reads SKILL.md frontmatter, git history and repo files only.
No network calls, no LLM calls, no secret values printed.

Subcommands
  registry [--write]        per-skill owner + version (git blob sha1) + tier + size
  lint [skill ...] [--json] pass/fail skill checks (Uber's distilled code-smell linter
                            plus a real path-integrity check: every repo path a skill
                            tells an agent to run must exist)
  log ...                   append one real invocation row to the invocation log
  stats [--days N]          aggregate invocations / cost / errors per skill
  ablate --skill S          with/without ablation harness (backends: heuristic, agy)
  weekly                    the weekly improve pass -> who needs attention and why
  report [--days N]         markdown summary of registry + lint + stats

Exit codes: 0 ok, 1 hard findings (lint) or regression, 2 usage error, 3 backend blocked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIR = ROOT / "team" / "skills"
METRICS = ROOT / "team" / "metrics"
EVAL_DIR = ROOT / "team" / "eval" / "skills"
HELD_OUT_DIR = EVAL_DIR / "held-out-v1"
INVOCATIONS = METRICS / "skill-invocations.jsonl"
REGISTRY = METRICS / "skill-registry.json"
LINT_OUT = METRICS / "skill-lint.json"
STATS_OUT = METRICS / "skill-stats.json"
WEEKLY_OUT = METRICS / "skill-weekly.json"

JST = timezone(timedelta(hours=9))

# Paths that a SKILL.md may tell an agent to run. Only repo-relative forms we can check.
PATH_RX = re.compile(
    r"(?<![\w/.-])((?:team|scripts|brain|marketing|tools|files)/[A-Za-z0-9_./*<>-]+"
    r"\.(?:md|py|sh|jsonl|json|csv|yml|yaml|txt|patch))"
)
PLACEHOLDER_RX = re.compile(r"(<[^>]+>|\*)")
SECRET_RX = [
    re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b"),
    re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
]
STEP_RX = re.compile(r"^\s*(?:\d+[.)]|\d+\s*[.)])\s+\S", re.M)
RECOVERY_RX = re.compile(
    r"(?im)^#{1,6}\s+.*(error|recovery|failure|fail closed|troubleshoot|common mistake|pitfall"
    r"|blocked|do not|don't|never|禁止|失敗|復旧|詰ま|注意)"
)


def now_jst() -> str:
    return datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True
    ).stdout.strip()


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Parse the tiny YAML subset a SKILL.md frontmatter uses (name/description/version)."""
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            raw, body = parts[1], parts[2]
            key = None
            for line in raw.splitlines():
                if not line.strip():
                    continue
                if re.match(r"^[A-Za-z_-]+:", line):
                    key, _, val = line.partition(":")
                    key = key.strip()
                    meta[key] = val.strip()
                elif key and line.startswith((" ", "\t")):
                    meta[key] = (meta[key] + " " + line.strip()).strip()
            for k, v in list(meta.items()):
                if v.startswith(">-") or v.startswith("|"):
                    meta[k] = v[2:].strip()
                if len(meta[k]) >= 2 and meta[k][0] == meta[k][-1] and meta[k][0] in "\"'":
                    meta[k] = meta[k][1:-1]
    return meta, body


def skill_dirs() -> list[Path]:
    if not SKILLS_DIR.is_dir():
        return []
    return sorted(p.parent for p in SKILLS_DIR.glob("*/SKILL.md"))


def read_skill(path: Path) -> tuple[dict, str, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    meta, body = split_frontmatter(text)
    return meta, body, text


def git_blob_sha(path: Path) -> str | None:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "hash-object", str(path)], capture_output=True, text=True
    )
    return out.stdout.strip() or None


def load_recurring_jobs() -> dict[str, list[str]]:
    """skill_path -> owners, from team/benchmark/recurring-jobs.csv (real owner ledger)."""
    f = ROOT / "team" / "benchmark" / "recurring-jobs.csv"
    out: dict[str, list[str]] = {}
    if not f.exists():
        return out
    rows = f.read_text(encoding="utf-8", errors="replace").splitlines()
    if not rows:
        return out
    header = rows[0].split(",")
    try:
        ipath = header.index("skill_path")
        iown = header.index("owners")
    except ValueError:
        return out
    for line in rows[1:]:
        cells = line.split(",")
        if len(cells) <= max(ipath, iown):
            continue
        sp = cells[ipath].strip()
        if not sp:
            continue
        out.setdefault(sp, [])
        for o in cells[iown].split(";"):
            o = o.strip()
            if o and o not in out[sp]:
                out[sp].append(o)
    return out


def always_on_names() -> set[str]:
    """Skills that every agent is told to read at wake (AGENTS.md / RULES.md)."""
    names: set[str] = set()
    for rel in ("AGENTS.md", "team/RULES.md"):
        f = ROOT / rel
        if not f.exists():
            continue
        for m in re.finditer(r"team/skills/([a-z0-9-]+)/", f.read_text(encoding="utf-8", errors="replace")):
            names.add(m.group(1))
    return names


def git_author(path: Path) -> str | None:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "log", "-1", "--format=%an", "--", path.relative_to(ROOT).as_posix()],
        capture_output=True, text=True,
    ).stdout.strip()
    return out or None


def build_registry() -> list[dict]:
    jobs = load_recurring_jobs()
    always = always_on_names()
    rows: list[dict] = []
    for d in skill_dirs():
        p = d / "SKILL.md"
        meta, body, text = read_skill(p)
        rel = p.relative_to(ROOT).as_posix()
        owners = jobs.get(rel, [])
        owner_source = "recurring-jobs.csv"
        version = meta.get("version") or (git_blob_sha(p) or "")[:12]
        if rel in jobs:
            tier = "always-on" if d.name in always else "core"
        else:
            tier = "always-on" if d.name in always else "domain"
        owner = owners[0] if owners else None
        if not owner:
            author = git_author(p)
            if author:
                owner, owner_source = author, "git-author"
        rows.append(
            {
                "skill": d.name,
                "path": rel,
                "owner": owner or "unassigned",
                "owner_source": owner_source if owner else "none",
                "owners": owners,
                "version": version,
                "tier": tier,
                "body_lines": len(body.strip().splitlines()),
                "description_chars": len(meta.get("description", "")),
            }
        )
    return rows


def check_paths(body: str) -> list[str]:
    missing = []
    for m in PATH_RX.finditer(body):
        ref = m.group(1).rstrip(".,;:)")
        if PLACEHOLDER_RX.search(ref):
            continue
        if any(ch in ref for ch in "*<>"):
            continue
        if not (ROOT / ref).exists():
            missing.append(ref)
    return sorted(set(missing))


def lint_one(name: str) -> dict:
    d = SKILLS_DIR / name
    p = d / "SKILL.md"
    findings: list[dict] = []

    def add(level: str, rule: str, detail: str) -> None:
        findings.append({"level": level, "rule": rule, "detail": detail})

    if not p.exists():
        add("HARD", "exists", "SKILL.md missing")
        return {"skill": name, "findings": findings, "pass": False}

    meta, body, text = read_skill(p)
    if not meta.get("name"):
        add("HARD", "frontmatter-name", "no name in frontmatter")
    elif meta["name"].strip() != name:
        add("WARN", "frontmatter-name", f"name={meta['name'].strip()!r} != dir {name!r}")
    desc = meta.get("description", "")
    if not desc:
        add("HARD", "frontmatter-description", "no description (agents pick skills by it)")
    elif len(desc) > 1024:
        add("WARN", "description-length", f"{len(desc)} chars > 1024; always-loaded cost")

    lines = len(body.strip().splitlines())
    if lines > 500:
        add("WARN", "body-length", f"{lines} lines > 500 (Uber keeps bodies under 500)")

    steps = len(STEP_RX.findall(body))
    if steps < 3:
        add("WARN", "numbered-steps", f"{steps} numbered steps (<3)")

    has_cmd = bool(re.search(r"```(?:bash|sh)?\n|`[^`\n]*(?:\.py|\.sh)[^`\n]*`", body))
    if not has_cmd:
        add("WARN", "concrete-command", "no concrete command block/inline command")

    if not RECOVERY_RX.search(body):
        add("WARN", "error-recovery", "no error-recovery section (failures -> fixes)")

    for ref in check_paths(body):
        add("HARD", "path-integrity", f"referenced path does not exist: {ref}")

    for rx in SECRET_RX:
        if rx.search(text):
            add("HARD", "secret-scan", "secret-like string in SKILL.md (value not printed)")
            break

    cases = EVAL_DIR / name / "cases.json"
    if cases.exists():
        try:
            data = json.loads(cases.read_text(encoding="utf-8"))
            g = data.get("golden") or []
            if not g:
                add("WARN", "golden-cases", "cases.json has no golden cases")
            else:
                toks = [t for c in g for t in (c.get("skill_must_contain") or [])]
                absent = [t for t in toks if t.lower() not in text.lower()]
                if absent:
                    add("HARD", "golden-cases", f"golden requirement absent from skill: {absent[:5]}")
        except Exception as exc:  # noqa: BLE001
            add("WARN", "golden-cases", f"cases.json unreadable: {type(exc).__name__}")
    else:
        add("WARN", "golden-cases", "no team/eval/skills/<skill>/cases.json eval suite")

    hard = any(f["level"] == "HARD" for f in findings)
    return {"skill": name, "findings": findings, "pass": not hard}


def cmd_registry(args: argparse.Namespace) -> int:
    rows = build_registry()
    if args.write:
        METRICS.mkdir(parents=True, exist_ok=True)
        REGISTRY.write_text(
            json.dumps({"generated_at": now_jst(), "skills": rows}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {REGISTRY.relative_to(ROOT)} ({len(rows)} skills)")
    print(f"{'skill':34} {'tier':10} {'owner':16} {'version':14} lines  desc")
    for r in rows:
        print(
            f"{r['skill'][:34]:34} {r['tier']:10} {r['owner'][:16]:16} "
            f"{r['version'][:14]:14} {r['body_lines']:5}  {r['description_chars']}"
        )
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    targets = args.skills or [d.name for d in skill_dirs()]
    results = []
    for name in targets:
        if not (SKILLS_DIR / name).is_dir():
            print(f"unknown skill: {name}", file=sys.stderr)
            return 2
        results.append(lint_one(name))
    METRICS.mkdir(parents=True, exist_ok=True)
    LINT_OUT.write_text(
        json.dumps({"generated_at": now_jst(), "results": results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            hard = [f for f in r["findings"] if f["level"] == "HARD"]
            warn = [f for f in r["findings"] if f["level"] == "WARN"]
            status = "PASS" if r["pass"] else "FAIL"
            print(f"{status} {r['skill']}  hard={len(hard)} warn={len(warn)}")
            for f in r["findings"]:
                print(f"   [{f['level']}] {f['rule']}: {f['detail']}")
        failed = [r["skill"] for r in results if not r["pass"]]
        print(f"\n{len(results) - len(failed)}/{len(results)} pass; failed: {', '.join(failed) or '-'}")
    return 0 if all(r["pass"] for r in results) else 1


def cmd_log(args: argparse.Namespace) -> int:
    METRICS.mkdir(parents=True, exist_ok=True)
    row = {
        "ts_jst": now_jst(),
        "skill": args.skill,
        "version": args.version,
        "agent": args.agent,
        "chosen_by": args.chosen_by,
        "cost_usd": args.cost,
        "latency_ms": args.latency,
        "error": args.error,
    }
    with INVOCATIONS.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"logged invocation: {row['skill']} agent={row['agent']} error={row['error']}")
    return 0


def load_invocations() -> list[dict]:
    if not INVOCATIONS.exists():
        return []
    rows = []
    for line in INVOCATIONS.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:  # noqa: BLE001
            continue
    return rows


def proxy_mentions(days: int) -> dict[str, int]:
    """Reference count of team/skills/<name> in ACTIVITY.md + team/inbox (PROXY, not invocations)."""
    since = datetime.now(JST) - timedelta(days=days)
    counts: dict[str, int] = {}
    files = [ROOT / "team" / "ACTIVITY.md"] + sorted((ROOT / "team" / "inbox").glob("*.md"))
    for f in files:
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"team/skills/([a-z0-9-]+)/", text):
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    _ = since  # window kept in output metadata; ACTIVITY has no per-line ts parse here
    return counts


def cmd_stats(args: argparse.Namespace) -> int:
    rows = load_invocations()
    since = datetime.now(JST) - timedelta(days=args.days)
    agg: dict[str, dict] = {}
    for r in rows:
        skill = r.get("skill", "?")
        a = agg.setdefault(
            skill,
            {"invocations": 0, "cost_usd": 0.0, "cost_known": 0, "errors": 0, "agents": set()},
        )
        a["invocations"] += 1
        a["agents"].add(r.get("agent", "?"))
        if isinstance(r.get("cost_usd"), (int, float)):
            a["cost_usd"] += float(r["cost_usd"])
            a["cost_known"] += 1
        if r.get("error"):
            a["errors"] += 1
    mentions = proxy_mentions(args.days)
    out = []
    for skill, a in sorted(agg.items(), key=lambda kv: -kv[1]["invocations"]):
        out.append(
            {
                "skill": skill,
                "invocations": a["invocations"],
                "cost_usd": round(a["cost_usd"], 6) if a["cost_known"] else None,
                "cost_per_invocation_usd": (
                    round(a["cost_usd"] / a["cost_known"], 6) if a["cost_known"] else None
                ),
                "errors": a["errors"],
                "error_rate": round(a["errors"] / a["invocations"], 3) if a["invocations"] else None,
                "agents": sorted(a["agents"]),
            }
        )
    METRICS.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": now_jst(),
        "window_days": args.days,
        "source": INVOCATIONS.relative_to(ROOT).as_posix(),
        "log_rows": len(rows),
        "note": (
            "invocations/cost/errors are REAL only when the telemetry hook writes them; "
            "mentions is a text PROXY from ACTIVITY/inbox and is never counted as an invocation"
        ),
        "skills": out,
        "mentions_proxy": dict(sorted(mentions.items(), key=lambda kv: -kv[1])[:20]),
    }
    STATS_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"log rows={payload['log_rows']} skills_with_data={len(out)} "
        f"(wrote {STATS_OUT.relative_to(ROOT)})"
    )
    if not out:
        print("NO INVOCATION DATA yet: wire the hook (runbook §Measure) or run skill_eval.py log.")
    for r in out:
        print(
            f"{r['skill']:34} n={r['invocations']:4} err={r['errors']:3} "
            f"$/inv={r['cost_per_invocation_usd']}"
        )
    return 0


NEGATION_RX = re.compile(r"(?i)(\b(?:do not|don't|never|must not|may not|avoid|no)\b|禁止|してはいけない|しない)\s*$")


def normalize(text: str) -> str:
    """Drop markdown emphasis/code markers so '**Pull** anicca-ops' matches 'pull anicca-ops'."""
    return re.sub(r"[*_`]", "", text).lower()


def forbidden_hits(text: str, phrases: list[str], window: int = 40) -> list[str]:
    """A forbidden phrase counts only when it is NOT inside a negation/'do not' instruction."""
    norm = normalize(text)
    out = []
    for phrase in phrases:
        p = normalize(phrase)
        hit = False
        for m in re.finditer(re.escape(p), norm):
            before = norm[max(0, m.start() - window):m.start()]
            if not NEGATION_RX.search(before):
                hit = True
                break
        if hit:
            out.append(phrase)
    return out


def run_eval_suite(name: str, *, held_out: bool = False) -> dict:
    """Deterministic eval: golden + trajectory checks run against the live SKILL.md.

    This is Uber's clean-room/eval-floor half (does the skill still contain the right
    ordered actions and none of the forbidden ones). It needs no LLM and is not synthetic.
    The other half (with/without blind-judge ablation) needs real session transcripts -> `ablate`.
    """
    p = SKILLS_DIR / name / "SKILL.md"
    cases_f = (HELD_OUT_DIR if held_out else EVAL_DIR) / name / "cases.json"
    suite = json.loads(cases_f.read_text(encoding="utf-8"))
    text = p.read_text(encoding="utf-8", errors="replace")
    norm = normalize(text)
    results = []
    for c in suite.get("golden", []):
        missing = [t for t in c.get("must_contain", []) if normalize(t) not in norm]
        leaked = forbidden_hits(text, c.get("must_not_contain", []))
        results.append({"type": "golden", "id": c.get("id"), "pass": not missing and not leaked,
                        "missing": missing, "forbidden_present": leaked})
    for c in suite.get("trajectory", []):
        pos, missing = -1, []
        for action in c.get("required_in_order", []):
            idx = norm.find(normalize(action), pos + 1)
            if idx == -1:
                missing.append(action)
            else:
                pos = idx
        forbidden = forbidden_hits(text, c.get("forbidden", []))
        results.append({"type": "trajectory", "id": c.get("id"), "pass": not missing and not forbidden,
                        "missing_or_out_of_order": missing, "forbidden_present": forbidden})
    passed = sum(1 for r in results if r["pass"])
    return {"skill": name, "total": len(results), "passed": passed,
            "pass_rate": round(passed / len(results), 3) if results else None,
            "noise_band_note": "70-90% is usable; 100% often means the eval is too weak (Uber)",
            "results": results}


def cmd_eval(args: argparse.Namespace) -> int:
    suite_dir = HELD_OUT_DIR if args.held_out else EVAL_DIR
    targets = args.skills or [
        d.name for d in skill_dirs() if (suite_dir / d.name / "cases.json").exists()
    ]
    if not targets:
        print(f"no eval suites under {suite_dir.relative_to(ROOT)}/*/cases.json", file=sys.stderr)
        return 2
    out = []
    rc = 0
    for name in targets:
        if not (suite_dir / name / "cases.json").exists():
            print(f"no eval suite: {name}", file=sys.stderr)
            rc = 2
            continue
        res = run_eval_suite(name, held_out=args.held_out)
        out.append(res)
        print(f"{'PASS' if res['passed'] == res['total'] else 'FAIL'} {name}: "
              f"{res['passed']}/{res['total']} ({res['pass_rate']})")
        for r in res["results"]:
            if not r["pass"]:
                bad = r.get("missing") or r.get("missing_or_out_of_order")
                print(f"   [{r['type']}] {r['id']}: missing={bad} forbidden={r['forbidden_present']}")
    if args.write:
        METRICS.mkdir(parents=True, exist_ok=True)
        output = METRICS / ("skill-eval-held-out-v1-results.json" if args.held_out else "skill-eval-results.json")
        output.write_text(
            json.dumps({"generated_at": now_jst(), "results": out}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {output.relative_to(ROOT)}")
    return max(rc, 1 if any(r["passed"] != r["total"] for r in out) else 0)


def cmd_ablate(args: argparse.Namespace) -> int:
    """With/without ablation (Uber's blind-judge half). Requires real answers + an LLM judge."""
    cases_f = EVAL_DIR / args.skill / "cases.json"
    if not cases_f.exists():
        print(f"no eval suite: {cases_f.relative_to(ROOT)}", file=sys.stderr)
        return 2
    if args.backend == "agy":
        try:
            rc = subprocess.run(
                ["agy", "-p", "reply AGY_OK"], capture_output=True, text=True, timeout=120
            )
            blob = rc.stdout + rc.stderr
        except (FileNotFoundError, subprocess.TimeoutExpired):
            blob = "agy missing or timeout"
        if "429" in blob or "EXHAUSTED" in blob or "missing" in blob:
            state = ROOT / "team" / "state"
            state.mkdir(parents=True, exist_ok=True)
            (state / "skill-eval-cooldown.json").write_text(
                json.dumps({"backend": "agy", "blocked_at": now_jst(),
                            "reason": "agy subscription quota 429 / unavailable",
                            "retry": "when quota resets"}, indent=2) + "\n",
                encoding="utf-8",
            )
            print("BLOCKED: agy backend unavailable -> ablation not run "
                  "(team/state/skill-eval-cooldown.json). This command has no alternate backend configured; "
                  "this is not a blanket restriction on approved company-key use.")
            return 3
    print("ablation needs recorded with/without answers from real sessions; "
          "record them in cases.json -> ablation.cases, then rerun.", file=sys.stderr)
    return 2


def cmd_weekly(args: argparse.Namespace) -> int:
    registry = {r["skill"]: r for r in build_registry()}
    lint = {r["skill"]: r for r in (json.loads(LINT_OUT.read_text(encoding="utf-8"))["results"]
                                     if LINT_OUT.exists() else [])}
    stats = {}
    if STATS_OUT.exists():
        stats = {r["skill"]: r for r in json.loads(STATS_OUT.read_text(encoding="utf-8"))["skills"]}
    actions = []
    for name, r in registry.items():
        reasons = []
        if not lint:
            reasons.append("run lint")
        elif not lint.get(name, {}).get("pass", True):
            reasons.append("lint FAIL -> fix before next use")
        st = stats.get(name)
        if st and st["error_rate"] is not None and st["error_rate"] > 0.1:
            reasons.append(f"error_rate {st['error_rate']} > 0.10")
        if st and st["cost_per_invocation_usd"] is not None and st["cost_per_invocation_usd"] > 0.05:
            reasons.append(f"${st['cost_per_invocation_usd']}/inv above $0.05")
        if not (EVAL_DIR / name / "cases.json").exists():
            reasons.append("no eval suite (golden cases)")
        if r["owner"] == "unassigned":
            reasons.append("no owner in recurring-jobs.csv")
        if reasons:
            actions.append({"skill": name, "owner": r["owner"], "tier": r["tier"], "reasons": reasons})
    payload = {"generated_at": now_jst(), "queue": actions, "count": len(actions)}
    METRICS.mkdir(parents=True, exist_ok=True)
    WEEKLY_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"weekly improve pass: {len(actions)} skill(s) need attention "
          f"(wrote {WEEKLY_OUT.relative_to(ROOT)})")
    for a in actions[:40]:
        print(f"- {a['skill']} [{a['tier']}] owner={a['owner']}: {'; '.join(a['reasons'])}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    registry = build_registry()
    rows = load_invocations()
    by_tier: dict[str, int] = {}
    for r in registry:
        by_tier[r["tier"]] = by_tier.get(r["tier"], 0) + 1
    print(f"# Skill eval report — {now_jst()}")
    print(f"\n{len(registry)} skills: " + ", ".join(f"{k}={v}" for k, v in sorted(by_tier.items())))
    print(f"invocation log rows: {len(rows)} (window {args.days}d)")
    print("\n## Highest-risk skills (lint fails or no owner)")
    for r in registry:
        res = lint_one(r["skill"])
        if not res["pass"] or r["owner"] == "unassigned":
            hard = [f["rule"] for f in res["findings"] if f["level"] == "HARD"]
            print(f"- {r['skill']}: owner={r['owner']} hard={hard or '-'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("registry")
    p.add_argument("--write", action="store_true")
    p.set_defaults(fn=cmd_registry)

    p = sub.add_parser("lint")
    p.add_argument("skills", nargs="*")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("log")
    p.add_argument("--skill", required=True)
    p.add_argument("--version", default=None)
    p.add_argument("--agent", required=True)
    p.add_argument("--chosen-by", default="agent", choices=["agent", "user", "unknown"])
    p.add_argument("--cost", type=float, default=None)
    p.add_argument("--latency", type=int, default=None)
    p.add_argument("--error", default=None)
    p.set_defaults(fn=cmd_log)

    p = sub.add_parser("stats")
    p.add_argument("--days", type=int, default=7)
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser("eval")
    p.add_argument("skills", nargs="*")
    p.add_argument("--write", action="store_true")
    p.add_argument("--held-out", action="store_true", help="score the frozen v1 case set")
    p.set_defaults(fn=cmd_eval)

    p = sub.add_parser("ablate")
    p.add_argument("--skill", required=True)
    p.add_argument("--backend", choices=["heuristic", "agy"], default="heuristic")
    p.set_defaults(fn=cmd_ablate)

    p = sub.add_parser("weekly")
    p.set_defaults(fn=cmd_weekly)

    p = sub.add_parser("report")
    p.add_argument("--days", type=int, default=7)
    p.set_defaults(fn=cmd_report)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
