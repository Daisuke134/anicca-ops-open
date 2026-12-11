#!/usr/bin/env python3
"""Offline contract tests for team/scripts/linkedin_presence.py (T1211-0000-SNSRECOVERY-DAISUKENARIT).

The lane kept re-firing because the only landing path was a manual handoff. These tests pin the
deterministic half: the SLA matches the watchdog, a post is owed only outside the window, the next
draft is never a published one, and the already-installed tiktok_daily cron actually calls it.
No network, no credentials, no posting.
"""
import importlib.util
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "team", "scripts")
QUEUE = os.path.join(ROOT, "team", "distribution", "linkedin", "linkedin-queue.json")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.argv = ["t"]
    spec.loader.exec_module(mod)
    return mod


LP = load("linkedin_presence", os.path.join(SCRIPTS, "linkedin_presence.py"))
WD = load("sns_posting_watchdog", os.path.join(SCRIPTS, "sns_posting_watchdog.py"))
PG = load("post_gate", os.path.join(SCRIPTS, "post_gate.py"))


def post(iid, iso, state="PUBLISHED", url="https://www.linkedin.com/feed/update/x"):
    return {"integration": {"id": iid}, "publishDate": iso, "state": state, "releaseURL": url}


IID = "cmvv0yppi03iio91cax0bwmjx"


class TestSlaAndGate(unittest.TestCase):
    def test_sla_matches_watchdog_presence_profile(self):
        """Two files must not drift: the poster and the judge must agree on 24h."""
        self.assertEqual(WD.PRESENCE_PROFILES["daisuke-narita"], LP.SLA_H)

    def test_owed_after_sla_only(self):
        now = LP.dt.datetime(2026, 12, 11, 0, 0, tzinfo=LP.dt.timezone.utc)
        owed, _, age = LP.needs_post([post(IID, "2026-12-07T01:09:00.000Z")], IID, now)
        self.assertTrue(owed)
        self.assertAlmostEqual(age, 94.85, places=1)  # SLA is 24h (RULE MEDIA-REQUIRED-SOCIAL daily loop)
        fresh = [post(IID, "2026-12-10T12:00:00.000Z")]
        self.assertFalse(LP.needs_post(fresh, IID, now)[0])

    def test_no_posts_is_owed(self):
        now = LP.dt.datetime(2026, 12, 11, tzinfo=LP.dt.timezone.utc)
        self.assertTrue(LP.needs_post([], IID, now)[0])

    def test_other_integration_and_queued_state_do_not_count(self):
        now = LP.dt.datetime(2026, 12, 11, tzinfo=LP.dt.timezone.utc)
        posts = [post("other", "2026-12-10T00:00:00.000Z"),
                 post(IID, "2026-12-10T00:00:00.000Z", state="QUEUE")]
        self.assertTrue(LP.needs_post(posts, IID, now)[0])


class TestDraftSelection(unittest.TestCase):
    def test_next_item_skips_published_even_without_url(self):
        items = [{"id": "a", "posted_url": "https://www.linkedin.com/x", "posted_at": None},
                 {"id": "b", "posted_url": None, "posted_at": "2026-12-10T00:00:00+09:00"},
                 {"id": "t", "posted_url": None, "posted_at": None},
                 {"id": "c", "posted_url": None, "posted_at": None, "media": ["m.mp4"]}]
        # "t" has no media: text-only drafts are never selected (RULE MEDIA-REQUIRED-SOCIAL)
        self.assertEqual(LP.next_item(items)["id"], "c")

    def test_record_posted_keeps_only_a_linkedin_permalink(self):
        it = {"id": "x"}
        LP.record_posted(it, "https://example.com/not-linkedin", "2026-12-11T00:00:00+09:00", "p1")
        self.assertIsNone(it["posted_url"])
        self.assertEqual(it["posted_at"], "2026-12-11T00:00:00+09:00")
        self.assertEqual(it["postiz_post_id"], "p1")
        LP.record_posted(it, "https://www.linkedin.com/feed/update/urn:li:share:1", "t")
        self.assertTrue(it["posted_url"].startswith("https://www.linkedin.com/"))


class TestCommittedInventory(unittest.TestCase):
    def test_every_item_has_a_winner_source_url_and_clean_text(self):
        q = json.load(open(QUEUE, encoding="utf-8"))
        self.assertGreaterEqual(len(q["items"]), 4)
        for it in q["items"]:
            self.assertTrue(str(it.get("source_url", "")).startswith("https://"), it["id"])
            self.assertEqual(PG.content_safety_check("linkedin", "@daisuke-narita", it["body"]), [],
                             it["id"])


class TestInstalledCronWiring(unittest.TestCase):
    def test_tiktok_daily_calls_the_presence_poster_before_its_final_push(self):
        src = open(os.path.join(SCRIPTS, "tiktok_daily.py"), encoding="utf-8").read()
        self.assertIn("linkedin_presence.py", src)
        self.assertLess(src.index("RUN linkedin-presence"),
                        src.index("if args.push and not args.dry_run"))
        # The empty-TikTok-day early return used to skip everything after the loop, so the
        # presence post would never run on a day TikTok was already posted.
        block = src[src.index("if not todo:"):src.index("if args.claim and todo:")]
        self.assertNotIn("return 0", block)

    def test_empty_tiktok_day_still_runs_linkedin(self):
        """Behaviour proof of the early-return fix: no TikTok work must not skip LinkedIn."""
        import contextlib
        import tempfile
        import types
        TD = load("tiktok_daily", os.path.join(SCRIPTS, "tiktok_daily.py"))
        calls = []

        def fake_sh(cmd, **kw):
            calls.append(list(cmd))
            return types.SimpleNamespace(returncode=0, stdout="SKIP linkedin: within SLA\n", stderr="")

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"focus_accounts": [], "items": []}, fh)
            empty_queue = fh.name
        old = (TD.QUEUE, TD.sh, sys.argv)
        try:
            TD.QUEUE, TD.sh, sys.argv = empty_queue, fake_sh, ["t", "--dry-run", "--poster", "grok-sanbo"]
            buf = __import__("io").StringIO()
            with contextlib.redirect_stdout(buf):
                rc = TD.main()
        finally:
            TD.QUEUE, TD.sh, sys.argv = old
            os.unlink(empty_queue)
        self.assertEqual(rc, 0)
        self.assertIn("RUN linkedin-presence", buf.getvalue())
        self.assertTrue(any("linkedin_presence.py" in " ".join(c) and "--dry-run" in c for c in calls),
                        calls)


if __name__ == "__main__":
    unittest.main(verbosity=2)
