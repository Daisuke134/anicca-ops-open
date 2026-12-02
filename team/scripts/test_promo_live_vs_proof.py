#!/usr/bin/env python3
"""Contract test for promo_live_vs_proof.py (Issue #1314 same-version overwrite detector).

Offline: no ASC calls. Injects a fake `fetch` so the live-vs-intended comparison,
the newest-READY_FOR_SALE selection, the two ship-proof shapes and the exit codes
are all exercised against fixtures.
"""
import os
import tempfile
import unittest

import promo_live_vs_proof as mod


def _versions(state="READY_FOR_SALE", vid="V1"):
    return {"data": [{"id": vid, "attributes": {"versionString": "1.0.4", "appStoreState": state, "createdDate": "2026-11-27T00:00:00Z"}}]}


def _localizations(locale, text):
    return {"data": [{"id": "L1", "attributes": {"locale": locale, "promotionalText": text}}]}


def make_fetch(version_id, live_text):
    def fetch(args, root):
        if args[0] == "versions":
            return _versions(vid=version_id)
        if args[0] == "localizations":
            return _localizations("en-US", live_text)
        raise AssertionError(args)
    return fetch


class TmpRoot:
    def __init__(self):
        self.dir = tempfile.mkdtemp()

    def write_proof(self, rel, obj):
        import json
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(obj, f)
        return path


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.root = TmpRoot()

    def test_match_returns_match(self):
        self.root.write_proof("marketing/thankful/aso/2026-12-01-2200-promo-en-US-ship-proof.json",
                              {"locale": "en-US", "new": "Holiday season, calmer nights."})
        res = mod.compare("Thankful", "1", fetch=make_fetch("V1", "Holiday season, calmer nights."), root=self.root.dir)
        self.assertEqual([r["verdict"] for r in res["rows"]], ["MATCH"])

    def test_overwrite_detected_as_mismatch(self):
        # Same version id live==previous; only this comparison sees the overwrite.
        self.root.write_proof("marketing/thankful/aso/2026-12-01-2200-promo-en-US-ship-proof.json",
                              {"locale": "en-US", "new": "Holiday season, calmer nights."})
        res = mod.compare("Thankful", "1", fetch=make_fetch("V1", "This Thanksgiving, write down three things."), root=self.root.dir)
        self.assertEqual([r["verdict"] for r in res["rows"]], ["MISMATCH"])
        self.assertEqual(res["rows"][0]["intended"], "Holiday season, calmer nights.")

    def test_changes_shape_multi_locale(self):
        self.root.write_proof("marketing/anicca/aso/2026-12-01-2200-trial-ship-proof.json",
                              {"changes": [{"locale": "de-DE", "new": "3 Tage gratis."}, {"locale": "ko", "new": "3일 무료 체험."}]})
        def fetch(args, root):
            if args[0] == "versions":
                return _versions(vid="V2")
            return {"data": [
                {"id": "a", "attributes": {"locale": "de-DE", "promotionalText": "3 Tage gratis."}},
                {"id": "b", "attributes": {"locale": "ko", "promotionalText": "WRONG"}},
            ]}
        res = mod.compare("Anicca", "2", fetch=fetch, root=self.root.dir)
        verdicts = {r["locale"]: r["verdict"] for r in res["rows"]}
        self.assertEqual(verdicts, {"de-DE": "MATCH", "ko": "MISMATCH"})

    def test_no_proof_yields_no_rows(self):
        res = mod.compare("Sleep Reset", "3", fetch=make_fetch("V3", "anything"), root=self.root.dir)
        self.assertEqual(res["rows"], [])

    def test_newest_ready_picks_latest_created(self):
        def fetch(args, root):
            if args[0] == "versions":
                return {"data": [
                    {"id": "old", "attributes": {"appStoreState": "READY_FOR_SALE", "createdDate": "2026-01-01T00:00:00Z"}},
                    {"id": "new", "attributes": {"appStoreState": "READY_FOR_SALE", "createdDate": "2026-11-27T00:00:00Z"}},
                    {"id": "rev", "attributes": {"appStoreState": "WAITING_FOR_REVIEW", "createdDate": "2026-12-01T00:00:00Z"}},
                ]}
            return _localizations("en-US", "x")
        res = mod.compare("Thankful", "4", fetch=fetch, root=self.root.dir)
        self.assertEqual(res["version"], "new")


class ExitCodeTests(unittest.TestCase):
    def test_exit_1_on_mismatch_via_compare(self):
        # main() maps a mismatch to exit 1; assert the count path without network by
        # patching compare in the module namespace.
        orig = mod.compare
        mod.compare = lambda *a, **k: {"app": "Thankful", "rows": [{"locale": "en-US", "verdict": "MISMATCH", "live": "x", "intended": "y", "proof": "p"}]}
        try:
            rc = mod.main(["--app", "6759514159"])
        finally:
            mod.compare = orig
        self.assertEqual(rc, 1)

    def test_unknown_app_exit_2(self):
        self.assertEqual(mod.main(["--app", "000"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
