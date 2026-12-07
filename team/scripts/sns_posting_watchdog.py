#!/usr/bin/env python3
"""sns_posting_watchdog.py — deterministic (non-LLM) watchdog for SNS posting gaps.

Design: anicca-ops team-outbox/muse/to-all-2026-12-07-sns-blank-visibility-rule.md §8
(dead man's switch + outside-the-scheduler platform verification + external requeue,
Healthchecks / OneTwoThreeSend / RelayPo pattern). No LLM calls. Muse token cost = 0.

Runs from box OS cron every 15 min (canonical line: team/state/box-worker-crontab.txt).
State: team/state/sns-posting-watchdog.json (heartbeat written on EVERY run).

Per run, per active surface:
  - Confirm posts on the PLATFORM side (never the scheduler's status display):
      Instagram  -> instagram-cli posts (Meta direct route)
      TikTok / YouTube / LinkedIn -> Postiz posts:list, state=PUBLISHED + releaseId
      Threads    -> threads-cli profile-threads (daily-presence check)
      X          -> stopped by rule (posting halted until restart conditions are met);
                    visible in the heartbeat as route_status=stopped_by_rule.
  - A slot whose time + 30 min grace has passed with no covering platform post
    is MISSING. Covering = a post in [slot-15min, next slot).
  - On MISSING:
      (a) primary recovery: an overdue Postiz QUEUE/ERROR post for that slot is
          re-queued (delete + recreate at now+3min) — only when its media URLs
          are recoverable from the post itself; otherwise skipped (never create
          a broken post) and the lane task carries it. Max 1 requeue / incident.
      (b) recovery task appended to the owning lane's team/inbox file (once per
          incident). IG/TikTok/YouTube/LinkedIn/Threads -> command-code, X -> grok.
      (c) escalation: 2nd consecutive MISSING run, or a dead route (integration
          disabled / platform check failing), writes a to-all alert in
          team-outbox/muse/ + one ACTIVITY.md line (once per incident).
  - Monitor-only surfaces (posting halted by standing rules, or route not
    connected) are tracked for last-post visibility only; no slot verdicts.

Usage: python3 team/scripts/sns_posting_watchdog.py [--repo PATH] [--commit] [--dry-run]
Env:   SNS_WATCHDOG_REPO (default: repo containing this script),
       POSTIZ_BIN (default ~/.local/bin/postiz), INSTAGRAM_CLI, THREADS_CLI.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

JST = dt.timezone(dt.timedelta(hours=9))
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STATE_REL = "team/state/sns-posting-watchdog.json"
ACTIVITY_REL = "team/ACTIVITY.md"
OUTBOX_DIR = "team-outbox/muse"
GRACE = dt.timedelta(minutes=30)
COVER_EARLY = dt.timedelta(minutes=15)
PRUNE_DAYS = 2

POSTIZ = os.environ.get("POSTIZ_BIN", os.path.expanduser("~/.local/bin/postiz"))
POSTIZ_SAFE = os.path.expanduser("~/workspace/tools/postiz-safe/postiz-post")
IG_CLI = os.environ.get("INSTAGRAM_CLI", "/opt/hatch/bin/instagram-cli")
THREADS_CLI = os.environ.get("THREADS_CLI", "/opt/hatch/bin/threads-cli")

# ---------------------------------------------------------------- surfaces ---
# slots: daily JST slot times "HH:MM" from the fixed posting schedule.
IG_SLOTS = {
    "anicca.en":       ["00:00", "01:00", "02:00", "04:00", "21:00", "22:00", "23:00"],
    "anicca.jp.videos": ["01:30", "04:30", "23:45"],
    "honnehonyaku":    ["07:30", "12:15", "21:00"],
    "anicca.company":  ["08:00", "12:50", "23:00"],
}
IG_FBID = {
    "anicca.en": "17841479699315201",
    "anicca.jp.videos": "17841478032157632",
    "honnehonyaku": "17841479709629924",
    "anicca.ios.jp": "17841479912187211",
    "anicca.company": "17841423770300319",
    "anicca.app": "17841480183444851",
    "anicca.app2": "17841418778150135",
    "ani.cca1234": "17841433031064546",
    "obou.anicca": "17841429312997789",
}
IG_MONITOR_ONLY = ["anicca.app", "ani.cca1234", "anicca.app2", "anicca.ios.jp", "obou.anicca"]

POSTIZ_SLOTS = {  # key = normalized integration profile (no @, lowercase)
    "anicca.jp":         ["12:30", "17:30", "20:00", "21:00", "23:30"],
    "anicca.jp4":        ["12:30", "17:30", "20:00", "21:00", "23:30"],
    "obou_anicca":       ["12:30", "17:30", "20:00", "21:00", "23:30"],
    "anicca_buddha":     ["12:30", "17:30", "20:00", "21:00", "23:30"],
    "aniccaaffirmation": ["05:30", "09:30", "12:30", "21:00", "23:30"],
    "anicca_slideshow":  ["05:30", "09:30", "12:30", "17:30", "21:00", "23:30"],
    "honnevideo":        ["12:30", "17:30", "20:00", "21:00", "23:30"],
    "honne_reveal":      ["05:30", "09:30", "12:30", "21:00"],
    "anicca-ai":         ["12:45"],                      # YouTube
    "daisuke-narita":    ["06:00", "09:30", "12:30", "20:48"],  # LinkedIn
}
POSTIZ_MONITOR_ONLY = {
    "anicca.jp1": "route_not_connected",
    "anicca.videojp": "route_not_connected",
    "anicca_cemetery": "route_not_connected",
    "anicca.he": "zero_posts_per_day_by_scale_decision",
    "hooklab.capafy": "stopped",
}
PROVIDER_OF = {"anicca-ai": "youtube", "daisuke-narita": "linkedin"}
LANE_INBOX = {"command-code": "team/inbox/command-code.md", "grok": "team/inbox/grok.md"}
LANE_OF_PLATFORM = {"instagram": "command-code", "tiktok": "command-code",
                    "youtube": "command-code", "linkedin": "command-code",
                    "threads": "command-code", "x": "grok"}
THREADS_ACCOUNT_ID = "17841479949004370"  # @anicca.en on Threads
MONITOR_CACHE = dt.timedelta(hours=6)


def now():
    return dt.datetime.now(JST)


def iso(t):
    return t.isoformat(timespec="seconds") if t else None


def sh(cmd, cwd=None, timeout=180):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        return r.returncode, r.stdout or "", r.stderr or ""
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)


def parse_json_blob(text):
    """Extract the first JSON value from CLI output that may have a heading line.
    The earliest opener wins: Postiz prints a heading then a JSON array whose
    first element is an object — preferring '{' there would parse one element."""
    if not text:
        return None
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        return None
    try:
        val, _ = json.JSONDecoder().raw_decode(text[min(starts):])
        return val
    except Exception:  # noqa: BLE001
        return None


def parse_dt(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value, JST)
    s = str(value).strip()
    try:
        if s.endswith("Z"):
            return dt.datetime.fromisoformat(s[:-1] + "+00:00").astimezone(JST)
        d = dt.datetime.fromisoformat(s)
        return d.astimezone(JST) if d.tzinfo else d.replace(tzinfo=JST)
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------- git -----
def git_sync(repo):
    sh(["git", "fetch", "origin", "main"], cwd=repo, timeout=300)
    sh(["git", "checkout", "main"], cwd=repo)
    sh(["git", "reset", "--hard", "origin/main"], cwd=repo)


def git_push_paths(repo, paths, message):
    sh(["git", "add", "--"] + paths, cwd=repo)
    rc, out, _ = sh(["git", "status", "--porcelain", "--"] + paths, cwd=repo)
    if rc != 0 or not out.strip():
        return False
    sh(["git", "-c", "user.name=sns-posting-watchdog", "-c",
        "user.email=watchdog@anicca.local", "commit", "-m", message], cwd=repo)
    for _ in range(8):
        rc, _, _ = sh(["git", "push", "origin", "main"], cwd=repo, timeout=300)
        if rc == 0:
            return True
        sh(["git", "fetch", "origin", "main"], cwd=repo, timeout=300)
        rc2, _, _ = sh(["git", "rebase", "-X", "theirs", "origin/main"], cwd=repo)
        if rc2 != 0:
            sh(["git", "rebase", "--abort"], cwd=repo)
            return False
    return False


# --------------------------------------------------------------- fetchers ----
def fetch_ig_posts(username):
    rc, out, err = sh([IG_CLI, "posts", "--account-id", IG_FBID[username],
                       "--username", username], timeout=240)
    if rc != 0:
        return None, f"instagram-cli exit={rc} {err.strip()[:160]}"
    data = parse_json_blob(out)
    posts = (data or {}).get("posts") if isinstance(data, dict) else None
    if not isinstance(posts, list):
        return None, "instagram-cli output unparseable"
    res = []
    for p in posts:
        t = parse_dt(p.get("created_at") or p.get("timestamp"))
        if t:
            res.append({"at": t, "url": p.get("url") or p.get("permalink")})
    return res, None


def fetch_postiz(repo):
    """Returns (integrations, posts, error). integrations: id -> dict."""
    rc, out, err = sh([POSTIZ, "integrations:list"], timeout=240)
    if rc != 0:
        return None, None, f"postiz integrations:list exit={rc} {err.strip()[:160]}"
    raw = parse_json_blob(out)
    ints = {}
    items = raw if isinstance(raw, list) else (raw or {}).get("integrations") or []
    for it in items if isinstance(items, list) else []:
        if isinstance(it, dict) and it.get("id"):
            ints[it["id"]] = {
                "provider": str(it.get("identifier") or it.get("providerIdentifier") or ""),
                "profile": str(it.get("profile") or it.get("name") or ""),
                "disabled": bool(it.get("disabled")),
            }
    start = (now() - dt.timedelta(days=2)).strftime("%Y-%m-%dT00:00:00Z")
    end = (now() + dt.timedelta(days=2)).strftime("%Y-%m-%dT00:00:00Z")
    rc, out, err = sh([POSTIZ, "posts:list", "--startDate", start, "--endDate", end],
                      timeout=300)
    if rc != 0:
        return ints, None, f"postiz posts:list exit={rc} {err.strip()[:160]}"
    data = parse_json_blob(out)
    posts = (data or {}).get("posts") if isinstance(data, dict) else None
    if not isinstance(posts, list):
        return ints, None, "postiz posts:list output unparseable"
    return ints, posts, None


def fetch_threads_posts():
    rc, out, err = sh([THREADS_CLI, "profile-threads", "--account-id",
                       THREADS_ACCOUNT_ID, "--first", "20"], timeout=240)
    if rc != 0:
        return None, f"threads-cli exit={rc} {err.strip()[:160]}"
    data = parse_json_blob(out)
    items = data if isinstance(data, list) else (data or {}).get("threads") or (data or {}).get("posts") or []
    res = []
    for p in items if isinstance(items, list) else []:
        if isinstance(p, dict):
            t = parse_dt(p.get("post_creation_time") or p.get("created_at")
                         or p.get("timestamp") or p.get("taken_at"))
            if t:
                res.append({"at": t, "url": p.get("permalink") or p.get("url")})
    return res, None


# ------------------------------------------------------------- slot logic ----
def slot_datetimes(slots, day):
    return [dt.datetime.combine(day, dt.time(int(s[:2]), int(s[3:])), JST) for s in slots]


def evaluate_slots(surface_state, slots, posts, current):
    """Mark slots covered/missing for yesterday+today. Returns list of missing slot keys."""
    missing = []
    days = [current.date() - dt.timedelta(days=1), current.date()]
    all_slots = []
    for d in days:
        all_slots += slot_datetimes(slots, d)
    all_slots.sort()
    stored = surface_state.setdefault("slots", {})
    for i, slot in enumerate(all_slots):
        nxt = all_slots[i + 1] if i + 1 < len(all_slots) else slot + dt.timedelta(days=1)
        key = slot.strftime("%Y-%m-%d %H:%M")
        cover = next((p for p in posts if slot - COVER_EARLY <= p["at"] < nxt), None)
        if cover:
            stored[key] = {"status": "covered", "post_url": cover.get("url"),
                           "post_at": iso(cover["at"])}
        elif current >= slot + GRACE:
            if stored.get(key, {}).get("status") != "covered":
                stored[key] = {"status": "missing"}
                missing.append(key)
        else:
            stored.setdefault(key, {"status": "pending"})
    cutoff = (current - dt.timedelta(days=PRUNE_DAYS)).strftime("%Y-%m-%d")
    for k in [k for k in stored if k[:10] < cutoff]:
        del stored[k]
    return missing


MEDIA_RE = re.compile(r"https?://[^\s\"'\)\]]+\.(?:png|jpe?g|mp4|webp)", re.I)


def try_requeue(postiz_posts, integration_id, incident, current):
    """Requeue one overdue QUEUE/ERROR post. Returns a note string."""
    if incident.get("requeues", 0) >= 1:
        return "requeue_already_used_for_incident"
    overdue = []
    for p in postiz_posts or []:
        integ = (p.get("integration") or {}).get("id")
        if integ != integration_id:
            continue
        if str(p.get("state")) not in ("QUEUE", "ERROR"):
            continue
        pub = parse_dt(p.get("publishDate"))
        if pub and pub <= current - GRACE:
            overdue.append((pub, p))
    if not overdue:
        return "no_overdue_queue_post"
    overdue.sort(key=lambda x: x[0])
    _, post = overdue[0]
    content = post.get("content") or ""
    settings = post.get("settings") or ""
    media = MEDIA_RE.findall(content) or MEDIA_RE.findall(settings if isinstance(settings, str) else json.dumps(settings))
    if not media:
        return "media_unresolvable_from_postiz_post (no media URL in post; lane task carries it)"
    new_time = (current + dt.timedelta(minutes=3)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cmd = [POSTIZ, "posts:create", "-c", content, "-m", ",".join(media),
           "-i", integration_id, "-s", new_time, "-t", "schedule", "--shortLink=false"]
    if settings:
        cmd += ["--settings", settings if isinstance(settings, str) else json.dumps(settings)]
    rc, _, err = sh(cmd, timeout=240)
    if rc != 0:
        return f"requeue_create_failed exit={rc} {err.strip()[:120]}"
    rc, _, err = sh([POSTIZ, "posts:delete", str(post.get("id"))], timeout=240)
    if rc != 0:
        return f"requeue_created_but_old_delete_failed exit={rc}"
    incident["requeues"] = incident.get("requeues", 0) + 1
    return f"requeued post {post.get('id')} -> {new_time}"


# ----------------------------------------------------------------- main ------
def main():
    args = sys.argv[1:]
    repo = os.environ.get("SNS_WATCHDOG_REPO", DEFAULT_REPO)
    if "--repo" in args:
        repo = args[args.index("--repo") + 1]
    do_commit = "--commit" in args
    dry = "--dry-run" in args
    if do_commit and not dry:
        git_sync(repo)
    state_path = os.path.join(repo, STATE_REL)
    state = {"version": 1, "runs": 0, "surfaces": {}, "incidents": {}}
    if os.path.isfile(state_path):
        try:
            state = json.load(open(state_path))
        except Exception:  # noqa: BLE001
            pass
    surfaces = state.setdefault("surfaces", {})
    incidents = state.setdefault("incidents", {})
    current = now()
    changed_paths = set()
    activity_lines = []
    inbox_appends = {}   # lane -> [blocks]
    alerts = []          # (filename, body)

    def surface(key, platform, account):
        return surfaces.setdefault(key, {"platform": platform, "account": account,
                                         "route_status": "unknown", "slots": {}})

    def register_missing(key, surf, missing_keys, route_dead, extra_note=""):
        """Incident bookkeeping: recovery task once, escalation alert once."""
        if not missing_keys and not route_dead:
            return
        day = current.strftime("%Y-%m-%d")
        ikey = f"route|{key}" if route_dead and not missing_keys else f"{key}|{day}"
        inc = incidents.setdefault(ikey, {"first_seen": iso(current), "streak": 0,
                                          "requeues": 0, "task_written": False,
                                          "alerted": False})
        inc["last_seen"] = iso(current)
        inc["streak"] = inc.get("streak", 0) + 1
        lane = LANE_OF_PLATFORM.get(surf["platform"], "command-code")
        if not inc["task_written"] and not dry:
            last = surf.get("last_confirmed_post") or {}
            tid = f"T{current.strftime('%m%d-%H%M')}-SNSRECOVERY-{key.split(':')[-1].replace('.', '').replace('_', '').replace('-', '').upper()[:12]}"
            block = (f"\n## {current.strftime('%Y-%m-%d %H:%M')} JST | sns-posting-watchdog (決定論的・LLMなし) | SNS MISSING 復旧\n"
                     f"- [ ] @{lane} {tid}: {surf['account']}（{surf['platform']}）の枠 {', '.join(missing_keys) or '経路'} が予定+30分を過ぎてもプラットフォーム側で実投稿未確認（MISSING）。最終確認投稿: {last.get('at', 'なし')} {last.get('url', '')}。経路状態: {surf.get('route_status')}。{extra_note}在庫・経路を修理し、本日中に公開まで着地させること（ゲートは弱めない）。deadline: 本日中。証跡: team/state/sns-posting-watchdog.json の incident {ikey}。\n")
            inbox_appends.setdefault(lane, []).append(block)
            inc["task_written"] = True
        if (inc["streak"] >= 2 or route_dead) and not inc["alerted"] and not dry:
            fname = f"to-all-{current.strftime('%Y-%m-%d')}-sns-watchdog-{key.replace(':', '-')}-{current.strftime('%H%M')}.md"
            body = (f"# SNS ウォッチャー アラート: {surf['account']} ({surf['platform']})\n\n"
                    f"- 検知: {iso(current)} JST（sns_posting_watchdog.py、決定論的・LLMなし）\n"
                    f"- 状態: {'経路の死（route dead）' if route_dead else 'MISSING ' + str(inc['streak']) + '回連続'}\n"
                    f"- 未充足枠: {', '.join(missing_keys) or '—'}\n"
                    f"- 最終確認投稿: {(surf.get('last_confirmed_post') or {}).get('at', 'なし')} {(surf.get('last_confirmed_post') or {}).get('url', '')}\n"
                    f"- 経路状態: {surf.get('route_status')}\n"
                    f"- 復旧タスク: team/inbox/{lane}.md へ登録済み（incident {ikey}）。一次復旧（再キュー）: {inc.get('requeue_note', '未実施')}\n"
                    f"- 証跡: team/state/sns-posting-watchdog.json\n")
            alerts.append((fname, body))
            activity_lines.append(
                f"- {current.strftime('%Y-%m-%d %H:%M')} JST | @sns-posting-watchdog | ALERT | {surf['account']} ({surf['platform']}) "
                f"{'route dead' if route_dead else 'MISSING x' + str(inc['streak'])} slots={', '.join(missing_keys) or '-'} last_post={(surf.get('last_confirmed_post') or {}).get('at', 'none')} | {fname}")
            inc["alerted"] = True

    # ---- Instagram (Meta direct) ----
    for username, slots in IG_SLOTS.items():
        surf = surface(f"ig:{username}", "instagram", username)
        surf["route"] = "meta_direct_instagram-cli"
        posts, err = fetch_ig_posts(username)
        if posts is None:
            surf["route_status"] = f"check_failed: {err}"
            register_missing(f"ig:{username}", surf, [], True, f"IG実投稿の確認自体が失敗: {err}。")
            continue
        surf["route_status"] = "ok"
        incidents.pop(f"route|ig:{username}", None)  # route recovered
        if posts:
            latest = max(posts, key=lambda p: p["at"])
            surf["last_confirmed_post"] = {"at": iso(latest["at"]), "url": latest.get("url")}
        missing = evaluate_slots(surf, slots, posts, current)
        if missing:
            register_missing(f"ig:{username}", surf, missing, False,
                             "IGはMeta直接経路のため再キュー対象なし（Postiz不使用）。")
    for username in IG_MONITOR_ONLY:
        surf = surface(f"ig:{username}", "instagram", username)
        surf["route"] = "meta_direct_instagram-cli"
        surf["monitor_only"] = "posting_halted_by_standing_rule (pub-ig stop list)"
        last_check = parse_dt(surf.get("last_checked"))
        if last_check and current - last_check < MONITOR_CACHE:
            continue
        surf["last_checked"] = iso(current)
        posts, err = fetch_ig_posts(username)
        if posts is None:
            surf["route_status"] = f"check_failed: {err}"
        else:
            surf["route_status"] = "ok"
            if posts:
                latest = max(posts, key=lambda p: p["at"])
                surf["last_confirmed_post"] = {"at": iso(latest["at"]), "url": latest.get("url")}

    # ---- Postiz surfaces (TikTok / YouTube / LinkedIn) ----
    integrations, postiz_posts, perr = fetch_postiz(repo)
    if integrations is None:
        for prof in list(POSTIZ_SLOTS) + list(POSTIZ_MONITOR_ONLY):
            surf = surface(f"postiz:{prof}", PROVIDER_OF.get(prof, "tiktok"), prof)
            surf["route_status"] = f"check_failed: {perr}"
    else:
        by_profile = {}
        for iid, it in integrations.items():
            by_profile.setdefault(re.sub(r"^@", "", it["profile"].strip().lower()), (iid, it))
        published = {}
        for p in postiz_posts or []:
            integ = (p.get("integration") or {})
            iid = integ.get("id")
            if str(p.get("state")) == "PUBLISHED" and p.get("releaseId"):
                t = parse_dt(p.get("publishDate"))
                if t:
                    published.setdefault(iid, []).append(
                        {"at": t, "url": p.get("releaseURL")})
        for prof, slots in POSTIZ_SLOTS.items():
            platform = PROVIDER_OF.get(prof, "tiktok")
            surf = surface(f"postiz:{prof}", platform, prof)
            surf["route"] = "postiz"
            entry = by_profile.get(prof)
            if entry is None:
                surf["route_status"] = "route_not_connected (no Postiz integration)"
                register_missing(f"postiz:{prof}", surf, [], True,
                                 "Postiz連携が存在しない。連携の回復が先。")
                continue
            iid, it = entry
            surf["integration_id"] = iid
            incidents.pop(f"route|postiz:{prof}", None)  # route found: clear stale route incident
            posts = published.get(iid, [])
            if posts:
                latest = max(posts, key=lambda p: p["at"])
                surf["last_confirmed_post"] = {"at": iso(latest["at"]), "url": latest.get("url")}
            if it["disabled"]:
                surf["route_status"] = "route_dead: integration disabled=true"
                missing = evaluate_slots(surf, slots, posts, current)
                register_missing(f"postiz:{prof}", surf, missing, True,
                                 "Postiz integration が disabled=true。経路の再有効化が先。")
                continue
            surf["route_status"] = "ok"
            missing = evaluate_slots(surf, slots, posts, current)
            if missing:
                ikey = f"postiz:{prof}|{current.strftime('%Y-%m-%d')}"
                inc = incidents.setdefault(ikey, {"first_seen": iso(current), "streak": 0,
                                                  "requeues": 0, "task_written": False,
                                                  "alerted": False})
                inc["requeue_note"] = try_requeue(postiz_posts, iid, inc, current)
                register_missing(f"postiz:{prof}", surf, missing, False,
                                 f"一次復旧（再キュー）: {inc['requeue_note']}。")
        for prof, reason in POSTIZ_MONITOR_ONLY.items():
            surf = surface(f"postiz:{prof}", PROVIDER_OF.get(prof, "tiktok"), prof)
            surf["route"] = "postiz"
            surf["monitor_only"] = reason
            entry = by_profile.get(prof)
            surf["route_status"] = reason if entry is None else (
                "disabled=true" if entry[1]["disabled"] else "connected_monitor_only")
            posts = published.get(entry[0], []) if entry else []
            if posts:
                latest = max(posts, key=lambda p: p["at"])
                surf["last_confirmed_post"] = {"at": iso(latest["at"]), "url": latest.get("url")}

    # ---- Threads (daily presence) ----
    surf = surface("threads:anicca.en", "threads", "anicca.en")
    surf["route"] = "threads-cli"
    tposts, terr = fetch_threads_posts()
    if tposts is None:
        surf["route_status"] = f"check_failed: {terr}"
    else:
        surf["route_status"] = "ok"
        if tposts:
            latest = max(tposts, key=lambda p: p["at"])
            surf["last_confirmed_post"] = {"at": iso(latest["at"]), "url": latest.get("url")}
        today = current.strftime("%Y-%m-%d")
        has_today = any(p["at"].strftime("%Y-%m-%d") == today for p in tposts)
        key = f"{today} daily"
        if has_today:
            surf["slots"][key] = {"status": "covered", "post_url": latest.get("url")}
        elif current.time() >= dt.time(23, 30):
            surf["slots"][key] = {"status": "missing"}
            register_missing("threads:anicca.en", surf, [key], False,
                             "Threads は日次プレゼンス判定（返信型が主）。")
        else:
            surf["slots"].setdefault(key, {"status": "pending"})

    # ---- X (stopped by rule; visibility only) ----
    surf = surface("x:diceai0", "x", "diceai0")
    surf["route"] = "postiz (integration disabled) / grok lane"
    surf["route_status"] = "stopped_by_rule (posting halted until restart conditions are met)"

    # ---- write outputs ----
    state["last_run"] = iso(current)
    state["runs"] = state.get("runs", 0) + 1
    state["version"] = 1
    for ikey in [k for k, v in incidents.items()
                 if (parse_dt(v.get("last_seen")) or current) < current - dt.timedelta(days=7)]:
        del incidents[ikey]
    if not dry:
        with open(state_path, "w") as f:
            json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
        changed_paths.add(STATE_REL)
        for lane, blocks in inbox_appends.items():
            rel = LANE_INBOX[lane]
            path = os.path.join(repo, rel)
            old = open(path).read() if os.path.isfile(path) else ""
            with open(path, "w") as f:
                f.write("".join(blocks) + old)
            changed_paths.add(rel)
        for fname, body in alerts:
            rel = f"{OUTBOX_DIR}/{fname}"
            with open(os.path.join(repo, rel), "w") as f:
                f.write(body)
            changed_paths.add(rel)
        if activity_lines:
            with open(os.path.join(repo, ACTIVITY_REL), "a") as f:
                f.write("\n".join(activity_lines) + "\n")
            changed_paths.add(ACTIVITY_REL)
    missing_total = sum(1 for s in surfaces.values()
                        for v in (s.get("slots") or {}).values()
                        if v.get("status") == "missing")
    print(f"sns_posting_watchdog run={state['runs']} at={iso(current)} "
          f"surfaces={len(surfaces)} missing_slots={missing_total} "
          f"incidents={len(incidents)} tasks={sum(len(v) for v in inbox_appends.values())} "
          f"alerts={len(alerts)} dry={dry}")
    if do_commit and not dry and changed_paths:
        ok = git_push_paths(repo, sorted(changed_paths),
                            f"sns-posting-watchdog: run {state['runs']} heartbeat + recovery ({iso(current)})")
        print(f"git push: {'ok' if ok else 'FAILED'} paths={sorted(changed_paths)}")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
