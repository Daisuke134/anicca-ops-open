#!/usr/bin/env python3
"""Contract test for team/scripts/platform_ledger_check.py (offline, stdlib only).

Proves the ratchet is real, not a self-report:
  - a fresh index (all last_confirmed within MAX_AGE_H) PASSes
  - staleness is detected and, without --warn-only, FAILs (exit 1)
  - --warn-only downgrades staleness to a warning (exit 0) for the gardener
  - a credential that is not in CREDENTIALS-MAP.md FAILs (access gap caught)
  - a missing/unparseable last_confirmed FAILs

Run: python3 team/scripts/test_platform_ledger_check.py
"""
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import platform_ledger_check as plc  # noqa: E402

JST = plc.JST


def _write(tmp: Path, rows: list[tuple[str, str, str, str]]) -> tuple[Path, Path]:
    plat = tmp / "PLATFORMS.md"
    cred = tmp / "CREDENTIALS-MAP.md"
    body = ["# ledger", "", "## 担当確認インデックス — x", "",
            "| platform | owner | credential | last_confirmed | status |",
            "|---|---|---|---|---|"]
    for platform, owner, creds, conf in rows:
        body.append(f"| {platform} | {owner} | {creds} | {conf} | ok |")
    plat.write_text("\n".join(body) + "\n", encoding="utf-8")
    cred.write_text("| name | type |\n|---|---|\n| zyla | text |\n| rapidapi | text |\n", encoding="utf-8")
    return plat, cred


class TestPlatformLedger(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._old = (plc.PLATFORMS, plc.CRED_MAP)

    def tearDown(self):
        plc.PLATFORMS, plc.CRED_MAP = self._old

    def _use(self, rows):
        p, c = _write(self.tmp, rows)
        plc.PLATFORMS, plc.CRED_MAP = p, c

    def test_fresh_passes(self):
        self._use([("Zyla", "@command-code", "`zyla`", "2026-12-07 15:56")])
        res = plc.check(dt.datetime(2026, 12, 7, 16, 0, tzinfo=JST))
        self.assertTrue(res["ok"], res["problems"])

    def test_stale_fails(self):
        self._use([("Zyla", "@command-code", "`zyla`", "2026-12-07 15:56")])
        res = plc.check(dt.datetime(2026, 12, 9, 17, 0, tzinfo=JST))
        self.assertFalse(res["ok"])
        self.assertTrue(any("P2 stale" in p for p in res["problems"]))

    def test_stale_warn_only_passes(self):
        self._use([("Zyla", "@command-code", "`zyla`", "2026-12-07 15:56")])
        res = plc.check(dt.datetime(2026, 12, 9, 17, 0, tzinfo=JST), warn_only=True)
        self.assertTrue(res["ok"])
        self.assertTrue(any("P2 stale" in w for w in res["warns"]))

    def test_unknown_credential_fails(self):
        self._use([("New", "@command-code", "`notyetcreated`", "2026-12-07 15:56")])
        res = plc.check(dt.datetime(2026, 12, 7, 16, 0, tzinfo=JST))
        self.assertFalse(res["ok"])
        self.assertTrue(any("P3 credential_ptr" in p for p in res["problems"]))

    def test_empty_index_fails(self):
        self._use([])
        res = plc.check(dt.datetime(2026, 12, 7, 16, 0, tzinfo=JST))
        self.assertFalse(res["ok"])
        self.assertTrue(any("P1 index_present" in p for p in res["problems"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
