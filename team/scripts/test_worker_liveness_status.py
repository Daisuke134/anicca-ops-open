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


def test_health_ok_alone_is_not_alive() -> None:
    # T261211-1835: the gemini health file said status=OK with last_done null
    # and 0 done / 12 fails. Engine-readiness must not read as life.
    w = _worker("gemini", [], health_status="OK", health_as_of=NOW - timedelta(minutes=10))
    assert w.status(NOW) == "DEAD", w.status(NOW)


def test_health_ok_with_recent_done_is_alive() -> None:
    w = _worker("gemini", [(NOW - timedelta(hours=6), "health-done")],
                health_status="OK", health_as_of=NOW - timedelta(minutes=5))
    assert w.status(NOW) == "ALIVE", w.status(NOW)


def test_health_ok_with_stale_done_is_not_alive() -> None:
    w = _worker("gemini", [(NOW - timedelta(hours=25), "health-done")],
                health_status="OK", health_as_of=NOW - timedelta(minutes=5))
    assert w.status(NOW) != "ALIVE", w.status(NOW)


def test_sandbox_health_file_never_alive() -> None:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "team" / "health").mkdir(parents=True)
        (root / "team" / "health" / "sandboxprobe.json").write_text(json.dumps({
            "worker": "sandboxprobe", "status": "OK", "host": "box-sandbox",
            "as_of_jst": "2026-12-01 19:10:00 JST",
            "last_heartbeat_jst": "2026-12-01 19:10:00 JST",
            "last_done_jst": "2026-12-01 19:05:00 JST",
        }))
        workers = {"sandboxprobe": wl.Worker("sandboxprobe")}
        wl.collect_health_files(root, workers, NOW)
        assert workers["sandboxprobe"].proofs == []
        assert workers["sandboxprobe"].health_status is None


def test_activity_pipe_message_row_credits_worker() -> None:
    # x-operator writes `TS | x-operator | <message containing DONE>`, not
    # `TS | x-operator | DONE | ...`; the strict parser dropped every row and
    # read the account DEAD while it posted all day.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "team").mkdir()
        (root / "team" / "ACTIVITY.md").write_text(
            "- 2026-12-11 17:3x JST | x-operator | @diceai0 batch 1211-1716 DONE: "
            "lock cleared, 10/10 verified\n"
        )
        workers = {"x-operator": wl.Worker("x-operator")}
        wl.collect_activity(root, workers)
        assert workers["x-operator"].proofs, "pipe-message ACTIVITY row was not credited"
        now = datetime(2026, 12, 11, 18, 37, tzinfo=JST)
        assert workers["x-operator"].status(now) == "ALIVE", workers["x-operator"].status(now)


def test_activity_pipe_message_without_status_not_credited() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "team").mkdir()
        (root / "team" / "ACTIVITY.md").write_text(
            "- 2026-12-11 17:0x JST | fo | T1211-1630-TINKER-SUBMIT NOT EXECUTED: staged\n"
        )
        workers = {"fo": wl.Worker("fo")}
        wl.collect_activity(root, workers)
        assert workers["fo"].proofs == []


def test_bluesky_jetstream_registered_and_heartbeat_reads_alive() -> None:
    # T1213-0135: the Bluesky Jetstream daemon writes a health JSON that the
    # liveness board must read, and it must be a registered worker or its proof
    # is silently ignored.
    import json
    import tempfile
    assert "bluesky-jetstream" in wl.CORE
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "team" / "health").mkdir(parents=True)
        (root / "team" / "health" / "bluesky-jetstream.json").write_text(json.dumps({
            "worker": "bluesky-jetstream", "status": "OK", "host": "box",
            "as_of_jst": NOW.strftime("%Y-%m-%d %H:%M:%S JST"),
            "last_heartbeat_jst": NOW.strftime("%Y-%m-%d %H:%M:%S JST"),
            "messages_seen": 4276, "events_last_hour": 3,
        }))
        workers = {"bluesky-jetstream": wl.Worker("bluesky-jetstream")}
        wl.collect_health_files(root, workers, NOW)
        assert workers["bluesky-jetstream"].proofs, "heartbeat JSON was not read"
        assert workers["bluesky-jetstream"].status(NOW) == "ALIVE"


if __name__ == "__main__":
    for fn in sorted(k for k in dict(globals()) if k.startswith("test_")):
        globals()[fn]()
        print(f"ok {fn}")
    print("ALL PASS")
