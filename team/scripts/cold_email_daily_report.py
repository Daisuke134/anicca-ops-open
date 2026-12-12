#!/usr/bin/env python3
"""cold_email_daily_report.py - daily due list + calibration report for the cold-email eval loop.

Runs the cold-email eval loop's due() and calib() over team/data/cold-email-interventions.jsonl and writes:
  team/state/COLD-EMAIL-EVAL.md            stable report, regenerated each run
  team/state/cold-email-eval-history.csv   one row per JST day (idempotent), so the loop is a measured series

It lists the rows that need a +4d / +14d resolve now, and prints Brier (reply, meeting) plus reply rate by
link_count (and link-free context: template_family, mail_host). It NEVER sends email. The resolve step reads the
sent inbox for a reply, then runs:
  python3 team/scripts/cold_email_eval_loop.py resolve --email-id <id> --outcome <outcome>

Zero-LLM, stdlib only, no network.
  python3 team/scripts/cold_email_daily_report.py            # write the report + today's history row
  python3 team/scripts/cold_email_daily_report.py --json     # print the data, write nothing
  python3 team/scripts/cold_email_daily_report.py --selftest  # offline end-to-end check (exit 0 = pass)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cold_email_eval_loop as ce  # noqa: E402

TEAM = os.path.dirname(HERE)
STATE = os.path.join(TEAM, "state")
MD = os.path.join(STATE, "COLD-EMAIL-EVAL.md")
CSV = os.path.join(STATE, "cold-email-eval-history.csv")
CSV_COLS = ["date", "rows_total", "finalized_scored", "pending_or_open", "due_count",
            "brier_reply", "brier_meeting", "reply_rate_link0", "reply_rate_link1", "reply_rate_link2plus"]

OUTCOME_HINT = ("replied_positive|replied_neutral|replied_negative|meeting_booked|bounced|no_reply_4d|no_reply_14d")


def build(rows_path: str | None = None, now: dt.datetime | None = None) -> dict:
    rows = ce.load(ce.Path(rows_path) if rows_path else ce.ROWS)
    now = now or dt.datetime.now(ce.JST)
    due = ce.due(rows, now)
    report = ce.calib(rows)
    return {"generated_at": now.strftime(ce.FMT), "date": now.strftime("%Y-%m-%d"),
            "rows_path": os.path.relpath(rows_path or ce.ROWS, os.path.dirname(TEAM)),
            "due": due, "report": report}


def _rate(cell) -> str:
    return "n/a" if cell is None else f"{cell:.4f}"


def render_markdown(d: dict) -> str:
    r = d["report"]
    L = [f"# Cold-email eval report - {d['date']} JST", "",
         f"Generated {d['generated_at']} by `team/scripts/cold_email_daily_report.py` over `{d['rows_path']}`. "
         f"Never sends email; the resolve step reads the sent inbox and runs `cold_email_eval_loop.py resolve`.", ""]
    L += ["## Due now (+4d / +14d resolve)", ""]
    if d["due"]:
        L += ["| id | domain | age_days | needs |", "|---|---|---|---|"]
        for x in d["due"]:
            L.append(f"| {x['id']} | {x['domain']} | {x['age_days']} | {x['needs']} |")
        L += ["", "Resolve each: read the sent inbox for a reply, then run "
              "`python3 team/scripts/cold_email_eval_loop.py resolve --email-id <id> --outcome "
              f"{OUTCOME_HINT}`."]
    else:
        L.append("None due now.")
    L += ["", "## Calibration", "",
          f"- rows_total: {r['rows_total']}",
          f"- finalized_scored: {r['finalized_scored']} (reply + meeting Brier computed over these)",
          f"- pending_or_open: {r['pending_or_open']}",
          f"- bounced: {r['bounced']}",
          f"- Brier (reply): {_rate(r['brier_reply'])}   baseline constant-rate p(1-p): {_rate(r['brier_reply_baseline_constant_rate'])}",
          f"- Brier (meeting): {_rate(r['brier_meeting'])}", ""]
    L += ["### Reply rate by link_count (the hypothesis this loop tests)", ""]
    by_link = r["reply_rate_by_link_count"]
    if by_link:
        L += ["| link_count | n | replied | reply_rate |", "|---|---|---|---|"]
        for k in ("0", "1", "2+"):
            if k in by_link:
                c = by_link[k]
                L.append(f"| {k} | {c['n']} | {c['replied']} | {c['reply_rate']} |")
    else:
        L.append("No finalized rows yet, so no bucket has a measured reply rate.")
    L += ["", f"Note: {r['note']}", "", "## Context (not the target metric)", ""]
    for field, title in (("reply_rate_by_template_family", "template_family"), ("reply_rate_by_mail_host", "mail_host")):
        block = r.get(field) or {}
        L.append(f"- {title}: " + ("; ".join(f"{k} n={v['n']} rr={v['reply_rate']}" for k, v in block.items()) if block else "no finalized rows yet"))
    return "\n".join(L) + "\n"


def _write_history_row(d: dict, path: str) -> None:
    r = d["report"]
    by_link = r["reply_rate_by_link_count"]
    row = {"date": d["date"], "rows_total": r["rows_total"], "finalized_scored": r["finalized_scored"],
           "pending_or_open": r["pending_or_open"], "due_count": len(d["due"]),
           "brier_reply": r["brier_reply"] if r["brier_reply"] is not None else "",
           "brier_meeting": r["brier_meeting"] if r["brier_meeting"] is not None else "",
           "reply_rate_link0": by_link.get("0", {}).get("reply_rate", ""),
           "reply_rate_link1": by_link.get("1", {}).get("reply_rate", ""),
           "reply_rate_link2plus": by_link.get("2+", {}).get("reply_rate", "")}
    old = []
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            old = [x for x in csv.DictReader(f) if x.get("date") != d["date"]]
    old.append(row)
    old.sort(key=lambda x: x["date"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_COLS)
    w.writeheader()
    for x in old:
        w.writerow({k: x.get(k, "") for k in CSV_COLS})
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(buf.getvalue())


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        rp = os.path.join(td, "rows.jsonl")
        JST = ce.JST
        rows = [
            # finalized, 0 links, replied positive: Brier contribution (0.2-1)^2
            {"id": "ce-a", "being_id": "being-aaaa", "recipient_domain": "x.edu", "channel": "gmail", "modality": "text", "link_count": 0,
             "template_family": "t0", "mail_host": "google", "outcome": "replied_positive", "predicted_reply_prob": 0.2,
             "predicted_meeting_prob": 0.05, "sent_at": "2026-12-01 10:00", "resolved_at": "2026-12-03 09:00", "split": "eval"},
            # finalized, 2+ links, no reply: Brier (0.2-0)^2
            {"id": "ce-b", "being_id": "being-bbbb", "recipient_domain": "y.com", "channel": "gmail", "modality": "text", "link_count": 3,
             "template_family": "t3", "mail_host": "google", "outcome": "no_reply_14d", "predicted_reply_prob": 0.2,
             "predicted_meeting_prob": 0.05, "sent_at": "2026-11-01 10:00", "resolved_at": "2026-11-20 09:00", "split": "train"},
            # sent 5 days ago, still pending -> due +4d
            {"id": "ce-c", "being_id": "being-cccc", "recipient_domain": "z.ai", "channel": "gmail", "modality": "text", "link_count": 1,
             "template_family": "t1", "mail_host": "generic", "outcome": "pending", "predicted_reply_prob": 0.1,
             "predicted_meeting_prob": 0.02, "sent_at": "2026-12-07 10:00", "resolved_at": None, "split": "eval"},
        ]
        ce.save(ce.Path(rp), rows)
        now = dt.datetime(2026, 12, 12, 12, 0, tzinfo=JST)
        d = build(rp, now)
        assert d["date"] == "2026-12-12", d["date"]
        assert [x["id"] for x in d["due"]] == ["ce-c"], d["due"]
        assert d["due"][0]["needs"] == "+4d", d["due"]
        r = d["report"]
        assert r["finalized_scored"] == 2, r["finalized_scored"]
        # Brier computed over the two finalized rows
        exp = round(((0.2 - 1) ** 2 + (0.2 - 0) ** 2) / 2, 4)
        assert r["brier_reply"] == exp, (r["brier_reply"], exp)
        assert r["reply_rate_by_link_count"]["0"]["reply_rate"] == 1.0, r["reply_rate_by_link_count"]
        assert r["reply_rate_by_link_count"]["2+"]["reply_rate"] == 0.0, r["reply_rate_by_link_count"]
        md = render_markdown(d)
        assert "Due now" in md and "ce-c" in md and "link_count" in md and "Brier (reply)" in md, md[:200]
        # history is idempotent per day
        hist = os.path.join(td, "hist.csv")
        _write_history_row(d, hist)
        _write_history_row(d, hist)
        with open(hist, encoding="utf-8") as f:
            lines = [l for l in f.read().splitlines() if l.strip()]
        assert len(lines) == 2 and lines[0].startswith("date,"), lines  # header + 1 row, no dup
        # a later same-day run updates in place, still 1 row
        d2 = build(rp, dt.datetime(2026, 12, 12, 23, 0, tzinfo=JST))
        _write_history_row(d2, hist)
        with open(hist, encoding="utf-8") as f:
            lines = [l for l in f.read().splitlines() if l.strip()]
        assert len(lines) == 2, lines
    print("selftest OK: due list, Brier, reply-rate-by-link_count, markdown, idempotent history all passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    d = build()
    if a.json:
        print(json.dumps(d, indent=1, ensure_ascii=False))
        return 0
    os.makedirs(STATE, exist_ok=True)
    with open(MD, "w", encoding="utf-8") as f:
        f.write(render_markdown(d))
    _write_history_row(d, CSV)
    r = d["report"]
    print(f"cold-email eval {d['date']}: due={len(d['due'])} rows_total={r['rows_total']} "
          f"finalized={r['finalized_scored']} pending={r['pending_or_open']} "
          f"brier_reply={_rate(r['brier_reply'])} wrote {os.path.relpath(MD, os.path.dirname(TEAM))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
