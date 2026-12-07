#!/usr/bin/env python3
"""Offline contract tests for T1207-0926-SNSRECOVERY-ANICCAJP.

Pins the two root causes measured 2026-12-07:
  1. sns_posting_watchdog judged accounts on hardcoded phantom slots that no scheduler produced.
     Expectations must come from the canonical schedule / the daily loop that actually runs.
  2. A declared ACTIVE cron job that is not installed is invisible (the watchdog itself died
     silently). cron_drift_check must report that drift.
Plus refresh_tiktok_queue must measure runway and refill idempotently.
"""
import datetime as dt
import glob
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "team", "scripts")
JST = dt.timezone(dt.timedelta(hours=9))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.argv = ["test"]
    spec.loader.exec_module(mod)
    return mod


w = load("sns_posting_watchdog")
rd = load("refresh_tiktok_queue")
cd = load("cron_drift_check")


class TestWatchdogExpectations(unittest.TestCase):
    def test_canonical_schedule_loaded_not_hardcoded(self):
        targets, holds = w.load_destinations(ROOT)
        self.assertEqual(targets.get("anicca.jp"), ["08:00", "16:00", "22:37"])
        # the old phantom list must be gone from the source
        src = open(os.path.join(SCRIPTS, "sns_posting_watchdog.py"), encoding="utf-8").read()
        self.assertNotIn('"anicca.jp":         ["12:30"', src)
        self.assertIn("anicca.jp", holds)

    def test_daily_loop_accounts_from_queue(self):
        accts = w.load_daily_loop_accounts(ROOT)
        self.assertIn("anicca.jp", accts)
        self.assertIn("anicca_buddha", accts)

    def test_daily_expectation_covered_when_post_that_day(self):
        day = dt.date(2026, 12, 7)
        posts = [{"at": dt.datetime(2026, 12, 7, 8, 45, tzinfo=JST), "url": "u"}]
        now = dt.datetime(2026, 12, 7, 22, 0, tzinfo=JST)
        self.assertEqual(w.daily_expectation("2026-12-07 daily", posts, now), "covered")

    def test_daily_expectation_missing_after_due_with_no_post(self):
        now = dt.datetime(2026, 12, 7, 22, 0, tzinfo=JST)
        # 12-06 blackout: no posts that day
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 21, tzinfo=JST), "url": "u"}]
        self.assertEqual(w.daily_expectation("2026-12-06 daily", posts, now), "missing")

    def test_daily_expectation_pending_before_due(self):
        now = dt.datetime(2026, 12, 7, 9, 0, tzinfo=JST)
        self.assertEqual(w.daily_expectation("2026-12-07 daily", [], now), "pending")

    def test_evaluate_expectation_daily_only_flags_real_blackout(self):
        # one post today, zero yesterday -> exactly one missing slot (yesterday)
        posts = [{"at": dt.datetime(2026, 12, 7, 8, 45, tzinfo=JST), "url": "u"}]
        now = dt.datetime(2026, 12, 7, 22, 0, tzinfo=JST)
        state = {"slots": {}}
        missing = w.evaluate_expectation(state, ["DAILY"], posts, now)
        self.assertEqual(missing, ["2026-12-06 daily"])
        self.assertEqual(state["slots"]["2026-12-07 daily"]["status"], "covered")

    def test_evaluate_expectation_empty_means_no_judgement(self):
        now = dt.datetime(2026, 12, 7, 22, 0, tzinfo=JST)
        self.assertEqual(w.evaluate_expectation({"slots": {}}, [], [], now), [])

    def test_legacy_phantom_slot_keys_are_pruned(self):
        # pre-fix state carried "2026-12-06 12:30" etc as missing; they must not survive a DAILY run
        now = dt.datetime(2026, 12, 7, 22, 0, tzinfo=JST)
        state = {"slots": {"2026-12-06 12:30": {"status": "missing"},
                           "2026-12-06 17:30": {"status": "missing"}}}
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 0, tzinfo=JST), "url": "u"}]
        w.evaluate_expectation(state, ["DAILY"], posts, now)
        self.assertNotIn("2026-12-06 12:30", state["slots"])
        self.assertIn("2026-12-07 daily", state["slots"])

    def test_explicit_cadence_still_uses_slot_logic(self):
        # a profile with an explicit canonical cadence keeps the original slot semantics
        now = dt.datetime(2026, 12, 7, 23, 59, tzinfo=JST)
        state = {"slots": {}}
        missing = w.evaluate_expectation(state, ["08:00"], [], now)
        self.assertIn("2026-12-07 08:00", missing)


class TestHeldRouteNotAnIncident(unittest.TestCase):
    """T1207-2315-SNSRECOVERY-ANICCA1234: a held profile (target_daily_limit 0, no cadence,
    not in the daily loop) with a disabled Postiz integration is in its *correct* state. The
    pre-fix watchdog flagged every such account as 'route dead -> publish today', minting 11
    phantom recovery tasks per run. Re-enabling would also evict a live channel (10-ch cap)."""

    def test_ani_cca1234_is_held_with_no_expectation(self):
        targets, holds = w.load_destinations(ROOT)
        daily = w.load_daily_loop_accounts(ROOT)
        self.assertIn("ani.cca1234", holds)
        self.assertEqual(holds["ani.cca1234"]["target_daily_limit"], 0)
        self.assertNotIn("ani.cca1234", daily)
        self.assertFalse(w.dead_route_is_incident([]))

    def test_held_profile_expectation_resolves_empty(self):
        targets, holds = w.load_destinations(ROOT)
        daily = w.load_daily_loop_accounts(ROOT)
        prof = "ani.cca1234"
        slots = w.POSTIZ_SLOTS.get(prof) or (["DAILY"] if prof in daily
                                              else ([] if prof in holds else targets.get(prof, [])))
        self.assertEqual(slots, [])

    def test_expected_account_dead_route_is_still_incident(self):
        # a profile the canonical schedule expects to post MUST still raise on a dead route
        self.assertTrue(w.dead_route_is_incident(["08:00", "16:00"]))
        self.assertTrue(w.dead_route_is_incident(["DAILY"]))

    def test_platform_derived_from_integration_not_default_tiktok(self):
        # the watchdog labelled instagram-standalone accounts as tiktok before this fix
        self.assertEqual(w.platform_of("instagram-standalone", "ani.cca1234"), "instagram")
        self.assertEqual(w.platform_of("youtube", "@anicca-ai"), "youtube")
        self.assertEqual(w.platform_of("linkedin", "daisuke-narita"), "linkedin")
        self.assertEqual(w.platform_of("tiktok", "anicca.jp"), "tiktok")
        self.assertEqual(w.platform_of("", "whatever"), "tiktok")


class TestCronDrift(unittest.TestCase):
    def test_detects_declared_but_not_installed(self):
        canon = "*/15 * * * * python3 team/scripts/sns_posting_watchdog.py --commit\n"
        live = "5 11 * * * python3 team/scripts/tiktok_daily.py\n"
        d = cd.parse_jobs(canon)
        l = cd.parse_jobs(live)
        self.assertIn("sns_posting_watchdog.py", d)
        self.assertNotIn("sns_posting_watchdog.py", l)

    def test_comment_lines_are_ignored(self):
        text = "# */5 * * * * python3 team/scripts/lane_supervisor.py\n"
        self.assertEqual(cd.parse_jobs(text), {})

    def test_no_drift_when_identical(self):
        text = "*/15 * * * * python3 team/scripts/sns_posting_watchdog.py\n"
        self.assertEqual(cd.parse_jobs(text), cd.parse_jobs(text))

    def test_check_exit_1_when_missing(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write("*/15 * * * * python3 team/scripts/sns_posting_watchdog.py\n")
            canon = fh.name
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write("5 11 * * * python3 team/scripts/tiktok_daily.py\n")
            live = fh.name
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cron_drift_check.py"),
                            "--canon", canon, "--live-file", live, "--check", "sns_posting_watchdog.py"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("DRIFT", r.stdout)
        os.unlink(canon)
        os.unlink(live)


class TestHeartbeatDeadMan(unittest.TestCase):
    def test_fresh_heartbeat_ok(self):
        now = dt.datetime.now(JST)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"last_run": now.isoformat()}, fh)
            path = fh.name
        age = cd.heartbeat_age_min(path)
        self.assertIsNotNone(age)
        self.assertLess(age, 1)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cron_drift_check.py"),
                            "--heartbeat", path, "--max-age-min", "45"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        os.unlink(path)

    def test_dead_heartbeat_detected(self):
        old = dt.datetime.now(JST) - dt.timedelta(hours=12)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"last_run": old.isoformat()}, fh)
            path = fh.name
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cron_drift_check.py"),
                            "--heartbeat", path, "--max-age-min", "45"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("STALE", r.stdout)
        os.unlink(path)

    def test_missing_heartbeat_is_unknown_not_ok(self):
        self.assertIsNone(cd.heartbeat_age_min("/nonexistent/heartbeat.json"))
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cron_drift_check.py"),
                            "--heartbeat", "/nonexistent/heartbeat.json"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)


class TestQueueRunway(unittest.TestCase):
    def test_runway_counts_fresh_items(self):
        q = {"items": [
            {"id": "a", "account": "@x", "used_on": None},
            {"id": "b", "account": "@x", "used_on": "2026-12-07"},
            {"id": "c", "account": "@x", "used_on": None},
        ]}
        per = rd.compute_runway(q)
        self.assertEqual(per["@x"]["fresh"], 2)
        self.assertEqual(per["@x"]["runway_days"], 2)

    def test_refill_respects_target_and_is_idempotent(self):
        tmp = tempfile.mkdtemp()
        bank = {
            "account": "@x", "source_url": "https://x.com/u/1", "footer": "f",
            "items": [
                {"slug": f"i{k}", "title": f"t{k}", "cta": "c", "lines": ["1", "2"],
                 "caption": f"cap {k}"}
                for k in range(5)
            ],
        }
        bank_path = os.path.join(tmp, "copy-bank-x.json")
        json.dump(bank, open(bank_path, "w"), ensure_ascii=False)
        q = {"focus_accounts": ["@x"], "items": []}
        old_bank_dir = rd.BANK_DIR
        rd.BANK_DIR = tmp
        old_root = rd.ROOT
        rd.ROOT = tmp
        try:
            log1 = rd.refill(q, target_days=3, dry=False)
            self.assertEqual(len(q["items"]), 3)
            n_before = len(q["items"])
            rd.refill(q, target_days=3, dry=False)  # already at target -> no change
            self.assertEqual(len(q["items"]), n_before)
            self.assertTrue(any("OK" in l for l in log1) or any("ADD" in l for l in log1))
        finally:
            rd.BANK_DIR = old_bank_dir
            rd.ROOT = old_root

    def test_copy_bank_captions_are_distinct(self):
        # Validate EVERY copy bank, not just anicca.jp: a duplicate caption inside any bank would be
        # blocked by the 7-day dedupe (so --refill silently under-fills), and a wrong line count or
        # missing cta would fail the card render at post time. T1207-2230-SNSRECOVERY-ANICCAJPX: the
        # bank this task added (anicca.jpx) joined the loop with fresh=0 runway=0d.
        banks = sorted(glob.glob(os.path.join(rd.BANK_DIR, "copy-bank-*.json")))
        if not banks:
            self.skipTest("no copy banks present")
        for path in banks:
            bank = json.load(open(path, encoding="utf-8"))
            caps = [i["caption"].strip() for i in bank["items"]]
            self.assertEqual(len(caps), len(set(caps)),
                             f"{os.path.basename(path)}: duplicate caption blocked by 7d dedupe")
            for i in bank["items"]:
                self.assertEqual(len(i["lines"]), 5, f"{os.path.basename(path)}: {i['slug']}")
                self.assertTrue(i["cta"] and i["title"], f"{os.path.basename(path)}: {i['slug']}")


class TestIgHeldRoute(unittest.TestCase):
    """T1207-2210-SNSRECOVERY-ANICCAEN: @anicca.en is on a canonical standing hold
    (muse_only_stop_our_tt_ig_yt_20261111, target_daily_limit 0). The IG branch used to judge it
    against 7 hardcoded slots and, because instagram-cli is absent on the box, mint a
    'route dead -> publish today' task every run. A held IG profile must be monitor-only (no
    route incident, no slot verdicts); a non-held IG account with a dead route must still raise."""

    def test_anicca_en_is_held_in_canonical_file(self):
        _targets, holds = w.load_destinations(ROOT)
        self.assertIn("anicca.en", holds)
        self.assertEqual(holds["anicca.en"]["target_daily_limit"], 0)

    def test_held_ig_set_includes_anicca_en(self):
        self.assertIn("anicca.en", w.IG_HELD)

    def test_held_ig_does_not_raise_route_incident(self):
        # replicate the branch decision: held -> monitor-only, no register_missing call
        _targets, holds = w.load_destinations(ROOT)
        held_ig = w.IG_HELD | {u for u in w.IG_SLOTS if w._norm_profile(u) in holds}
        self.assertIn("anicca.en", held_ig)
        # held means we skip register_missing; non-held honours dead_route_is_incident
        self.assertFalse("anicca.en" in (set(w.IG_SLOTS) - held_ig))
        # a non-held IG account with slots is still judged
        non_held = [u for u in w.IG_SLOTS if u not in held_ig]
        self.assertIn("anicca.company", non_held)
        self.assertTrue(w.dead_route_is_incident(w.IG_SLOTS["anicca.company"]))


class TestRetirePhantomTasks(unittest.TestCase):
    """T1207-2330-SNSRECOVERY-ANICCA1234: the code fix stopped NEW phantom tasks but the ones
    already written (75 open lines) kept being claimed. The generator must retire its own
    route-dead lines for held/no-expectation profiles, status-only and idempotently, while
    leaving a real slot-miss line and a genuinely-expected dead route untouched."""

    def _inbox(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        return tmp

    def _line(self, tid, prof, kind="route"):
        cited = (f"incident route|{kind if kind != 'route' else 'postiz'}:{prof}。"
                 if kind in ("route", "ig", "threads")
                 else f"incident postiz:{prof}|2026-12-07。")
        return (f"- [ ] @command-code {tid}: {prof}（tiktok）の枠 経路 が予定+30分を過ぎても"
                f"未確認。証跡: team/state/sns-posting-watchdog.json の {cited}")

    def test_retires_held_route_dead_only(self):
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        phantom = self._line("T1207-2330-SNSRECOVERY-ANICCA1234", "ani.cca1234", "route")
        real_miss = self._line("T1207-2330-SNSRECOVERY-ANICCAJP", "anicca.jp", "miss")
        expected_dead = self._line("T1207-2330-SNSRECOVERY-ANICCAHE", "anicca.he", "route")
        open(path, "w", encoding="utf-8").write("\n".join([phantom, real_miss, expected_dead]))
        # ani.cca1234 gone (held); anicca.jp miss day key + anicca.he route still live -> kept
        changed = w.retire_phantom_tasks(
            tmp, {"route|postiz:anicca.he": {"streak": 2},
                  "postiz:anicca.jp|2026-12-07": {"streak": 1}}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-2330-SNSRECOVERY-ANICCA1234", text)
        self.assertIn("RETIRED", text)
        self.assertIn("- [ ] @command-code T1207-2330-SNSRECOVERY-ANICCAJP", text)   # real miss kept
        self.assertIn("- [ ] @command-code T1207-2330-SNSRECOVERY-ANICCAHE", text)   # live dead route kept

    def test_no_retire_when_incident_still_exists(self):
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        open(path, "w", encoding="utf-8").write(
            self._line("T1207-2330-SNSRECOVERY-ANICCA1234", "ani.cca1234", "route"))
        changed = w.retire_phantom_tasks(
            tmp, {"route|postiz:ani.cca1234": {"streak": 1}}, dry=False)
        self.assertEqual(changed, [])
        self.assertIn("- [ ] ", open(path, encoding="utf-8").read())

    def test_idempotent_and_dry_run(self):
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        open(path, "w", encoding="utf-8").write(
            self._line("T1207-2330-SNSRECOVERY-ANICCA1234", "ani.cca1234", "route"))
        # dry run reports but does not write
        self.assertEqual(w.retire_phantom_tasks(tmp, {}, dry=True), [(rel, 1)])
        self.assertIn("- [ ] ", open(path, encoding="utf-8").read())
        # apply once, then a second run is a no-op
        self.assertEqual(len(w.retire_phantom_tasks(tmp, {}, dry=False)), 1)
        self.assertEqual(w.retire_phantom_tasks(tmp, {}, dry=False), [])
        self.assertNotIn("- [ ] @command-code T1207-2330-SNSRECOVERY-ANICCA1234",
                         open(path, encoding="utf-8").read())

    def test_retires_claimed_phantom_line(self):
        """T1207-2330-SNSRECOVERY-ANICCAAFFIRM: once a lane claims a phantom route-dead line it
        reads `- [~] ... — CLAIMED ...`. The pre-fix retirer only matched `- [ ]`, skipped the
        claimed line, and the loop re-claimed the same phantom every fire. A claimed line whose
        cited route|postiz incident is gone must retire too."""
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        claimed = (self._line("T1207-2330-SNSRECOVERY-ANICCAAFFIRM",
                              "anicca-affirmation-video", "route")
                   .replace("- [ ] ", "- [~] ", 1) + " — CLAIMED commandcode@box 2026-12-07 23:52 JST")
        real_miss = self._line("T1207-2330-SNSRECOVERY-ANICCAJP", "anicca.jp", "miss")
        open(path, "w", encoding="utf-8").write("\n".join([claimed, real_miss]))
        # route|postiz:anicca-affirmation-video is gone (held) -> the claimed phantom retires,
        # the real slot-miss line's day key is still live -> untouched.
        changed = w.retire_phantom_tasks(
            tmp, {"postiz:anicca.jp|2026-12-07": {"streak": 1}}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertNotIn("- [~] ", text)
        self.assertIn("- [x] @command-code T1207-2330-SNSRECOVERY-ANICCAAFFIRM", text)
        self.assertIn("RETIRED", text)
        self.assertIn("- [ ] @command-code T1207-2330-SNSRECOVERY-ANICCAJP", text)
        # idempotent: a second pass does nothing
        self.assertEqual(w.retire_phantom_tasks(
            tmp, {"postiz:anicca.jp|2026-12-07": {"streak": 1}}, dry=False), [])

    def test_kept_claimed_line_when_incident_present(self):
        """A claimed phantom whose route|postiz incident STILL exists is a real incident; keep it."""
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        claimed = (self._line("T1207-2330-SNSRECOVERY-ANICCAHE", "anicca.he", "route")
                   .replace("- [ ] ", "- [~] ", 1) + " — CLAIMED commandcode@box 2026-12-07 23:52 JST")
        open(path, "w", encoding="utf-8").write(claimed)
        changed = w.retire_phantom_tasks(tmp, {"route|postiz:anicca.he": {"streak": 2}}, dry=False)
        self.assertEqual(changed, [])
        self.assertIn("- [~] ", open(path, encoding="utf-8").read())

    def test_retires_ig_route_dead_line(self):
        """T1207-2210-SNSRECOVERY-ANICCAEN: a `route|ig:` line (held @anicca.en with the absent
        instagram-cli rail) must retire once its incident is gone, and stay open when it exists."""
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        phantom = self._line("T1207-2210-SNSRECOVERY-ANICCAEN", "anicca.en", "ig")
        expected = self._line("T1207-2210-SNSRECOVERY-ANICCACOMPAN", "anicca.company", "ig")
        open(path, "w", encoding="utf-8").write("\n".join([phantom, expected]))
        # anicca.en held -> its incident is gone; anicca.company is a real non-held dead route -> kept
        changed = w.retire_phantom_tasks(
            tmp, {"route|ig:anicca.company": {"streak": 3}}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-2210-SNSRECOVERY-ANICCAEN", text)
        self.assertIn("route|ig:anicca.en", text)  # reason names the exact retiring key
        self.assertIn("- [ ] @command-code T1207-2210-SNSRECOVERY-ANICCACOMPAN", text)
        # idempotent
        self.assertEqual(w.retire_phantom_tasks(tmp, {"route|ig:anicca.company": {"streak": 3}},
                                               dry=False), [])


class TestIgSlotMissPhantom(unittest.TestCase):
    """T1207-2210-SNSRECOVERY-ANICCAJPVIDE: @anicca.jp.videos is held exactly like @anicca.en
    (canonical `muse_only_stop_our_tt_ig_yt_20261111`, target_daily_limit 0) and instagram-cli is
    absent. The ANICCAEN fix dropped the `route|ig:` key but left the *day-scoped slot-miss* key
    `ig:<user>|<day>` and its `incident ig:<user>|<day>` inbox line open forever — the same
    re-claim loop, one family over. A held profile must clear both key families, and the retirer
    must retire slot-miss lines whose day key is gone while keeping a real slot-miss line."""

    def _inbox(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        return tmp

    def _slot_line(self, tid, prof, day, marker=" "):
        return (f"- [{marker}] @command-code {tid}: {prof}（instagram）の枠 {day} 02:00 が予定+30分"
                f"を過ぎても未確認。証跡: team/state/sns-posting-watchdog.json の "
                f"incident ig:{prof}|{day}。")

    def test_anicca_jp_videos_is_held_in_canonical_file(self):
        _targets, holds = w.load_destinations(ROOT)
        self.assertIn("anicca.jp.videos", holds)
        self.assertEqual(holds["anicca.jp.videos"]["target_daily_limit"], 0)

    def test_clear_ig_incidents_drops_route_and_day_keys(self):
        incidents = {
            "route|ig:anicca.jp.videos": {"streak": 1},
            "ig:anicca.jp.videos|2026-12-07": {"streak": 3},
            "route|ig:anicca.company": {"streak": 1},
            "ig:anicca.company|2026-12-07": {"streak": 1},
        }
        w._clear_ig_incidents(incidents, "anicca.jp.videos")
        self.assertNotIn("route|ig:anicca.jp.videos", incidents)
        self.assertNotIn("ig:anicca.jp.videos|2026-12-07", incidents)
        # other profiles untouched
        self.assertIn("route|ig:anicca.company", incidents)
        self.assertIn("ig:anicca.company|2026-12-07", incidents)

    def test_retires_slot_miss_line_when_day_key_gone(self):
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        phantom = self._slot_line("T1207-0924-SNSRECOVERY-ANICCAJPVIDE",
                                  "anicca.jp.videos", "2026-12-07")
        real = self._slot_line("T1207-0924-SNSRECOVERY-ANICCACOMPAN",
                              "anicca.company", "2026-12-07")
        open(path, "w", encoding="utf-8").write("\n".join([phantom, real]))
        # anicca.jp.videos day key gone (held); anicca.company miss still live -> kept
        changed = w.retire_phantom_tasks(
            tmp, {"ig:anicca.company|2026-12-07": {"streak": 2}}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-0924-SNSRECOVERY-ANICCAJPVIDE", text)
        self.assertIn("ig:anicca.jp.videos|2026-12-07", text)  # reason names the exact key
        self.assertIn("- [ ] @command-code T1207-0924-SNSRECOVERY-ANICCACOMPAN", text)  # real kept
        # idempotent
        self.assertEqual(w.retire_phantom_tasks(
            tmp, {"ig:anicca.company|2026-12-07": {"streak": 2}}, dry=False), [])

    def test_retires_claimed_slot_miss_line(self):
        tmp = self._inbox()
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        claimed = self._slot_line("T1207-2210-SNSRECOVERY-ANICCAJPVIDE",
                                  "anicca.jp.videos", "2026-12-07", marker="~")
        claimed += " — CLAIMED commandcode@box 2026-12-08 02:32 JST"
        open(path, "w", encoding="utf-8").write(claimed)
        changed = w.retire_phantom_tasks(tmp, {}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertNotIn("- [~] ", text)
        self.assertIn("- [x] @command-code T1207-2210-SNSRECOVERY-ANICCAJPVIDE", text)
        self.assertIn("RETIRED", text)
        self.assertEqual(w.retire_phantom_tasks(tmp, {}, dry=False), [])


class TestPreStockPhantom(unittest.TestCase):
    """T1207-2230-SNSRECOVERY-ANICCAHE: @anicca.he joined focus_accounts / the daily loop on
    2026-12-07 (its only original item is tt-he-2026-12-07-…), so a '2026-12-06 daily' MISSING
    on 12-07 was a day it had no stock and was never expected to post. Judging *yesterday*
    unconditionally was the watchdog bug. A real blackout on/after the first-stock day must
    still flag, and @anicca.he must no longer carry the stale monitor-only posture."""

    def test_load_daily_loop_since_reads_earliest_item_date(self):
        since = w.load_daily_loop_since(ROOT)
        self.assertEqual(since.get("anicca.he"), dt.date(2026, 12, 7))
        self.assertEqual(since.get("anicca.jp"), dt.date(2026, 12, 6))
        self.assertLessEqual(since.get("anicca_buddha"), dt.date(2026, 11, 28))

    def test_since_clears_pre_stock_phantom(self):
        now = dt.datetime(2026, 12, 7, 22, 30, tzinfo=JST)   # incident first_seen
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 24, tzinfo=JST), "url": "u"}]
        state = {"slots": {"2026-12-06 daily": {"status": "missing"}}}
        missing = w.evaluate_expectation(state, ["DAILY"], posts, now,
                                         since=dt.date(2026, 12, 7))
        self.assertEqual(missing, [])
        self.assertNotIn("2026-12-06 daily", state["slots"])   # stale pre-stock verdict dropped
        self.assertEqual(state["slots"]["2026-12-07 daily"]["status"], "covered")

    def test_since_does_not_mask_real_blackout(self):
        # anicca.jp had stock since 12-06 and posted nothing -> both days still flagged
        now = dt.datetime(2026, 12, 7, 22, 30, tzinfo=JST)
        missing = w.evaluate_expectation({"slots": {}}, ["DAILY"], [], now,
                                         since=dt.date(2026, 12, 6))
        self.assertEqual(missing, ["2026-12-06 daily", "2026-12-07 daily"])

    def test_pre_stock_key_dropped_even_outside_window(self):
        # 12-06 is outside yesterday+today (12-07/12-08); a leftover pre-fix key must still go
        now = dt.datetime(2026, 12, 8, 1, 0, tzinfo=JST)
        state = {"slots": {"2026-12-06 daily": {"status": "missing"},
                           "2026-12-07 daily": {"status": "covered"}}}
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 0, tzinfo=JST), "url": "u"}]
        w.evaluate_expectation(state, ["DAILY"], posts, now, since=dt.date(2026, 12, 7))
        self.assertNotIn("2026-12-06 daily", state["slots"])
        self.assertEqual(state["slots"]["2026-12-08 daily"]["status"], "pending")

    def test_daily_keys_are_age_pruned(self):
        now = dt.datetime(2026, 12, 8, 1, 0, tzinfo=JST)
        state = {"slots": {"2026-12-01 daily": {"status": "missing"},
                           "2026-12-07 daily": {"status": "covered"}}}
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 0, tzinfo=JST), "url": "u"}]
        w.evaluate_expectation(state, ["DAILY"], posts, now)
        self.assertNotIn("2026-12-01 daily", state["slots"])   # older than PRUNE_DAYS
        self.assertIn("2026-12-07 daily", state["slots"])

    def test_anicca_he_is_not_monitor_only(self):
        # it joined the daily loop 12-07, so it must not also read monitor-only (contradiction)
        self.assertNotIn("anicca.he", w.POSTIZ_MONITOR_ONLY)
        self.assertIn("anicca.he", w.load_daily_loop_accounts(ROOT))

    def test_held_monitor_only_profile_keeps_label(self):
        # a held / route-not-connected profile with an empty expectation is not judged by the main
        # loop, so the monitor-only loop must still label it (narrowing the guard must not drop it).
        targets, holds = w.load_destinations(ROOT)
        daily = w.load_daily_loop_accounts(ROOT)
        prof = "anicca.jp1"
        if prof in daily:
            self.skipTest("anicca.jp1 now in the daily loop; pick another held profile")
        expectation = w.POSTIZ_SLOTS.get(prof) or (
            ["DAILY"] if prof in daily else ([] if prof in holds else targets.get(prof, [])))
        self.assertEqual(expectation, [])
        self.assertFalse(bool(expectation))  # empty -> not judged -> monitor-only loop keeps it


class TestIgRailAbsentRoute(unittest.TestCase):
    """T1207-2210-SNSRECOVERY-HONNEHONYAKU: the Instagram rail (instagram-cli, Meta direct) lives on
    the Muse VM's /opt/hatch/bin, not the box, so every IG check on this host fails exit=127/ENOENT.
    That is a fact about the HOST, not the account. A held profile stays monitor-only (no incident);
    a non-held account with slots still raises (the gate is not weakened) but is labelled
    `unverified_on_host`, not `check_failed` (a platform outage it is not)."""

    ERR = ("instagram-cli exit=127 [Errno 2] No such file or directory: "
           "'/opt/hatch/bin/instagram-cli'")

    def test_rail_absent_detected(self):
        self.assertTrue(w.ig_rail_absent(self.ERR))
        self.assertFalse(w.ig_rail_absent("instagram-cli output unparseable"))
        self.assertFalse(w.ig_rail_absent(""))

    def test_non_held_rail_absent_still_raises_but_labelled_host(self):
        mode, status = w.ig_failure_verdict(self.ERR, held=False)
        self.assertEqual(mode, "rail_absent")
        self.assertTrue(status.startswith("unverified_on_host:"))
        self.assertNotIn("check_failed", status)

    def test_held_rail_absent_is_monitor_only_not_incident(self):
        mode, status = w.ig_failure_verdict(self.ERR, held=True)
        self.assertEqual(mode, "held")   # held: never an incident, whatever the rail does
        self.assertTrue(status.startswith("unverified_on_host:"))

    def test_non_held_platform_failure_is_check_failed(self):
        mode, status = w.ig_failure_verdict("rate limited 429", held=False)
        self.assertEqual(mode, "platform")
        self.assertTrue(status.startswith("check_failed:"))

    def test_honnehonyaku_is_non_held_expected(self):
        # it must NOT be a canonical hold — the incident for it is real
        _targets, holds = w.load_destinations(ROOT)
        self.assertNotIn("honnehonyaku", holds)
        self.assertIn("honnehonyaku", w.IG_SLOTS)
        self.assertTrue(w.dead_route_is_incident(w.IG_SLOTS["honnehonyaku"]))

    def test_instagram_rail_lane_is_muse(self):
        # the IG "publish today" task must go to the lane that owns instagram-cli, not the box
        self.assertEqual(w.LANE_OF_PLATFORM.get("instagram"), "muse")
        self.assertIn("muse", w.LANE_INBOX)


class TestMigrateMisroutedIgTasks(unittest.TestCase):
    """A box lane cannot run instagram-cli, so an OPEN IG recovery line routed there can only loop
    to rc=124. The migration moves the task to the rail owner (muse), keeps the incident (real for a
    non-held account), is id-stable (no duplicate on re-run), and never touches a held/no-IG line."""

    def _repo(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        return tmp

    def _line(self, lane, tid, acct, ikey):
        return (f"- [ ] @{lane} {tid}: {acct}（instagram）の枠 経路 が予定+30分を過ぎても"
                f"未確認。証跡: team/state/sns-posting-watchdog.json の incident {ikey}。")

    def _lane_of(self):
        return {"instagram": "muse", "tiktok": "command-code", "x": "grok"}

    def test_moves_open_ig_line_to_muse_keeps_incident(self):
        tmp = self._repo()
        cc = w.LANE_INBOX["command-code"]
        igline = self._line("command-code", "T1207-2210-SNSRECOVERY-HONNEHONYAKU",
                            "honnehonyaku", "route|ig:honnehonyaku")
        open(os.path.join(tmp, cc), "w", encoding="utf-8").write(igline)
        changed = w.migrate_misrouted_ig_tasks(tmp, self._lane_of(), dry=False)
        self.assertEqual(changed, [(cc, 1)])
        cc_text = open(os.path.join(tmp, cc), encoding="utf-8").read()
        self.assertIn("- [x] @command-code T1207-2210-SNSRECOVERY-HONNEHONYAKU", cc_text)
        self.assertIn("RE-ROUTED", cc_text)
        self.assertIn("route|ig:honnehonyaku", cc_text)   # incident is preserved/named
        m_text = open(os.path.join(tmp, w.LANE_INBOX["muse"]), encoding="utf-8").read()
        self.assertIn("- [ ] @muse T1207-2210-SNSRECOVERY-HONNEHONYAKU", m_text)
        self.assertIn("（instagram）", m_text)

    def test_idempotent_no_duplicate_task(self):
        tmp = self._repo()
        cc = w.LANE_INBOX["command-code"]
        igline = self._line("command-code", "T1207-2210-SNSRECOVERY-HONNEHONYAKU",
                            "honnehonyaku", "route|ig:honnehonyaku")
        open(os.path.join(tmp, cc), "w", encoding="utf-8").write(igline)
        w.migrate_misrouted_ig_tasks(tmp, self._lane_of(), dry=False)
        # second run: the box line is now [x], so nothing matches
        self.assertEqual(w.migrate_misrouted_ig_tasks(tmp, self._lane_of(), dry=False), [])
        m_text = open(os.path.join(tmp, w.LANE_INBOX["muse"]), encoding="utf-8").read()
        self.assertEqual(m_text.count("T1207-2210-SNSRECOVERY-HONNEHONYAKU:"), 1)

    def test_dry_run_does_not_write(self):
        tmp = self._repo()
        cc = w.LANE_INBOX["command-code"]
        igline = self._line("command-code", "T1207-2210-SNSRECOVERY-HONNEHONYAKU",
                            "honnehonyaku", "route|ig:honnehonyaku")
        open(os.path.join(tmp, cc), "w", encoding="utf-8").write(igline)
        changed = w.migrate_misrouted_ig_tasks(tmp, self._lane_of(), dry=True)
        self.assertEqual(changed, [(cc, 1)])
        self.assertIn("- [ ] @command-code", open(os.path.join(tmp, cc), encoding="utf-8").read())
        self.assertFalse(os.path.isfile(os.path.join(tmp, w.LANE_INBOX["muse"])))

    def test_does_not_touch_non_ig_line(self):
        tmp = self._repo()
        cc = w.LANE_INBOX["command-code"]
        tt = self._line("command-code", "T1207-0926-SNSRECOVERY-HONNEVIDEO",
                        "honnevideo", "postiz:honnevideo|2026-12-07")
        open(os.path.join(tmp, cc), "w", encoding="utf-8").write(tt)
        self.assertEqual(w.migrate_misrouted_ig_tasks(tmp, self._lane_of(), dry=False), [])
        self.assertIn("- [ ] @command-code", open(os.path.join(tmp, cc), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
