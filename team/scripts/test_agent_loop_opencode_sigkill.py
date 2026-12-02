"""Contract tests for T1202-1835-OC-SIGKILL (opencode rc=-9 investigation & loop fixes).

Verifies:
  1. run_engine() timeout always returns rc=124 (never -9) and kills only its own
     process group (start_new_session=True), never a sibling process group.
  2. run_opencode_watched() timeout returns rc=124, isolates sibling process groups,
     and reaps the killed child (no zombie leak).
  3. run_opencode_watched() detects `Free usage limit reached` (rc=429), including
     after log truncation/rotation.
  4. run_opencode_watched(..., first_output_tmo=...) aborts a 0-byte non-limit hang
     early with rc=124 while allowing active processes past that window.
  5. External SIGKILL returns rc=-9 in both run_engine() and run_opencode_watched(),
     and describe_signal_exit() labels external signals explicitly.
  6. transition_claim_line() and release_limit_claim_line() never clobber another
     slot's live [~] claim on failure or free-tier limit release.
  7. release_idle_claims() isolates opencode@box vs opencode@box-s2 claims.
  8. oc_backoff_set()/oc_backoff_clear() create missing parent directories safely.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402


def _wait_and_kill_from_marker(marker: Path, sig: int = signal.SIGKILL) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not marker.exists():
        time.sleep(0.05)
    if marker.exists():
        pid = int(marker.read_text().strip())
        os.kill(pid, sig)


def test_run_engine_timeout_returns_124_and_isolates_sibling_pgroup(tmp_path):
    """run_engine's killpg(SIGKILL) kills only its own session, never a sibling slot,
    and returns rc=124 (never -9)."""
    sibling = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    try:
        rc, out = A.run_engine(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            tmp_path,
            tmo=1,
        )
        assert rc == 124, (rc, out)
        assert "timeout after 1s" in out
        assert sibling.poll() is None, "sibling process group must not be killed"
    finally:
        sibling.terminate()
        try:
            sibling.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sibling.kill()
            sibling.wait(timeout=5)


def test_run_opencode_watched_timeout_returns_124_isolates_sibling_and_reaps_child(tmp_path):
    """run_opencode_watched timeout returns rc=124, never kills a sibling pgroup,
    and reaps its own child via p.wait() so no zombie PID lingers."""
    oc_log = tmp_path / "opencode.log"
    oc_log.write_text("")
    marker = tmp_path / "child.pid"
    sibling = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    try:
        rc, out = A.run_opencode_watched(
            [
                sys.executable, "-c",
                f"import os, sys, time; open({str(marker)!r}, 'w').write(str(os.getpid())); "
                "print('started', flush=True); time.sleep(30)",
            ],
            tmp_path,
            tmo=1,
            oc_log=oc_log,
            poll_interval=0.05,
        )
        assert rc == 124, (rc, out)
        assert "timeout after 1s" in out
        assert sibling.poll() is None, "sibling process group must not be killed"
        pid = int(marker.read_text().strip())
        # If child was reaped properly, /proc/<pid> is gone (or not our zombie).
        try:
            os.kill(pid, 0)
            still_exists = True
        except ProcessLookupError:
            still_exists = False
        assert not still_exists, f"killed child pid {pid} was left unreaped/alive"
    finally:
        sibling.terminate()
        try:
            sibling.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sibling.kill()
            sibling.wait(timeout=5)


def test_run_opencode_watched_limit_and_log_rotation(tmp_path):
    """Free usage limit line kills with rc=429 even if opencode.log was truncated/rotated."""
    oc_log = tmp_path / "opencode.log"
    # Pre-populate large content so initial offset > post-truncation size.
    oc_log.write_text("old-line\n" * 200)

    def rotate_and_write_limit():
        time.sleep(0.2)
        oc_log.write_text("timestamp=2026-12-02T09:24:50Z error=\"AI_APICallError: Free usage limit reached\"\n")

    t = threading.Thread(target=rotate_and_write_limit, daemon=True)
    t.start()
    t0 = time.monotonic()
    rc, out = A.run_opencode_watched(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        tmp_path,
        tmo=15,
        oc_log=oc_log,
        poll_interval=0.05,
    )
    elapsed = time.monotonic() - t0
    t.join(timeout=5)
    assert rc == 429, (rc, out)
    assert "FREE-LIMIT:" in out
    assert elapsed < 5, f"should abort promptly on rotated limit log, took {elapsed:.2f}s"


def test_run_opencode_watched_first_output_timeout_aborts_silent_hang(tmp_path):
    """A 0-byte hang with no opencode.log limit line aborts at first_output_tmo (rc=124)."""
    oc_log = tmp_path / "opencode.log"
    oc_log.write_text("")
    t0 = time.monotonic()
    rc, out = A.run_opencode_watched(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        tmp_path,
        tmo=20,
        first_output_tmo=1,
        oc_log=oc_log,
        poll_interval=0.05,
    )
    elapsed = time.monotonic() - t0
    assert rc == 124, (rc, out)
    assert "no output before first byte" in out
    assert elapsed < 5, f"should abort near 1s, took {elapsed:.2f}s"


def test_run_opencode_watched_first_output_timeout_allows_active_process(tmp_path):
    """Once stdout receives bytes before first_output_tmo, the child runs to completion."""
    oc_log = tmp_path / "opencode.log"
    oc_log.write_text("")
    rc, out = A.run_opencode_watched(
        [
            sys.executable, "-c",
            "import sys, time; print('step_start', flush=True); time.sleep(1.3); print('done', flush=True)",
        ],
        tmp_path,
        tmo=10,
        first_output_tmo=1,
        oc_log=oc_log,
        poll_interval=0.05,
    )
    assert rc == 0, (rc, out)
    assert "step_start" in out and "done" in out


def test_external_sigkill_returns_minus_9_in_both_runners(tmp_path):
    """External SIGKILL (e.g. operator pkill -9) yields rc=-9 in both run_engine
    and run_opencode_watched, never rc=124."""
    oc_log = tmp_path / "opencode.log"
    oc_log.write_text("")

    for name in ("run_engine", "run_opencode_watched"):
        marker = tmp_path / f"pid-{name}.txt"
        cmd = [
            sys.executable, "-c",
            f"import os, time; open({str(marker)!r}, 'w').write(str(os.getpid())); time.sleep(30)",
        ]
        t = threading.Thread(target=_wait_and_kill_from_marker, args=(marker,), daemon=True)
        t.start()
        if name == "run_engine":
            rc, _out = A.run_engine(cmd, tmp_path, tmo=15)
        else:
            rc, _out = A.run_opencode_watched(cmd, tmp_path, tmo=15, oc_log=oc_log, poll_interval=0.05)
        t.join(timeout=5)
        assert rc == -9, f"{name}: expected -9 on external SIGKILL, got {rc}"


def test_describe_signal_exit():
    msg = A.describe_signal_exit(-9, 816, 2700)
    assert "external SIGKILL (rc=-9)" in msg
    assert "816s/2700s" in msg
    assert "not agent_loop timeout" in msg
    assert A.describe_signal_exit(0, 10, 900) == ""
    assert A.describe_signal_exit(124, 900, 900) == ""
    assert A.describe_signal_exit(429, 15, 900) == ""


def test_transition_and_release_limit_protect_other_slot():
    ln_s2 = "- [~] @opencode T1202-1800-DS-LANE-PROOF: desc — CLAIMED opencode@box-s2 2026-12-02 18:09 JST"

    # Slot 1 failing or hitting free-tier limit must NEVER clobber slot 2's live claim.
    assert A.transition_claim_line(
        ln_s2, "opencode@box", ok=False, rc=-9,
        deliverable="team/opencode/out/T1202-1800-DS-LANE-PROOF.md", when_ts="2026-12-02 18:23",
    ) is None
    assert A.release_limit_claim_line(ln_s2, "opencode@box") is None

    # Own free-tier limit release returns [ ] untouched.
    lim = A.release_limit_claim_line(ln_s2, "opencode@box-s2")
    assert lim == "- [ ] @opencode T1202-1800-DS-LANE-PROOF: desc"

    # Own failure releases to [ ] on first fail, [!] on second fail.
    rel1 = A.transition_claim_line(
        ln_s2, "opencode@box-s2", ok=False, rc=-9,
        deliverable="team/opencode/out/T1202-1800-DS-LANE-PROOF.md", when_ts="2026-12-02 18:23",
    )
    assert rel1 is not None and rel1.startswith("- [ ] ") and "(fail opencode@box-s2" in rel1

    ln_prior_fail = (
        "- [~] @opencode T1201-0935-BP-OUTREACH: desc "
        "(fail opencode@box-s2 2026-12-02 18:06 rc=-9) → team/opencode/out/T1201-0935-BP-OUTREACH.md "
        "— CLAIMED opencode@box 2026-12-02 18:09 JST"
    )
    rel2 = A.transition_claim_line(
        ln_prior_fail, "opencode@box", ok=False, rc=-9,
        deliverable="team/opencode/out/T1201-0935-BP-OUTREACH.md", when_ts="2026-12-02 18:23",
    )
    assert rel2 is not None and rel2.startswith("- [!] ")

    # DONE succeeds cleanly.
    done = A.transition_claim_line(
        ln_s2, "opencode@box-s2", ok=True, rc=0,
        deliverable="team/opencode/out/T1202-1800-DS-LANE-PROOF.md", when_ts="2026-12-02 18:25",
    )
    assert done is not None and done.startswith("- [x] ") and "— DONE opencode@box-s2" in done


def test_release_idle_claims_isolates_slots(tmp_path):
    """opencode@box must never release a claim owned by opencode@box-s2, and sends no signals."""
    old = (A.jst_now() - timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M")
    lines = [
        f"- [~] @opencode T1202-9999-FAKE-IDLE-S2: desc — CLAIMED opencode@box-s2 {old} JST",
        f"- [~] @opencode T1202-9999-FAKE-IDLE-S1: desc — CLAIMED opencode@box {old} JST",
    ]
    released = A.release_idle_claims(lines, "opencode", "opencode@box", tmp_path, idle_min=30)
    assert released == ["T1202-9999-FAKE-IDLE-S1"]
    assert "CLAIMED opencode@box-s2" in lines[0]
    assert lines[1].startswith("- [ ] ")


def test_oc_backoff_creates_missing_parent_dir(tmp_path, monkeypatch):
    """oc_backoff_set/clear create missing parent directories instead of raising FileNotFoundError."""
    bf = tmp_path / "nested" / "logs" / "opencode-free-backoff.json"
    monkeypatch.setattr(A, "OC_BACKOFF", bf)
    wait = A.oc_backoff_set()
    assert wait == 180
    assert A.oc_backoff_active() is not None
    A.oc_backoff_clear()
    assert A.oc_backoff_active() is None
