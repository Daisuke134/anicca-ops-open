"""Ratchet: the private-repo open-metrics workflow must not auto-run.

T1212-0445-OPENMETRICS-FIX. The canonical open-metrics job runs in the public
Daisuke134/anicca-products repo, whose GitHub-hosted Actions are free. This private
repo's GitHub-hosted Actions are blocked by billing, so any push/schedule trigger on
.github/workflows/open-metrics.yml here only produces ~3s failing runs. The workflow
was disabled on 2026-12-07 (workflow id 401517184) but regressed to active, so this
test makes a re-added auto-trigger fail loudly instead of silently burning runs.

Keep the step content intact: team/scripts/open/test_open_metrics_publish.py asserts it.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github/workflows/open-metrics.yml"


def on_block(text):
    """Return the text of the top-level `on:` mapping (up to the next top-level key)."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.rstrip() == "on:":
            start = i
            break
    if start is None:
        raise AssertionError("no top-level `on:` block found")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        line = lines[j]
        if line and not line[0].isspace():  # next top-level key, e.g. `permissions:`
            end = j
            break
    return "\n".join(lines[start:end])


class PrivateOpenMetricsNotAutoScheduled(unittest.TestCase):
    def test_no_push_trigger(self):
        block = on_block(WORKFLOW.read_text())
        self.assertNotRegex(
            block,
            r"(?m)^\s+push:",
            "open-metrics.yml re-added a push: trigger; the private repo's Actions are "
            "billing-blocked, so this fires failing runs. Canonical job is in anicca-products.",
        )

    def test_no_schedule_trigger(self):
        block = on_block(WORKFLOW.read_text())
        self.assertNotRegex(
            block,
            r"(?m)^\s+schedule:",
            "open-metrics.yml re-added a schedule: trigger; every run here fails on billing. "
            "Canonical job is in anicca-products.",
        )

    def test_workflow_dispatch_only_is_valid(self):
        block = on_block(WORKFLOW.read_text())
        self.assertIn("workflow_dispatch", block)


if __name__ == "__main__":
    unittest.main()
