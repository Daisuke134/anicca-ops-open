#!/usr/bin/env python3
"""Offline unit tests for bluesky_post.facets / guard logic (no network, no secrets).

Run: python3 -m unittest team/scripts/test_bluesky_post.py -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bluesky_post as bp  # noqa: E402


class TestFacets(unittest.TestCase):
    def test_link_and_tag(self):
        text = "hello https://aniccaai.com #anicca"
        fs = bp.facets(text)
        kinds = {f["$type"] for x in fs for f in x["features"]}
        self.assertIn("app.bsky.richtext.facet#link", kinds)
        self.assertIn("app.bsky.richtext.facet#tag", kinds)

    def test_byte_offsets_multibyte(self):
        # Japanese is 3 bytes/char in UTF-8; byteEnd must stay within the text bytes and slice back correctly
        text = "こんにちは https://aniccaai.com"
        fs = bp.facets(text)
        link = [x for x in fs if x["features"][0]["$type"].endswith("#link")][0]
        b = text.encode("utf-8")
        got = b[link["index"]["byteStart"]:link["index"]["byteEnd"]].decode("utf-8")
        self.assertEqual(got, "https://aniccaai.com")

    def test_no_facet_when_none(self):
        self.assertEqual(bp.facets("plain text with no url or tag"), [])


class TestAccounts(unittest.TestCase):
    def test_known_accounts_have_secret_and_handle(self):
        for name, (secret, handle) in bp.ACCOUNTS.items():
            self.assertTrue(secret)
            self.assertIn(".bsky.social", handle)


if __name__ == "__main__":
    unittest.main()
