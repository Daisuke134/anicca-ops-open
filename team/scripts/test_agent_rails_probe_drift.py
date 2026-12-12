"""Offline contract test for the payTo-drift wiring in team/scripts/agent_rails_probe.py.

Pins that the daily Agent-Rails probe records the drift check and exits non-zero on drift
(or when the check cannot run), so a live payTo switch cannot pass silently. No network:
the subprocess runner is injected.
"""

import importlib.util
import pathlib
import sys

_MOD = pathlib.Path(__file__).with_name("agent_rails_probe.py")
_spec = importlib.util.spec_from_file_location("agent_rails_probe", _MOD)
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)


class _Result:
    def __init__(self, rc, stdout="", stderr=""):
        self.returncode = rc
        self.stdout = stdout
        self.stderr = stderr


def test_invokes_the_drift_check_with_json():
    seen = {}

    def run(cmd, **kwargs):
        seen["cmd"] = cmd
        seen["kwargs"] = kwargs
        return _Result(0, '{"drift": false}')

    probe.probe_payto_drift(run=run)
    assert seen["cmd"][0] == sys.executable
    assert seen["cmd"][1].endswith("x402_payto_drift_check.py")
    assert "--json" in seen["cmd"]
    assert seen["kwargs"].get("timeout") == 120


def test_clean_check_is_not_drift():
    out = probe.probe_payto_drift(run=lambda *a, **k: _Result(0, '{"drift": false}'))
    assert out["rc"] == 0 and out["drift"] is False
    assert out["result"] == {"drift": False}


def test_nonzero_exit_is_drift():
    out = probe.probe_payto_drift(run=lambda *a, **k: _Result(1, '{"drift": true}'))
    assert out["drift"] is True


def test_run_failure_fails_closed():
    def boom(*a, **k):
        raise FileNotFoundError("no interpreter")

    out = probe.probe_payto_drift(run=boom)
    assert out["rc"] is None and out["drift"] is True


def test_exit_code_maps_drift_to_one():
    assert probe.exit_code({"payto_drift": {"drift": True}}) == 1
    assert probe.exit_code({"payto_drift": {"drift": False}}) == 0
    assert probe.exit_code({}) == 0  # no section => not a drift signal
