"""Unit tests for agent_loop_support (health, proof, cooldown, proactive)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop_support as als

JST = als.JST
ENGINES = {
    "opencode": {"inbox": "team/inbox/opencode.md", "actor": "@opencode", "out": "team/opencode/out"},
    "commandcode": {"inbox": "team/inbox/command-code.md", "actor": "@command-code", "out": "team/command-code/out"},
    "gemini": {"inbox": "team/inbox/gemini.md", "actor": "@gemini", "out": "team/gemini/out"},
}


def test_has_proof_url():
    assert als.has_proof("See https://github.com/Daisuke134/anicca-ops/commit/abc1234 for the change.\n" + "x" * 200)


def test_has_proof_label_and_sha():
    text = "Proof: commit 1fa0b5c51 on main.\n" + "details " * 40
    assert als.has_proof(text)


def test_has_proof_command_output():
    text = "$ grep -c '^- \\[ \\]' team/inbox/gemini.md\n12\n" + "notes " * 40
    assert als.has_proof(text)


def test_quality_rejects_short_and_no_proof(tmp_path):
    p = tmp_path / "out.md"
    p.write_text("too short")
    ok, err = als.quality_check(p)
    assert not ok and "under" in err
    p.write_text("This is a long enough writeup about the work that was done, " * 8)
    ok, err = als.quality_check(p)
    assert not ok and "proof" in err.lower()
    p.write_text("This is a long enough writeup about the work that was done, " * 8 + "\nProof: ran grep -c, got 4 integers.\n")
    ok, err = als.quality_check(p)
    assert ok, err


def test_status_ok_stale_dead_cooldown():
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    assert als.status_from_heartbeat(now - timedelta(minutes=5), now) == "OK"
    assert als.status_from_heartbeat(now - timedelta(minutes=45), now) == "OK"
    assert als.status_from_heartbeat(now - timedelta(hours=2), now) == "STALE"
    assert als.status_from_heartbeat(now - timedelta(hours=7), now) == "DEAD"
    assert als.status_from_heartbeat(None, now) == "DEAD"
    cd = {"until_jst": "2026-11-30 17:00 JST", "reason": "daily quota"}
    assert als.status_from_heartbeat(now - timedelta(minutes=1), now, cd) == "COOLDOWN"


def test_cooldown_until_daily_and_weekly():
    # after 17:00 JST -> next day 17:00
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    u = als.cooldown_until("daily", now)
    assert u == datetime(2026, 11, 30, 17, 0, tzinfo=JST)
    # before 17:00 same day
    now = datetime(2026, 11, 29, 10, 0, tzinfo=JST)
    u = als.cooldown_until("daily", now)
    assert u == datetime(2026, 11, 29, 17, 0, tzinfo=JST)
    # Sunday evening -> next Monday 09:00 JST
    sun = datetime(2026, 11, 29, 18, 0, tzinfo=JST)  # Sunday
    w = als.cooldown_until("weekly", sun)
    assert w == datetime(2026, 11, 30, 9, 0, tzinfo=JST)


def test_quota_kind_daily_vs_rpm():
    assert als.quota_kind("You have exhausted your daily quota for this model") == "daily"
    assert als.quota_kind("Status: 429 Too Many Requests (rate limit)") == "rpm"
    assert als.quota_kind("Free usage limit reached") == "daily"
    assert als.quota_kind("all good") is None


def test_set_and_expire_cooldown(tmp_path):
    repo = tmp_path
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    row = als.set_cooldown(repo, "gemini", "daily", "429 daily", now)
    assert "2026-11-30 17:00" in row["until_jst"]
    assert als.cooldown_active(repo, "gemini", now)
    assert not als.cooldown_active(repo, "gemini", now + timedelta(days=1, hours=1))
    assert als.pick_live_other(repo, "gemini", now) == "commandcode"


def test_health_push_interval(tmp_path):
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    assert als.health_push_due(tmp_path, "gemini", now)
    als.mark_health_pushed(tmp_path, "gemini", now)
    assert not als.health_push_due(tmp_path, "gemini", now + timedelta(minutes=10))
    assert als.health_push_due(tmp_path, "gemini", now + timedelta(minutes=31))


def test_self_claim_cap(tmp_path):
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    assert not als.recently_self_claimed(tmp_path, "gemini", now)
    als.record_self_claim(tmp_path, "gemini", "T1129-1850-GM-SELF", now)
    assert als.recently_self_claimed(tmp_path, "gemini", now + timedelta(minutes=29))
    assert not als.recently_self_claimed(tmp_path, "gemini", now + timedelta(minutes=31))


def test_next_backlog_prefers_own_unfinished_and_skips_known_or_outward(tmp_path):
    for rel in (
        "team/inbox/gemini.md",
        "team/inbox/opencode.md",
        "team/inbox/command-code.md",
        "team/STRATEGY.md",
    ):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("# inbox\n")
    (tmp_path / "team/inbox/gemini.md").write_text("- [x] @gemini T1127-1111-KNOWN: already here\n")
    (tmp_path / "team/STRATEGY.md").write_text(
        "# STRATEGY\n\n"
        "| task-id | owner | % | next step | proof |\n"
        "|---|---|---:|---|---|\n"
        "| T1127-1111-KNOWN | @gemini | 0% | write a draft | — |\n"
        "| T1127-2222-SEND | @gemini | 0% | Send 15 frozen bodies | log |\n"
        "| T1127-3333-DRAFT | @gemini | 40% | Write the eval README under team/data-lab/ | path |\n"
        "| T1127-4444-OTHER | @muse | 0% | Write a card | path |\n"
    )
    item = als.next_backlog_item(tmp_path, "gemini", ENGINES)
    assert item is not None
    new_id, body = item
    assert new_id.startswith("T") and "GM-SELF" in new_id
    assert "T1127-3333-DRAFT" in body
    assert "T1127-2222-SEND" not in body
    assert "T1127-4444-OTHER" not in body


def test_copy_open_tasks_and_requeue_line(tmp_path):
    src = tmp_path / "team/inbox/opencode.md"
    dst = tmp_path / "team/inbox/command-code.md"
    src.parent.mkdir(parents=True)
    src.write_text(
        "- [ ] @opencode T1127-1650-OC-D4-TRAJECTORY-V0: build the pack\n"
        "- [x] @opencode T1111-DONE-TASK: already done\n"
        "- [ ] STALE hold this\n"
    )
    dst.write_text("# command-code\n")
    copied = als.copy_open_tasks_to(tmp_path, "opencode", "commandcode", ENGINES, "quality cooldown")
    assert copied == ["T1127-1650-OC-D4-TRAJECTORY-V0"]
    text = dst.read_text()
    assert "T1127-1650-OC-D4-TRAJECTORY-V0" in text
    assert "requeued from @opencode" in text
    line = als.requeue_quality_line("T1 body", "opencode", "deliverable under 200 chars")
    assert als.already_requeued(line)
    assert "from @opencode" in line


def test_activity_counts(tmp_path):
    act = tmp_path / "team/ACTIVITY.md"
    act.parent.mkdir(parents=True)
    act.write_text(
        "- 2026-11-29 17:50 JST | @opencode (box loop) | DONE | T1129-1745-OC-SMOKE → team/opencode/out/T1129-1745-OC-SMOKE.md\n"
        "- 2026-11-29 17:56 JST | @opencode (box loop) | DONE | T1129-1755-OC-SMOKE2 → team/opencode/out/x.md\n"
        "- 2026-11-29 17:39 JST | @opencode (box loop) | BLOCKED | T1129-1540-MG06-XLEARNER failed rc=124\n"
        "- 2026-11-28 10:00 JST | @opencode (box loop) | DONE | OLD-TASK too old\n"
        "- 2026-11-29 18:06 JST | @gemini (cron worker) | DONE | FU-SCRIPT-QA-REV\n"
    )
    now = datetime(2026, 11, 29, 18, 50, tzinfo=JST)
    done, fail, last, last_id = als.activity_counts(tmp_path, "@opencode", now)
    assert done == 2
    assert fail == 1
    assert last_id == "T1129-1755-OC-SMOKE2"
    assert last and last.startswith("2026-11-29 17:56")


def test_closed_ids_ignores_rollup_mentions(tmp_path):
    import agent_loop as al
    inbox = tmp_path / "inbox.md"
    inbox.write_text(
        "- [ ] @gemini T1129-1855-GM-LOOP-SMOKE: do the smoke\n"
        "- [x] @gemini T1129-1720-GM-SMOKE: already done\n"
        "- [!] @opencode T1128-0945-TIKTOK: failed twice\n"
    )
    act = tmp_path / "team/ACTIVITY.md"
    act.parent.mkdir(parents=True)
    act.write_text(
        "- 2026-11-29 18:13 JST | @opencode (box loop) | DONE | T1129-1800-OC-SMOKE3 → team/opencode/out/T1129-1800-OC-SMOKE3.md (52s)\n"
        "- 2026-11-29 18:48 JST | 参謀 | DONE | Worker loops: Gemini smoke T1129-1855-GM-LOOP-SMOKE queued; T1128-0945-TIKTOK requeued\n"
        "- 2026-11-29 18:00 JST | @gemini | DONE | something superseded T1111-OLD-TASK\n"
    )
    lines = inbox.read_text().splitlines()
    closed = al.closed_ids(tmp_path, lines)
    assert "T1129-1720-GM-SMOKE" in closed  # [x] in inbox
    assert "T1128-0945-TIKTOK" in closed    # [!] in this inbox
    assert "T1129-1800-OC-SMOKE3" in closed  # real DONE with arrow
    assert "T1129-1855-GM-LOOP-SMOKE" not in closed  # rollup mention only



def test_agy_oauth_ready_and_env(tmp_path, monkeypatch):
    assert als.agy_oauth_ready(tmp_path) is False
    token = tmp_path / als.AGY_TOKEN_REL
    token.parent.mkdir(parents=True)
    token.write_text("placeholder-not-a-real-token\n")
    assert als.agy_oauth_ready(tmp_path) is True

    monkeypatch.setenv("GEMINI_API_KEY", "should-be-stripped")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "should-be-stripped")
    env = als.agy_worker_env({"PATH": "/usr/bin", "GEMINI_API_KEY": "nope", "HOME": str(tmp_path)})
    assert "GEMINI_API_KEY" not in env
    assert "GOOGLE_CLOUD_PROJECT" not in env
    assert env["GEMINI_FORCE_FILE_STORAGE"] == "true"
    assert "SSH_CONNECTION" in env
    assert env["PATH"].startswith("/home/box/.local/bin:")

    cmd = als.agy_print_cmd("hello", 120)
    assert cmd[0] == "agy"
    assert cmd[-2:] == ["-p", "hello"]
    assert cmd.index("-p") == len(cmd) - 2
    assert "--dangerously-skip-permissions" in cmd


def test_gemini_quota_switches_when_agy_token_present(tmp_path):
    q = als.gemini_quota(tmp_path, None, home=tmp_path)
    assert q["kind"] == "gemini-free-tier"
    token = tmp_path / als.AGY_TOKEN_REL
    token.parent.mkdir(parents=True)
    token.write_text("placeholder-not-a-real-token\n")
    q2 = als.gemini_quota(tmp_path, None, home=tmp_path)
    assert q2["kind"] == "gemini-antigravity-oauth"
    assert q2["state"] == "ok"


def test_should_park_only_on_failed_quota():
    assert als.should_park(True, True, "daily") is None  # DONE task never parks the engine
    assert als.should_park(False, False, None) is None
    assert als.should_park(False, True, "daily") == "daily"
    assert als.should_park(False, True, "weekly") == "weekly"
    assert als.should_park(False, True, None) == "daily"
    assert als.should_park(False, True, "rpm") is None


def test_commandcode_login_ready_does_not_need_contents(tmp_path):
    assert als.commandcode_login_ready(tmp_path) is False
    auth = tmp_path / als.CC_AUTH_REL
    auth.parent.mkdir(parents=True)
    auth.write_text("placeholder-not-a-real-login\n")
    assert als.commandcode_login_ready(tmp_path) is True


def test_count_open_and_refill_from_stalled(tmp_path):
    ENGINES = {
        "commandcode": {"inbox": "team/inbox/command-code.md", "actor": "@command-code", "out": "team/command-code/out"},
        "gemini": {"inbox": "team/inbox/gemini.md", "actor": "@gemini", "out": "team/gemini/out"},
        "opencode": {"inbox": "team/inbox/opencode.md", "actor": "@opencode", "out": "team/opencode/out"},
    }
    inbox = tmp_path / "team/inbox/command-code.md"
    inbox.parent.mkdir(parents=True)
    inbox.write_text(
        "# inbox\n"
        "- [ ] @command-code T1111-AAAA: already open one\n"
        "- [~] @command-code T1111-BBBB: claimed — CLAIMED commandcode@box 2026-11-30 08:00 JST\n"
        "- [x] @command-code T1111-CCCC: done\n"
    )
    assert als.count_open_tasks(tmp_path, "team/inbox/command-code.md") == 1

    stalled = tmp_path / "team/STALLED-NOW.md"
    stalled.write_text(
        "# STALLED-NOW\n\n"
        "| # | what | owner（旧→新は「新」） | since | 止まっていた理由 | 情報の場所 | 次の一手（今） | 状態 |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| 1 | Finish the zyla listing notes | @command-code | 2026-11-30 | parked | team/client-work/zyla | Write NOTES.md with curl proof | OPEN |\n"
        "| 2 | Outward tweet | @command-code | 2026-11-30 | parked | x | draft the tweet text | OPEN |\n"
        "| 3 | Already finished | @command-code | 2026-11-29 | done | x | n/a | DONE 2026-11-29 |\n"
        "| 4 | Something else useful | unassigned | 2026-11-30 | parked | team/ | Add a 200-char proof note | OPEN |\n"
    )
    added = als.refill_inbox_to_min(tmp_path, "commandcode", ENGINES, "team/inbox/command-code.md", min_open=4)
    assert "T" in added[0] and "STALL-1" in added[0]
    assert any("STALL-2" in t or "STALL-4" in t for t in added)
    assert all("STALL-3" not in t for t in added)
    assert als.count_open_tasks(tmp_path, "team/inbox/command-code.md") >= 4
    # second refill is a no-op once at the min
    added2 = als.refill_inbox_to_min(tmp_path, "commandcode", ENGINES, "team/inbox/command-code.md", min_open=4)
    assert added2 == []


def test_next_backlog_item_prefers_stalled(tmp_path):
    ENGINES = {
        "gemini": {"inbox": "team/inbox/gemini.md", "actor": "@gemini", "out": "team/gemini/out"},
        "commandcode": {"inbox": "team/inbox/command-code.md", "actor": "@command-code", "out": "team/command-code/out"},
        "opencode": {"inbox": "team/inbox/opencode.md", "actor": "@opencode", "out": "team/opencode/out"},
    }
    (tmp_path / "team/inbox").mkdir(parents=True)
    (tmp_path / "team/inbox/gemini.md").write_text("# inbox\n")
    (tmp_path / "team/STALLED-NOW.md").write_text(
        "| # | what | owner | since | why | where | next | 状態 |\n"
        "| 7 | Recover parked loop | unassigned | 2026-11-30 | x | y | Fix the lock | OPEN |\n"
    )
    item = als.next_backlog_item(tmp_path, "gemini", ENGINES)
    assert item is not None
    tid, body = item
    assert tid.endswith("STALL-7")
    assert "Unstall STALLED-NOW #7" in body
    assert "Fix the lock" in body


def test_quality_reject_or_task_text_never_parks():
    """2026-11-30 08:17 false park: quality reject + 'daily quota' in text must not park.

    Same rule for Command Code and Gemini (agy / Google AI Pro).
    """
    prose = (
        "I read team/finance/SUBSCRIPTIONS.md which mentions exhausted your daily quota "
        "and a 17:00 JST reset. The failing step tests ai-monk-directory."
    )
    # quality rejection, even with rc=0 and quota words in the answer
    assert als.cli_quota_kind(0, prose, err="deliverable under 200 chars (154)", engine="commandcode") is None
    assert als.should_park(False, True, "daily", err="deliverable under 200 chars (154)", rc=0) is None
    assert als.cli_quota_kind(0, prose, err="deliverable missing proof (url, commit SHA, Proof: line, or command output)", engine="gemini") is None
    assert als.should_park(False, True, "daily", err="deliverable missing proof (url, commit SHA, Proof: line, or command output)", rc=0) is None
    # incidental quota words + a non-quota failure (rc=8 test/CLI fail) — no 429
    assert als.cli_quota_kind(8, prose, err="", engine="commandcode") is None
    assert als.should_park(False, True, "daily", err="", rc=8) is None
    # timeout never parks
    assert als.cli_quota_kind(124, "timeout after 2700s\nStatus: 429 Too Many Requests", err="", engine="commandcode") is None
    assert als.should_park(False, True, "daily", err="", rc=124) is None
    # real CLI 429 / RESOURCE_EXHAUSTED with a failed rc does park
    assert als.cli_quota_kind(1, "Status: 429 Too Many Requests\nexhausted your daily quota", err="", engine="commandcode") == "daily"
    assert als.cli_quota_kind(1, "ERROR: RESOURCE_EXHAUSTED: requests per day limit exceeded", err="", engine="gemini") == "daily"
    assert als.should_park(False, True, "daily", err="", rc=1) == "daily"
    # a DONE task still never parks (existing contract)
    assert als.should_park(True, True, "daily", err="", rc=0) is None


AGY_429 = (
    "[agy rc=3]\nerror: Individual quota reached. Please upgrade your subscription to increase your limits. "
    "Resets in 1h58m47s.\nAGY_ERROR: {\"short_error\":\"RESOURCE_EXHAUSTED (code 429): Individual quota reached. "
    "Resets in 1h58m47s.\",\"status\":\"RESOURCE_EXHAUSTED\",\"error_code\":429}"
)


def test_parse_resets_in_agy_429():
    assert als.parse_resets_in(AGY_429) == timedelta(hours=1, minutes=58, seconds=47)
    assert als.parse_resets_in("Resets in 45m") == timedelta(minutes=45)
    assert als.parse_resets_in("Resets in 30s.") == timedelta(seconds=30)
    assert als.parse_resets_in("no hint here") is None


def test_set_cooldown_uses_reset_until_not_1700(tmp_path):
    now = datetime(2026, 11, 30, 10, 28, tzinfo=JST)
    until = now + als.parse_resets_in(AGY_429) + timedelta(minutes=2)
    row = als.set_cooldown(tmp_path, "gemini", "daily", "t", now=now, until=until)
    assert row["until_jst"] == "2026-11-30 12:28 JST"
    row2 = als.set_cooldown(tmp_path, "gemini", "daily", "t", now=now)
    assert row2["until_jst"] == "2026-11-30 17:00 JST"  # legacy default unchanged


def test_rc3_auth_vs_quota():
    assert als.is_auth_failure("gemini", 3, "error: not logged in; run agy login") is True
    assert als.is_auth_failure("gemini", 3, AGY_429) is False
    assert als.is_auth_failure("gemini", 1, "anything") is False
    assert als.is_auth_failure("commandcode", 3, "x") is False
    assert als.cli_quota_kind(3, AGY_429, engine="gemini") in ("daily", "rpm")


def test_codex_login_ready_requires_chatgpt_mode(tmp_path):
    assert als.codex_login_ready(tmp_path) is False
    auth = tmp_path / "auth.json"
    auth.write_text('{"auth_mode": "apikey", "OPENAI_API_KEY": "placeholder"}\n')
    assert als.codex_login_ready(tmp_path) is False
    auth.write_text('{"auth_mode": "chatgpt"}\n')
    assert als.codex_login_ready(tmp_path) is True
    q = als.codex_quota()
    assert q["kind"] == "chatgpt-subscription"
    assert q["model"] == "gpt-6.2-sol"
    assert q["speed"] == "normal"


def test_build_health_accepts_codex_engine(tmp_path):
    (tmp_path / "team").mkdir()
    (tmp_path / "team/ACTIVITY.md").write_text("")
    logdir = tmp_path / "logs"
    logdir.mkdir()
    pl = als.build_health(tmp_path, "codex", "box", logdir)
    assert pl["worker"] == "codex"
    assert pl["engine"] == "codex"
    assert pl["quota"]["kind"] == "chatgpt-subscription"


@pytest.mark.parametrize(
    ("name", "base", "current", "incoming", "expected"),
    [
        ("history.csv", b"id,note\r\n", b'1,"a\r\nb"\r\n', b"2,c\r\n", b'1,"a\r\nb"\r\n2,c\r\n'),
        ("events.md", b"# Events\n", b"- upstream\n", b"- worker\n", b"- upstream\n- worker\n"),
        ("events.md", b"# Events\n", b"- upstream\n", b"- worker", None),
        ("state.csv", b"id,state\n1,old\n", None, b"2,new\n", None),
        ("code.py", b"# Base\n", b"# upstream\n", b"# worker\n", None),
    ],
)
def test_resolve_append_conflicts(tmp_path, name, base, current, incoming, expected):
    def git(*args, check=True):
        return subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, check=check)

    git("init", "-q")
    ledger = tmp_path / name
    ledger.write_bytes(base)
    git("add", "--", name)
    ledger.write_bytes(base + incoming)
    artifact = tmp_path / "artifact.txt"
    artifact.write_text("worker result\n")
    git("add", "--intent-to-add", "--", artifact.name)
    patch = git("diff", "--binary").stdout

    if current is None:
        ledger.write_bytes(base.replace(b"1,old", b"1,updated"))
    else:
        ledger.write_bytes(base + current)
    artifact.unlink()
    git("rm", "--cached", "--", artifact.name)
    git("add", "--", name)
    patch_file = tmp_path / "worker.patch"
    patch_file.write_bytes(patch)
    applied = git("apply", "--index", "--3way", str(patch_file), check=False)
    assert applied.returncode != 0
    assert git("ls-files", "--unmerged").stdout
    assert als.resolve_append_conflicts(tmp_path) is (expected is not None)
    if expected is not None:
        assert not git("ls-files", "--unmerged").stdout
        assert git("show", f":{name}").stdout == base + expected
        assert git("show", ":artifact.txt").stdout == b"worker result\n"


@pytest.mark.parametrize(("age", "live", "removed"), [(601, False, True), (600, False, False), (601, True, False)])
def test_clear_stale_index_lock(tmp_path, monkeypatch, age, live, removed):
    lock = tmp_path / "index.lock"
    lock.touch()
    now = lock.stat().st_mtime + age
    monkeypatch.setattr(als.time, "time", lambda: now)
    os.utime(lock, (now - age, now - age))
    monkeypatch.setattr(als, "_git_holds_worktree", lambda repo, path: live)
    assert als.clear_stale_index_lock(tmp_path, lock) is removed
    assert lock.exists() is not removed


def test_git_retries_after_clearing_stale_index_lock(tmp_path):
    import agent_loop

    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    lock = tmp_path / ".git" / "index.lock"
    lock.touch()
    stale = time.time() - 601
    os.utime(lock, (stale, stale))
    (tmp_path / "ledger.md").write_text("# Ledger\n")
    assert agent_loop.git(tmp_path, "add", "--", "ledger.md").returncode == 0
    assert not lock.exists()



@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="requires Linux process inspection")
def test_clear_stale_index_lock_preserves_lock_with_live_git_in_worktree(tmp_path):
    lock = tmp_path / "index.lock"
    lock.touch()
    stale = time.time() - 601
    os.utime(lock, (stale, stale))
    with subprocess.Popen(
        ["git", "hash-object", "--stdin"], cwd=tmp_path,
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
    ) as process:
        try:
            assert process.poll() is None
            assert not als.clear_stale_index_lock(tmp_path, lock)
            assert lock.exists()
        finally:
            process.terminate()
