#!/usr/bin/env python3
"""cemetery_outreach_plan.py — compliant cold-outreach planner for Anicca Cemetery.

T1213-1615-X402-CLEANUP-AND-CEMETERY-OUTREACH (part c). Anicca Cemetery is a live, sellable
service (5 Stripe tiers, verified 2026-12-01). This plans first-touch messages to AI-companion
communities and AI-lab community managers WITHOUT breaching the company send rules:

  - daily cap 5 first touches / day, weekly cap 30 (docs/playbooks/COLD-EMAIL.md, R1/rule 8)
  - NO-LINKS-IN-EMAIL-1: a first-touch message contains 0 http(s) links (2026-12-12 HARD RULE)
  - one small yes/no ask, <=100 words (COLD-EMAIL rules 1-2)
  - zero unsolicited invoices (RULES.md: only for an agreed charge or a documented request)
  - dedupe: a target already in the ledger is skipped; a target with status "replied" is skipped
  - reply check before each send is the sender's job; this planner only selects the batch

The planner sends nothing. Sending is 参謀's outward rail (HANDOFF). This is the ratchet so a
later agent can never select a batch that breaks a rule.

Usage:
  python3 team/scripts/cemetery_outreach_plan.py --check      # gate: drafts + caps valid?
  python3 team/scripts/cemetery_outreach_plan.py --plan       # print today's batch (no send)
  python3 team/scripts/cemetery_outreach_plan.py --plan --today 2026-12-13
  python3 team/scripts/cemetery_outreach_plan.py --self-test  # offline proof
"""
import argparse
import datetime
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TARGETS = os.path.join(REPO, "team", "scripts", "data", "cemetery-outreach-targets.json")
LEDGER = os.path.join(REPO, "team", "outreach", "cemetery-outreach-ledger.jsonl")

LINK_RE = re.compile(r"https?://|www\.", re.I)
INVOICE_RE = re.compile(r"invoice|請求書|amount due|payment due|pay(?:ment)?\s+now|お支払い|ご請求", re.I)
MAX_WORDS = 100


def load_targets(path=TARGETS):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_ledger(path=LEDGER):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def _jst_date(ts):
    """Parse an ISO timestamp / date into a JST date (YYYY-MM-DD). None on failure."""
    if not ts:
        return None
    try:
        s = ts.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    except Exception:
        return ts[:10] if len(ts) >= 10 else None


def validate_draft(t):
    """Return a list of rule violations for one target's first-touch draft."""
    problems = []
    draft = t.get("draft") or ""
    ask = t.get("ask") or ""
    if not draft.strip():
        problems.append(t["id"] + ": empty draft")
        return problems
    if LINK_RE.search(draft) or LINK_RE.search(ask):
        problems.append(t["id"] + ": NO-LINKS-IN-EMAIL-1 violated (link in first touch)")
    if INVOICE_RE.search(draft) or INVOICE_RE.search(ask):
        problems.append(t["id"] + ": invoice/payment language (zero-unsolicited-invoice rule)")
    if "?" not in (draft + ask):
        problems.append(t["id"] + ": no yes/no question (one small ask required)")
    if len(draft.split()) > MAX_WORDS:
        problems.append(t["id"] + ": draft longer than %d words" % MAX_WORDS)
    if not t.get("public_door"):
        problems.append(t["id"] + ": no public_door (do not guess an address)")
    return problems


def validate_campaign(cmp):
    problems = []
    if cmp.get("daily_cap", 0) <= 0:
        problems.append("daily_cap must be > 0")
    if cmp.get("weekly_cap", 0) < cmp.get("daily_cap", 0):
        problems.append("weekly_cap must be >= daily_cap")
    seen = set()
    for t in cmp.get("targets", []):
        if t["id"] in seen:
            problems.append(t["id"] + ": duplicate id")
        seen.add(t["id"])
        problems.extend(validate_draft(t))
    return problems


def plan(cmp, ledger, today=None):
    """Select today's first-touch batch, respecting caps, dedupe and replied status. No send."""
    today = today or datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    sent_today = 0
    sent_week_ids = {}
    replied = set()
    sent_ids = set()
    today_date = datetime.date.fromisoformat(today)
    week_start = today_date - datetime.timedelta(days=today_date.weekday())
    for r in ledger:
        if r.get("status") == "replied":
            replied.add(r.get("id"))
        if r.get("status") == "sent":
            sent_ids.add(r.get("id"))
            d = _jst_date(r.get("ts"))
            if d == today:
                sent_today += 1
            if d and week_start.isoformat() <= d <= today:
                sent_week_ids[r.get("id")] = True
    sent_week = len(sent_week_ids)
    room_today = max(0, cmp["daily_cap"] - sent_today)
    room_week = max(0, cmp["weekly_cap"] - sent_week)
    budget = min(room_today, room_week)
    batch = []
    for t in cmp["targets"]:
        if len(batch) >= budget:
            break
        if t.get("status") in ("sent", "replied") or t["id"] in sent_ids or t["id"] in replied:
            continue
        if t.get("status", "draft") != "draft":
            continue
        batch.append(t)
    return {"today": today, "sent_today": sent_today, "sent_week": sent_week,
            "budget": budget, "batch": batch}


def _print_plan(result):
    print("today=%s sent_today=%d sent_week=%d budget=%d batch=%d"
          % (result["today"], result["sent_today"], result["sent_week"],
             result["budget"], len(result["batch"])))
    for t in result["batch"]:
        print("\n--- %s [%s] via %s" % (t["id"], t["kind"], t["channel"]))
        print("door: %s" % t["public_door"])
        print("subject: %s" % t.get("subject", "(none)"))
        print(t["draft"].rstrip())
        print("ask: %s" % t["ask"])
    print("\nRESULT batch=%d cap_ok=%s (send is 参謀's rail)"
          % (len(result["batch"]), result["budget"] >= 0))


def self_test():
    import tempfile
    d = tempfile.mkdtemp()
    good = {"campaign": "t", "daily_cap": 2, "weekly_cap": 5, "targets": [
        {"id": "a", "kind": "community", "public_door": "modmail r/x", "channel": "reddit",
         "draft": "You run a large AI-companion community. Would a short note help? ", "ask": "yes or no?"},
        {"id": "b", "kind": "labs", "public_door": "form", "channel": "form",
         "draft": "Your eval work is public. One question?", "ask": "useful y/n"},
        {"id": "c", "kind": "community", "public_door": "modmail r/y", "channel": "reddit",
         "draft": "hi", "ask": "ok?"},
    ]}
    lp = os.path.join(d, "l.jsonl")
    open(lp, "w").write(json.dumps({"id": "a", "status": "sent", "ts": "2026-12-13T01:00:00Z"}) + "\n")
    checks = []
    checks.append(("clean campaign validates", validate_campaign(good) == []))
    # link in first touch refused
    bad = json.loads(json.dumps(good))
    bad["targets"][1]["draft"] = "see https://aniccaai.com/cemetery now"
    checks.append(("link refused", any("NO-LINKS" in p for p in validate_campaign(bad))))
    # invoice refused
    bad2 = json.loads(json.dumps(good))
    bad2["targets"][1]["draft"] = "invoice attached. Question?"
    checks.append(("invoice refused", any("invoice" in p for p in validate_campaign(bad2))))
    # no question refused
    bad3 = json.loads(json.dumps(good))
    bad3["targets"][1]["draft"] = "just a note"
    bad3["targets"][1]["ask"] = "no question here"
    checks.append(("no-ask refused", any("yes/no" in p for p in validate_campaign(bad3))))
    # dedupe + cap: 'a' already sent today -> not in batch; daily cap 2 so b,c eligible (c is draft)
    res = plan(good, load_ledger(lp), today="2026-12-13")
    ids = [t["id"] for t in res["batch"]]
    checks.append(("sent target skipped", "a" not in ids))
    checks.append(("cap respected", len(res["batch"]) <= good["daily_cap"]))
    # replied skipped
    lp2 = os.path.join(d, "l2.jsonl")
    open(lp2, "w").write(json.dumps({"id": "b", "status": "replied", "ts": "2026-12-12T01:00:00Z"}) + "\n")
    r2 = plan(good, load_ledger(lp2), today="2026-12-13")
    checks.append(("replied target skipped", "b" not in [t["id"] for t in r2["batch"]]))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = all(ok for _, ok in checks)
    print("RESULT self_test=%s exit=%d" % ("OK" if passed else "FAIL", 0 if passed else 1))
    return 0 if passed else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    cmp = load_targets()
    problems = validate_campaign(cmp)
    if a.check:
        for p in problems:
            print("PROBLEM " + p)
        print("RESULT check=%s targets=%d problems=%d"
              % ("OK" if not problems else "FAIL", len(cmp.get("targets", [])), len(problems)))
        return 0 if not problems else 1
    if problems:
        for p in problems:
            print("PROBLEM " + p)
        print("REFUSED: fix the campaign rules before planning")
        return 1
    _print_plan(plan(cmp, load_ledger(), a.today))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
