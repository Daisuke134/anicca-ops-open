#!/usr/bin/env python3
"""Contract test for team/scripts/ct_taps_per_post.py parsing (no network, no secrets).

Run: python3 team/scripts/test_ct_taps_per_post.py
Guards the two failure modes found on 2026-12-01: (a) a slug attached to the reply
instead of the original post, (b) a ct space-separated ("ct art-store-jp-gap-1130")
or queue-only slug being dropped entirely.
"""
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ctt", os.path.join(HERE, "ct_taps_per_post.py"))
ctt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ctt)

SAMPLE = """## 2026-11-30 08:10 JST run (08:00 JA connect slot) @diceai0
- JA connect c1: https://x.com/diceai0/status/2127180264254456242 (copies 1; 3 JA tags), link self-reply c2: 2127180361532625244 slug ct=x-diceai0-connect-ja-1130am
- reply-back b1: 2127180469301080155 (parent 2127180493104033863)

## 2026-11-30 11:09 JST X Article run (Mon slot) @diceai0
- X ARTICLE: 「t」 https://x.com/diceai0/status/2127223222806417608 (published 11:08 JST) ct art-store-jp-gap-1130. Draft x.md

## 2026-12-01 09:17 JST run (09:00 slot) @diceai0
- Day 21 EN: https://x.com/diceai0/status/2127556687426892119 + link self-reply 2127556814703055358 (ct=day21-en). Shipped block.
"""


class ParsePostCtPairs(unittest.TestCase):
    def setUp(self):
        fh = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        fh.write(SAMPLE)
        fh.close()
        self.path = fh.name

    def tearDown(self):
        os.unlink(self.path)

    def test_reply_slug_attaches_to_original(self):
        pairs = ctt.parse_post_ct_pairs(self.path, "2026-11-30", "2026-12-01")
        by_ct = {p["ct"]: p for p in pairs}
        self.assertEqual(by_ct["x-diceai0-connect-ja-1130am"]["parent_id"], "2127180264254456242")
        self.assertEqual(by_ct["x-diceai0-connect-ja-1130am"]["link_id"], "2127180361532625244")

    def test_ct_space_form_kept(self):
        pairs = ctt.parse_post_ct_pairs(self.path, "2026-11-30", "2026-12-01")
        parents = {p["parent_id"] for p in pairs}
        self.assertIn("2127223222806417608", parents)

    def test_unlabeled_link_self_reply_pairs_first_and_last(self):
        pairs = ctt.parse_post_ct_pairs(self.path, "2026-11-30", "2026-12-01")
        by_ct = {p["ct"]: p for p in pairs}
        self.assertEqual(by_ct["day21-en"]["parent_id"], "2127556687426892119")

    def test_window_filter(self):
        pairs = ctt.parse_post_ct_pairs(self.path, "2026-12-01", "2026-12-01")
        self.assertTrue(all(p["day"] == "2026-12-01" for p in pairs))


DOTTED = """## 2026-12-02 09:00 JST run (09:00 slot) @diceai0
- EN connect o1: 2131817817359991005 link self-reply o1link: 2131817817359991006 ct=instagram_anicca.en_bio
- Day 33 d1: 2131817817359991007 link self-reply d2: 2131817817359991008 ct=x-diceai0-connect-en-1129.
"""


class DottedSlug(unittest.TestCase):
    """Dotted canonical ct slugs (bio links) must parse whole, not truncate at the dot.

    Before 2026-12-13 the ct regex stopped at the first dot, so `instagram_anicca.en_bio`
    parsed as `instagram_anicca` and its taps were attributed to a ct that never maps
    back to the post. The trailing sentence period on `ct=...-1129.` must be dropped,
    not glued onto the ct.
    """

    def setUp(self):
        fh = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        fh.write(DOTTED)
        fh.close()
        self.path = fh.name

    def tearDown(self):
        os.unlink(self.path)

    def test_interior_dot_kept(self):
        by_ct = {p["ct"]: p for p in ctt.parse_post_ct_pairs(self.path, "2026-12-02", "2026-12-02")}
        self.assertIn("instagram_anicca.en_bio", by_ct)
        self.assertNotIn("instagram_anicca", by_ct)

    def test_trailing_period_stripped(self):
        by_ct = {p["ct"] for p in ctt.parse_post_ct_pairs(self.path, "2026-12-02", "2026-12-02")}
        self.assertIn("x-diceai0-connect-en-1129", by_ct)
        self.assertNotIn("x-diceai0-connect-en-1129.", by_ct)

    def test_parsed_cts_satisfy_canonical_contract(self):
        # Every ct the parser extracts must be one the live /go handler preserves
        # unchanged, so the two rules cannot drift (ct_contract parity).
        import ct_contract
        for p in ctt.parse_post_ct_pairs(self.path, "2026-12-02", "2026-12-02"):
            self.assertTrue(ct_contract.handler_preserves(p["ct"]), p["ct"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
