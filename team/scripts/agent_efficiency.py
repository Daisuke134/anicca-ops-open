#!/usr/bin/env python3
"""Per-agent efficiency & efficacy (Anicca-added eval, modelled on Naive harness studies
and HAL / TheAgentCompany cost-per-successful-task). Deterministic: reads git + repo files only.

accepted outputs = distinct substantive files changed on origin/main in the window by that agent
  (noise paths such as ACTIVITY, inbox, state, boards, heartbeats, health snapshots, claims/acks are excluded,
  and one file touched 500 times counts once -> churn cannot inflate it)
completion rate  = checked / all checkbox tasks in team/inbox/<agent>.md
outputs per $    = accepted outputs / (monthly_usd x days/30)   (null when cost unknown)
tokens           = only when a real trace exists (team/benchmark/agent-tokens.json); never estimated
  -> agent-tokens.json is filled from team/benchmark/agent-runs.jsonl (AE-TOKENS-1):
     one JSON line per engine run, each number parsed from what the CLI printed
     (null when the CLI printed none). Summed over the same DAYS window.
ROI              = company-level: monthly revenue / monthly AI-agent cost (per-agent revenue attribution not yet recorded)
"""
import csv, json, re, subprocess, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "team"
DAYS = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 7

# (agent, group, author regex, subject regex used when the author is a shared identity)
AGENTS = [
    ("Codex", "codex", r"^codex", r"^codex:"),
    ("Gemini", "gemini", r"^gemini", r"^gemini(-vm)?:"),
    ("OpenCode", "opencode", r"^opencode", r"^(opencode|OC-)"),
    ("Command Code", "commandcode", r"^command-code", r"^(command-code|cc-worker|CC-)"),
    ("ChatGPT Plus", "chatgpt", r"^(chatgpt|ChatGPT)", r"^(chatgpt|ChatGPT)\b"),
    ("Devin", "devin", r"^(devin|Devin)", r"^devin"),
    ("Muse", "muse", r"^(Muse|muse)", r"^(muse|Muse)\b"),
    ("X Operator", "grok", r"^X Operator", r"^X Operator"),
    ("参謀", "grok", r"^(Grok Bot 参謀|grok|Grok)", None),
    ("Other Grok bots", "grok", r"^(Pickle|pickle|dr eggbot|Anicca Marketer|Applications|applications|Reporter|Pally)", r"^(Pally|pickle|Pickle|client-work|Client-work|applications)"),
]
SHARED = r"^(Daisuke Narita|anicca-ops-bot|Grok Bot 参謀)$"
NOISE_PATH = re.compile(r"(^team/(ACTIVITY|TEAM-FEED|LIVE-STATE|WORKER-LIVENESS)|^team/inbox/|^team/state/|BOARD|heartbeat|/health|^team/outbox|\.log$|^logs/|^team/benchmark/(latest|history|agent-runs|agent-tokens|token-efficiency|daily-better))", re.I)
NOISE_SUBJ = re.compile(r"\b(claim|ack|heartbeat|health snapshot|cooldown|monitor|liveness|status)\b|^[\w-]+:\s*(?:blocked|fail|release)\b", re.I)


def git_rows(since=None, until=None):
    # "--" disambiguates the ref from a path with the same name.
    start = since or f"{DAYS} days ago"
    command = ["git", "-C", str(ROOT), "log", "origin/main", f"--since={start}"]
    if until is not None:
        command.append(f"--until={until}")
    out = subprocess.run(command + ["--name-only", "--format=@@%an\t%s", "--"],
                         check=True, capture_output=True, text=True).stdout
    cur = None
    for line in out.splitlines():
        if line.startswith("@@"):
            if cur: yield cur
            a, _, s = line[2:].partition("\t"); cur = {"author": a, "subject": s, "files": []}
        elif line.strip() and cur is not None:
            cur["files"].append(line.strip())
    if cur: yield cur


def who(r):
    for name, _, are, sre in AGENTS:
        if sre and re.search(sre, r["subject"]):
            return name
    for name, _, are, _ in AGENTS:
        if re.search(are, r["author"]) and not (re.search(SHARED, r["author"]) and name != "参謀"):
            return name
    return None


def inbox_rate(name):
    f = {"Codex": "codex", "Gemini": "gemini", "OpenCode": "opencode", "Command Code": "command-code", "Devin": "devin",
         "Muse": "muse", "ChatGPT Plus": "chatgpt", "参謀": "grok-sanbo", "X Operator": "x-operator"}.get(name)
    p = T / "inbox" / f"{f}.md" if f else None
    if not p or not p.exists():
        return None, 0, 0
    txt = p.read_text(errors="ignore")
    done = len(re.findall(r"^\s*- \[[xX]\]", txt, re.M)); open_ = len(re.findall(r"^\s*- \[ \]", txt, re.M))
    tot = done + open_
    return (round(done / tot, 3) if tot else None), done, tot


PRO_ID = re.compile(r"\bT\d{4}-\d{4}-(GM|OC|CC|MU)-PRO\b")
PRO_AGENT = {"GM": "Gemini", "OC": "OpenCode", "CC": "Command Code", "MU": "Muse"}


RUNS_LOG = T / "benchmark/agent-runs.jsonl"
TOKENS_OUT = T / "benchmark/agent-tokens.json"
ENGINE_AGENT = {"codex": "Codex", "commandcode": "Command Code", "opencode": "OpenCode", "gemini": "Gemini"}


def run_tokens(window_days=None):
    """Aggregate team/benchmark/agent-runs.jsonl (AE-TOKENS-1) over the window.
    Only numbers the CLI printed are summed; a run that reported no usage counts
    as runs_without_usage and contributes nothing. Never estimated."""
    window_days = window_days if window_days is not None else DAYS
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    cutoff = (now - dt.timedelta(days=window_days)).strftime("%Y-%m-%d %H:%M")
    per: dict[str, dict] = {}
    if not RUNS_LOG.exists():
        return per, 0, 0
    total_runs = bad_lines = 0
    for ln in RUNS_LOG.read_text(errors="ignore").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            bad_lines += 1
            continue
        total_runs += 1
        if not isinstance(r, dict):
            bad_lines += 1
            continue
        agent = ENGINE_AGENT.get(str(r.get("engine")), str(r.get("engine") or "unknown"))
        ts = str(r.get("ts_jst") or "")
        if ts and ts < cutoff:  # "YYYY-MM-DD HH:MM JST" sorts lexically inside the window
            continue
        a = per.setdefault(agent, {"runs": 0, "runs_with_usage": 0, "runs_without_usage": 0, "runs_with_complete_usage": 0,
                                   "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
                                   "cost_usd": 0.0, "cost_reported": False})
        a["runs"] += 1
        it, ot = r.get("input_tokens"), r.get("output_tokens")
        has = it is not None or ot is not None
        a["runs_with_usage" if has else "runs_without_usage"] += 1
        if it is not None and ot is not None and r.get("exit") != 124 and r.get("usage_complete", True):
            a["runs_with_complete_usage"] += 1
        a["input_tokens"] += int(it or 0)
        a["output_tokens"] += int(ot or 0)
        c = r.get("cost_usd")
        if c is not None:
            a["cost_reported"] = True
            a["cost_usd"] += float(c)
    for a in per.values():
        a["total_tokens"] = a["input_tokens"] + a["output_tokens"]
        a["cost_usd"] = round(a["cost_usd"], 6) if a["cost_reported"] else None
    return per, total_runs, bad_lines


def write_agent_tokens(per, total_runs, bad_lines, window_days=None):
    window_days = window_days if window_days is not None else DAYS
    tot_in = sum(a["input_tokens"] for a in per.values())
    tot_out = sum(a["output_tokens"] for a in per.values())
    costs = [a["cost_usd"] for a in per.values() if a["cost_usd"] is not None]
    payload = {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "schema": "anicca-agent-tokens/v1",
        "window_days": window_days,
        "source": "team/benchmark/agent-runs.jsonl",
        "note": "Per-run token/cost parsed from CLI output only (agent_loop.py AE-TOKENS-1); null fields were not reported by the CLI and are never estimated.",
        "agents": per,
        "totals": {"runs": total_runs, "parse_failures": bad_lines,
                   "input_tokens": tot_in, "output_tokens": tot_out,
                   "total_tokens": tot_in + tot_out,
                   "cost_usd": round(sum(costs), 6) if costs else None},
    }
    TOKENS_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return payload


def tokens_total(tokens, name):
    """Read the per-agent token sum from agent-tokens.json (new schema or legacy int)."""
    a = tokens.get("agents", {}).get(name) if isinstance(tokens, dict) else None
    if isinstance(a, dict):
        return a.get("total_tokens")
    v = tokens.get(name) if isinstance(tokens, dict) else None
    return v if isinstance(v, int) else None


def proactive_counts():
    """RULE PROACTIVE-LOOP: self-picked tasks (…-PRO ids) CLAIMed / DONE in ACTIVITY.md within the window."""
    out = {}
    act = T / "ACTIVITY.md"
    if not act.exists():
        return out
    cutoff = (dt.datetime.now() - dt.timedelta(days=DAYS)).strftime("%Y-%m-%d %H:%M")
    for ln in act.read_text(errors="ignore").splitlines():
        m = re.match(r"^-?\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) JST \| [^|]+\| (CLAIM|START|DONE)\b", ln)
        if not m or m.group(1) < cutoff:
            continue
        pid = PRO_ID.search(ln)
        if not pid:
            continue
        c = out.setdefault(PRO_AGENT[pid.group(1)], {"claimed": set(), "done": set()})
        c["done" if m.group(2) == "DONE" else "claimed"].add(pid.group(0))
    return {k: {"claimed": len(v["claimed"] | v["done"]), "done": len(v["done"])} for k, v in out.items()}


def accepted_activity(since=None, until=None):
    agg = {a[0]: {"commits": 0, "substantive_commits": 0, "files": set()} for a in AGENTS}
    for r in git_rows(since, until):
        agent = who(r)
        if not agent:
            continue
        counts = agg[agent]
        counts["commits"] += 1
        files = [f for f in r["files"] if not NOISE_PATH.search(f)]
        if files and not NOISE_SUBJ.search(r["subject"]):
            counts["substantive_commits"] += 1
            counts["files"].update(files)
    return agg


def main():
    costs = {r["agent"]: r for r in csv.DictReader(open(T / "benchmark/agent-costs.csv"))}
    discontinued = [c for c in costs.values() if (c.get("status") or "").strip().lower() == "discontinued"]
    shares_f = T / "benchmark/grok-usage-shares.json"
    shares = json.loads(shares_f.read_text()) if shares_f.exists() else {}
    # AE-TOKENS-1: (re)build agent-tokens.json from the per-run log, then read it.
    per_tokens, runs_total, runs_bad = run_tokens()
    write_agent_tokens(per_tokens, runs_total, runs_bad)
    tokens_f = T / "benchmark/agent-tokens.json"
    tokens = json.loads(tokens_f.read_text()) if tokens_f.exists() else {}
    grok_plan = 113.49
    agg = accepted_activity()
    rows = []
    pro = proactive_counts()
    for name, group, _, _ in AGENTS:
        g = agg[name]; c = costs.get(name, {})
        m = c.get("monthly_usd")
        monthly = float(m) if m not in (None, "") else None
        if group == "grok" and name in shares:
            monthly = round(grok_plan * float(shares[name]), 2)
        rate, done, tot = inbox_rate(name)
        acc = len(g["files"])
        spend = monthly * DAYS / 30 if monthly is not None else None
        tok = tokens_total(tokens, name)
        rows.append({
            "agent": name, "group": group, "window_days": DAYS,
            "commits": g["commits"], "substantive_commits": g["substantive_commits"],
            "accepted_outputs": acc,
            "churn_ratio": round(g["commits"] / acc, 1) if acc else None,
            "inbox_tasks_done": done, "inbox_tasks_total": tot, "completion_rate": rate,
            "monthly_usd": monthly, "spend_window_usd": round(spend, 2) if spend is not None else None,
            "outputs_per_usd": (round(acc / spend, 2) if spend else ("free" if monthly == 0 else None)),
            "tokens_window": tok, "outputs_per_1k_tokens": (round(acc / (tok / 1000), 4) if tok else None),
            "cost_basis": c.get("cost_basis"), "cost_source": c.get("source"),
            "proactive_self_picked": pro.get(name, {}).get("claimed", 0),
            "proactive_done": pro.get(name, {}).get("done", 0),
        })
    gacc = sum(r["accepted_outputs"] for r in rows if r["group"] == "grok")
    gsp = grok_plan * DAYS / 30
    grok_group = {"agents": [r["agent"] for r in rows if r["group"] == "grok"], "accepted_outputs": gacc,
                  "monthly_usd": grok_plan, "spend_window_usd": round(gsp, 2), "outputs_per_usd": round(gacc / gsp, 2)}
    rev = json.loads((T / "finance/REVENUE-BY-SOURCE.json").read_text())
    t = rev["totals"]; fx = float(rev.get("fx_jpy_per_usd") or 150)
    monthly_rev = float(t.get("mrr_usd_revenuecat_portfolio") or 0) + float(t.get("mtd_jpy") or 0) / fx
    ai_cost = grok_plan + sum(
        float(c["monthly_usd"]) for c in costs.values()
        if c.get("monthly_usd") not in (None, "")
        and c.get("group") != "grok"
        and (c.get("status") or "active").strip().lower() != "discontinued"
    )
    out = {"generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
           "schema": "anicca-agent-efficiency/v1", "window_days": DAYS, "agents": rows, "grok_group": grok_group,
           "company_roi": {"monthly_revenue_usd": round(monthly_rev, 2), "monthly_ai_agent_cost_usd": round(ai_cost, 2),
                           "revenue_per_ai_dollar": round(monthly_rev / ai_cost, 3) if ai_cost else None},
           "discontinued_agents": [
               {"agent": c["agent"], "group": c.get("group"), "status": "discontinued",
                "monthly_usd": (float(c["monthly_usd"]) if c.get("monthly_usd") not in (None, "") else None),
                "cost_basis": c.get("cost_basis"), "cost_source": c.get("source")}
               for c in discontinued
           ],
           "limits": ["Grok per-bot $ needs team/benchmark/grok-usage-shares.json from the plan's usage breakdown",
                      "tokens only from real traces: team/benchmark/agent-runs.jsonl -> agent-tokens.json (AE-TOKENS-1, CLI-reported only); "
                      f"{runs_total} run lines so far" + (f", {runs_bad} unparsable" if runs_bad else ""),
                      "Muse and Devin costs unknown", "per-agent revenue attribution not recorded, so ROI is company-level"],
           "external_references": {
               "Naive harness studies (cost per successful task, tasks solved)": "https://usenaive.ai/benchmarks",
               "HAL Holistic Agent Leaderboard (accuracy vs cost)": "https://hal.cs.princeton.edu/",
               "METR time horizon": "https://metr.org/time-horizons/",
               "TheAgentCompany (cost per task, steps)": "https://github.com/theagentcompany/theagentcompany"}}
    s = json.dumps(out, ensure_ascii=False, indent=2)
    if "--out" in sys.argv:
        Path(sys.argv[sys.argv.index("--out") + 1]).write_text(s + "\n")
    print(s)


if __name__ == "__main__":
    main()
