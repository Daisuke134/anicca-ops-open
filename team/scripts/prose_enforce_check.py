#!/usr/bin/env python3
"""Enforce the mechanically checkable subset of team/RULES.md + CULTURE.md.

Turns prose rules into CI checks (poteto: "enforceable -> lint/test"), so the
prose can then be deleted without losing the rule. Deterministic, offline.

Checks
  SECRET-LITERAL       a token/private-key literal appears in tracked markdown
  SENDTOAGENT          a doc instructs SendToAgent without prohibiting it
  JST-MISSING          a dated RULE heading in a root rule file omits JST
  REALNAME-HANDLE      a real name and @diceai0 on the same outward-copy line
  PROMO-AVAILABLE      outward copy claims "available"/"公開中" with no proof
  UNMEASURED-NUMBER    a money/scale number with no source on the same line

Baseline: team/state/prose-enforce-baseline.json holds accepted existing
violations (fingerprints). CI fails only on NEW violations. `--update-baseline`
regenerates it. Never prints credential values (matches are masked).
"""
import argparse
import hashlib
import json
import os
import re
import sys

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASELINE_REL = "team/state/prose-enforce-baseline.json"

ROOT_RULE_FILES = ["team/RULES.md", "team/CULTURE.md", "team/LOOPS.md"]
OUTWARD_DIRS = ["marketing", "social", "articles", "hp", "docs"]
OUTWARD_FILES = ["note-v3-body.md", "README.md"]
SKIP_DIRS = {"team/vendor", "team/scripts", ".git", "node_modules", "archive", "work-tmp"}

SECRET_PATTERNS = [
    ("openai", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("github", re.compile(r"\b(ghp|gho|ghu|ghs)_[A-Za-z0-9]{30,}")),
    ("aws", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("pem", re.compile(r"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}")),
]
PLACEHOLDER = re.compile(r"(<[^>]*>|REDACTED|EXAMPLE|example|xxxx|XXXX|\.\.\.|\*\*\*)")
NEGATION = re.compile(r"(\bno\s+|never|wasn't|not\s+|don't|do\s+not|禁止|廃止|使用しない|使わない|no\s+longer|置かな|送らな|使わな|しない|不可|\bNG\b|remove|replace|削除)", re.I)
DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
HEADING = re.compile(r"^#{1,3}\s+(.*)$")
REALNAME = re.compile(r"(成田|Narita)")
HANDLE = re.compile(r"@diceai0")
AVAILABLE_CLAIM = re.compile(r"(公開中|配信中|available now|now live|now available|リリース済み)", re.I)
PROOF = re.compile(r"(https?://|ship-proof|PROOF|proof:|TODO|team/state/|marketing/)")
MONEY_NUMBER = re.compile(
    r"([$¥]\s?\d[\d,.]*"
    r"|\d[\d,.]*\s*(?:円|ドル|USD|JPY|万|億|users|ダウンロード|DL)"
    r"|(?:MRR|ARR|revenue|売上|profit|利益)[^\n]{0,25}\d[\d,.]*)",
    re.I,
)
SOURCE = re.compile(r"(https?://|team/|files/|marketing/|PROOF|proof|source|出典|#\d+)")
COPY_NAME = re.compile(r"(draft|post|copy|launch|note|article|cta)", re.I)
INTERNAL_NAME = re.compile(r"(ACTIONS|PLAYBOOK|TACTICS|TRACKER|LOG|AUDIT|RESEARCH)", re.I)
PRODUCT = re.compile(r"(Anicca|アニッチャ|[Aa]ffirmation|アファメーション)", re.I)


def iter_md(root):
    for base in ["team", "marketing", "social", "articles", "hp", "docs", "files"]:
        d = os.path.join(root, base)
        if not os.path.isdir(d):
            continue
        for dirpath, dirs, files in os.walk(d):
            rel = os.path.relpath(dirpath, root)
            if any(rel.startswith(s) or rel == s for s in SKIP_DIRS):
                dirs[:] = []
                continue
            dirs[:] = [x for x in dirs if not x.startswith(".") and x not in {"vendor", "node_modules"}]
            for name in files:
                if name.endswith(".md"):
                    yield os.path.join(dirpath, name)
    for name in OUTWARD_FILES:
        p = os.path.join(root, name)
        if os.path.isfile(p):
            yield p


def is_copy(r):
    if any(r.startswith(d + "/") for d in ["social", "articles", "hp"]):
        return True
    if r.startswith("marketing/"):
        name = os.path.basename(r)
        return bool(COPY_NAME.search(name)) and not bool(INTERNAL_NAME.search(name))
    return False


def rel(root, p):
    return os.path.relpath(p, root)


def read_lines(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.readlines()
    except OSError:
        return []


def scan(root):
    findings = []
    seen = set()
    for p in iter_md(root):
        r = rel(root, p)
        if r in seen:
            continue
        seen.add(r)
        outward = is_copy(r)
        for i, line in enumerate(read_lines(p), 1):
            low = line
            # SECRET-LITERAL
            for label, rx in SECRET_PATTERNS:
                m = rx.search(low)
                if m and not PLACEHOLDER.search(m.group(0)) and not ("`" in line or "公開鍵" in line or "Never" in line):
                    findings.append(mk("SECRET-LITERAL", r, i, f"{label} literal", mask(m.group(0))))
            # SENDTOAGENT instruction without a negation on the line
            if "SendToAgent" in low and not NEGATION.search(low):
                findings.append(mk("SENDTOAGENT", r, i, "instruction to use SendToAgent", "SendToAgent"))
            # JST-MISSING on dated headings in root rule files
            if r in ROOT_RULE_FILES:
                hm = HEADING.match(line)
                if hm and DATE.search(hm.group(1)) and "JST" not in hm.group(1):
                    findings.append(mk("JST-MISSING", r, i, "dated heading without JST", hm.group(1)[:80]))
            # Outward-copy checks
            if outward:
                if REALNAME.search(low) and HANDLE.search(low):
                    findings.append(mk("REALNAME-HANDLE", r, i, "real name with @diceai0", "redacted"))
                if AVAILABLE_CLAIM.search(low) and PRODUCT.search(low) and not PROOF.search(low):
                    findings.append(mk("PROMO-AVAILABLE", r, i, "available claim without proof", "claim"))
                if MONEY_NUMBER.search(low) and not SOURCE.search(low):
                    findings.append(mk("UNMEASURED-NUMBER", r, i, "money number without source", "n"))
    return findings


def mask(value):
    if len(value) <= 8:
        return "***"
    return value[:3] + "***" + value[-2:]


def mk(check, path, line, detail, snippet):
    fp = hashlib.sha1(f"{check}|{path}|{line}|{snippet}".encode()).hexdigest()[:16]
    return {"check": check, "path": path, "line": line, "detail": detail, "fp": fp}


def load_baseline(root):
    p = os.path.join(root, BASELINE_REL)
    if not os.path.isfile(p):
        return set()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return {row["fp"] for row in data.get("accepted", [])}


def write_baseline(root, findings):
    p = os.path.join(root, BASELINE_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    rows = [{"fp": x["fp"], "check": x["check"], "path": x["path"], "line": x["line"]} for x in findings]
    rows.sort(key=lambda r: (r["check"], r["path"], r["line"]))
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"note": "Accepted existing violations. Remove rows as the prose is pruned; do not add without a Ruling.", "accepted": rows}, f, indent=2)
        f.write("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    findings = scan(root)
    if a.update_baseline:
        write_baseline(root, findings)
        print(f"baseline updated: {len(findings)} accepted violations -> {BASELINE_REL}")
        return 0
    base = load_baseline(root)
    new = [x for x in findings if x["fp"] not in base]
    by_check = {}
    for x in findings:
        by_check[x["check"]] = by_check.get(x["check"], 0) + 1
    summary = f"RESULT total={len(findings)} accepted={len(findings) - len(new)} new={len(new)} " + " ".join(
        f"{k}={v}" for k, v in sorted(by_check.items())
    )
    if a.json:
        print(json.dumps({"summary": summary, "new": new, "counts": by_check}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        for x in new[:50]:
            print(f"  NEW {x['check']} {x['path']}:{x['line']} {x['detail']}")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
