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
        path = os.path.join(rd.BANK_DIR, "copy-bank-anicca.jp.json")
        if not os.path.isfile(path):
            self.skipTest("copy bank absent")
        bank = json.load(open(path, encoding="utf-8"))
        caps = [i["caption"].strip() for i in bank["items"]]
        self.assertEqual(len(caps), len(set(caps)), "duplicate caption would be blocked by 7d dedupe")
        for i in bank["items"]:
            self.assertEqual(len(i["lines"]), 5)
            self.assertTrue(i["cta"])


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
        cited = f"incident route|postiz:{prof}。" if kind == "route" else f"incident postiz:{prof}|2026-12-07。"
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
        # ani.cca1234 gone (held); anicca.he still a live route incident -> kept; miss line kept
        changed = w.retire_phantom_tasks(
            tmp, {"route|postiz:anicca.he": {"streak": 2}}, dry=False)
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
        # the real slot-miss line is untouched.
        changed = w.retire_phantom_tasks(tmp, {}, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertNotIn("- [~] ", text)
        self.assertIn("- [x] @command-code T1207-2330-SNSRECOVERY-ANICCAAFFIRM", text)
        self.assertIn("RETIRED", text)
        self.assertIn("- [ ] @command-code T1207-2330-SNSRECOVERY-ANICCAJP", text)
        # idempotent: a second pass does nothing
        self.assertEqual(w.retire_phantom_tasks(tmp, {}, dry=False), [])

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
