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

    def test_refill_does_not_duplicate_a_fresh_queued_caption(self):
        # T1209-1215-SNSRECOVERY-ANICCASLIDES: item ids carry the run date, so the old used-only
        # caption filter re-added a caption already FRESH in the queue under a new date-id
        # (@anicca_slideshow overthinking-loop 12-08 fresh -> 12-09 duplicate), which the 7-day
        # exact-caption gate then blocks. Refill must skip a caption present anywhere in the queue.
        tmp = tempfile.mkdtemp()
        bank = {
            "account": "@x", "source_url": "https://x.com/u/1", "footer": "f",
            "items": [
                {"slug": "dup", "title": "A", "cta": "c", "lines": ["1", "2"], "caption": "cap A"},
                {"slug": "new", "title": "B", "cta": "c", "lines": ["1", "2"], "caption": "cap B"},
            ],
        }
        bank_path = os.path.join(tmp, "copy-bank-x.json")
        json.dump(bank, open(bank_path, "w"), ensure_ascii=False)
        # cap A already sits in the queue, fresh (never posted); target=2 so refill wants 1 more.
        q = {"focus_accounts": ["@x"], "items": [
            {"id": "tt-x-old-dup", "account": "@x", "caption": "cap A"},
        ]}
        old_bank_dir, old_root = rd.BANK_DIR, rd.ROOT
        rd.BANK_DIR, rd.ROOT = tmp, tmp
        try:
            rd.refill(q, target_days=2, dry=False)
        finally:
            rd.BANK_DIR, rd.ROOT = old_bank_dir, old_root
        caps = [i["caption"] for i in q["items"]]
        self.assertEqual(caps.count("cap A"), 1, "a fresh queued caption must not be re-added")
        self.assertIn("cap B", caps, "refill must add the genuinely unused caption")
        self.assertEqual(len(q["items"]), 2)

    def test_dry_refill_writes_no_card_lines_file(self):
        # A --refill --dry-run preview must not leave orphan card-lines files or mutate the queue.
        tmp = tempfile.mkdtemp()
        bank = {"account": "@x", "source_url": "https://x.com/u/1", "footer": "f",
                "items": [{"slug": "only", "title": "T", "cta": "c", "lines": ["1", "2"],
                           "caption": "cap only"}]}
        json.dump(bank, open(os.path.join(tmp, "copy-bank-x.json"), "w"), ensure_ascii=False)
        q = {"focus_accounts": ["@x"], "items": []}
        old_bank_dir, old_root = rd.BANK_DIR, rd.ROOT
        rd.BANK_DIR, rd.ROOT = tmp, tmp
        try:
            rd.refill(q, target_days=1, dry=True)
            written = glob.glob(os.path.join(tmp, "card-lines-*.json"))
        finally:
            rd.BANK_DIR, rd.ROOT = old_bank_dir, old_root
        self.assertEqual(written, [], "--dry-run must not write card-lines files")
        self.assertEqual(q["items"], [], "--dry-run must not mutate the queue")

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


class TestRefillCommit(unittest.TestCase):
    """T1209-1230-SNSRECOVERY-ANICCASLIDES: a refill cron must PUSH queue additions, because the
    poster reads the queue from origin/main via its reset worktree. --commit must be accepted and
    _commit() must no-op when nothing changed, else commit+message when the queue moved."""

    def _git(self, cwd, *args):
        return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)

    def test_commit_flag_is_accepted(self):
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "refresh_tiktok_queue.py"),
             "--refill", "--commit", "--dry-run"],
            capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("unrecognized arguments", r.stderr)

    def test_commit_helper_noop_when_unchanged_then_commits_change(self):
        tmp = tempfile.mkdtemp()
        self._git(tmp, "init", "-q")
        self._git(tmp, "config", "user.email", "t@example.com")
        self._git(tmp, "config", "user.name", "t")
        subdir = os.path.join(tmp, "team", "distribution", "shortform")
        os.makedirs(subdir, exist_ok=True)
        f = os.path.join(subdir, "tiktok-queue.json")
        json.dump({"x": 1}, open(f, "w"))
        self._git(tmp, "add", "-A")
        self._git(tmp, "commit", "-q", "-m", "base")
        head0 = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        old_root = rd.ROOT
        rd.ROOT = tmp
        try:
            rd._commit("noop", ["team/distribution/shortform"])
            self.assertEqual(self._git(tmp, "rev-parse", "HEAD").stdout.strip(), head0,
                             "no change under the path must not create a commit")
            json.dump({"x": 2}, open(f, "w"))
            rd._commit("cron: refill", ["team/distribution/shortform"])
        finally:
            rd.ROOT = old_root
        head1 = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(head1, head0, "a real change must be committed even with no remote")
        self.assertIn("refill", self._git(tmp, "log", "-1", "--pretty=%s").stdout)


class TestPosterRetryCadence(unittest.TestCase):
    """T1209-1401-SNSRECOVERY-ANICCASLIDES: the TikTok daily poster retried only at 11:05 and 19:05,
    so one transient upload failure left a daily-loop account MISSING for 8h before any second
    attempt (the watchdog then re-fired a recovery task every 15 min). Pin a retry cadence: after the
    morning primary there must be another attempt within RETRY_GAP_H hours. tiktok_daily skips
    accounts already posted today (line ~111), so extra slots only retry the failures."""

    RETRY_GAP_H = 4

    def _active_poster_line(self):
        path = os.path.join(ROOT, "team", "state", "box-worker-crontab.txt")
        for raw in open(path, encoding="utf-8"):
            line = raw.strip()
            if line.startswith("#") or "tiktok_daily.py" not in line:
                continue
            return line
        self.fail("no active tiktok_daily.py cron line in box-worker-crontab.txt")

    def test_poster_has_a_retry_within_gap_after_the_morning_primary(self):
        line = self._active_poster_line()
        fields = line.split()
        minute, hour = fields[0], fields[1]
        self.assertEqual(minute, "5", "the cadence test assumes the :05 minute field")
        hours = sorted(int(h) for h in hour.split(","))
        self.assertGreaterEqual(len(hours), 2, "need a retry slot beyond the morning primary")
        self.assertLessEqual(hours[0], 12, "the morning primary must fire by noon")
        self.assertGreaterEqual(hours[-1], 19, "keep the evening retry slot")
        gaps = [b - a for a, b in zip(hours, hours[1:])]
        self.assertLessEqual(
            max(gaps), self.RETRY_GAP_H,
            f"retry gap {max(gaps)}h > {self.RETRY_GAP_H}h; a transient failure would leave a "
            f"daily-loop account MISSING that long; hours={hours}")


class TestStaleCheckoutGuard(unittest.TestCase):
    """T1209-1315-SNSRECOVERY-ANICCASLIDES: the box cron is
    `cd posting-wt && git fetch origin main && git reset --hard origin/main; flock ... tiktok_daily.py`,
    so a fetch/reset failure leaves the poster running from a stale checkout. posting-wt is
    branch-switched by the backup pass (measured 2026-12-09: on `backup/2026-12-09-posting-wt`, 101
    commits behind, the upload retry absent) — the same stranded-checkout class that blacked out
    YouTube (T1207-1023). `tiktok_daily.checkout_staleness` must refuse only when HEAD is positively
    behind origin/main, and allow equal/ahead/unresolvable so it cannot false-block a real post."""

    def _git(self, cwd, *args):
        return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)

    def _repo(self):
        tmp = tempfile.mkdtemp()
        self._git(tmp, "init", "-q")
        self._git(tmp, "config", "user.email", "t@example.com")
        self._git(tmp, "config", "user.name", "t")
        open(os.path.join(tmp, "f"), "w").write("a")
        self._git(tmp, "add", "-A")
        self._git(tmp, "commit", "-q", "-m", "A")
        return tmp

    def test_equal_head_is_not_stale(self):
        td = load("tiktok_daily")
        tmp = self._repo()
        a = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        self._git(tmp, "update-ref", "refs/remotes/origin/main", a)
        stale, detail = td.checkout_staleness(tmp)
        self.assertFalse(stale, detail)
        self.assertIn("HEAD==origin/main", detail)

    def test_behind_is_stale(self):
        td = load("tiktok_daily")
        tmp = self._repo()
        a = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        open(os.path.join(tmp, "f"), "w").write("b")
        self._git(tmp, "commit", "-q", "-am", "B")
        b = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        self._git(tmp, "update-ref", "refs/remotes/origin/main", b)
        # detach at the older commit: HEAD=A is one commit behind origin/main=B
        self._git(tmp, "checkout", "-q", "--detach", a)
        stale, detail = td.checkout_staleness(tmp)
        self.assertTrue(stale, detail)
        self.assertIn("behind origin/main", detail)

    def test_ahead_is_not_stale(self):
        td = load("tiktok_daily")
        tmp = self._repo()
        a = self._git(tmp, "rev-parse", "HEAD").stdout.strip()
        open(os.path.join(tmp, "f"), "w").write("b")
        self._git(tmp, "commit", "-q", "-am", "B")
        # origin/main still at A (an ancestor of HEAD) -> local commits ahead are allowed
        self._git(tmp, "update-ref", "refs/remotes/origin/main", a)
        stale, detail = td.checkout_staleness(tmp)
        self.assertFalse(stale, detail)
        self.assertIn("not behind", detail)

    def test_unresolvable_refs_do_not_block(self):
        td = load("tiktok_daily")
        tmp = tempfile.mkdtemp()  # not a git repo
        stale, detail = td.checkout_staleness(tmp)
        self.assertFalse(stale, detail)
        self.assertIn("refs unavailable", detail)


class TestPushEvidenceOnPartialFailure(unittest.TestCase):
    """T1209-1123-TAKEOVER-TIKTOK: a failure in ONE account must not discard the evidence for the
    accounts that posted. The box cron resets posting-wt to origin/main before each run, so if
    tiktok_daily's end-of-run push is skipped (old `and rc == 0` gate), the successful posts'
    used_on/ACTIVITY/ledger never reach main and the next 2h slot re-posts the same items. Measured
    2026-12-09: identical captions published twice per account. Pin: (1) push retries the race and
    reports failure, (2) the end-of-run push is not conditioned on rc==0."""

    class _R:
        def __init__(self, rc):
            self.returncode = rc

    def _fake_sh(self, push_rcs):
        seq = list(push_rcs)
        calls = {"push": 0}

        def fake(cmd, **kw):
            if cmd[:2] == ["git", "push"]:
                calls["push"] += 1
                return TestPushEvidenceOnPartialFailure._R(seq.pop(0) if seq else 1)
            return TestPushEvidenceOnPartialFailure._R(0)

        return fake, calls

    def test_push_retries_then_succeeds(self):
        td = load("tiktok_daily")
        fake, calls = self._fake_sh([1, 0])  # first push fails, second succeeds
        orig = td.sh
        td.sh = fake
        try:
            self.assertTrue(td.push("msg", attempts=3))
        finally:
            td.sh = orig
        self.assertEqual(calls["push"], 2, "must retry after a non-fast-forward, not give up")

    def test_push_gives_up_and_returns_false(self):
        td = load("tiktok_daily")
        fake, calls = self._fake_sh([1, 1, 1])
        orig = td.sh
        td.sh = fake
        try:
            self.assertFalse(td.push("msg", attempts=3))
        finally:
            td.sh = orig
        self.assertEqual(calls["push"], 3, "must exhaust attempts and report failure")

    def test_end_of_run_push_is_not_gated_on_rc_zero(self):
        src = open(os.path.join(SCRIPTS, "tiktok_daily.py"), encoding="utf-8").read()
        self.assertNotIn("not args.dry_run and rc == 0:", src,
                         "the push must not be skipped when one account failed")
        self.assertIn("if args.push and not args.dry_run:", src)
        self.assertIn("evidence push failed", src,
                      "a failed evidence push must surface, not be swallowed")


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

    def test_load_daily_loop_since_floors_at_contract_start(self):
        # T1207-0926-SNSRECOVERY-ANICCAAFFIRM: the daily poster cron first existed 2026-12-07 09:30
        # JST (2d5e270b65), so no account can be expected to post before DAILY_LOOP_CONTRACT_START
        # — regardless of how old its queue items are. @aniccaaffirmation carried an 11-28 item and
        # kept reading a 12-06 MISSING for a day no cron could post.
        since = w.load_daily_loop_since(ROOT)
        self.assertEqual(w.DAILY_LOOP_CONTRACT_START, dt.date(2026, 12, 7))
        for prof in ("aniccaaffirmation", "anicca.jp", "anicca.jp4", "anicca_buddha",
                     "anicca_slideshow", "honnevideo", "anicca.he"):
            self.assertGreaterEqual(since.get(prof), dt.date(2026, 12, 7),
                                    f"{prof} since must not predate the scheduler contract")
        self.assertEqual(since.get("anicca.he"), dt.date(2026, 12, 7))

    def test_contract_start_clears_12_06_phantom_for_any_account(self):
        # 12-06 predates the contract start -> never a slot verdict, even with an 11-28 item and a
        # 12-07 post. This is the exact @aniccaaffirmation case in the T1207-0926 task.
        now = dt.datetime(2026, 12, 8, 7, 45, tzinfo=JST)
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 19, tzinfo=JST), "url": "u"}]
        state = {"slots": {"2026-12-06 daily": {"status": "missing"}}}
        missing = w.evaluate_expectation(state, ["DAILY"], posts, now,
                                         since=w.DAILY_LOOP_CONTRACT_START)
        self.assertNotIn("2026-12-06 daily", state["slots"])
        self.assertNotIn("2026-12-06 daily", missing)

    def test_contract_start_does_not_mask_real_blackout_on_12_07(self):
        # A no-post day on/after the floor is still a real MISSING (gate not weakened).
        now = dt.datetime(2026, 12, 8, 12, 0, tzinfo=JST)
        missing = w.evaluate_expectation({"slots": {}}, ["DAILY"], [], now,
                                         since=w.DAILY_LOOP_CONTRACT_START)
        self.assertEqual(missing, ["2026-12-07 daily", "2026-12-08 daily"])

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


class TestResolvedDayIncidentCleared(unittest.TestCase):
    """T1207-0926-SNSRECOVERY-OBOUANICCA: @obou_anicca was flagged MISSING at the 12-07 11:35 check,
    wrote `postiz:obou_anicca|2026-12-07`, then posted 17:30 the same day. The daily-loop else-branch
    cleared only *today's* key, so the older resolved key survived and its inbox line was re-claimed
    every fire. `_clear_resolved_day_incidents` drops a day-key only when its day is covered by a
    PUBLISHED post or predates the account's first stock; a genuinely uncovered day is kept."""

    def _state(self, days):
        return {f"postiz:obou_anicca|{d}": {"streak": 9, "task_written": True} for d in days}

    def test_covered_day_key_is_cleared(self):
        inc = self._state(["2026-12-07"])
        posts = [{"at": dt.datetime(2026, 12, 7, 17, 30, tzinfo=JST), "url": "u"}]
        slots = {"2026-12-07 daily": {"status": "covered"}, "2026-12-08 daily": {"status": "pending"}}
        w._clear_resolved_day_incidents(inc, "obou_anicca", dt.date(2026, 12, 7), posts, slots)
        self.assertEqual(inc, {})

    def test_uncovered_day_key_is_kept(self):
        # 12-07 missed and never got a post -> a real incident; do not clear.
        inc = self._state(["2026-12-07"])
        w._clear_resolved_day_incidents(inc, "obou_anicca", dt.date(2026, 12, 6), [], {})
        self.assertIn("postiz:obou_anicca|2026-12-07", inc)

    def test_pre_stock_day_key_is_cleared(self):
        inc = self._state(["2026-12-06"])
        w._clear_resolved_day_incidents(inc, "obou_anicca", dt.date(2026, 12, 7), [], {})
        self.assertEqual(inc, {})

    def test_open_miss_keeps_day_key_even_if_detection_day_covered(self):
        # anicca.jp-style: 12-07 got a post (detection day covered) but 12-06 is a REAL blackout,
        # so the incident key must stay or that miss goes untracked.
        inc = self._state(["2026-12-07"])
        posts = [{"at": dt.datetime(2026, 12, 7, 9, 21, tzinfo=JST), "url": "u"}]
        slots = {"2026-12-06 daily": {"status": "missing"},
                 "2026-12-07 daily": {"status": "covered"}}
        w._clear_resolved_day_incidents(inc, "obou_anicca", dt.date(2026, 12, 6), posts, slots)
        self.assertIn("postiz:obou_anicca|2026-12-07", inc)

    def test_other_profile_keys_untouched(self):
        inc = self._state(["2026-12-07"])
        inc["postiz:anicca.jp|2026-12-07"] = {"streak": 3}
        posts = [{"at": dt.datetime(2026, 12, 7, 17, 30, tzinfo=JST), "url": "u"}]
        slots = {"2026-12-07 daily": {"status": "covered"}, "2026-12-08 daily": {"status": "pending"}}
        w._clear_resolved_day_incidents(inc, "obou_anicca", dt.date(2026, 12, 7), posts, slots)
        self.assertEqual(list(inc), ["postiz:anicca.jp|2026-12-07"])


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


class TestFocusAccountRunwaySafety(unittest.TestCase):
    """T1207-0926-SNSRECOVERY-ANICCABUDDHA: @anicca_buddha sat in focus_accounts with 2 queue items
    that both reused the same lines file and the same caption, so fresh=0 runway=0d. The 11:05 JST
    tiktok_daily cron had nothing unused to post and the watchdog flagged MISSING the next day. The
    durable rule: a focus account with no fresh stock must have a copy bank that --refill can draw
    from, so the runway is repairable instead of needing hand-written items. This fails when a new
    account joins the daily loop with an empty queue and no bank."""

    def test_every_under_runway_focus_account_has_a_copy_bank(self):
        # T1207-0926-SNSRECOVERY-ANICCASLIDES: @anicca_slideshow carried fresh=2 runway=2d with NO
        # copy bank, so --refill could not top it up and it would have gone MISSING for real on the
        # 3rd day. The old guard only fired at fresh==0, so an account already *under* the 7-day
        # floor but not yet empty slipped through silently. Any focus account below MIN_RUNWAY_DAYS
        # that lacks a bank is unrepairable by --refill; that must fail here, not surface as a
        # watchdog MISSING task once the stock actually runs dry.
        q = json.load(open(rd.QUEUE, encoding="utf-8"))
        per = rd.compute_runway(q)
        for acct in q.get("focus_accounts", []):
            a = rd.norm_account(acct)
            if per.get(a, {}).get("fresh", 0) >= rd.MIN_RUNWAY_DAYS:
                continue
            bank = rd.bank_path(a)
            self.assertTrue(
                os.path.isfile(bank),
                f"{a} has fresh={per.get(a, {}).get('fresh', 0)} (< {rd.MIN_RUNWAY_DAYS}d) and no copy "
                f"bank at {os.path.relpath(bank, rd.ROOT)}; --refill cannot repair it and the daily "
                f"cron will dry-fire (add copy-bank-{a.lstrip('@')}.json)")

    def test_buddha_bank_is_valid_and_refillable(self):
        bank = json.load(open(rd.bank_path("@anicca_buddha"), encoding="utf-8"))
        self.assertGreaterEqual(len(bank["items"]), rd.MIN_RUNWAY_DAYS,
                                "@anicca_buddha bank must cover MIN_RUNWAY_DAYS so one refill clears the gap")
        caps = [i["caption"].strip() for i in bank["items"]]
        self.assertEqual(len(caps), len(set(caps)), "duplicate caption blocked by 7d dedupe")
        for i in bank["items"]:
            self.assertEqual(len(i["lines"]), 5, f"buddha {i['slug']}: 5 value lines")
            self.assertTrue(i["cta"] and i["title"], f"buddha {i['slug']}: needs cta + title")
            self.assertEqual(i.get("cta_index", 3), 3, f"buddha {i['slug']}: CTA on slide 3, not last")

    def test_buddha_runway_repaired(self):
        q = json.load(open(rd.QUEUE, encoding="utf-8"))
        per = rd.compute_runway(q)
        self.assertGreaterEqual(per.get("@anicca_buddha", {}).get("fresh", 0), rd.MIN_RUNWAY_DAYS,
                                "@anicca_buddha must hold a full week of fresh stock after the refill")


class TestHeldPostizDayKeyCleared(unittest.TestCase):
    """T1207-0926-SNSRECOVERY-HONNEREVEAL: @honne_reveal (t4384u_tt_owner_opencode_20261127,
    target_daily_limit 0) is canonically held, so its expectation is `none` and any dead route or
    day-miss is phantom. The pre-fix held branch popped only `route|postiz:<prof>` and left the
    day-scoped `postiz:<prof>|<day>` key in state, so the `[~]` line citing it could never retire and
    the loop re-claimed it every fire — the same re-claim class the IG fix closed for held IG
    profiles. A held profile must clear BOTH families; a non-held profile's real day key must stay."""

    def test_honne_reveal_is_held_no_expectation(self):
        targets, holds = w.load_destinations(ROOT)
        self.assertIn("honne_reveal", holds)
        self.assertEqual(holds["honne_reveal"]["target_daily_limit"], 0)
        # resolved expectation is empty (held wins over the canonical cadence)
        daily = w.load_daily_loop_accounts(ROOT)
        self.assertNotIn("honne_reveal", daily)

    def test_clear_postiz_incidents_drops_route_and_day_keys(self):
        incidents = {
            "route|postiz:honne_reveal": {"streak": 1},
            "postiz:honne_reveal|2026-12-07": {"streak": 2},
            "postiz:honne_reveal|2026-12-06": {"streak": 1},
            "postiz:anicca.jp|2026-12-07": {"streak": 1},  # other profile: untouched
        }
        w._clear_postiz_incidents(incidents, "honne_reveal")
        self.assertNotIn("route|postiz:honne_reveal", incidents)
        self.assertNotIn("postiz:honne_reveal|2026-12-07", incidents)
        self.assertNotIn("postiz:honne_reveal|2026-12-06", incidents)
        self.assertIn("postiz:anicca.jp|2026-12-07", incidents)  # unrelated key kept

    def test_retire_phantom_after_held_day_key_gone(self):
        """End-to-end shape: a claimed `[~]` slot-miss line whose cited day key the held-clear
        removed must flip to `[x]` with RETIRED; a non-held real miss line must stay open."""
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)

        def line(marker, tid, prof):
            return (f"- [{marker}] @command-code {tid}: {prof}（tiktok）の枠 2026-12-07 05:30 が"
                    f"予定+30分を過ぎても実投稿未確認。証跡: team/state/sns-posting-watchdog.json "
                    f"の incident postiz:{prof}|2026-12-07。")

        open(path, "w", encoding="utf-8").write("\n".join([
            line("~", "T1207-0926-SNSRECOVERY-HONNEREVEAL", "honne_reveal"),  # held, claimed
            line(" ", "T1207-0926-SNSRECOVERY-DAISUKENARITA", "daisuke-narita"),  # real miss
        ]))
        incidents = {"postiz:honne_reveal|2026-12-07": {"streak": 2},
                     "postiz:daisuke-narita|2026-12-07": {"streak": 1}}
        w._clear_postiz_incidents(incidents, "honne_reveal")  # held profile cleared
        changed = w.retire_phantom_tasks(tmp, incidents, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-0926-SNSRECOVERY-HONNEREVEAL", text)
        self.assertIn("- [ ] @command-code T1207-0926-SNSRECOVERY-DAISUKENARITA", text)


class TestHeldDailyLoopNotWiped(unittest.TestCase):
    """T1209-1245-SNSRECOVERY-ANICCASLIDES: every enabled TikTok account is ALSO in holds[] with
    target_daily_limit 0 (the holds only carry the allowed_posters owner list, they do not stop the
    daily cron). The Postiz main loop judged such a profile as ["DAILY"] (line ~1010 gives the daily
    loop precedence over holds), but the held-clear branch then matched `prof in holds` and wiped the
    incident, which the daily branch immediately re-registered with a fresh first_seen and streak=1.
    Every 15-min run minted another recovery line for ONE live incident (7 by 13:15), the streak never
    reached 2 so escalation never fired, and the lane re-fired forever. The held-clear must not apply
    to a profile the daily loop actually posts: only a held profile with NO expectation is phantom."""

    def test_all_daily_loop_accounts_are_also_in_holds(self):
        targets, holds = w.load_destinations(ROOT)
        daily = w.load_daily_loop_accounts(ROOT)
        overlap = set(holds) & set(daily)
        # the bug only exists because these two sets overlap; pin it so a future config edit is seen
        self.assertIn("anicca_slideshow", overlap)

    def test_daily_loop_profile_gets_daily_expectation_not_held(self):
        targets, holds = w.load_destinations(ROOT)
        daily = w.load_daily_loop_accounts(ROOT)
        prof = "anicca_slideshow"
        # mirrors the main-loop precedence: daily_loop before holds
        slots = w.POSTIZ_SLOTS.get(prof) or (
            ["DAILY"] if prof in daily else ([] if prof in holds else targets.get(prof, [])))
        self.assertEqual(slots, ["DAILY"])

    def test_two_runs_do_not_duplicate_recovery_line(self):
        # Faithful main() replay on a scratch copy: a held + daily-loop account that missed today must
        # get exactly ONE line across two runs (task_written survives, streak climbs), never two.
        import shutil

        tmp = tempfile.mkdtemp()
        try:
            repo = os.path.join(tmp, "repo")
            os.makedirs(os.path.join(repo, "team", "state"))
            os.makedirs(os.path.join(repo, "team", "inbox"))
            os.makedirs(os.path.join(repo, "team-outbox", "muse"))
            for rel in (w.DESTINATIONS_REL, w.QUEUE_REL):
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                shutil.copy(os.path.join(ROOT, rel), os.path.join(repo, rel))
            for rel in (w.LANE_INBOX["command-code"], w.LANE_INBOX["grok"]):
                open(os.path.join(repo, rel), "a").close()
            open(os.path.join(repo, "team/ACTIVITY.md"), "a").close()
            with open(os.path.join(repo, w.STATE_REL), "w") as f:
                f.write('{"version": 1, "runs": 0, "surfaces": {}, "incidents": {}}')

            def run(when):
                w.now = lambda: when

                def fetch(repo):
                    ints = {"iid-slideshow": {"provider": "tiktok", "profile": "@anicca_slideshow",
                                              "disabled": False}}
                    yest = when - dt.timedelta(days=1)
                    posts = [{"integration": {"id": "iid-slideshow"}, "state": "PUBLISHED",
                              "releaseId": "r1",
                              "publishDate": yest.strftime("%Y-%m-%dT%H:%M:%SZ"),
                              "releaseURL": "u"}]
                    return ints, posts, None

                w.fetch_postiz = fetch
                w.fetch_ig_posts = lambda username: ([], None)
                w.fetch_threads_posts = lambda: ([], None)
                sys.argv = ["watchdog", "--repo", repo]
                w.main()

            def count():
                p = os.path.join(repo, w.LANE_INBOX["command-code"])
                return sum(1 for ln in open(p, encoding="utf-8")
                           if "SNSRECOVERY-ANICCASLIDES" in ln and ln.lstrip().startswith("- [ ]"))

            run(dt.datetime(2026, 12, 9, 11, 50, tzinfo=JST))
            n1 = count()
            run(dt.datetime(2026, 12, 9, 12, 5, tzinfo=JST))
            n2 = count()
            self.assertEqual(n1, 1)
            self.assertEqual(n2, 1)  # a second run must NOT mint a duplicate line
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestHeldYoutubeAniccaAi(unittest.TestCase):
    """T1207-0926-SNSRECOVERY-ANICCAAI: @anicca-ai (YouTube Postiz cmq3u37gi005iqp0y90a2w92n) was
    flagged for a 12-06 12:45 slot with `route_dead: integration disabled=true`. The account is a
    canonically held YouTube destination (t4385u_yt_owner_sanbo_20261127, target_daily_limit 0, owner
    参謀/grok-sanbo), it is not in the TikTok daily loop, and 12:45 is not in its canonical cadence
    (07:45/13:15/19:45). So it has no expectation from any running scheduler: a disabled route is
    its correct state (re-enabling would evict a live channel under the 10-channel Team-plan cap),
    and the cited `postiz:anicca-ai|<day>` incident is phantom. The HONNEREVEAL fix clears both
    key families for a held Postiz profile; this ratchet pins that it does so for a YouTube profile
    too, and that a genuinely-expected account's line stays open (the gate is not weakened)."""

    def test_anicca_ai_is_held_no_expectation(self):
        targets, holds = w.load_destinations(ROOT)
        self.assertIn("anicca-ai", holds)
        self.assertEqual(holds["anicca-ai"]["target_daily_limit"], 0)
        self.assertEqual(holds["anicca-ai"]["reason"], "t4385u_yt_owner_sanbo_20261127")
        self.assertEqual(w.platform_of("youtube", "@anicca-ai"), "youtube")
        # not in the TikTok daily loop -> the only scheduler that could post does not include it
        self.assertNotIn("anicca-ai", w.load_daily_loop_accounts(ROOT))
        # resolved expectation exactly as the main loop computes it: held wins over the cadence
        daily = w.load_daily_loop_accounts(ROOT)
        slots = (["DAILY"] if "anicca-ai" in daily
                 else ([] if "anicca-ai" in holds else targets.get("anicca-ai", [])))
        self.assertEqual(slots, [], "@anicca-ai must have no expectation: a dead route is not an incident")
        self.assertFalse(w.dead_route_is_incident(slots))

    def test_clear_drops_route_and_day_keys_for_youtube(self):
        incidents = {
            "route|postiz:anicca-ai": {"streak": 44},
            "postiz:anicca-ai|2026-12-07": {"streak": 2},
            "postiz:anicca-ai|2026-12-06": {"streak": 1},
            "postiz:anicca.jp|2026-12-07": {"streak": 1},  # real daily-loop account: untouched
        }
        w._clear_postiz_incidents(incidents, "anicca-ai")
        self.assertNotIn("route|postiz:anicca-ai", incidents)
        self.assertNotIn("postiz:anicca-ai|2026-12-07", incidents)
        self.assertNotIn("postiz:anicca-ai|2026-12-06", incidents)
        self.assertIn("postiz:anicca.jp|2026-12-07", incidents)

    def test_claimed_anicca_ai_line_retires_real_youtube_line_stays(self):
        """End-to-end: the exact claimed `[~]` line from the incident (slot text `2026-12-06 12:45`)
        retires to `[x]` once the held clear drops its day key; a genuinely-expected account's line
        (anicca.jp, in the daily loop) stays open."""
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)

        def line(marker, tid, prof, slot):
            return (f"- [{marker}] @command-code {tid}: {prof}（youtube）の枠 {slot} が"
                    f"予定+30分を過ぎてもプラットフォーム側で実投稿未確認（MISSING）。"
                    f"証跡: team/state/sns-posting-watchdog.json の incident postiz:{prof}|2026-12-07。")

        open(path, "w", encoding="utf-8").write("\n".join([
            line("~", "T1207-0926-SNSRECOVERY-ANICCAAI", "anicca-ai", "2026-12-06 12:45"),
            line(" ", "T1207-0926-SNSRECOVERY-ANICCAJP", "anicca.jp", "2026-12-07 08:00"),
        ]))
        incidents = {"postiz:anicca-ai|2026-12-07": {"streak": 2},
                     "postiz:anicca.jp|2026-12-07": {"streak": 1}}
        w._clear_postiz_incidents(incidents, "anicca-ai")  # held profile cleared
        changed = w.retire_phantom_tasks(tmp, incidents, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-0926-SNSRECOVERY-ANICCAAI", text)
        self.assertIn("- [ ] @command-code T1207-0926-SNSRECOVERY-ANICCAJP", text)


class TestPresenceModeDaisukeNarita(unittest.TestCase):
    """T1207-0926-SNSRECOVERY-DAISUKENARIT: `daisuke-narita` (LinkedIn build-in-public) is a real
    distribution account (owner grok-sanbo, lane_freshness SLA 72h, last PUBLISHED post 2026-12-07
    10:09 JST via the plan-cap swap T1207-0935-TAKEOVER-LINKEDIN) whose poster is an on-demand swap,
    not a per-slot scheduler. The ANICCAJP fix dropped it from POSTIZ_SLOTS, so nothing judged it any
    more — its 5 frozen `missing` slots and its `postiz:daisuke-narita|2026-12-07` incident never
    left state, so `retire_phantom_tasks` never retired the claimed line and the loop re-claimed it
    every fire. Presence mode (>=1 PUBLISHED post within the lane SLA) puts it back in the loop
    WITHOUT inventing phantom slots and WITHOUT weakening the gate (a post past SLA still raises)."""

    def test_daisuke_is_presence_72h_not_fixed_slots(self):
        self.assertIn("daisuke-narita", w.PRESENCE_PROFILES)
        self.assertEqual(w.PRESENCE_PROFILES["daisuke-narita"], 72)
        # Not judged by invented fixed slots, not the TikTok daily loop, not a hold
        self.assertNotIn("daisuke-narita", w.POSTIZ_SLOTS)
        self.assertNotIn("daisuke-narita", w.load_daily_loop_accounts(ROOT))
        _t, holds = w.load_destinations(ROOT)
        self.assertNotIn("daisuke-narita", holds)

    def test_within_sla_is_covered(self):
        now = dt.datetime(2026, 12, 8, 9, 20, tzinfo=JST)
        posts = [{"at": dt.datetime(2026, 12, 7, 10, 9, tzinfo=JST), "url": "u"}]
        st = {}
        self.assertEqual(w.evaluate_expectation(st, ["PRESENCE:72"], posts, now), [])
        self.assertEqual(st["slots"]["presence"]["status"], "covered")

    def test_beyond_sla_still_raises_gate_not_weakened(self):
        now = dt.datetime(2026, 12, 8, 9, 20, tzinfo=JST)
        old = [{"at": dt.datetime(2026, 12, 4, 10, 0, tzinfo=JST), "url": "u"}]
        self.assertEqual(w.evaluate_expectation({}, ["PRESENCE:72"], old, now), ["presence"])
        # no posts at all is also a real miss
        self.assertEqual(w.evaluate_expectation({}, ["PRESENCE:72"], [], now), ["presence"])

    def test_presence_drops_legacy_phantom_slot_keys(self):
        now = dt.datetime(2026, 12, 8, 9, 20, tzinfo=JST)
        posts = [{"at": dt.datetime(2026, 12, 7, 10, 9, tzinfo=JST), "url": "u"}]
        st = {"slots": {"2026-12-06 06:00": {"status": "missing"},
                        "2026-12-06 09:30": {"status": "missing"},
                        "2026-12-07 09:30": {"status": "pending"}}}
        w.evaluate_expectation(st, ["PRESENCE:72"], posts, now)
        self.assertEqual(list(st["slots"]), ["presence"])

    def test_claimed_daisuke_line_retires_after_real_post(self):
        """End-to-end: with the real 12-07 10:09 post inside SLA, the claimed `[~]` line retires
        to `[x]` once its day incident is cleared; a real IG miss line stays open."""
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "team", "inbox"))
        rel = w.LANE_INBOX["command-code"]
        path = os.path.join(tmp, rel)
        open(path, "w", encoding="utf-8").write("\n".join([
            ("- [~] @command-code T1207-0926-SNSRECOVERY-DAISUKENARIT: daisuke-narita（linkedin）の枠 "
             "2026-12-06 06:00 が予定+30分を過ぎてもプラットフォーム側で実投稿未確認（MISSING）。"
             "証跡: team/state/sns-posting-watchdog.json の incident postiz:daisuke-narita|2026-12-07。"),
            ("- [ ] @command-code T1207-2400-SNSRECOVERY-IGCOMPANY: anicca.company（instagram）の枠 "
             "2026-12-07 08:00 が予定+30分を過ぎても実投稿未確認。"
             "証跡: team/state/sns-posting-watchdog.json の incident ig:anicca.company|2026-12-07。"),
        ]))
        incidents = {"postiz:daisuke-narita|2026-12-07": {"streak": 2},
                     "ig:anicca.company|2026-12-07": {"streak": 3}}
        # presence covered (real post within SLA) -> the day incident is resolved and dropped
        w._clear_resolved_day_incidents(
            incidents, "daisuke-narita", None,
            [{"at": dt.datetime(2026, 12, 7, 10, 9, tzinfo=JST), "url": "u"}], {"presence": {}})
        changed = w.retire_phantom_tasks(tmp, incidents, dry=False)
        text = open(path, encoding="utf-8").read()
        self.assertEqual(changed, [(rel, 1)])
        self.assertIn("- [x] @command-code T1207-0926-SNSRECOVERY-DAISUKENARIT", text)
        self.assertIn("- [ ] @command-code T1207-2400-SNSRECOVERY-IGCOMPANY", text)

    def test_fetch_window_covers_72h_sla(self):
        """The /posts read must span >72h or an in-SLA post aged 48-72h would read as a false miss."""
        src = open(os.path.join(SCRIPTS, "sns_posting_watchdog.py"), encoding="utf-8").read()
        self.assertIn("dt.timedelta(days=4)).strftime", src)

    def test_linkedin_inventory_passes_post_gate(self):
        """The on-demand account's durable gap is inventory: every recovery used to re-derive text
        from scratch. The committed queue must exist, keep the 4 verified drafts distinct, and every
        draft must pass the post-gate hard safety checks (real-name/secret/clipboard) so a swap can
        publish without a rewrite. Numbers must be traceable to PROOF-NUMBERS."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("post_gate", os.path.join(SCRIPTS, "post_gate.py"))
        pg = importlib.util.module_from_spec(spec)
        sys.argv = ["t"]
        spec.loader.exec_module(pg)
        q = json.load(open(os.path.join(ROOT, "team", "distribution", "linkedin", "linkedin-queue.json"),
                           encoding="utf-8"))
        self.assertEqual(q["account"], "daisuke-narita")
        self.assertEqual(q["postiz_integration_id"], "cmvv0yppi03iio91cax0bwmjx")
        items = q["items"]
        self.assertGreaterEqual(len(items), 4)
        firsts = [it["first_line"].strip().lower() for it in items]
        self.assertEqual(len(firsts), len(set(firsts)), "first lines must be distinct (post-gate e2)")
        bodies = [it["body"].strip() for it in items]
        self.assertEqual(len(bodies), len(set(bodies)), "bodies must be distinct")
        for it in items:
            self.assertEqual(it["body"].splitlines()[0].strip(), it["first_line"].strip(),
                             f"{it['id']}: first_line must be the body's first line")
            warns = pg.content_safety_check("linkedin", "@daisuke-narita", it["body"])
            self.assertEqual(warns, [], f"{it['id']}: safety warnings {warns}")
            # Publication state (T1210-1015-SNSRECOVERY-DAISUKENARIT): the bank must carry which
            # draft was actually posted, so the next run picks the next unused one and never
            # reposts the same item. A non-null posted_url must be a real LinkedIn permalink (never
            # a placeholder), or an already-published draft could silently re-ship.
            self.assertIn("posted_url", it, f"{it['id']}: missing posted_url")
            self.assertIn("posted_at", it, f"{it['id']}: missing posted_at")
            pu = it["posted_url"]
            self.assertTrue(
                pu is None or str(pu).startswith("https://www.linkedin.com/"),
                f"{it['id']}: posted_url must be null or a linkedin.com URL, got {pu!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
