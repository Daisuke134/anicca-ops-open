#!/usr/bin/env python3
"""backlog_triage.py — bulk triage of open GitHub issues across our repos (GB-96).

Search-first sources (team/backlog/BACKLOG-TRIAGE.md): GitHub gh-aw auto-triage
(fixed taxonomy, 1 primary label, needs-triage when unsure), Anthropic claude-code
triage command (only existing labels, conservative lifecycle labels), Microsoft
hve-core backlog triage (Match → close as duplicate with reference; Similar /
Uncertain → flag, never close), Agent Upstart backlog playbook (frozen list,
oldest first, report labelled/assigned/closed/waiting counts), loop-engineering
issue-triage (stale = label first, close only after review).

Rules applied here:
  * Taxonomy: exactly one area:*, one owner:*, one status:* per open issue.
  * Duplicate = identical normalised title. Digits are normalised ONLY inside
    machine-filed families (self-improve / x402 service ads / [self-heal]) where
    titles differ only by amounts or ids. Hand-written titles must match exactly.
    Newest issue in a group stays open as canonical; the rest are closed with
    state_reason=duplicate and recorded in the ledger (reopen to undo). Nothing
    is deleted. Similar-but-not-identical issues are left open.
  * Stale = no update for STALE_DAYS → status:stale label (never auto-closed).
  * Owner = one subscription worker per issue. Existing owner label kept if that
    worker is OK in worker_capacity.py; otherwise routed by worker_capacity.route()
    (implementation areas → codex up to CODEX_CAP share, rest → command-code;
    gemini only when not COOLDOWN; never OpenCode / Pickle / API keys).
  * Work handoff = batches of BATCH issues per (owner, repo, area) written to
    team/backlog/batches/*.md and one inbox line per batch (inbox is the pickup
    queue; issues are the mirror — team/runbooks/DELEGATION-BEST-PRACTICE.md).

  python3 team/scripts/backlog_triage.py fetch            # cache open issues (gh)
  python3 team/scripts/backlog_triage.py plan             # ledger + batches + inbox lines (no GitHub writes)
  python3 team/scripts/backlog_triage.py apply [--limit N]  # labels + duplicate closes, resumable
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker_capacity as wc  # noqa: E402

JST = dt.timezone(dt.timedelta(hours=9))
REPOS = ["Daisuke134/anicca-ops", "Daisuke134/anicca"]
CACHE = Path(os.environ.get("BACKLOG_CACHE", "/workspace/gb96-data"))
STALE_DAYS = 30
BATCH = 25
BATCH_RUNTIME = 50
CODEX_CAP = 0.0  # NO-CODEX-DELEGATION t4761u 2026-12-02 17:06 JST
ROOT = Path(__file__).resolve().parent.parent.parent

AREAS = [  # first match wins; keep the list short (a label used once is not a category)
    ("runtime", r"self-improve|x\d* service: web-research|\[self-heal\]|lm:type:self-heal|bot2bot-lesson"),
    ("clientwork", r"gig|clientwork|client work|fiverr|coconala|upwork|lancers|crowdworks|\bcw\b|contra|legiit|ココナラ"),
    ("model", r"model|manager|bench|eval|train|colab|dataset|\bdata\b|twin|simulation|\bsim\b|causal|psych|persimmon|turing"),
    ("product", r"\bios\b|\bapp\b|landing|product|paywall|onboarding|\bui\b|aso|e2e|maestro|pixelmatch|app store|interactivity|chat ta|living home"),
    ("revenue", r"revenue|x402|sales|pricing|stripe|revenuecat|capafy|superteam|bounty|usdc|売上|payanagent|platform|marketplace"),
    ("growth", r"\bx\b|\bx/|newsletter|growth|marketing|seo|linkedin|tiktok|instagram|note\b|article|viral|distribution|sns"),
    ("applications", r"apply|application|\byc\b|grant|accelerator|hackathon|fellowship|residency|応募|助成"),
    ("research", r"research|paper|survey|mirofish|論文"),
    ("infra", r"infra|railway|deploy|cron|loop|health|ci\b|github action|vm\b|mac mini|box"),
    ("team", r"team|process|rule|delegat|agent|instinct|defaultrule|ルール"),
]
IMPLEMENTATION_AREAS = ["model", "product", "infra"]
MACHINE_FAMILY = re.compile(r"^(self-improve:|x\d* service:|\[self-heal\])", re.I)
OWNER_LABEL = re.compile(r"^owner:")
STATUS_LABEL = re.compile(r"^status:")
AREA_LABEL = re.compile(r"^area:")
LABEL_COLORS = {"area": "1d76db", "owner": "5319e7", "status": "fbca04"}


def now() -> dt.datetime:
    return dt.datetime.now(JST)


def gh(*args: str, check: bool = True, input_: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], text=True, capture_output=True, check=check, input=input_)


def cache_file(repo: str) -> Path:
    return CACHE / f"{repo.split('/')[1]}-open.json"


def fetch(repos: list[str]) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for repo in repos:
        r = gh("issue", "list", "-R", repo, "--state", "open", "--limit", "5000",
               "--json", "number,title,labels,assignees,createdAt,updatedAt")
        cache_file(repo).write_text(r.stdout)
        print(f"{repo}: {len(json.loads(r.stdout))} open")


def area_of(title: str, labels: list[str]) -> str:
    for lab in labels:
        if AREA_LABEL.match(lab):
            return lab.split(":", 1)[1]
    hay = (title + " " + " ".join(labels)).lower()
    for name, pat in AREAS:
        if re.search(pat, hay):
            return name
    return "misc"


def dup_key(title: str) -> str:
    t = re.sub(r"\s+", " ", title.strip().lower())
    if MACHINE_FAMILY.match(t):
        t = re.sub(r"\d+(\.\d+)?", "#", t)
    return t


def plan(repos: list[str], snap: dict) -> list[dict]:
    ok = {r["worker"] for r in snap["workers"] if r["capacity"] == "OK"} - {"codex"}  # NO-CODEX-DELEGATION t4761u
    rows: list[dict] = []
    for repo in repos:
        issues = json.loads(cache_file(repo).read_text())
        groups: dict[str, list[dict]] = collections.defaultdict(list)
        for i in issues:
            groups[dup_key(i["title"])].append(i)
        canon = {}
        for key, items in groups.items():
            items.sort(key=lambda x: x["number"], reverse=True)
            for it in items:
                canon[it["number"]] = items[0]["number"]
        for i in issues:
            labels = [l["name"] for l in i["labels"]]
            upd = dt.datetime.fromisoformat(i["updatedAt"].replace("Z", "+00:00"))
            stale = (now() - upd).days >= STALE_DAYS
            cur_owner = next((l.split(":", 1)[1] for l in labels if OWNER_LABEL.match(l)), None)
            cur_status = next((l.split(":", 1)[1] for l in labels if STATUS_LABEL.match(l)), None)
            c = canon[i["number"]]
            rows.append({
                "repo": repo, "number": i["number"], "title": i["title"],
                "area": area_of(i["title"], labels),
                "dup_of": c if c != i["number"] else None,
                "stale": stale, "updated": i["updatedAt"][:10],
                "prior_owner": cur_owner or "", "prior_status": cur_status or "",
                "labels_before": labels,
            })
    # owners
    open_rows = [r for r in rows if not r["dup_of"]]
    codex_budget = int(CODEX_CAP * len(open_rows)) if False else 0  # codex never receives work
    for r in open_rows:
        if r["prior_owner"] in ok:
            r["owner"] = r["prior_owner"]
            if r["owner"] == "codex":
                codex_budget -= 1
    for area in IMPLEMENTATION_AREAS:
        for r in sorted((x for x in open_rows if "owner" not in x and x["area"] == area),
                        key=lambda x: (x["stale"], -x["number"])):
            kind = "model" if area == "model" else "implementation"
            w = wc.route(kind, snap)
            if w == "codex" and codex_budget <= 0:
                w = next((x for x in wc.PREFERENCE["default"] if x in ok and x != "codex"), None)
            if w == "codex":
                codex_budget -= 1
            r["owner"] = w or "gemini"  # command-code COOLDOWN to 12/05: never default to it
    for r in open_rows:
        if "owner" not in r:
            w = wc.route("default", snap)
            r["owner"] = w if w and w != "codex" else "gemini"
    for r in rows:
        if r["dup_of"]:
            r["owner"], r["status"] = "", "duplicate"
        else:
            if r["prior_status"] in ("doing", "blocked"):
                r["status"] = r["prior_status"]
            else:
                r["status"] = "stale" if r["stale"] else "todo"
        new = [l for l in r["labels_before"]
               if not (OWNER_LABEL.match(l) or STATUS_LABEL.match(l) or AREA_LABEL.match(l))]
        if r["dup_of"]:
            new += ["duplicate", "status:duplicate", f"area:{r['area']}"]
        else:
            new += [f"area:{r['area']}", f"owner:{r['owner']}", f"status:{r['status']}"]
        r["labels_after"] = sorted(set(new))
    return rows


def short(repo: str) -> str:
    return {"Daisuke134/anicca-ops": "OPS", "Daisuke134/anicca": "APP"}[repo]


def write_plan(rows: list[dict], stamp: str, tid_prefix: str) -> dict:
    bdir = ROOT / "team/backlog/batches"
    bdir.mkdir(parents=True, exist_ok=True)
    led = ROOT / f"team/backlog/triage-ledger-{stamp}.csv"
    with led.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "number", "area", "owner", "status", "dup_of", "stale", "updated",
                    "prior_owner", "prior_status", "batch", "title"])
        groups: dict[tuple, list[dict]] = collections.defaultdict(list)
        for r in rows:
            if not r["dup_of"]:
                groups[(r["owner"], r["repo"], r["area"])].append(r)
        batches = []
        for (owner, repo, area), items in sorted(groups.items()):
            items.sort(key=lambda x: (x["stale"], -x["number"]))  # freshest first
            size = BATCH_RUNTIME if area == "runtime" else BATCH
            for n in range(0, len(items), size):
                chunk = items[n:n + size]
                bid = f"{tid_prefix}-BL-{short(repo)}-{area.upper()}-{n // size + 1:02d}"
                for it in chunk:
                    it["batch"] = bid
                batches.append({"id": bid, "owner": owner, "repo": repo, "area": area, "issues": chunk})
                lines = [f"# {bid} — {repo} area:{area} owner:@{owner} ({len(chunk)} issues)", "",
                         "Deadline: NOW (start on the next 5-minute loop; first result 30–60 min).",
                         "Source of truth for pickup: your inbox line. These issues are the mirror.", "",
                         "For each issue, in order:",
                         "1. `gh issue view N -R REPO` and read it in full; check main for evidence it is already done (commit, file, URL).",
                         "2. Done → close with a comment citing the evidence (`gh issue close N -R REPO --comment \"Done: <commit/file/url>\"`).",
                         "3. Still valid and doable in ≤30 min → do it, push, close with the commit SHA.",
                         "4. Still valid but bigger → `gh issue edit N -R REPO --remove-label status:todo,status:stale --add-label status:doing` and add a one-line next step comment; append a `- [ ]` line for it to your own inbox.",
                         "5. Obsolete (feature removed, generator stopped, link dead) → close as not planned with the reason.",
                         "Never delete issues. Never use API keys. If you hit a usage limit, stop and leave the rest unclaimed.",
                         "Receipt: team/backlog/receipts/" + bid + ".md with one row per issue (number, action, evidence).", "",
                         "| # | stale | title |", "|---|---|---|"]
                for it in chunk:
                    t = it["title"].replace("|", "/")[:110]
                    lines.append(f"| {it['repo'].split('/')[1]}#{it['number']} | {'Y' if it['stale'] else ''} | {t} |")
                (bdir / f"{bid}.md").write_text("\n".join(lines) + "\n")
        for r in rows:
            w.writerow([r["repo"], r["number"], r["area"], r["owner"], r["status"], r["dup_of"] or "",
                        "Y" if r["stale"] else "", r["updated"], r["prior_owner"], r["prior_status"],
                        r.get("batch", ""), r["title"][:140]])
    return {"ledger": str(led.relative_to(ROOT)), "batches": batches}


def inbox_lines(batches: list[dict]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = collections.defaultdict(list)
    for b in batches:
        out[b["owner"]].append(
            f"- [ ] @{b['owner']} {b['id']}: (deadline NOW, GB-96 backlog) Work batch "
            f"`team/backlog/batches/{b['id']}.md` — {len(b['issues'])} open issues in {b['repo']} area:{b['area']}. "
            f"Close with evidence / do / mark status:doing per the batch file. "
            f"Acceptance: receipt team/backlog/receipts/{b['id']}.md, every issue in it has an action.")
    return out


def ensure_labels(repo: str, labels: set[str]) -> None:
    out = gh("label", "list", "-R", repo, "--limit", "500", "--json", "name").stdout
    have = {x["name"] for x in json.loads(out or "[]")}
    for lab in sorted(labels - have):
        color = LABEL_COLORS.get(lab.split(":")[0], "cccccc")
        gh("label", "create", lab, "-R", repo, "--color", color, check=False)


def apply(rows: list[dict], limit: int | None, sleep: float) -> dict:
    done_path = CACHE / "applied.txt"
    done = set(done_path.read_text().split()) if done_path.exists() else set()
    for repo in {r["repo"] for r in rows}:
        ensure_labels(repo, {l for r in rows if r["repo"] == repo for l in r["labels_after"]})
    # real tasks first, then machine families, duplicates last
    order = sorted(rows, key=lambda r: (bool(r["dup_of"]), r["area"] == "runtime", r["repo"] != REPOS[0], -r["number"]))
    stats = collections.Counter()
    n = 0
    with done_path.open("a") as log:
        for r in order:
            key = f"{r['repo']}#{r['number']}"
            if key in done:
                continue
            if limit is not None and n >= limit:
                break
            body = {"labels": r["labels_after"]}
            if r["dup_of"]:
                body.update({"state": "closed", "state_reason": "duplicate"})
            for attempt in range(6):
                p = gh("api", "-X", "PATCH", f"repos/{r['repo']}/issues/{r['number']}", "--input", "-",
                       check=False, input_=json.dumps(body))
                if p.returncode == 0:
                    break
                err = p.stderr + p.stdout
                if "state_reason" in err and r["dup_of"] and body.get("state_reason") == "duplicate":
                    body["state_reason"] = "not_planned"
                    continue
                wait = 60 * (attempt + 1) if ("rate limit" in err.lower() or "403" in err or "429" in err) else 5
                print(f"retry {key} in {wait}s: {err.strip()[:160]}", flush=True)
                time.sleep(wait)
            else:
                stats["failed"] += 1
                continue
            stats["closed_duplicate" if r["dup_of"] else "labelled"] += 1
            log.write(key + "\n")
            log.flush()
            n += 1
            if n % 100 == 0:
                print(f"{now():%H:%M} applied {n} {dict(stats)}", flush=True)
            time.sleep(sleep)
    return dict(stats)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["fetch", "plan", "apply"])
    ap.add_argument("--repos", default=",".join(REPOS))
    ap.add_argument("--tid-prefix", default=None, help="task id prefix, default TMMDD-HHMM")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--sleep", type=float, default=1.0)
    a = ap.parse_args(argv)
    repos = a.repos.split(",")
    if a.cmd == "fetch":
        fetch(repos)
        return 0
    snap = wc.snapshot()
    rows = plan(repos, snap)
    plan_path = CACHE / "plan.json"
    if a.cmd == "plan":
        stamp = now().strftime("%Y-%m-%d")
        res = write_plan(rows, stamp, a.tid_prefix or now().strftime("T%m%d-%H%M"))
        plan_path.write_text(json.dumps(rows, ensure_ascii=False))
        lines = inbox_lines(res["batches"])
        (CACHE / "inbox-lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1))
        summ = {
            "open_before": {r: sum(1 for x in rows if x["repo"] == r) for r in repos},
            "duplicates_to_close": {r: sum(1 for x in rows if x["repo"] == r and x["dup_of"]) for r in repos},
            "stale_open": sum(1 for x in rows if x["stale"] and not x["dup_of"]),
            "owners": dict(collections.Counter(x["owner"] for x in rows if not x["dup_of"])),
            "areas": dict(collections.Counter(x["area"] for x in rows if not x["dup_of"])),
            "batches": dict(collections.Counter(b["owner"] for b in res["batches"])),
            "ledger": res["ledger"],
        }
        (ROOT / "team/backlog/triage-summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(summ, ensure_ascii=False, indent=2))
        return 0
    rows = json.loads(plan_path.read_text())  # apply exactly what was planned and committed
    print(json.dumps(apply(rows, a.limit, a.sleep)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
