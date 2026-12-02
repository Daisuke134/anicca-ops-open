"""agent_loop never loses a task on any engine exit (T1201-2030-LOOP-NO-LOSS).

Covers the three fixes:
  1. release_idle_claims(): a [~] claim idle > 30 min with no live process is released,
     but a claim with a live process, a fresh claim, or another worker's claim is kept.
  2. write_blocked_stub(): a non-DONE exit always lands an out file that passes
     quality_check (>= MIN_DELIVERABLE_CHARS + a Proof: line).
  3. finish() downgrade: when the engine patch cannot be applied on fresh origin/main,
     the commit still carries a BLOCKED stub and a BLOCKED ACTIVITY line.
"""
from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402
import agent_loop_support as als  # noqa: E402


def _claimed(task_id: str, worker: str, when_jst: str) -> str:
    return f"- [~] @cc {task_id}: desc — CLAIMED {worker} {when_jst} JST"


def test_release_idle_claims_releases_dead_and_keeps_live(tmp_path, monkeypatch):
    now = A.jst_now()
    old = (now - timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M")
    fresh = (now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M")
    lines = [
        _claimed("T1201-1000-DEAD", "commandcode@box", old),
        _claimed("T1201-0900-FRESH", "commandcode@box", fresh),
        _claimed("T1201-0800-OTHER", "codex@box", old),
    ]
    # DEAD has no process; FRESH is protected by age; OTHER is a different worker.
    monkeypatch.setattr(A, "task_process_alive", lambda tid: tid == "T1201-0900-FRESH")
    logdir = tmp_path / "logs"
    swept = A.release_idle_claims(lines, "commandcode", "commandcode@box", logdir, now=now)
    assert swept == ["T1201-1000-DEAD"], swept
    assert "[ ]" in lines[0] and "released idle 30m" in lines[0]
    assert "[~]" in lines[1]  # protected by age
    assert "[ ]" not in lines[2]  # another worker untouched


def test_release_idle_claims_keeps_claim_with_live_process(tmp_path, monkeypatch):
    now = A.jst_now()
    old = (now - timedelta(minutes=90)).strftime("%Y-%m-%d %H:%M")
    lines = [_claimed("T1201-1200-LIVE", "commandcode@box", old)]
    monkeypatch.setattr(A, "task_process_alive", lambda tid: True)
    swept = A.release_idle_claims(lines, "commandcode", "commandcode@box", tmp_path, now=now)
    assert swept == []
    assert "[~]" in lines[0]


def test_write_blocked_stub_passes_quality(tmp_path):
    deliverable = "team/command-code/out/T1201-0000-EXAMPLE.md"
    ok = A.write_blocked_stub(tmp_path, deliverable, "T1201-0000-EXAMPLE", "commandcode",
                              rc=8, reason="engine produced no file changes", out_text="boom\n" * 50)
    assert ok
    p = tmp_path / deliverable
    text = p.read_text()
    assert "BLOCKED" in text and "T1201-0000-EXAMPLE" in text and "rc=8" in text
    good, err = als.quality_check(p)
    assert good, err


def test_write_blocked_stub_keeps_existing_good_deliverable(tmp_path):
    deliverable = "team/command-code/out/T1201-0001-KEEP.md"
    p = tmp_path / deliverable
    p.parent.mkdir(parents=True)
    good_text = (
        "# Real deliverable\n\n"
        + "x" * (als.MIN_DELIVERABLE_CHARS + 10)
        + "\n\nProof: worked.\n"
    )
    p.write_text(good_text)
    A.write_blocked_stub(tmp_path, deliverable, "T1201-0001-KEEP", "commandcode", rc=0,
                         reason="", out_text="")
    assert p.read_text() == good_text  # never clobber a good deliverable


def test_finish_downgrade_writes_stub_and_blocked_activity(tmp_path, monkeypatch):
    """Simulate finish(): patch fails to apply -> BLOCKED stub + BLOCKED ACTIVITY line."""
    (tmp_path / "team").mkdir()
    (tmp_path / "team/ACTIVITY.md").write_text("")
    inbox = tmp_path / "team/inbox/command-code.md"
    inbox.parent.mkdir(parents=True)
    inbox.write_text("# inbox\n" + _claimed("T1201-0700-DOWN", "commandcode@box",
                                           A.jst_now().strftime("%Y-%m-%d %H:%M")) + "\n")

    deliverable = "team/command-code/out/T1201-0700-DOWN.md"

    def fake_git(repo, *args, **kw):
        import subprocess
        class R:
            returncode = 1
            stdout = ""
            stderr = "patch does not apply"
        if args[0] == "apply":
            return R()
        if args[0] == "reset":
            return R()
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(A, "git", fake_git)
    monkeypatch.setattr(als, "resolve_append_conflicts", lambda repo: False)

    ok = True
    err = ""

    def finish():
        nonlocal ok, err
        if ok:
            applied = A.git(tmp_path, "apply", "--index", "--3way", "pf", check=False)
            if applied.returncode and not als.resolve_append_conflicts(tmp_path):
                A.git(tmp_path, "reset", "-q", "--hard", "HEAD", check=False)
                ok = False
                err = "engine patch did not apply on fresh origin/main"
        if not ok:
            A.write_blocked_stub(tmp_path, deliverable, "T1201-0700-DOWN", "commandcode", 8, err, "out")
        A.append_activity(tmp_path, "@command-code (box loop)", "DONE" if ok else "BLOCKED",
                          f"T1201-0700-DOWN → {deliverable}")
        return True

    finish()
    assert ok is False
    assert (tmp_path / deliverable).exists()
    act = (tmp_path / "team/ACTIVITY.md").read_text()
    assert "| BLOCKED |" in act and "T1201-0700-DOWN" in act
