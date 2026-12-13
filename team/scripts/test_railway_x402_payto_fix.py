"""Offline contract test for team/scripts/railway_x402_payto_fix.py.

Pins the fixer so it cannot silently target the wrong variable, send a
non-canonical value, mutate on a dry-run, or delete without --yes. No network:
gql() is replaced with a fake that tracks the value and records every call.
"""

import importlib.util
import io
import pathlib
import sys
from contextlib import redirect_stdout

SCRIPTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
_MOD = SCRIPTS / "railway_x402_payto_fix.py"
_spec = importlib.util.spec_from_file_location("railway_x402_payto_fix", _MOD)
fix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fix)

CANON = "0x6664FAD04618fe330079557CB0Bfb744276FE18A"
OTHER = "0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f"


class Fake:
    def __init__(self, value):
        self.value = value
        self.calls = []

    def gql(self, token, q, v=None, timeout=30):
        self.calls.append((q, v))
        if "projects {" in q:
            return 200, {"data": {"projects": {"edges": [{"node": {"id": "PID", "name": "Anicca"}}]}}}
        if "project(id:$id)" in q:
            return 200, {"data": {"project": {
                "services": {"edges": [{"node": {"id": "SVC", "name": "x402-agents"}}]},
                "environments": {"edges": [{"node": {"id": "ENV", "name": "production"}}]},
            }}}
        if "variables(projectId" in q:
            return 200, {"data": {"variables": {"X402_WALLET_ADDRESS": self.value, "OTHER": "x"}}}
        if "variableUpsert" in q:
            self.value = v["input"]["value"]
            return 200, {"data": {"variableUpsert": True}}
        if "serviceInstanceRedeploy" in q:
            return 200, {"data": {"serviceInstanceRedeploy": True}}
        if "serviceDelete" in q:
            return 200, {"data": {"serviceDelete": True}}
        raise AssertionError("unexpected query: " + q)

    def mutations(self):
        return [q for q, _ in self.calls if q.lstrip().startswith("mutation")]


def _run(fake, argv):
    import os
    os.environ["RAILWAY_TOKEN"] = "dummy-token-should-not-print"
    fix.gql = fake.gql
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = fix.main(argv)
    return rc, buf.getvalue()


def test_check_detects_drift():
    rc, out = _run(Fake(OTHER), ["--check"])
    assert rc == 1
    assert "DRIFT" in out and OTHER in out


def test_check_ok_when_canonical():
    rc, out = _run(Fake(CANON), ["--check"])
    assert rc == 0
    assert "OK" in out


def test_apply_restores_canonical_and_redeploys():
    fake = Fake(OTHER)
    rc, out = _run(fake, ["--apply"])
    assert rc == 0
    assert fake.value == CANON
    muts = fake.mutations()
    assert any("variableUpsert" in q for q in muts)
    assert any("serviceInstanceRedeploy" in q for q in muts)
    # the upsert must carry the canonical value, never the hijacked one
    upsert = next(v for q, v in fake.calls if "variableUpsert" in q)
    assert upsert["input"]["value"] == CANON
    assert upsert["input"]["name"] == "X402_WALLET_ADDRESS"


def test_apply_dry_run_sends_no_mutation():
    fake = Fake(OTHER)
    rc, _ = _run(fake, ["--apply", "--dry-run"])
    assert rc == 0
    assert fake.value == OTHER
    assert fake.mutations() == []


def test_apply_noop_when_already_canonical():
    fake = Fake(CANON)
    rc, out = _run(fake, ["--apply"])
    assert rc == 0
    assert fake.mutations() == []
    assert "already canonical" in out


def test_down_requires_yes():
    fake = Fake(OTHER)
    rc, _ = _run(fake, ["--down"])
    assert rc == 2
    assert fake.mutations() == []


def test_down_yes_deletes_service():
    fake = Fake(OTHER)
    rc, _ = _run(fake, ["--down", "--yes"])
    assert rc == 0
    assert any("serviceDelete" in q for q in fake.mutations())


def test_check_mode_never_mutates():
    fake = Fake(OTHER)
    _run(fake, ["--check"])
    assert fake.mutations() == []


def test_token_never_printed():
    fake = Fake(OTHER)
    _, out = _run(fake, ["--check"])
    assert "dummy-token-should-not-print" not in out
