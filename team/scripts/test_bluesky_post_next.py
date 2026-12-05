#!/usr/bin/env python3
"""Offline unit tests for bluesky_post_next.pick / check_cap_gap / build_post (no network, no secrets).

Run: python3 -m unittest team/scripts/test_bluesky_post_next.py -v
"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bluesky_post_next as bpn  # noqa: E402

JST = bpn.JST


def cfg(**over):
    c = dict(label="bluesky_anicca_en", secret="anicca-en-bluesky_app",
             handle="aniccaapp.bsky.social", lang="en", cap=4, gap=3.0,
             products=["anicca_en_daily", "anicca_en"])
    c.update(over)
    return c


def item(i, product="anicca_en", text=None, images=None):
    return {"id": i, "product": product, "lang": "en",
            "text": text or f"line {i} https://aniccaai.com", "link": None,
            "images": images if images is not None else []}


def write_queue(d, product, items):
    (Path(d) / f"bluesky__{product}.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")


def row(acct, at, product="anicca_en", ok=True, dry=False, id="x"):
    return {"id": id, "channel": "bluesky", "account": acct, "product": product,
            "ok": ok, "dry_run": dry, "at": at}


class TestCapGap(unittest.TestCase):
    def test_no_rows_allows(self):
        now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=JST)
        self.assertIsNone(bpn.check_cap_gap(cfg(), [], now, ignore_gap=False))

    def test_cap_reached_blocks(self):
        now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=JST)
        rows = [row("bluesky_anicca_en", (now - dt.timedelta(hours=h)).isoformat()) for h in (1, 4, 7, 10)]
        self.assertIn("cap", bpn.check_cap_gap(cfg(cap=4), rows, now, ignore_gap=False))

    def test_gap_blocks_then_ignore_gap_allows(self):
        now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=JST)
        rows = [row("bluesky_anicca_en", (now - dt.timedelta(hours=1)).isoformat())]
        self.assertIn("gap", bpn.check_cap_gap(cfg(gap=3), rows, now, ignore_gap=False))
        self.assertIsNone(bpn.check_cap_gap(cfg(gap=3), rows, now, ignore_gap=True))

    def test_old_post_beyond_gap_allows(self):
        now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=JST)
        rows = [row("bluesky_anicca_en", (now - dt.timedelta(hours=5)).isoformat())]
        self.assertIsNone(bpn.check_cap_gap(cfg(gap=3), rows, now, ignore_gap=False))


class TestPick(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=JST)

    def test_picks_next_unposted(self):
        write_queue(self.tmp, "anicca_en_daily", [item("a", text="first https://aniccaai.com")])
        write_queue(self.tmp, "anicca_en", [item("b", text="second https://aniccaai.com")])
        rows = [row("bluesky_anicca_en", (self.now - dt.timedelta(hours=6)).isoformat(), id="a")]
        it, product = bpn.pick(cfg(), rows, set(), set(), self.now, queue_dir=self.tmp)
        # 'a' posted -> not offered; 'b' both not posted but same product order puts daily first (empty now)
        self.assertIsNotNone(it)
        self.assertNotEqual(it["id"], "a")

    def test_skips_posted_id(self):
        write_queue(self.tmp, "anicca_en", [item("z")])
        rows = [row("bluesky_anicca_en", (self.now - dt.timedelta(hours=6)).isoformat(), id="z")]
        it, reason = bpn.pick(cfg(products=["anicca_en"]), rows, set(), set(), self.now, queue_dir=self.tmp)
        self.assertIsNone(it)
        self.assertIn("nothing eligible", reason)

    def test_skips_missing_image(self):
        write_queue(self.tmp, "anicca_en",
                    [item("img", images=[{"path": "/nonexistent/zzz.png", "alt": "x"}])])
        it, _ = bpn.pick(cfg(products=["anicca_en"]), [], set(), set(), self.now, queue_dir=self.tmp)
        self.assertIsNone(it)

    def test_skips_duplicate_hash(self):
        write_queue(self.tmp, "anicca_en", [item("d", text="hello world repeated https://aniccaai.com")])
        h = bpn.dedupe.text_hash("hello world repeated https://aniccaai.com")
        it, _ = bpn.pick(cfg(products=["anicca_en"]), [], {h}, set(), self.now, queue_dir=self.tmp)
        self.assertIsNone(it)

    def test_skips_used_hook(self):
        txt = "Shared hook line\n\nbody https://aniccaai.com"
        write_queue(self.tmp, "anicca_en", [item("h", text=txt)])
        hook = bpn.pn.item_hook({"text": txt})
        it, _ = bpn.pick(cfg(products=["anicca_en"]), [], set(), {hook}, self.now, queue_dir=self.tmp)
        self.assertIsNone(it)

    def test_cap_blocks_before_queue(self):
        write_queue(self.tmp, "anicca_en", [item("q")])
        rows = [row("bluesky_anicca_en", (self.now - dt.timedelta(hours=h)).isoformat(), id=f"p{h}")
                for h in (1, 4, 7, 10)]
        it, reason = bpn.pick(cfg(products=["anicca_en"], cap=4), rows, set(), set(), self.now, queue_dir=self.tmp)
        self.assertIsNone(it)
        self.assertIn("cap", reason)

    def test_build_post_trims_to_card_line(self):
        write_queue(self.tmp, "anicca_en",
                    [item("b", text="Just one line.\n\nSecond paragraph\n\nhttps://aniccaai.com")])
        it, product = bpn.pick(cfg(products=["anicca_en"]), [], set(), set(), self.now, queue_dir=self.tmp)
        built = bpn.build_post(cfg(products=["anicca_en"]), it, product, self.now)
        self.assertLessEqual(len(built["text"]), bpn.MAX_CHARS)
        self.assertIn("Just one line", built["text"])


class TestAccounts(unittest.TestCase):
    def test_labels_are_valid_post_next_labels(self):
        for name, c in bpn.ACCOUNTS.items():
            self.assertTrue(c["label"].startswith("bluesky_"))
            self.assertIn(".bsky.social", c["handle"])
            self.assertGreater(c["cap"], 0)

    def test_live_cmd_uses_tested_poster_and_passes_fields(self):
        built = {"text": "hi https://aniccaai.com", "link": "https://aniccaai.com",
                 "image": "/tmp/card.png", "alt": "a card"}
        argv = bpn._live_cmd("anicca_app", bpn.ACCOUNTS["anicca_app"], built)
        self.assertTrue(argv[1].endswith("bluesky_post.py"))
        self.assertIn("--live", argv)
        self.assertIn("--json", argv)
        self.assertEqual(argv[argv.index("--link") + 1], "https://aniccaai.com")
        self.assertEqual(argv[argv.index("--image") + 1], "/tmp/card.png")
        self.assertEqual(argv[argv.index("--lang") + 1], "en")

    def test_live_cmd_omits_optional_flags_when_absent(self):
        built = {"text": "plain line", "link": None, "image": None, "alt": ""}
        argv = bpn._live_cmd("anicca", bpn.ACCOUNTS["anicca"], built)
        self.assertNotIn("--link", argv)
        self.assertNotIn("--image", argv)
        self.assertEqual(argv[argv.index("--lang") + 1], "ja")


if __name__ == "__main__":
    unittest.main()
