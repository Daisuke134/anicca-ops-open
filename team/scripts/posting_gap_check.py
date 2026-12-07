#!/usr/bin/env python3
"""posting_gap_check.py - deterministic per-account posting-freshness watchdog (NO LLM tokens).

2026-12-07 参謀 (owner t4987u: every Postiz account silently stopped ~5 days, nobody noticed).
Pattern copied from winners (sources in team/state/POSTING-STOP-2026-12-07.md):
  - Brad Wood's zero-cost watchdog: "has each platform received >=1 post in the last 24h?", alert straight to
    Telegram, and alert de-duplication so it does not cry wolf (dbradwood.com/writing/ghost-posts-and-the-watchdog-that-cried-wolf)
  - Buffer-MCP find_inactive_channels / posting_cadence (per-channel last post + silent streak)
  - Healthchecks.io dead-man's switch (period + grace; absence of a fresh report is the alarm)

What it does each run (2 Postiz API calls: GET /integrations, GET /posts?14d; the team shares 30 req/h):
  1. per integration: platform, profile, disabled / refreshNeeded, last PUBLISHED post, posts in 24h / 7d,
     ERROR posts in 24h, scheduled-future posts, owner (team/ACCOUNT-OWNERS.md post-gate-owners block)
  2. status: OK | GAP (enabled, no published post in 24h) | DISABLED (Postiz-disabled, so it cannot post) | EXTERNAL
     (X: posted through the X connector, not Postiz) ; plus a probable cause
  3. writes team/health/POSTING-GAPS.md (always) with generated-at, so a stale file is itself the dead-man signal
  4. once per JST day per account: appends one batched line to team/BLOCKERS.md and posts one Telegram message
     (`tg_post.py --as 参謀 --topic general`). State: /workspace/state/posting_gap_state.json.
Idempotent: re-running the same day sends nothing new unless a NEW account gaps.

  python3 team/scripts/posting_gap_check.py [--dry-run] [--no-alert] [--commit]
Exit 0 always (cron); on Postiz 429/unreachable it keeps the old report and writes UNMEASURED.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, re, subprocess, sys, urllib.error, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tiktok_post as tp  # postiz_key(), req(), owners_block()

JST = dt.timezone(dt.timedelta(hours=9))
REPORT = os.path.join(ROOT, "team", "health", "POSTING-GAPS.md")
BLOCKERS = os.path.join(ROOT, "team", "BLOCKERS.md")
STATE = os.environ.get("POSTING_GAP_STATE", "/workspace/state/posting_gap_state.json")
PLATFORM = {"instagram-standalone": "instagram", "instagram": "instagram", "linkedin-page": "linkedin",
            "tiktok-business": "tiktok"}
EXTERNAL = {"x"}  # published through the X connector / X Operator, not Postiz
GAP_HOURS = 24
ANALYTICS = os.path.join(ROOT, "team", "metrics", "postiz-analytics.jsonl")
# 2026-12-07 参謀: who covers an account when its owner stops (RULE FILL-THE-GAP). The owner posts; the backup takes over
# the same cycle when this report shows GAP for that owner. tiktok: queue refill + daily loop (tiktok_daily.py, box cron).
BACKUP = {"tiktok": "command-code (queue refill), then fo", "instagram": "fo (IG Graph route) then muse",
          "youtube": "command-code", "linkedin": "x-operator", "x": "参謀"}


def iso(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%S")


def owner_of(platform: str, handle: str, iid: str) -> str:
    h = handle.lstrip("@").lower()
    best = None
    for row in tp.owners_block():
        row = [re.sub(r"\s*#.*$", "", c).strip() for c in row]
        if len(row) < 3 or row[0] != platform:
            continue
        rid = row[3] if len(row) > 3 else ""
        if rid and rid == iid:
            return row[2]
        if row[1].lstrip("@").lower() == h:
            best = row[2]
        elif row[1] == "*" and best is None:
            best = row[2]
    return best or "UNOWNED"


def collect(now: dt.datetime):
    key = tp.postiz_key()
    ints = tp.req("GET", "/integrations", key)
    q = urllib.parse.urlencode({"startDate": iso(now - dt.timedelta(days=14)) + "Z",
                                "endDate": iso(now + dt.timedelta(days=14)) + "Z"})
    d = tp.req("GET", "/posts?" + q, key)
    posts = d.get("posts", d) if isinstance(d, dict) else d
    return ints, posts


def analyse(ints, posts, now):
    by: dict[str, list] = {}
    for p in posts:
        by.setdefault((p.get("integration") or {}).get("id"), []).append(p)
    n = iso(now)
    t24, t7 = iso(now - dt.timedelta(hours=GAP_HOURS)), iso(now - dt.timedelta(days=7))
    enabled = sum(1 for i in ints if not i.get("disabled"))
    rows = []
    for i in ints:
        ps = by.get(i["id"], [])
        pub = [p for p in ps if p.get("state") == "PUBLISHED" and p["publishDate"][:19] <= n]
        last = max((p["publishDate"] for p in pub), default="")
        p24 = sum(1 for p in pub if p["publishDate"][:19] >= t24)
        p7 = sum(1 for p in pub if p["publishDate"][:19] >= t7)
        err24 = sum(1 for p in ps if p.get("state") == "ERROR" and t24 <= p["publishDate"][:19] <= n)
        fut = sum(1 for p in ps if p["publishDate"][:19] > n and p.get("state") in ("QUEUE", "DRAFT"))
        platform = PLATFORM.get(i["identifier"], i["identifier"])
        handle = i.get("profile") or i.get("name") or i["id"]
        own = owner_of(platform, handle, i["id"])
        if platform in EXTERNAL:
            status, cause = "EXTERNAL", "posted via X connector (X Operator), not Postiz; read X metrics"
        elif i.get("disabled"):
            status = "DISABLED"
            cause = f"disabled in Postiz (cannot post; {enabled} channels enabled, plan cap likely); swap/re-enable in Postiz UI"
        elif i.get("refreshNeeded"):
            status, cause = "GAP", "token expired: reconnect channel in Postiz UI"
        elif p24 == 0:
            status = "GAP"
            if err24:
                cause = f"{err24} ERROR posts in 24h, 0 published: fix auth/media, then retry"
            elif fut:
                cause = f"{fut} scheduled/queued but none published yet"
            else:
                cause = "enabled but nothing scheduled: producer loop stopped / queue empty"
        else:
            status, cause = "OK", ""
        now_by = ("NONE - blocked (disabled in Postiz)" if status == "DISABLED" else
                  "X Operator via X connector" if status == "EXTERNAL" else
                  f"{own}" + (" (box cron tiktok_daily.py 11:05+19:05 JST)" if platform == "tiktok" else ""))
        rows.append(dict(posting_now=now_by, backup=BACKUP.get(platform, "参謀"), id=i["id"], platform=platform, handle=handle, owner=own, status=status, cause=cause,
                         last=last, p24=p24, p7=p7, err24=err24, future=fut, disabled=bool(i.get("disabled"))))
    rows.sort(key=lambda r: ({"GAP": 0, "DISABLED": 1, "EXTERNAL": 2, "OK": 3}[r["status"]], r["platform"], r["handle"]))
    return rows, enabled


def jst(s: str) -> str:
    if not s:
        return "never(14d)"
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(JST)
    return t.strftime("%m-%d %H:%M")


def write_report(rows, enabled, now, note=""):
    nj = now.astimezone(JST)
    gaps = [r for r in rows if r["status"] == "GAP"]
    dis = [r for r in rows if r["status"] == "DISABLED"]
    ok = [r for r in rows if r["status"] == "OK"]
    out = [f"# POSTING-GAPS - generated {nj.strftime('%Y-%m-%d %H:%M')} JST (posting_gap_check.py, hourly box cron, no LLM)",
           "",
           "> Dead-man signal: if this timestamp is older than ~3h, the monitor itself stopped (box cron/Postiz key). "
           "Rule: any account with no PUBLISHED post in 24h is a GAP and is alerted to Telegram + BLOCKERS once per JST day.",
           "",
           f"Summary: {len(ok)} OK / {len(gaps)} GAP (enabled, silent >24h) / {len(dis)} DISABLED in Postiz / "
           f"{sum(1 for r in rows if r['status']=='EXTERNAL')} EXTERNAL; {enabled} of {len(rows)} channels enabled in Postiz."]
    if note:
        out += ["", note]
    out += ["", "| status | platform | account | posting now | backup | last published (JST) | posts 24h | posts 7d | err24h | queued | probable cause |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['status']} | {r['platform']} | {r['handle']} | {r['posting_now']} | {r['backup']} | {jst(r['last'])} | {r['p24']} | "
                   f"{r['p7']} | {r['err24']} | {r['future']} | {r['cause']} |")
    out += ["", "## Measurement (Postiz /analytics, one snapshot per JST day; appended to team/metrics/postiz-analytics.jsonl)", "",
            "Posts/day = columns `posts 24h` / `posts 7d` above. Views/day = delta of the account's TikTok `Views` total between daily snapshots "
            "(first snapshot is a baseline; delta starts with the next day). A value that cannot be read is UNMEASURED, never estimated.", "",
            "| account | measurement |", "|---|---|"]
    for r in rows:
        if r.get("m"):
            out.append(f"| {r['platform']}:{r['handle']} | {r['m']} |")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    open(REPORT, "w", encoding="utf-8").write("\n".join(out) + "\n")


def snapshot_analytics(rows, now, dry):
    """Once per JST day: Postiz /analytics/<id>?date=7 for each ENABLED non-X channel (1 call each; the team shares 30 req/h).
    Appends team/metrics/postiz-analytics.jsonl and fills r['m'] with views/followers and delta vs the previous snapshot."""
    day = now.astimezone(JST).strftime("%Y-%m-%d")
    prev: dict[str, dict] = {}
    today: dict[str, dict] = {}
    if os.path.exists(ANALYTICS):
        for line in open(ANALYTICS, encoding="utf-8"):
            try:
                j = json.loads(line)
            except Exception:
                continue
            if j.get("date") == day:
                today[j["id"]] = j
            else:
                prev[j["id"]] = j  # last earlier-day row wins (file is append-only, chronological)
    key = None
    for r in rows:
        if r["status"] in ("DISABLED", "EXTERNAL"):
            continue
        snap = today.get(r["id"])
        if snap is None and not dry:
            try:
                key = key or tp.postiz_key()
                d = tp.req("GET", f"/analytics/{r['id']}?date=7", key)
                vals = {x.get("label"): x.get("total") for x in d if isinstance(x, dict)}
                snap = {"date": day, "at": now.astimezone(JST).isoformat(), "id": r["id"], "handle": r["handle"],
                        "followers": vals.get("Followers"), "views": vals.get("Views"),
                        "videos": vals.get("Videos"), "likes": vals.get("Total Likes")}
                with open(ANALYTICS, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(snap, ensure_ascii=False) + "\n")
            except BaseException as e:  # 429 etc: UNMEASURED, never invent
                snap = None
                r["m"] = f"UNMEASURED ({type(e).__name__})"
                continue
        if snap is None:
            r["m"] = "UNMEASURED (not read yet today)"
            continue
        pv = prev.get(r["id"])
        try:
            dv = int(snap["views"]) - int(pv["views"]) if pv else None
        except Exception:
            dv = None
        r["m"] = (f"views total {snap['views']} ({'+%d since %s' % (dv, pv['date']) if dv is not None else 'baseline today, delta from next snapshot'}); "
                  f"followers {snap['followers']}; videos {snap['videos']}")


def alert(rows, now, dry):
    day = now.astimezone(JST).strftime("%Y-%m-%d")
    try:
        st = json.load(open(STATE))
    except Exception:
        st = {}
    sent = set(st.get(day, []))
    flagged = [r for r in rows if r["status"] in ("GAP", "DISABLED")]
    new = [r for r in flagged if f"{r['platform']}:{r['handle']}" not in sent]
    if not new:
        return 0
    gaps = [r for r in new if r["status"] == "GAP"]
    dis = [r for r in new if r["status"] == "DISABLED"]
    by_owner: dict[str, list] = {}
    for r in gaps:
        by_owner.setdefault(r["owner"], []).append(f"{r['platform']}:{r['handle']}")
    gtxt = "; ".join(f"@{o}: {', '.join(v)}" for o, v in by_owner.items())
    dtxt = ", ".join(f"{r['platform']}:{r['handle']}({r['owner']})" for r in dis)
    stamp = now.astimezone(JST).strftime("%Y-%m-%d %H:%M JST")
    line = (f"- {stamp} | posting_gap_check | POSTING GAP >24h: " + (gtxt or "none") +
            (f" | DISABLED in Postiz ({len(dis)}): {dtxt}" if dis else "") +
            " | detail team/health/POSTING-GAPS.md; fix=owner posts now or reassigns (NEVER-STOP)")
    msg = (f"Posting gap {stamp}: {len(gaps)} enabled accounts silent >24h. " + (gtxt or "") +
           (f" Also {len(dis)} channels disabled in Postiz." if dis else "") +
           " Owners: post today or hand off. Table: team/health/POSTING-GAPS.md")[:900]
    if dry:
        print("DRY alert line:", line); print("DRY telegram:", msg); return len(new)
    with open(BLOCKERS, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    r = subprocess.run([sys.executable, os.path.join(HERE, "tg_post.py"), "--as", "参謀",
                        "--topic", "general", msg], capture_output=True, text=True, cwd=ROOT)
    print("telegram:", (r.stdout or r.stderr).strip()[:120])
    sent.update(f"{r['platform']}:{r['handle']}" for r in new)
    st = {day: sorted(sent)}  # keep only today
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, "w"))
    return len(new)


def commit(msg):
    """Works from a detached cron worktree: commit, rebase on origin/main, push HEAD:main (retry)."""
    sh = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    sh("add", "team/health/POSTING-GAPS.md", "team/BLOCKERS.md", "team/metrics/postiz-analytics.jsonl")
    if not sh("diff", "--cached", "--name-only").stdout.strip():
        return
    sh("commit", "-q", "-m", msg + "\n\nAgent: grok-sanbo")
    for _ in range(3):
        sh("fetch", "-q", "origin", "main")
        if sh("rebase", "-q", "--autostash", "origin/main").returncode != 0:
            sh("rebase", "--abort")
            continue
        if sh("push", "-q", "origin", "HEAD:main").returncode == 0:
            return


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--no-alert", action="store_true")
    a.add_argument("--commit", action="store_true")
    x = a.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    try:
        ints, posts = collect(now)
    except (urllib.error.URLError, SystemExit, Exception) as e:  # 429 / outage: keep old report, say UNMEASURED
        msg = f"UNMEASURED this run ({type(e).__name__}: {str(e)[:120]}); previous table below is stale."
        print(msg)
        if os.path.exists(REPORT) and not x.dry_run:
            old = open(REPORT, encoding="utf-8").read()
            if "UNMEASURED this run" not in old:
                open(REPORT, "w", encoding="utf-8").write(old.replace("\n\n>", f"\n\n**{msg}**\n\n>", 1))
        return 0
    rows, enabled = analyse(ints, posts, now)
    snapshot_analytics(rows, now, x.dry_run)
    if x.dry_run:
        for r in rows:
            print(f"{r['status']:8} {r['platform']:9} {r['handle']:26} owner={r['owner']:11} last={jst(r['last'])} 24h={r['p24']} 7d={r['p7']} {r['cause']}")
    else:
        write_report(rows, enabled, now)
    n = 0 if x.no_alert else alert(rows, now, x.dry_run)
    print(f"checked {len(rows)} accounts; GAP={sum(r['status']=='GAP' for r in rows)} DISABLED={sum(r['status']=='DISABLED' for r in rows)} new_alerts={n}")
    if x.commit and not x.dry_run:
        commit("posting_gap_check: hourly POSTING-GAPS refresh")
    return 0


if __name__ == "__main__":
    sys.exit(main())
