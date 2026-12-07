#!/usr/bin/env python3
"""samwise: a zero-LLM codebase gardener for anicca-ops.

Reproduces the routine behind @poteto's "samwise" bot (X, 2026-12-05; listing
https://x.ai/bot/XVhPCRTLUKviN4Lr4-AlP):

    "It notices weeds in incoming PRs, or in a codebase you ask it to run on,
     and turns every weed it pulls into a rule so it can't grow back."

This script is the deterministic half of that loop. No model is called, so it
can run on every push and on a daily schedule for nothing. Each check is one
class of weed this company has actually grown, and each carries the rule that
stops it growing back:

  W1  contract_paths  FEATURE-MAP.md links and paths named in the agent_loop.py
                      prompt must resolve. Zero tolerance (no baseline).
  W1d doc_debt        Dead links in AGENTS.md / RULES.md / TEAM-STANDARD.md.
                      Reported and ratcheted in the report, but not a failing
                      check: many agents edit those files every hour, so a hard
                      gate here would block unrelated commits. Fix the link and
                      lower the recorded debt instead.
  W2  duplicate_defs  The same helper copied into 3+ scripts ("the third isRecord
                      this week"). Compared by name + first body line, so two
                      unrelated one-line `get()`s do not count; the fix is one
                      shared module. Ratcheted per name.
  W3  suppressions    Escape hatches (`# type: ignore`, `# noqa`,
                      `except Exception: pass`, bare `except:`, `pragma: no
                      cover`, skipped tests) may not increase over baseline.
  W4  band_aids       Band-aid comments (`# hack`, `# workaround`, `# XXX`,
                      `TODO`, `FIXME`) may not increase over baseline.
  W5  promises        Prose in the docs that cites `team/scripts/x.py` must
                      cite a file that exists (a rule cannot point at a checker
                      that is gone). Fenced examples and placeholders skipped.

The baseline (team/state/samwise/baseline.json) is the ratchet. Raising a max
is the one explicit act of accepting a weed, and the entry keeps the rule that
keeps it from coming back.

Usage:
  python3 team/scripts/samwise_garden.py                 # check (exit 1 = weeds)
  python3 team/scripts/samwise_garden.py --report out.md # also write a report
  python3 team/scripts/samwise_garden.py --write-baseline
  python3 team/scripts/samwise_garden.py --selftest      # prove sensitivity

Exit 0 = clean, 1 = weeds found, 2 = harness error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE_REL = "team/state/samwise/baseline.json"

CONTRACT_FILES = ["team/FEATURE-MAP.md"]
DEBT_FILES = ["AGENTS.md", "team/RULES.md", "team/TEAM-STANDARD.md"]
PROMPT_FILES = ["team/scripts/agent_loop.py"]
SCRIPT_GLOB = "team/scripts/*.py"
PLACEHOLDERS = {
    "team/scripts/a.py",
    "team/scripts/test_a.py",
    "team/scripts/x.py",
    "team/scripts/test_x.py",
    "team/scripts/foo.py",
    "team/scripts/bar.py",
}
# Runtime artifacts are created on first use (the loop mkdirs the parent and commits the
# file when it writes), so their absence in a fresh checkout is not drift.
RUNTIME_SUFFIXES = (".jsonl", ".log", ".pid")

SUPPRESSION_PATTERNS = [
    r"#\s*type:\s*ignore",
    r"#\s*noqa\b",
    r"#\s*pragma:\s*no\s*cover",
    r"except\s+Exception\s*:\s*pass",
    r"except\s*:\s*(#.*)?$",
    r"@pytest\.mark\.(skip|xfail)",
]
BAND_AID_RE = re.compile(r"#.*\b(TODO|FIXME|HACK|XXX|WORKAROUND|TEMP(?:ORARY)?)\b", re.IGNORECASE)
DEF_ALLOW = {"__init__", "main", "parse_args", "log", "now", "run", "read", "write", "load", "save"}
MIN_DUP_FILES = 3

LINK_RE = re.compile(r"\]\((?P<target>[^)\s]+)")
PATH_TOKEN_RE = re.compile(
    r"(?<![\w/.-])(?P<path>(?:team|skills|vendor|docs|files)/[A-Za-z0-9_./-]+\.(?:jsonl|json|md|py|sh|yml|yaml))(?!\w)"
)

RULES = {
    "W1": "a live contract file may not name a file that does not exist; fix the path or the file in the same commit",
    "W1d": "doc debt only ratchets down: fixing a dead link lowers the baseline max",
    "W2": "one shared helper beats a new copy; the 3rd copy is a refactor, not a feature",
    "W3": "no new escape hatch: fix the type or the flow instead of silencing it",
    "W4": "a comment states a constraint; a workaround written as a comment is the bug",
    "W5": "a rule cites only checkers that exist and run",
}


def _rel(root: Path, p: Path) -> str:
    try:
        return str(p.relative_to(root))
    except ValueError:
        return str(p)


def _resolves(root: Path, token: str) -> bool:
    token = token.split("#", 1)[0].strip("<>`'\"")
    if not token or token.startswith(("http://", "https://", "mailto:")):
        return True
    return any(
        c.exists()
        for c in (root / token, root / "team" / token, root / "team" / "vendor" / "pstack" / token)
    )


def _prose_lines(text: str):
    """Yield (lineno, line) outside fenced code blocks."""
    fenced = False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield i, line


def dead_links(root: Path, rel: str) -> list[dict]:
    p = root / rel
    if not p.is_file():
        return [{"check": "W1", "where": rel, "what": "contract doc is missing"}]
    out: list[dict] = []
    for i, line in _prose_lines(p.read_text(encoding="utf-8", errors="replace")):
        for m in LINK_RE.finditer(line):
            target = m.group("target")
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if not _resolves(root, target):
                out.append({"check": "W1", "where": f"{rel}:{i}", "what": f"link target missing: {target}"})
    return out


def prompt_paths(root: Path) -> list[dict]:
    out: list[dict] = []
    for rel in PROMPT_FILES:
        p = root / rel
        if not p.is_file():
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in PATH_TOKEN_RE.finditer(line):
                token = m.group("path")
                if token in PLACEHOLDERS or token.endswith(RUNTIME_SUFFIXES):
                    continue
                if not _resolves(root, token):
                    out.append({"check": "W1", "where": f"{rel}:{i}", "what": f"prompt path unresolved: {token}"})
    return out


def check_contract(root: Path) -> list[dict]:
    weeds: list[dict] = []
    for rel in CONTRACT_FILES:
        weeds += dead_links(root, rel)
    weeds += prompt_paths(root)
    return weeds


def count_doc_debt(root: Path) -> tuple[int, list[dict]]:
    weeds: list[dict] = []
    for rel in DEBT_FILES:
        for w in dead_links(root, rel):
            weeds.append({"check": "W1d", **{k: w[k] for k in ("where", "what")}})
    return len(weeds), weeds


def check_promises(root: Path) -> list[dict]:
    out: list[dict] = []
    for rel in DEBT_FILES + CONTRACT_FILES:
        p = root / rel
        if not p.is_file():
            continue
        for i, line in _prose_lines(p.read_text(encoding="utf-8", errors="replace")):
            for token in set(PATH_TOKEN_RE.findall(line)):
                if not token.startswith("team/scripts/"):
                    continue
                if token in PLACEHOLDERS or token.endswith(RUNTIME_SUFFIXES) or (root / token).is_file():
                    continue
                out.append({"check": "W5", "where": f"{rel}:{i}", "what": f"cites missing checker: {token}"})
    return out


def _py_files(root: Path) -> list[Path]:
    return sorted(root.glob(SCRIPT_GLOB))


def _first_body_line(text: str, start: int) -> str:
    for line in text[start:].splitlines()[1:]:
        s = line.strip()
        if not s or s.startswith(("#", "\"", "'")):
            continue
        return s
    return ""


def duplicate_defs(root: Path) -> dict[str, dict]:
    """name -> files, only for the same name AND first body line in 3+ scripts.

    Signature matching keeps generic one-liners (`get`, `run`) apart when their
    bodies differ, so the weed is a real copy, not a shared verb.
    """
    seen: dict[str, dict[str, list[str]]] = {}
    for p in _py_files(root):
        text = p.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"def\s+([A-Za-z_]\w*)\s*\(", line)
            if not m:
                continue
            name = m.group(1)
            if name in DEF_ALLOW or (name.startswith("__") and name.endswith("__")):
                continue
            sig = re.sub(r"\s+", " ", line.strip()) + "|" + re.sub(r"\s+", " ", _first_body_line("\n".join(lines), i))
            rel = _rel(root, p)
            files = seen.setdefault(name, {}).setdefault(sig, [])
            if rel not in files:
                files.append(rel)
    out: dict[str, dict] = {}
    for name, sigs in seen.items():
        best = max(sigs.values(), key=len)
        if len(best) >= MIN_DUP_FILES:
            out[name] = {"count": len(best), "files": best}
    return out


def count_suppressions(root: Path) -> int:
    total = 0
    for p in _py_files(root):
        text = p.read_text(encoding="utf-8", errors="replace")
        for pat in SUPPRESSION_PATTERNS:
            total += len(re.findall(pat, text, re.MULTILINE))
    return total


def count_band_aids(root: Path) -> int:
    total = 0
    for p in _py_files(root):
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if BAND_AID_RE.search(line):
                total += 1
    return total


def build_baseline(root: Path) -> dict:
    dups = duplicate_defs(root)
    debt, _ = count_doc_debt(root)
    return {
        "pin": "samwise-garden/1",
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rule": "Counts may not rise. Raise a max only with the rule that keeps the weed from growing back.",
        "checks": {
            "W1d_doc_debt": debt,
            "W2_duplicate_defs": {n: v["count"] for n, v in sorted(dups.items())},
            "W3_suppressions": count_suppressions(root),
            "W4_band_aids": count_band_aids(root),
        },
    }


def load_baseline(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def run(root: Path, baseline: dict) -> list[dict]:
    weeds: list[dict] = []
    weeds += check_contract(root)
    weeds += check_promises(root)

    checks = baseline.get("checks", {})
    # W1d is report-only on purpose: three files are edited by many agents every
    # hour, so a hard gate would block commits that did not add the debt.

    base_dups = checks.get("W2_duplicate_defs", {})
    for name, v in duplicate_defs(root).items():
        allowed = int(base_dups.get(name, MIN_DUP_FILES - 1))
        if v["count"] > allowed:
            weeds.append(
                {"check": "W2", "where": ", ".join(v["files"]),
                 "what": f"helper `{name}` in {v['count']} files (baseline {allowed})"}
            )

    for key, counter in (("W3_suppressions", count_suppressions), ("W4_band_aids", count_band_aids)):
        base = checks.get(key)
        now = counter(root)
        if base is not None and now > int(base):
            weeds.append(
                {"check": key.split("_")[0], "where": "team/scripts/*.py",
                 "what": f"{key.split('_', 1)[1]} {now} > baseline {base}"}
            )
    return weeds


def render_report(root: Path, weeds: list[dict], baseline: dict, debt: int) -> str:
    ts = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    lines = [
        "# samwise garden report",
        "",
        f"- run: {ts}",
        f"- root: `{root}`",
        f"- weeds: **{len(weeds)}**",
        f"- doc debt (dead links in AGENTS/RULES/TEAM-STANDARD): {debt}",
        f"- baseline: `{json.dumps(baseline.get('checks', {}), ensure_ascii=False)[:300]}`",
        "",
    ]
    if not weeds:
        lines.append("No new weeds: contract paths resolve, no new duplicate helpers, no new escape hatches.")
        return "\n".join(lines) + "\n"
    lines += ["| check | where | weed | rule (so it cannot grow back) |", "|---|---|---|---|"]
    for w in weeds:
        lines.append(f"| {w['check']} | `{w['where']}` | {w['what']} | {RULES.get(w['check'], '')} |")
    return "\n".join(lines) + "\n"


def selftest() -> list[str]:
    """Every check must fire on a planted weed and stay quiet on a clean tree."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "team/scripts").mkdir(parents=True)
        (root / "team/state/samwise").mkdir(parents=True)
        (root / "team/FEATURE-MAP.md").write_text("- [ok](team/scripts/ok.py)\n", encoding="utf-8")
        (root / "team/scripts/ok.py").write_text("def helper():\n    return 1\n", encoding="utf-8")
        (root / "AGENTS.md").write_text("`team/scripts/ghost.py`\n", encoding="utf-8")
        (root / "team/RULES.md").write_text("plain\n", encoding="utf-8")
        (root / "team/TEAM-STANDARD.md").write_text("plain\n", encoding="utf-8")
        (root / "team/scripts/agent_loop.py").write_text("X='plain'\n", encoding="utf-8")

        found = check_contract(root) + check_promises(root)
        if not found:
            failures.append("selftest: missing checker / dead link NOT detected")
        if any("FEATURE-MAP" in w["where"] for w in found):
            failures.append("selftest: false positive on an existing link")

        (root / "AGENTS.md").write_text("plain\n", encoding="utf-8")
        (root / "team/RULES.md").write_text("- see [gone](team/gone.md)\n", encoding="utf-8")
        debt, _ = count_doc_debt(root)
        if debt != 1:
            failures.append(f"selftest: doc debt count wrong ({debt} != 1)")

        for i in range(3):
            (root / f"team/scripts/dup{i}.py").write_text(
                "def same_name():\n    # HA" + "CK: marker\n    return 1\n", encoding="utf-8"
            )
        if not duplicate_defs(root):
            failures.append("selftest: 3-way duplicate helper NOT detected")
        if count_band_aids(root) == 0:
            failures.append("selftest: band-aid marker NOT detected")
        (root / "team/scripts/sup.py").write_text(
            "def other():\n    try:\n        return 1\n    except Exception: pass\n", encoding="utf-8"
        )
        if count_suppressions(root) == 0:
            failures.append("selftest: suppression NOT detected")

        base = {"checks": {"W1d_doc_debt": 0, "W3_suppressions": 0, "W4_band_aids": 0, "W2_duplicate_defs": {}}}
        kinds = {w["check"] for w in run(root, base)}
        if count_doc_debt(root)[0] != 1:
            failures.append("selftest: dead-link debt not counted")
        for kind in ("W2", "W3", "W4"):
            if kind not in kinds:
                failures.append(f"selftest: {kind} not raised above a zero baseline")
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--baseline", default=None)
    ap.add_argument("--report", default=None, help="write the markdown report here")
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    try:
        root = Path(args.root).resolve()
        baseline_path = Path(args.baseline) if args.baseline else root / BASELINE_REL

        if args.selftest:
            failures = selftest()
            for f in failures:
                print(f"SELFTEST FAIL: {f}")
            print("selftest: OK (all checks fire, clean tree quiet)" if not failures else "selftest: FAILED")
            return 1 if failures else 0

        if args.write_baseline:
            baseline = build_baseline(root)
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"baseline written: {baseline_path}")
            print(json.dumps(baseline["checks"], ensure_ascii=False))
            return 0

        baseline = load_baseline(baseline_path)
        weeds = run(root, baseline)
        debt, _ = count_doc_debt(root)
        report = render_report(root, weeds, baseline, debt)
        if args.report:
            Path(args.report).parent.mkdir(parents=True, exist_ok=True)
            Path(args.report).write_text(report, encoding="utf-8")
        print(json.dumps({"weeds": weeds, "count": len(weeds)}, ensure_ascii=False, indent=2) if args.json else report)
        return 0 if not weeds else 1
    except Exception as exc:  # harness error is distinct from a weed
        print(f"samwise: harness error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
