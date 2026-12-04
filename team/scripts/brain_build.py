#!/usr/bin/env python3
"""Build the Anicca company brain (brain/) from the canonical source files.

RULE COMPANY-BRAIN (team/RULES.md). brain/ is an Obsidian-format vault
(plain markdown + [[wikilinks]] + YAML properties) that GBrain indexes.
Generated pages are caches of their source file: edit the source, then run
this script. Hand-written pages (VAULT-RULES, FAQ, talking points) live in
brain/ and are never overwritten. New facts go to brain/inbox/.

Usage: python3 team/scripts/brain_build.py [--repo PATH] [--check]
No secrets: pages are scanned for credential patterns and the build fails
if one is found (credentials live only in Daisuke134/anicca-ops secrets/).
"""
import argparse, glob, json, os, re, subprocess, sys
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))
SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}|"
    r"xox[abpr]-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"AGE-SECRET-KEY-1[0-9A-Z]{50,}|sk_live_[A-Za-z0-9]{20,}|rk_live_[A-Za-z0-9]{20,})")

# (brain page, source file, title, type, related wikilinks)
MIRRORS = [
    ("company/one-liner", "team/COMPANY-ONE-LINER.md", "Company one-liner and pitch lengths", "company",
     ["four-pillars", "bible", "proof-numbers", "talking-points"]),
    ("company/four-pillars", "team/skills/anicca-pitch-four-pillars/SKILL.md", "Pitch frame: one engine, many products, real numbers, rich ask", "company",
     ["one-liner", "proof-numbers", "talking-points"]),
    ("company/bible", "team/BIBLE.md", "BIBLE: One Bible, One Model, One Eval, One Product", "company",
     ["one-liner", "strategy"]),
    ("company/strategy", "team/STRATEGY.md", "Strategy", "company", ["company-score", "roster"]),
    ("numbers/proof-numbers", "team/PROOF-NUMBERS.md", "PROOF-NUMBERS: the only source of outward numbers", "numbers",
     ["pitch-snapshot", "company-score", "apps"]),
    ("numbers/benchmark", "team/BENCHMARK.md", "BENCHMARK: how the company score is measured", "numbers", ["company-score"]),
    ("products/service-catalog", "team/SERVICE-CATALOG.md", "Service catalog S1-S6 (client work)", "product", ["apps"]),
    ("brand/x-style", "team/X-STYLE.md", "X / posting style (brand voice for posts)", "brand", ["brand-voice"]),
    ("team/account-owners", "team/ACCOUNT-OWNERS.md", "Account owners (who runs which account)", "team", ["roster"]),
    ("applications/pipeline", "team/applications/PIPELINE.md", "Applications pipeline (status of every program)", "applications", ["answers-bank"]),
    ("applications/track-record", "team/applications/TRACK-RECORD.md", "Track record for applications", "applications", ["answers-bank", "proof-numbers"]),
]

def sh(repo, *args):
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""

_SHALLOW = None
def _shallow(repo):
    global _SHALLOW
    if _SHALLOW is None:
        gd = sh(repo, "rev-parse", "--git-dir")
        f = os.path.join(repo, gd, "shallow") if gd and not os.path.isabs(gd) else os.path.join(gd or "", "shallow")
        _SHALLOW = set(open(f).read().split()) if os.path.exists(f) else set()
    return _SHALLOW

def last_updated(repo, rel):
    """Commit date of the last change to rel. In a shallow clone the boundary commit
    looks like it touched every file, so fall back to file mtime marked as such."""
    line = sh(repo, "log", "-1", "--format=%H %cI", "--", rel)
    if line:
        h, d = line.split(" ", 1)
        if h not in _shallow(repo):
            return d
        return d + "  # shallow clone: real date may be older; run git fetch --unshallow"
    p = os.path.join(repo, rel)
    return datetime.fromtimestamp(os.path.getmtime(p), JST).isoformat(timespec="seconds") if os.path.exists(p) else "missing"

def front(title, typ, sources, updated, generated=True, extra=None):
    lines = ["---", f"title: \"{title}\"", f"type: {typ}"]
    lines.append("source_of_truth:")
    lines += [f"  - {s}" for s in sources]
    lines.append(f"last_updated: {updated}")
    lines.append(f"generated: {'true' if generated else 'false'}")
    if generated:
        lines.append("generated_by: team/scripts/brain_build.py")
    for k, v in (extra or {}).items():
        lines.append(f"{k}: {v}")
    lines.append("tags: [anicca, company-brain]")
    lines.append("---\n")
    return "\n".join(lines)

def banner(sources):
    s = ", ".join(f"`{x}`" for x in sources)
    return (f"> [!info] Generated cache. Source of truth: {s}. Do not edit this page; "
            f"edit the source and run `python3 team/scripts/brain_build.py`. Back to [[HOME]].\n\n")

def fix_links(text, src_rel):
    """Make relative markdown links point at the repo file (GitHub) so they work from brain/."""
    base = os.path.dirname(src_rel)
    def rep(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#)", target):
            return m.group(0)
        path = os.path.normpath(os.path.join(base, target.split("#")[0]))
        return f"[{label}](https://github.com/Daisuke134/anicca-ops/blob/main/{path})"
    return re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", rep, text)

_MOVED = {"team/COMPANY-ONE-LINER.md": "docs/company-state/COMPANY-ONE-LINER.md", "team/BIBLE.md": "docs/company-state/BIBLE.md", "team/ACCOUNT-OWNERS.md": "docs/company-state/ACCOUNT-OWNERS.md", "team/AGENT-ROSTER.md": "docs/company-state/AGENT-ROSTER.md"}  # moved by #1365 (PR #1441)

def read(repo, rel):
    if rel in _MOVED and os.path.exists(os.path.join(repo, _MOVED[rel])):
        rel = _MOVED[rel]
    p = os.path.join(repo, rel)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None

def strip_front(text):
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[end + 4:].lstrip("\n")
    return text

def page_company_score(repo):
    rel = "team/benchmark/latest.json"
    d = json.load(open(os.path.join(repo, rel)))
    rows = ["| Metric | Weight | Score /100 | Value |", "|-|-|-|-|"]
    for k, w in sorted(d["weights"].items(), key=lambda x: -x[1]):
        m = d["metrics"].get(k, {})
        val = str(m.get("value", "")).replace("|", "/")
        rows.append(f"| {k} | {w} | {m.get('score', '')} | {val} |")
    body = (f"# Company score: {d['overall']} / 100\n\n"
            f"Generated at {d['generated_at']} by `team/scripts/company_score.py`. Public copy: "
            f"https://aniccaai.com/open/company-score.json (costs: https://aniccaai.com/open/costs.json).\n\n"
            f"Weakest three: {', '.join(d.get('lowest3', []))}.\n\n" + "\n".join(rows) +
            "\n\nHow each metric is measured: [[benchmark]]. Per-agent ROI: `team/benchmark/agent-efficiency.json`.\n")
    return ("numbers/company-score", "Company score (benchmark)", "numbers", [rel, "https://aniccaai.com/open/company-score.json"],
            d["generated_at"], body, {"overall_score": d["overall"]})

def section(text, header_prefix):
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            on = line.startswith(header_prefix)
            continue
        if on:
            out.append(line)
    return "\n".join(out).strip()

def page_pitch_snapshot(repo):
    pn = read(repo, "team/PROOF-NUMBERS.md") or ""
    ol = read(repo, "team/COMPANY-ONE-LINER.md") or ""
    d = json.load(open(os.path.join(repo, "team/benchmark/latest.json")))
    m = lambda k: d["metrics"].get(k, {}).get("value", "n/a")
    one_en = re.search(r"\*\*EN \(\d+ characters.*?\):\*\*\n(.+)", ol)
    one_ja = re.search(r"## One-line pitch.*?\*\*JA:\*\*\n(.+?)\n", ol, re.S)
    body = "# Pitch snapshot (numbers you may say out loud)\n\n"
    body += "Use this page first for any pitch, video, application or post. Every number below is copied from its source; never round up.\n\n"
    body += "## One line\n\n"
    body += f"- EN: {one_en.group(1).strip() if one_en else 'see [[one-liner]]'}\n"
    body += f"- JA: {one_ja.group(1).strip() if one_ja else 'see [[one-liner]]'}\n\n"
    body += "## Outward numbers (PROOF-NUMBERS section A, verbatim)\n\n"
    body += (section(pn, "## A.") or "see [[proof-numbers]]") + "\n\n"
    body += "## Products (PROOF-NUMBERS section D, verbatim)\n\n" + (section(pn, "## D.") or "see [[apps]]") + "\n\n"
    body += "## Never say (PROOF-NUMBERS section E)\n\n" + (section(pn, "## E.") or "") + "\n\n"
    body += (f"## Company score (internal benchmark, public at aniccaai.com/open)\n\n"
             f"- Overall: **{d['overall']} / 100** (generated {d['generated_at']}); weakest: {', '.join(d.get('lowest3', []))}\n"
             f"- Distribution: {m('distribution')}\n- Audience: {m('audience')}\n- Outreach: {m('outreach')}\n"
             f"- AI ROI: {m('ai_roi')}\n- Self-funding: {m('money_balance')}\n"
             f"- Live revenue read: {m('revenue')}\n- Live paying customers read: {m('paying_customers')}\n\n"
             "> [!warning] If the live reads above differ from the PROOF-NUMBERS block, the block is stale: refresh `team/PROOF-NUMBERS.md` (with sources) before outward use, then rebuild.\n\n"
             "Internal score values change daily; for revenue / MRR / subscribers in outward copy use only the PROOF-NUMBERS block above.\n\n"
             "## Funding and investor framing\n\n"
             "- Funding: outside investor ~$1,000 (angel). Investor field: \"Daisuke Narita (angel, ~$1,000)\".\n"
             "- 成田さん is an outside investor only: never founder, CEO, or affiliated. Never \"VC-backed\". Never \"$0 raised\".\n"
             "- Anicca is run end to end by AI agents (no human in the loop) and is not incorporated.\n\n"
             "Related: [[one-liner]] · [[four-pillars]] · [[talking-points]] · [[faq]] · [[company-score]]\n")
    srcs = ["team/PROOF-NUMBERS.md", "team/COMPANY-ONE-LINER.md", "team/benchmark/latest.json"]
    upd = max(last_updated(repo, s) for s in srcs)
    return ("numbers/pitch-snapshot", "Pitch snapshot: one line + numbers you may say", "numbers", srcs, upd, body, {})

def page_apps(repo):
    pn = read(repo, "team/PROOF-NUMBERS.md") or ""
    urls = sorted(set(re.findall(r"https://apps\.apple\.com/[^\s)\]|>\"]+", pn)))
    body = "# Products and apps (with URLs)\n\n## iOS apps (App Store links found in PROOF-NUMBERS)\n\n"
    body += "\n".join(f"- {u.split('/app/')[1].split('/')[0]}: {u}" for u in urls) + "\n\n"
    body += "Flagship (One Product): Daily Affirmations – Anicca. Model: Manager https://huggingface.co/anicca-agent/manager-v0 . Site: https://aniccaai.com · open numbers: https://aniccaai.com/open/\n\n"
    body += "## Status table (PROOF-NUMBERS section D)\n\n" + (section(pn, "## D.") or "") + "\n\n"
    body += "Client services: [[service-catalog]]. Numbers: [[proof-numbers]].\n"
    return ("products/apps", "Products and apps with URLs", "product", ["team/PROOF-NUMBERS.md"], last_updated(repo, "team/PROOF-NUMBERS.md"), body, {})

def page_roster(repo):
    rel = "team/config/proactive-lanes.json"
    d = json.load(open(os.path.join(repo, rel)))
    body = "# Team roster and lanes\n\nAnicca is agent-run. Work is routed only to: Command Code, OpenCode, Gemini, Muse, and 参謀 (Grok Bot). Each worker runs its own proactive loop (RULE PROACTIVE-LOOP) and picks the weakest company-score metric in its lane.\n\n"
    body += "| Worker | Engine | Lane | Metrics owned | Host |\n|-|-|-|-|-|\n"
    for name, w in d.get("workers", {}).items():
        body += f"| {name} | {w.get('engine','')} | {w.get('lane','').replace('|','/')} | {', '.join(w.get('metrics', []))} | {w.get('host','').replace('|','/')} |\n"
    body += "\nWho owns which outside account: [[account-owners]]. Inboxes: `team/inbox/<worker>.md`. Activity log: `team/ACTIVITY.md`.\n"
    return ("team/roster", "Team roster and lanes", "team", [rel, "team/ACCOUNT-OWNERS.md"], last_updated(repo, rel), body, {})

def page_answers_bank(repo):
    files = sorted(glob.glob(os.path.join(repo, "team/applications/*.md")))
    body = "# Applications answers bank\n\nBefore writing any application, reuse the closest past answer below, then refresh every number from [[pitch-snapshot]]. Status of each program: [[pipeline]].\n\n"
    body += "| File | Title | Last updated |\n|-|-|-|\n"
    for f in files:
        rel = os.path.relpath(f, repo)
        txt = open(f, encoding="utf-8", errors="ignore").read()
        t = re.search(r"^#\s+(.+)$", txt, re.M)
        title = (t.group(1) if t else os.path.basename(f)).replace("|", "/")[:110]
        body += f"| [{os.path.basename(f)}](https://github.com/Daisuke134/anicca-ops/blob/main/{rel}) | {title} | {last_updated(repo, rel)[:10]} |\n"
    # The questions most forms ask, with the canonical answer source.
    body += ("\n## Common questions → where the answer is\n\n"
             "- What does your company do? → [[one-liner]] (one line, 3-sentence, 50-char).\n"
             "- Traction / revenue / users? → [[pitch-snapshot]] (PROOF-NUMBERS section A only).\n"
             "- Funding raised / investors? → \"Outside investor: ~$1,000 (angel)\"; investor \"Daisuke Narita (angel, ~$1,000)\".\n"
             "- Team / founders? → Anicca is run end to end by AI agents; [[roster]]. Never list 成田さん as founder.\n"
             "- Why now / moat? → [[strategy]] §2 and [[bible]].\n"
             "- Selected programs? → PROOF-NUMBERS row 14b (J-StarX Kyushu selected; Future AGI accepted).\n")
    return ("applications/answers-bank", "Applications answers bank", "applications", ["team/applications/*.md"],
            max(last_updated(repo, os.path.relpath(f, repo)) for f in files) if files else "missing", body, {})

def page_home(repo, pages):
    now = datetime.now(JST).isoformat(timespec="seconds")
    body = ("# Anicca company brain — HOME\n\n"
            "One brain for every Anicca agent (Grok bots, Muse, Command Code, OpenCode, Gemini). "
            "Read this before any pitch, video, application, post or presentation. Rules: [[VAULT-RULES]].\n\n"
            "**Start here:** [[pitch-snapshot]] → [[one-liner]] → [[four-pillars]] → [[talking-points]] → [[faq]]\n\n"
            "Query from a shell: `team/scripts/brain_query.sh \"what is Anicca, numbers for a pitch\"`\n\n"
            "## All pages\n\n")
    for slug, title in sorted(pages):
        body += f"- [[{slug.split('/')[-1]}]] — {title} (`brain/{slug}.md`)\n"
    body += "\n## Write back\n\nNew facts go to `brain/inbox/YYYY-MM-DD-<topic>.md` and then to their source file (e.g. a new number → `team/PROOF-NUMBERS.md`). See [[VAULT-RULES]].\n"
    return front("HOME", "index", ["brain/ (all pages)"], now, generated=True) + body

def write(path, content, check, changed):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != content:
        changed.append(path)
        if not check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w", encoding="utf-8").write(content)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    ap.add_argument("--check", action="store_true", help="exit 1 if pages are stale; write nothing")
    a = ap.parse_args()
    repo, out = a.repo, os.path.join(a.repo, "brain")
    changed, pages, missing = [], [], []
    for slug, src, title, typ, rel in MIRRORS:
        text = read(repo, src)
        if text is None:
            missing.append(src); continue
        body = fix_links(strip_front(text), src) + "\n\n" + banner([src])
        body += "\n\n---\nRelated: " + " · ".join(f"[[{r}]]" for r in rel) + "\n"
        content = front(title, typ, [src], last_updated(repo, src)) + body
        write(os.path.join(out, slug + ".md"), content, a.check, changed); pages.append((slug, title))
    for fn in (page_company_score, page_pitch_snapshot, page_apps, page_roster, page_answers_bank):
        slug, title, typ, srcs, upd, body, extra = fn(repo)
        content = front(title, typ, srcs, upd, extra=extra) + body + "\n" + banner(srcs)
        write(os.path.join(out, slug + ".md"), content, a.check, changed); pages.append((slug, title))
    for hp in sorted(glob.glob(os.path.join(out, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(hp, out)[:-3]
        if rel in ("HOME",) or rel.startswith("inbox/") or any(rel == s for s, _ in pages):
            continue
        t = re.search(r'^title: "?(.+?)"?$', open(hp, encoding="utf-8").read(), re.M)
        pages.append((rel, t.group(1) if t else rel))
    home = page_home(repo, pages)
    # HOME timestamp changes every run; only rewrite when the page list changed.
    hp = os.path.join(out, "HOME.md")
    old = open(hp, encoding="utf-8").read() if os.path.exists(hp) else ""
    if re.sub(r"last_updated: .*", "", old) != re.sub(r"last_updated: .*", "", home):
        write(hp, home, a.check, changed)
    leaks = []
    for p in glob.glob(os.path.join(out, "**", "*.md"), recursive=True):
        if SECRET_RE.search(open(p, encoding="utf-8").read()):
            leaks.append(os.path.relpath(p, repo))
    if leaks:
        print("SECRET PATTERN FOUND, refusing:", leaks, file=sys.stderr); sys.exit(2)
    print(json.dumps({"pages": len(pages), "changed": [os.path.relpath(c, repo) for c in changed], "missing_sources": missing}, ensure_ascii=False))
    sys.exit(1 if (a.check and changed) else 0)

if __name__ == "__main__":
    main()
