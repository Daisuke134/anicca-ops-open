import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from worker_liveness import JST, Worker, collect_activity


class CollectActivityTests(unittest.TestCase):
    def collect(self, row):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        root = Path(temp_dir.name)
        (root / "team").mkdir()
        (root / "team" / "ACTIVITY.md").write_text(row + "\n", encoding="utf-8")
        workers = {name: Worker(name) for name in ("x-operator", "pickle")}
        collect_activity(root, workers)
        return workers

    def test_compact_self_report_counts_as_alive(self):
        workers = self.collect(
            "- 2026-12-08 07:48 JST x-operator: DONE T1208-0645-TWIN-1121-LIVE"
        )
        proof = workers["x-operator"].best()
        self.assertIsNotNone(proof)
        self.assertEqual(proof.when, datetime(2026, 12, 8, 7, 48, tzinfo=JST))
        self.assertEqual(
            workers["x-operator"].status(datetime(2026, 12, 8, 10, 35, tzinfo=JST)),
            "ALIVE",
        )

    def test_pipe_delimited_self_report_still_counts(self):
        workers = self.collect(
            "2026-12-08 10:00 JST | @pickle | DONE | T1208-0645-TWIN-1121-DEMO"
        )
        self.assertIsNotNone(workers["pickle"].best())

    def test_router_report_does_not_count_as_worker_self_report(self):
        workers = self.collect(
            "2026-12-08 10:00 JST | @grok-sanbo | DONE | x-operator task handed off"
        )
        self.assertIsNone(workers["x-operator"].best())


if __name__ == "__main__":
    unittest.main()
