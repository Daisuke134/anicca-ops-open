"""Offline contract test for the gemini/agy eligibility failure (T1211-1430-GEMINI-RC1).

Measured root cause: `agy` (Antigravity CLI) is called because the OAuth token file
exists, but Google answers `Eligibility check failed: Your current account is not
eligible for Antigravity` and agy exits rc=1 in 1-3 s on every task. `run_gemini`
treated any non-zero agy exit as a hard stop (rc=1, no fallback), so the gemini lane
failed every fire. These tests pin the fix:

  * agy_ineligible() detects the real stderr and nothing quota-shaped.
  * is_auth_failure(gemini) reports the eligibility failure as an auth failure.
  * run_gemini() falls through to the company-key path on ineligibility (the
    subscription path is permanently gone for that account).
  * A generic (non-eligibility) agy failure still respects GEMINI_ALLOW_COMPANY_KEY,
    so a transient error never silently switches to the API key.

Sensitivity: removing the `agy_ineligible` branch makes
test_ineligible_falls_back_to_key fail (rc=1, only the agy call), so the test is not
vacuous.
"""
from __future__ import annotations

import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agent_loop as al  # noqa: E402
import agent_loop_support as als  # noqa: E402

REAL_STDERR = (
    "error: Eligibility check failed: Your current account is not eligible for "
    "Antigravity. Verify your account to continue.\n"
    '{"event":"result","result":{"status":"ERROR","finished_reason":"error"}}'
)


def test_agy_ineligible_detects_real_stderr():
    assert als.agy_ineligible(REAL_STDERR) is True
    assert als.agy_ineligible("429 RESOURCE_EXHAUSTED quota") is False
    assert als.agy_ineligible("") is False
    assert als.agy_ineligible(None) is False


def test_is_auth_failure_flags_eligibility_not_quota():
    assert als.is_auth_failure("gemini", 1, REAL_STDERR) is True
    assert als.is_auth_failure("gemini", 3, REAL_STDERR) is True
    assert als.is_auth_failure("gemini", 3, "Status: 429 RESOURCE_EXHAUSTED") is False
    assert als.is_auth_failure("commandcode", 1, REAL_STDERR) is False


def _run(monkeypatch, allow: bool, agy_out: str, agy_rc: int = 1):
    calls: list[str] = []

    monkeypatch.setattr(als, "agy_oauth_ready", lambda home=None: True)
    monkeypatch.setattr(als, "agy_worker_env", lambda base=None: dict(os.environ))
    monkeypatch.setattr(als, "agy_print_cmd", lambda prompt, tmo: ["agy", "-p", prompt])
    monkeypatch.setattr(als, "load_gemini_key", lambda: "test-key")
    monkeypatch.setattr(als, "quota_kind", lambda text: None)
    monkeypatch.setattr(al.shutil, "which", lambda name: "/home/box/.local/bin/agy")

    def fake_run_engine(cmd, repo, tmo, env=None, stdin_data=None):
        if cmd and cmd[0] == "agy":
            calls.append("agy")
            return agy_rc, agy_out
        calls.append("gemini-key")
        return 0, '{"response":"OK"}'

    monkeypatch.setattr(al, "run_engine", fake_run_engine)
    if allow:
        monkeypatch.setenv("GEMINI_ALLOW_COMPANY_KEY", "1")
    else:
        monkeypatch.delenv("GEMINI_ALLOW_COMPANY_KEY", raising=False)

    rc, out, _quota = al.run_gemini(
        pathlib.Path("/tmp"), "prompt", "out.md", 60, pathlib.Path("/nonexistent-scripts")
    )
    return rc, out, calls


def test_ineligible_falls_back_to_key(monkeypatch):
    # Subscription account permanently ineligible: always use the authorized key path.
    for allow in (True, False):
        rc, out, calls = _run(monkeypatch, allow=allow, agy_out=REAL_STDERR)
        assert rc == 0, out
        assert calls == ["agy", "gemini-key"], calls
        assert "not eligible for Antigravity" in out


def test_generic_failure_gated_without_authorization(monkeypatch):
    rc, out, calls = _run(monkeypatch, allow=False, agy_out="network error: connection reset")
    assert rc == 1, out
    assert calls == ["agy"], "a transient agy failure must not spend the key"


def test_generic_failure_falls_back_when_authorized(monkeypatch):
    rc, out, calls = _run(monkeypatch, allow=True, agy_out="network error: connection reset")
    assert rc == 0, out
    assert calls == ["agy", "gemini-key"], calls
