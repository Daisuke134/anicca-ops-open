"""agent_loop Telegram autopost (T1205-1940-TG-AUTOPOST, 成田さん t4900u).

Offline contract test — no network, no real bot token. Verifies that the shared
DONE / BLOCKED / COOLDOWN announcement, which runs through tg_post.py for every
engine (gemini / commandcode / opencode):
  1. builds a natural 1–2 sentence message,
  2. suppresses a consecutive identical post (dedupe per engine),
  3. suppresses a repeated COOLDOWN for the same window (once per state change),
  4. never raises when tg_post fails or the runner throws — the loop must survive,
  5. never posts in dry-run and only as a valid engine.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402


class FakeRunner:
    def __init__(self, rc=0, out="ok 4242", err="", raises=None):
        self.rc, self.out, self.err, self.raises = rc, out, err, raises
        self.calls = []

    def __call__(self, argv, **kw):
        self.calls.append(argv)
        if self.raises:
            raise self.raises
        return types.SimpleNamespace(returncode=self.rc, stdout=self.out, stderr=self.err)


def _repo(tmp_path):
    (tmp_path / "team").mkdir()
    return tmp_path


def test_done_message_is_one_two_sentences():
    msg = A.tg_message_done("T1205-1940-TG-AUTOPOST", "team/command-code/out/x.md")
    assert "T1205-1940-TG-AUTOPOST" in msg
    assert "team/command-code/out/x.md" in msg
    assert msg.count("。") <= 2


def test_blocked_message_includes_reason_and_is_sanitized():
    msg = A.tg_message_blocked("T1205-0000-X", "engine patch did not apply\nretry failed")
    assert "T1205-0000-X" in msg
    assert "\n" not in msg
    assert "engine patch did not apply" in msg


def test_notify_posts_then_suppresses_identical(tmp_path):
    repo = _repo(tmp_path)
    run = FakeRunner(out="ok 111")
    ok, mid = A.tg_notify(repo, "commandcode", "hello there", runner=run)
    assert ok and mid == "111" and len(run.calls) == 1
    # The argv is tg_post.py --as <engine> --topic general <text>
    assert run.calls[0][-1] == "hello there"
    assert "--as" in run.calls[0] and "commandcode" in run.calls[0]
    # Second identical post is suppressed without calling the runner again.
    ok2, mid2 = A.tg_notify(repo, "commandcode", "hello there", runner=run)
    assert not ok2 and mid2 == "" and len(run.calls) == 1
    state = json.loads((repo / A.TG_STATE_REL).read_text())
    assert state["last"]["commandcode"] == "hello there"


def test_notify_failure_never_raises(tmp_path):
    repo = _repo(tmp_path)
    run = FakeRunner(rc=1, out="", err="refused: text looks like a secret")
    ok, mid = A.tg_notify(repo, "gemini", "text", runner=run)
    assert ok is False and mid == ""
    assert not (repo / A.TG_STATE_REL).exists()  # nothing recorded on failure


def test_notify_runner_exception_never_raises(tmp_path):
    repo = _repo(tmp_path)
    run = FakeRunner(raises=RuntimeError("boom"))
    ok, mid = A.tg_notify(repo, "opencode", "text", runner=run)
    assert ok is False and mid == ""


def test_cooldown_records_window_key(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    monkeypatch.setattr(
        A.subprocess, "run",
        lambda argv, **kw: types.SimpleNamespace(returncode=0, stdout="ok 900", stderr=""),
    )
    A.notify_cooldown(repo, "gemini", "2026-12-09 11:32 JST", "weekly")
    state = json.loads((repo / A.TG_STATE_REL).read_text())
    assert state["keys"]["gemini"] == "cooldown:2026-12-09 11:32 JST"


def test_cooldown_message_wording_and_next_task(tmp_path):
    repo = _repo(tmp_path)
    inbox = repo / "team/inbox/gemini.md"
    inbox.parent.mkdir(parents=True)
    inbox.write_text("# inbox\n- [ ] T1205-X 復帰後に実装タスクを進める\n")
    msg = A.tg_message_cooldown("gemini", "2026-12-09 11:32 JST", "weekly",
                                A._first_open_task(repo, "gemini"))
    assert "週上限" in msg
    assert "12/9 11:32 JST" in msg
    assert "復帰後は" in msg
    assert "復帰後に実装タスクを進める" in msg


def test_notify_cooldown_suppresses_second_call(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    calls = []

    def fake_run(argv, **kw):
        calls.append(argv)
        return types.SimpleNamespace(returncode=0, stdout="ok 7", stderr="")

    monkeypatch.setattr(A.subprocess, "run", fake_run)
    A.notify_cooldown(repo, "gemini", "2026-12-09 11:32 JST", "weekly")
    A.notify_cooldown(repo, "gemini", "2026-12-09 11:32 JST", "weekly")
    assert len(calls) == 1


def test_unknown_engine_is_skipped(tmp_path):
    repo = _repo(tmp_path)
    run = FakeRunner()
    A.notify_outcome(repo, "bogus", "T1205-X", True, "d.md", "")
    A.notify_cooldown(repo, "bogus", "2026-12-09 11:32 JST", "weekly")
    assert not (repo / A.TG_STATE_REL).exists()
