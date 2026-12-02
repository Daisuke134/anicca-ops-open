"""Tests that shared runner ledger records the model passed to Command Code."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop


class ModelArgLedgerTests(unittest.TestCase):
    def test_records_exact_command_code_model_argument(self):
        record = agent_loop.make_run_record(
            "commandcode", "T1130-1052-CC-NEWSLETTER-MODEL-PROOF", 0, 12, "",
            model_arg="deepseek/deepseek-v4.1-flash",
        )
        self.assertEqual(record["engine"], "commandcode")
        self.assertEqual(record["model_arg"], "deepseek/deepseek-v4.1-flash")

    def test_omits_model_when_not_recorded(self):
        record = agent_loop.make_run_record("gemini", "G-TEST", 0, 1, "")
        self.assertNotIn("model_arg", record)

    def test_rejects_non_model_argument(self):
        record = agent_loop.make_run_record(
            "commandcode", "CC-TEST", 0, 1, "", model_arg="bad value with spaces"
        )
        self.assertNotIn("model_arg", record)


if __name__ == "__main__":
    unittest.main()
