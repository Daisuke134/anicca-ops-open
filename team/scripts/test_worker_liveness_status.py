"""Unit + CLI checks for T1201-1830-LIVENESS-HONEST.

Locks in two fixes:
  1. A heartbeat / health-file conclusion older than 2h is never ALIVE
     (a 23h-old "status: OK" or heartbeat must not print ALIVE), and workers
     that are deliberately not assigned are labelled NOT-ROUTED, never ALIVE.
  2. The subscription setup check-in table is setup status, not liveness, and
     prints only with --setup.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker_liveness as wl  # noqa: E402

JST = timezone(timedelta(hours=9))
NOW = datetime(2026, 12, 1, 19, 17, tzinfo=JST)
ROOT = Path(__file__).resolve().parents[2]


def _worker(name: str, proofs, health_status=None, health_as_of=None) -> wl.Worker:
    w = wl.Worker(name)
    for when, kind in proofs:
        w.proofs.append(wl.Proof(when, kind, "test"))
    w.health_status = health_status
    w.health_as_of = health_as_of
    return w


def test_old_health_ok_and_old_heartbeat_is_stale() -> None:
    # The reported case: @opencode health file said OK at 09:31, heartbeat 19:11
    # the day before; at 19:17 next day it must be STALE, not ALIVE.
    w = _worker(
        "opencode",
        [(datetime(2026, 11, 30, 19, 11, tzinfo=JST), "heartbeat")],
        health_status="OK",
        health_as_of=datetime(2026, 11, 30, 9, 31, tzinfo=JST),
    )
    assert w.status(NOW) == "STALE", w.status(NOW)


def test_fresh_health_ok_is_alive() -> None:
    w = _worker(
        "codex",
        [(NOW - timedelta(minutes=40), "health-file")],
        health_status="OK",
        health_as_of=NOW - timedelta(minutes=30),
    )
    assert w.status(NOW) == "ALIVE"


def test_heartbeat_older_than_2h_is_stale() -> None:
    w = _worker("opencode", [(NOW - timedelta(hours=3), "heartbeat")])
    assert w.status(NOW) == "STALE"


def test_heartbeat_within_2h_is_alive() -> None:
    w = _worker("opencode", [(NOW - timedelta(minutes=90), "heartbeat")])
    assert w.status(NOW) == "ALIVE"


def test_git_self_output_uses_6h_window() -> None:
    assert _worker("muse", [(NOW - timedelta(hours=5), "git")]).status(NOW) == "ALIVE"
    assert _worker("muse", [(NOW - timedelta(hours=10), "git")]).status(NOW) == "STALE"


def test_not_routed_label() -> None:
    fresh = _worker("devin", [(NOW - timedelta(minutes=5), "heartbeat")])
    assert fresh.status(NOW) == "ALIVE"  # measured
    assert wl.display_status("devin", fresh, NOW) == "NOT-ROUTED"
    assert wl.display_status("reporter", fresh, NOW) == "NOT-ROUTED"
    assert wl.display_status("codex", fresh, NOW) == "ALIVE"


def test_setup_table_prints_only_with_setup_flag() -> None:
    script = ROOT / "team" / "scripts" / "worker_liveness.py"
    plain = subprocess.run(
        [sys.executable, str(script)], cwd=ROOT,
        capture_output=True, text=True, timeout=120,
    )
    assert plain.returncode == 0, plain.stderr
    assert "setup check-in" not in plain.stdout.lower(), "setup table leaked into default output"

    with_setup = subprocess.run(
        [sys.executable, str(script), "--setup"], cwd=ROOT,
        capture_output=True, text=True, timeout=120,
    )
    assert with_setup.returncode == 0, with_setup.stderr
    assert "setup check-in (not liveness)" in with_setup.stdout.lower()


if __name__ == "__main__":
    for fn in sorted(k for k in dict(globals()) if k.startswith("test_")):
        globals()[fn]()
        print(f"ok {fn}")
    print("ALL PASS")
