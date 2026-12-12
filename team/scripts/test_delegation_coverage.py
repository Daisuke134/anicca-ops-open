#!/usr/bin/env python3
import datetime as dt
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delegation_coverage import (
    JST, box_loop_starts, classify, compute, iter_open_tasks,
    is_dormant_backlog, load_activity_times, parse_ts, release_stale_claims,
    retired_ids_in, stamp_text, task_date,
)

NOW = dt.datetime(2026, 12, 1, 9, 20, tzinfo=JST)

INBOX = """
- [ ] @command-code T1201-0900-KABU-PAPER: do paper trading. deadline: NOW
- [~] @command-code T1201-0910-FLYWHEEL-IMPL-PR: open the PR. — CLAIMED commandcode@box 2026-12-01 09:10 JST
- [~] @command-code T1201-0420-ZINNHUB-ID: leftover claim. — CLAIMED commandcode@box 2026-12-01 04:20 JST
- [x] @command-code T1201-0700-DONE: finished
- [ ] do something with no owner and no id
"""

ACT = """
- 2026-12-01 09:12 JST | @command-code | START | T1201-0910-FLYWHEEL-IMPL-PR: opening PR | commit abc
- 2026-12-01 04:21 JST | @command-code | START | T1201-0420-ZINNHUB-ID: started hours ago | commit def
"""


class TestCoverage(unittest.TestCase):
    def test_buckets(self):
        tasks = iter_open_tasks(INBOX, "command-code")
        ids = {t["id"] for t in tasks}
        self.assertIn("T1201-0900-KABU-PAPER", ids)
        self.assertIn("T1201-0910-FLYWHEEL-IMPL-PR", ids)
        self.assertIn("T1201-0420-ZINNHUB-ID", ids)
        self.assertNotIn("T1201-0700-DONE", ids)
        activity = load_activity_times(ACT)
        buckets = {t["id"] or "noid": classify(t, activity, NOW) for t in tasks}
        self.assertEqual(buckets["T1201-0900-KABU-PAPER"], "queued_unclaimed")
        self.assertEqual(buckets["T1201-0910-FLYWHEEL-IMPL-PR"], "in_progress_real")
        self.assertEqual(buckets["T1201-0420-ZINNHUB-ID"], "stale_claimed")
        self.assertEqual(buckets["noid"], "unowned")

    def test_dedupe_requeue_and_closed(self):
        from delegation_coverage import dedupe
        a = iter_open_tasks("- [ ] @codex T1201-0945-MG06-UPLIFTRF: x\n- [ ] @codex T1201-0100-OLD: y\n- [ ] @codex T1201-0200-RET: **SUPERSEDED 2026-12-01** z", "codex")
        b = iter_open_tasks("- [~] @codex T1201-0945-MG06-UPLIFTRF: x — CLAIMED cc@box 2026-12-01 09:10 JST", "command-code")
        self.assertEqual(len(a), 2)  # SUPERSEDED line is not open work
        rows = a + b
        for t in rows:
            t["bucket"] = classify(t, {}, NOW)
        out = dedupe(rows, {"T1201-0100-OLD"})
        self.assertEqual([t["id"] for t in out], ["T1201-0945-MG06-UPLIFTRF"])
        self.assertEqual(out[0]["worker"], "command-code")

    def test_bare_captured_stamp_parses(self):
        # Regression T1206-1030-COVERAGE-CLAIM: ACT_RE / CLAIM_TS_RE capture the
        # stamp WITHOUT the trailing "JST"; STAMP_RE used to require " JST", so
        # every claim and ACTIVITY proof parsed to None and a live claim read as
        # stale_claimed (in_progress_real=0 while command-code held MG06 at 10:27).
        self.assertEqual(stamp_text("2026-12-06 10:27"), "2026-12-06 10:27")
        self.assertEqual(stamp_text("2026-12-06 10:2x"), "2026-12-06 10:25")
        self.assertEqual(stamp_text("… 2026-12-06 10:27 JST …"), "2026-12-06 10:27")
        self.assertIsNotNone(parse_ts(stamp_text("2026-12-06 10:27") or ""))


LIVE_INBOX = (
    "- [~] @command-code T1206-0945-MG06-POWER-COMMIT-R2: reproduce the DR-learner "
    "power sizing | from: @sanbo — CLAIMED commandcode@box 2026-12-06 10:27 JST\n"
)
LIVE_ACT = (
    "- 2026-12-06 10:27 JST | @command-code (box loop) | START | "
    "T1206-0945-MG06-POWER-COMMIT-R2 claimed by commandcode@box (self-driven loop)\n"
)


class TestLiveClaimIsCounted(unittest.TestCase):
    """The exact 10:28 JST state: a box loop claim written 10:27 with a START
    ACTIVITY line the same minute must read in_progress_real, not stale_claimed."""

    NOW_1028 = dt.datetime(2026, 12, 6, 10, 28, tzinfo=JST)

    def test_claimed_with_fresh_activity(self):
        activity = load_activity_times(LIVE_ACT)
        self.assertIsNotNone(activity.get("T1206-0945-MG06-POWER-COMMIT-R2"))
        task = iter_open_tasks(LIVE_INBOX, "command-code")[0]
        self.assertIsNotNone(task["claim_ts"])
        self.assertEqual(classify(task, activity, self.NOW_1028), "in_progress_real")

    def test_claim_ts_alone_is_fresh(self):
        # Even if the ACTIVITY line has not landed, a 10:27 claim is proof at 10:28.
        task = iter_open_tasks(LIVE_INBOX, "command-code")[0]
        self.assertEqual(classify(task, {}, self.NOW_1028), "in_progress_real")


class TestBoxLoopAndSixDigitIds(unittest.TestCase):
    """T261211-1835: 6-digit (T261211) ids were invisible to the metric and the
    box loop's START/DONE read in_progress_real=0."""

    NOW = dt.datetime(2026, 12, 11, 18, 40, tzinfo=JST)
    START = ("- 2026-12-11 18:37 JST | @command-code (box loop) | START | "
             "T261211-1835-GEMINI-LOOP-LIVENESS claimed by commandcode@box (self-driven loop)\n")

    def test_six_digit_id_is_parsed(self):
        task = iter_open_tasks(
            "- [~] @command-code T261211-1835-GEMINI-LOOP-LIVENESS: x "
            "— CLAIMED commandcode@box 2026-12-11 18:37 JST\n",
            "command-code",
        )[0]
        self.assertEqual(task["id"], "T261211-1835-GEMINI-LOOP-LIVENESS")

    def test_box_loop_start_without_inbox_line_is_in_progress(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team").mkdir()
            (root / "team" / "ACTIVITY.md").write_text(self.START)
            out = compute(root, self.NOW)
            self.assertEqual(out["in_progress_real"], 1)
            self.assertEqual(out["samples"]["in_progress_real"][0]["id"],
                             "T261211-1835-GEMINI-LOOP-LIVENESS")

    def test_box_loop_start_older_than_window_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team").mkdir()
            (root / "team" / "ACTIVITY.md").write_text(self.START)
            out = compute(root, dt.datetime(2026, 12, 11, 19, 30, tzinfo=JST))
            self.assertEqual(out["in_progress_real"], 0)

    def test_box_loop_starts_helper(self):
        starts = box_loop_starts(self.START)
        self.assertIn("T261211-1835-GEMINI-LOOP-LIVENESS", starts)


class TestBoxLoopStartOrHeartbeatCounts(unittest.TestCase):
    """T1213-0231-COVERAGE-COUNT-BOXLOOP: a fresh box-loop START or heartbeat is
    in-progress proof — it must count as in_progress_real even when the inbox
    claim line has not landed — and a stale one must not. The synthetic row also
    has to survive the loose `| STATUS TASK_ID:` shape and the HEARTBEAT/PROGRESS
    statuses (a running task writes those, not only START)."""

    NOW = dt.datetime(2026, 12, 13, 3, 10, tzinfo=JST)

    def _run(self, act, inbox=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team" / "inbox").mkdir(parents=True)
            (root / "team" / "ACTIVITY.md").write_text(act)
            if inbox:
                (root / "team" / "inbox" / "command-code.md").write_text(inbox)
            return compute(root, self.NOW)

    def test_fresh_start_without_inbox_line_is_in_progress(self):
        act = ("- 2026-12-13 03:05 JST | @command-code (box loop) | START | "
               "T1213-0305-FRESH claimed by commandcode@box (self-driven loop)\n")
        out = self._run(act)
        self.assertEqual(out["in_progress_real"], 1)
        self.assertEqual(out["samples"]["in_progress_real"][0]["id"], "T1213-0305-FRESH")

    def test_fresh_heartbeat_without_inbox_line_is_in_progress(self):
        # A running loop task that has only a heartbeat line (no START in window,
        # no inbox claim) is still in progress.
        act = ("- 2026-12-13 03:05 JST | @command-code (box loop) | HEARTBEAT | "
               "T1213-0305-BEAT still working\n")
        out = self._run(act)
        self.assertEqual(out["in_progress_real"], 1)
        self.assertEqual(out["samples"]["in_progress_real"][0]["id"], "T1213-0305-BEAT")

    def test_loose_start_shape_without_inbox_line_is_in_progress(self):
        # `| START TASK_ID:` (no pipe after the status) — a real @fo/loop shape —
        # must count, not be dropped for formatting.
        act = ("- 2026-12-13 03:05 JST | @command-code (box loop) | START "
               "T1213-0305-LOOSE: claimed, working\n")
        out = self._run(act)
        self.assertEqual(out["in_progress_real"], 1)

    def test_stale_start_and_heartbeat_are_not_in_progress(self):
        # One fresh sample + one stale sample: the 40-min-old heartbeat is not
        # in progress, so it must not be counted nor read in_progress_real.
        act = ("- 2026-12-13 02:30 JST | @command-code (box loop) | HEARTBEAT | "
               "T1213-0230-STALE still working\n")
        out = self._run(act)
        self.assertEqual(out["in_progress_real"], 0)

    def test_done_status_is_not_in_progress(self):
        act = ("- 2026-12-13 03:05 JST | @command-code (box loop) | DONE | "
               "T1213-0305-DONE → out/T1213-0305-DONE.md\n")
        out = self._run(act)
        self.assertEqual(out["in_progress_real"], 0)

    def test_claimed_task_with_fresh_heartbeat_is_in_progress(self):
        # The `[~]` claim exists (no CLAIMED stamp) and the only fresh proof is a
        # box-loop heartbeat — the exact "claim + fresh START/heartbeat" ask.
        act = ("- 2026-12-13 03:05 JST | @command-code (box loop) | HEARTBEAT | "
               "T1213-0305-CLAIM working\n")
        inbox = "- [~] @command-code T1213-0305-CLAIM: do it\n"
        out = self._run(act, inbox)
        self.assertEqual(out["in_progress_real"], 1)
        self.assertEqual(out["stale_claimed"], 0)

    def test_claimed_task_with_stale_heartbeat_is_stale(self):
        act = ("- 2026-12-13 02:20 JST | @command-code (box loop) | HEARTBEAT | "
               "T1213-0220-CLAIM working\n")
        inbox = "- [~] @command-code T1213-0220-CLAIM: do it\n"
        out = self._run(act, inbox)
        self.assertEqual(out["in_progress_real"], 0)
        self.assertEqual(out["stale_claimed"], 1)


class TestRetiredIdsNotDoubleCounted(unittest.TestCase):
    """T261212-0230-COVERAGE-REAL-PRUNE: a task retired in one inbox ([x], [!],
    **SUPERSEDED**, or [-] OBSOLETE) must not read as open work from a requeued
    `[ ]` twin in another inbox. Before this, only [x] was global, so a prune that
    edited the retired copy left the twin counting and the metric never moved."""

    NOW = dt.datetime(2026, 12, 12, 2, 30, tzinfo=JST)

    def test_retired_ids_collects_every_disposition(self):
        text = (
            "- [x] @a T1201-0301-DONE: finished\n"
            "- [!] @a T1201-0302-PARKED: WAIT forever\n"
            "- [ ] @a T1201-0303-SUP: x — **SUPERSEDED 2026-12-01**\n"
            "- [-] @a T1201-0304-OBS: obsolete\n"
            "- [~] @a T1201-0305-CLAIM: real claim\n"
            "- [ ] @a T1201-0306-OPEN: still open\n"
        )
        got = retired_ids_in(text)
        self.assertEqual(
            got,
            {"T1201-0301-DONE", "T1201-0302-PARKED", "T1201-0303-SUP", "T1201-0304-OBS"},
        )
        self.assertNotIn("T1201-0305-CLAIM", got)  # a live claim is not retired
        self.assertNotIn("T1201-0306-OPEN", got)

    def test_retired_elsewhere_does_not_count_open_twin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team" / "inbox").mkdir(parents=True)
            (root / "team" / "ACTIVITY.md").write_text("")
            # same id retired as [!] in command-code, still [ ] in muse
            (root / "team" / "inbox" / "command-code.md").write_text(
                "- [!] @command-code T1202-0100-RETIRED: parked — WAIT forever\n")
            (root / "team" / "inbox" / "muse.md").write_text(
                "- [ ] @muse T1202-0100-RETIRED: requeued copy\n"
                "- [ ] @muse T1202-0200-LIVE: genuinely open\n")
            out = compute(root, self.NOW)
            self.assertEqual(out["open_tasks"], 1)  # only the genuinely open one
            self.assertEqual(out["queued_unclaimed"], 1)

    def test_superseded_mark_counts_retired_across_inboxes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "team" / "inbox").mkdir(parents=True)
            (root / "team" / "ACTIVITY.md").write_text("")
            (root / "team" / "inbox" / "applications.md").write_text(
                "- [ ] @applications T1203-0300-SUP: do it — **SUPERSEDED 2026-12-01**\n")
            (root / "team" / "inbox" / "opencode.md").write_text(
                "- [ ] @opencode T1203-0300-SUP: requeued copy\n")
            self.assertEqual(compute(root, self.NOW)["open_tasks"], 0)


class TestReleaseStaleFinishedClaim(unittest.TestCase):
    """T1203-0040-PROFILE-PASTE: a [~] claim kept open 6 days after its DONE."""

    NOW = dt.datetime(2026, 12, 11, 18, 40, tzinfo=JST)

    def _root(self, d: str, act: str, inbox: str) -> Path:
        root = Path(d)
        (root / "team" / "inbox").mkdir(parents=True)
        (root / "team" / "ACTIVITY.md").write_text(act)
        (root / "team" / "inbox" / "command-code.md").write_text(inbox)
        return root

    def test_releases_when_done_after_claim(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:18 JST | @command-code (box loop) | DONE | "
                "T1203-0040-PROFILE-PASTE → out/T1203-0040-PROFILE-PASTE.md\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            written = release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"})
            self.assertEqual(len(written), 1)
            body = (root / "team" / "inbox" / "command-code.md").read_text()
            self.assertIn("- [x] @command-code T1203-0040-PROFILE-PASTE", body)
            self.assertIn("RELEASED", body)
            # idempotent: a second pass finds nothing to release
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])

    def test_keeps_claim_with_no_done(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:20 JST | @command-code (box loop) | START | T1203-0040-PROFILE-PASTE\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])
            self.assertIn("- [~]", (root / "team" / "inbox" / "command-code.md").read_text())

    def test_done_before_claim_does_not_release(self):
        with tempfile.TemporaryDirectory() as d:
            root = self._root(
                d,
                "- 2026-12-05 12:10 JST | @command-code (box loop) | DONE | T1203-0040-PROFILE-PASTE\n",
                "- [~] @command-code T1203-0040-PROFILE-PASTE: do it "
                "— CLAIMED commandcode@box 2026-12-05 12:13 JST\n",
            )
            self.assertEqual(release_stale_claims(root, self.NOW, {"T1203-0040-PROFILE-PASTE"}), [])


class TestCoverageDenominator(unittest.TestCase):
    """T1212-1030-COVERAGE-METRIC: a 300-line graveyard of id-less notes and 7d+
    dormant queue pinned coverage at ~0 while the box loop finished a task every
    ~4 min. Work the id-keyed claim pipeline can never touch (id-less notes) and
    stale unclaimed backlog must not sit in the coverage denominator."""

    NOW = dt.datetime(2026, 12, 12, 11, 0, tzinfo=JST)

    def _root(self, d, inbox, act=""):
        root = Path(d)
        (root / "team" / "inbox").mkdir(parents=True)
        (root / "team" / "ACTIVITY.md").write_text(act)
        (root / "team" / "inbox" / "command-code.md").write_text(inbox)
        return root

    def test_task_date_parses_both_id_forms_and_leading_date(self):
        self.assertEqual(task_date("T261211-1835-X", None), dt.date(2026, 12, 11))
        self.assertEqual(task_date("T1203-0040-X", None), dt.date(2026, 12, 3))
        self.assertEqual(
            task_date(None, "2026-11-20 10:00 JST from @sanbo: old nudge"),
            dt.date(2026, 11, 20))
        self.assertEqual(task_date(None, "@muse 2026-12-01 do x"), dt.date(2026, 12, 1))
        self.assertIsNone(task_date(None, "STALE: hold; only S1 work if you come back."))
        self.assertIsNone(task_date("T999999-X", None))  # invalid month -> no date

    def test_idless_and_dormant_excluded_from_denominator(self):
        notes = "".join(
            f"- [ ] 2026-11-20 10:0{i} JST from @sanbo: old nudge {i}\n" for i in range(3)
        )
        old_ids = "".join(
            f"- [ ] @command-code T1115-090{i}-OLD: never worked {i}\n" for i in range(3)
        )
        live = ("- [~] @command-code T1212-1100-LIVE: do it "
                "— CLAIMED commandcode@box 2026-12-12 10:59 JST\n")
        with tempfile.TemporaryDirectory() as d:
            root = self._root(d, notes + old_ids + live)
            out = compute(root, self.NOW)
            self.assertEqual(out["open_tasks"], 7)
            self.assertEqual(out["idless_open"], 3)
            self.assertEqual(out["stale_backlog"], 6)  # 3 notes + 3 old ids
            self.assertEqual(out["active_open"], 1)
            self.assertEqual(out["in_progress_real"], 1)
            self.assertEqual(out["coverage"], 1.0)  # not 1/7 ~= 0.14

    def test_recent_unclaimed_id_stays_in_denominator(self):
        recent = "- [ ] @command-code T1212-1100-QUEUED: today's queue\n"
        live = ("- [~] @command-code T1212-1101-LIVE: do it "
                "— CLAIMED commandcode@box 2026-12-12 10:59 JST\n")
        with tempfile.TemporaryDirectory() as d:
            root = self._root(d, recent + live)
            out = compute(root, self.NOW)
            self.assertEqual(out["stale_backlog"], 0)
            self.assertEqual(out["active_open"], 2)
            self.assertEqual(out["coverage"], 0.5)

    def test_stale_claim_never_ages_out(self):
        # A silent [~] claim is a delegation defect, not backlog — it must stay in
        # the denominator (and be penalised), never be hidden as dormant.
        live = ("- [~] @command-code T1115-0900-STUCK: silent claim "
                "— CLAIMED commandcode@box 2026-11-15 09:00 JST\n")
        with tempfile.TemporaryDirectory() as d:
            root = self._root(d, live)
            out = compute(root, self.NOW)
            self.assertEqual(out["stale_backlog"], 0)
            self.assertEqual(out["active_open"], 1)
            self.assertEqual(out["stale_claimed"], 1)
            self.assertEqual(out["coverage"], 0.0)
            self.assertEqual(out["score"], 0.0)

    def test_box_loop_health_visible_over_old_backlog(self):
        # The reported symptom: 30 old [ ] lines + one fresh box-loop START read
        # in_progress_real=0 / coverage 0.0. After the fix the fresh START counts.
        old = "".join(f"- [ ] @command-code T1115-08{i:02d}-OLD: {i}\n" for i in range(30))
        act = ("- 2026-12-12 10:58 JST | @command-code (box loop) | START | "
               "T1212-1058-FRESH claimed by commandcode@box (self-driven loop)\n")
        with tempfile.TemporaryDirectory() as d:
            root = self._root(d, old, act)
            out = compute(root, self.NOW)
            self.assertEqual(out["open_tasks"], 31)
            self.assertEqual(out["stale_backlog"], 30)
            self.assertEqual(out["active_open"], 1)
            self.assertEqual(out["in_progress_real"], 1)
            self.assertEqual(out["coverage"], 1.0)


if __name__ == "__main__":
    unittest.main()
