#!/usr/bin/env python3
"""Contract test for team/scripts/last_x_post.py (no network, no secrets).

Run: python3 team/scripts/test_last_x_post.py

Guards the 2026-12-01 false FAIL (T1201-1830-HEALTH-DICEAI0-PARSE): health_check.sh reported
`FAIL diceai0 last_post 2026-11-29 18:13 (2888m ago)` at 18:08/18:21 although the 18:00 slot
had posted, because it only understood legacy `YYYY-MM-DD HH:MM,x,diceai0` rows.
"""
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("last_x_post", os.path.join(HERE, "last_x_post.py"))
lxp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lxp)

X_ACTIONS = """## 2026-12-01 17:20 JST run (17:00 slot) @diceai0
- Quotes: q1 2127677183892029805

## 2026-12-01 18:13 JST run (18:00 slot) @diceai0
- Quotes: q1 2127692197000868303

## 2026-12-01 19:40 JST run (19:00 slot)
- JA connect (no @ handle: same X Operator loop)

## 2026-12-01 20:05 JST drift audit 参謀
- not a post
"""

POST_LOG = """date_jst,platform,account,post_url,topic
2026-11-29 18:13,x,@diceai0,useful-ja,2126967535237247340
2026-12-01 14:2x JST,quote,EN dead tap counter quote,ja,2127634709974774133
2026-12-01 21:1x JST,quote,after-window,ja,2127000000000000000
"""


def _dir(actions: str, log: str, activity: str = None):
    # production layout: marketing_dir is <repo>/marketing, ACTIVITY.md is <repo>/team/ACTIVITY.md
    base = tempfile.mkdtemp()
    d = os.path.join(base, "marketing")
    os.makedirs(d)
    with open(os.path.join(d, "X-ACTIONS.md"), "w", encoding="utf-8") as fh:
        fh.write(actions)
    with open(os.path.join(d, "POST-LOG.csv"), "w", encoding="utf-8") as fh:
        fh.write(log)
    if activity is not None:
        tdir = os.path.join(base, "team")
        os.makedirs(tdir)
        with open(os.path.join(tdir, "ACTIVITY.md"), "w", encoding="utf-8") as fh:
            fh.write(activity)
    return d


class LastXPost(unittest.TestCase):
    def test_compact_jst_row_is_visible(self):
        """The regression: a today row in `HH:Mx JST` form must beat the legacy 11-29 row."""
        got = lxp.latest(_dir(X_ACTIONS, POST_LOG))
        self.assertEqual(lxp._display(got), "2026-12-01 21:1x")

    def test_run_header_without_account_is_diceai0(self):
        """19:40 has no @ handle but is the X Operator loop, not 参謀."""
        got = lxp.latest(_dir(X_ACTIONS, "date_jst,platform,account\n"))
        self.assertEqual(lxp._display(got), "2026-12-01 19:4x")

    def test_sanbou_header_is_not_a_post(self):
        """參謀 headers must never count as an @diceai0 post."""
        actions = "## 2026-12-01 23:05 JST drift audit 参謀\n"
        got = lxp.latest(_dir(actions, "date_jst,platform,account\n"))
        self.assertIsNone(got)

    def test_legacy_row_still_reads_and_redaction_maps_to_midpoint(self):
        """14:2x -> minute 25; legacy `x,@diceai0` still accepted when it is the only row."""
        log = "date_jst,platform,account\n2026-11-30 07:00,x,@diceai0,u\n"
        self.assertEqual(lxp._display(lxp.latest(_dir("", log))), "2026-11-30 07:0x")

    def test_foreign_account_legacy_row_is_ignored(self):
        """A selawmqt row must not be attributed to @diceai0."""
        log = "date_jst,platform,account\n2026-12-01 09:00,x,selawmqt,u\n"
        self.assertIsNone(lxp.latest(_dir("", log)))


    def test_activity_bar_row_is_a_diceai0_run(self):
        """T1207-1230: the ACTIVITY.md bar-separator X Operator run row must count;
        a 参謀 health FAIL row that only mentions diceai0 must not."""
        activity = (
            "- 2026-12-07 11:43 JST｜X Operator｜@diceai0 run b1207-1120｜done｜"
            "EV5 JA uplift CI https://x.com/diceai0/status/2129768236162093431\n"
            "- 2026-12-07 12:30 JST｜参謀｜health｜FAIL｜diceai0 last_post 3313m ago (>240m)｜@X Operator\n"
        )
        got = lxp.latest(_dir("", "date_jst,platform,account\n", activity=activity))
        self.assertEqual(lxp._display(got), "2026-12-07 11:4x")

if __name__ == "__main__":
    unittest.main(verbosity=2)
