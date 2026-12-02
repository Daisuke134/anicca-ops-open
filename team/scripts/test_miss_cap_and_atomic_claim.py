"""Contract test for T1202-0830-MISS-RECURSION.

Two defects, both measured on main on 2026-12-02:

  1. RECURSION. `worker_liveness.apply_reassigns` re-derived the base id and
     appended another `-MISS` on every pass, so a missed CP could grow
     `-MISS` -> `-MISS-MISS` -> `-MISS-MISS-MISS` forever. Real evidence:
     `team/inbox/command-code.md` held `T1201-0935-BP-GIGS-MISS-MISS` and
     `T1201-0935-BP-DATA-MISS-MISS`, inserted by the 13:36 checkpoint enforcer
     commit 86c1bc68dc. Now a task is reassigned AT MOST once; a second miss is
     appended to `team/BLOCKERS.md` instead of spawning another task.

  2. DOUBLE CLAIM. box and box-s2 both claimed `T1201-0935-BP-GIGS-MISS`
     (commits f31841e042 at 08:09 and faf355111b at 08:10) because the inbox held
     TWO `[ ]` lines for that id (lines 1260 and 1368) and each lane's set_line()
     flipped a different duplicate, so the two pushes touched different hunks and
     neither was rejected. `agent_loop.claim_task` now decides against every line
     with that exact id, and `append_inbox_line` refuses to create the duplicate.

Offline, stdlib only. Run: python3 team/scripts/test_miss_cap_and_atomic_claim.py
"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402
import agent_loop_support as als  # noqa: E402
import worker_liveness as wl  # noqa: E402

JST = timezone(timedelta(hours=9))
NOW = datetime(2026, 12, 2, 8, 30, tzinfo=JST)
BASE = "T1201-0935-BP-GIGS"  # the real task id; -MISS is the reassign suffix
ART = "team/benchmark/gig-speed.md"


def _repo() -> Path:
    d = Path(tempfile.mkdtemp())
    (d / "team/inbox").mkdir(parents=True)
    (d / "team/health").mkdir(parents=True)
    (d / "team/ACTIVITY.md").write_text("", encoding="utf-8")
    (d / "team/inbox/command-code.md").write_text("# inbox\n", encoding="utf-8")
    (d / "team/inbox/codex.md").write_text("# inbox\n", encoding="utf-8")
    import json
    (d / "team/health/codex.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-02 08:20 JST"}), encoding="utf-8"
    )
    (d / "team/health/command-code.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-02 08:20 JST"}), encoding="utf-8"
    )
    return d


def _miss(task_id: str = BASE, owner: str = "command-code") -> dict:
    return {"owner": owner, "id": task_id, "artifact": ART,
            "criteria": "median job-age number", "when": NOW - timedelta(hours=3)}


# The router also reads the live /workspace/logs/health, so pin the destination:
# these tests are about the CAP and the ATOMICITY, not about who is alive today.
_ORIG_DEST = wl.choose_reassign_dest


def _pin_dest() -> None:
    wl.choose_reassign_dest = lambda root, owner, now, already=None: (
        "codex" if (owner or "").lower() != "codex" else "command-code"
    )


def _unpin_dest() -> None:
    wl.choose_reassign_dest = _ORIG_DEST


# ---------- 1. generation helpers ----------

def test_generation_and_base() -> None:
    assert wl.miss_generation(BASE) == 0
    assert wl.miss_generation(BASE + "-MISS") == 1
    assert wl.miss_generation(BASE + "-MISS-MISS") == 2
    assert wl.miss_generation(BASE + "-miss-miss-miss") == 3
    assert wl.base_task_id(BASE + "-MISS-MISS") == BASE
    assert wl.base_task_id(BASE) == BASE
    # A task whose own name ends in MISS but not as a suffix is untouched.
    assert wl.base_task_id("T1201-BP-MISSING") == "T1201-BP-MISSING"


# ---------- 2. the recurrence is capped at one -MISS ----------

def test_first_miss_reassigns_once() -> None:
    _pin_dest()
    try:
        d = _repo()
        written = wl.apply_reassigns(d, [_miss()], NOW)
    finally:
        _unpin_dest()
    codex = (d / "team/inbox/codex.md").read_text()
    assert f"{BASE}-MISS " in codex, written
    assert "-MISS-MISS" not in codex
    assert "generation 1/1" in codex
    assert any("→ @codex" in w for w in written), written


def test_second_miss_escalates_and_creates_no_task() -> None:
    """The exact regression: a -MISS that misses again must NOT become -MISS-MISS."""
    d = _repo()
    (d / "team/inbox/command-code.md").write_text(
        f"- [ ] @command-code {BASE}-MISS (reassign of @command-code missed CP): "
        f"produce `{ART}` — median job-age number | deadline: NOW | from: @sanbo\n"
        f"- CP: 2026-12-02 08:00 JST | {ART} | median job-age number\n",
        encoding="utf-8",
    )
    _pin_dest()
    try:
        written = wl.apply_reassigns(d, [_miss(BASE + "-MISS")], NOW)
    finally:
        _unpin_dest()
    cc = (d / "team/inbox/command-code.md").read_text()
    codex = (d / "team/inbox/codex.md").read_text()
    blockers = (d / "team/BLOCKERS.md").read_text()
    assert "-MISS-MISS" not in cc, cc
    assert "-MISS-MISS" not in codex, codex
    assert "-MISS-MISS-MISS" not in blockers
    assert f"`{BASE}`" in blockers and "cap 1" in blockers
    assert any("ESCALATED" in w for w in written), written
    act = (d / "team/ACTIVITY.md").read_text()
    assert "| MISS-CAP |" in act, act


def test_escalation_is_deduped() -> None:
    d = _repo()
    _pin_dest()
    try:
        wl.apply_reassigns(d, [_miss(BASE + "-MISS")], NOW)
        wl.apply_reassigns(d, [_miss(BASE + "-MISS")], NOW + timedelta(minutes=30))
    finally:
        _unpin_dest()
    rows = [ln for ln in (d / "team/BLOCKERS.md").read_text().splitlines() if f"`{BASE}`" in ln]
    assert len(rows) == 1, rows


def test_three_miss_still_capped() -> None:
    """Legacy ids that already reached -MISS-MISS do not grow a fourth suffix."""
    d = _repo()
    _pin_dest()
    try:
        written = wl.apply_reassigns(d, [_miss(BASE + "-MISS-MISS")], NOW)
    finally:
        _unpin_dest()
    assert all("-MISS-MISS-MISS" not in w for w in written), written
    assert "-MISS-MISS-MISS" not in (d / "team/inbox/codex.md").read_text()
    assert any("ESCALATED" in w for w in written), written


# ---------- 3. claims are atomic across duplicate lines ----------

def test_duplicate_open_lines_cannot_be_claimed_twice() -> None:
    """Reproduce 08:09/08:10: two lanes, two duplicate lines, one winner."""
    d = _repo()
    inbox = d / "team/inbox/command-code.md"
    line = f"- [ ] @command-code {BASE} (reassign of @command-code missed CP): produce `{ART}`\n"
    inbox.write_text("# inbox\n" + line + line, encoding="utf-8")

    assert A.claim_task(d, "team/inbox/command-code.md", BASE, "commandcode@box") is True
    # Second lane syncs the winner's push and finds a claimed id: it must lose.
    assert A.claim_task(d, "team/inbox/command-code.md", BASE, "commandcode@box-s2") is False

    text = inbox.read_text()
    assert text.count("— CLAIMED") == 1, text
    assert "commandcode@box-s2" not in text
    assert text.count(BASE) == 1, "the duplicate open line must be collapsed"


def test_claim_refuses_substring_sibling() -> None:
    """Claiming BASE must never touch a longer id that merely starts with it."""
    d = _repo()
    inbox = d / "team/inbox/command-code.md"
    sibling = f"- [ ] @command-code {BASE}-R2: other task\n"
    inbox.write_text("# inbox\n" + sibling, encoding="utf-8")
    assert A.claim_task(d, "team/inbox/command-code.md", BASE, "commandcode@box") is False
    assert inbox.read_text() == "# inbox\n" + sibling, inbox.read_text()


def test_set_line_closes_every_duplicate_and_spares_siblings() -> None:
    """A DONE must retire all duplicates; a `in`-substring match did only the first."""
    d = _repo()
    inbox = d / "team/inbox/command-code.md"
    line = f"- [~] @command-code {BASE}: x — CLAIMED commandcode@box 2026-12-02 08:09 JST\n"
    sibling = f"- [~] @command-code {BASE}-MISS: x — CLAIMED commandcode@box 2026-12-02 08:09 JST\n"
    inbox.write_text("# inbox\n" + line + line + sibling, encoding="utf-8")

    def done(ln: str):
        import re
        m = re.match(r"^(\s*[-*]\s+)\[~\]\s+(.*?)\s+— CLAIMED \S+ .* JST\s*$", ln)
        return f"{m.group(1)}[x] {m.group(2)} — DONE commandcode@box 2026-12-02 08:13 JST" if m else None

    assert A.set_line(d, "team/inbox/command-code.md", BASE, done) is True
    text = inbox.read_text()
    assert text.count("[x]") == 2, text          # both duplicates retired
    assert text.count("[~]") == 1, text          # the -MISS sibling is untouched
    assert f"{BASE}-MISS: x — CLAIMED" in text, text


def test_claim_loses_when_any_duplicate_is_already_claimed() -> None:
    d = _repo()
    inbox = d / "team/inbox/command-code.md"
    inbox.write_text(
        f"# inbox\n- [~] @command-code {BASE}: x — CLAIMED commandcode@box 2026-12-02 08:09 JST\n"
        f"- [ ] @command-code {BASE}: x\n",
        encoding="utf-8",
    )
    assert A.claim_task(d, "team/inbox/command-code.md", BASE, "commandcode@box-s2") is False
    assert "box-s2" not in inbox.read_text()


# ---------- 4. the duplicate is not created at the source ----------

def test_append_inbox_line_refuses_duplicate_id() -> None:
    d = _repo()
    rel = "team/inbox/command-code.md"
    line = f"- [ ] @command-code {BASE}: desc\n"
    assert als.append_inbox_line(d, rel, line) is True
    assert als.append_inbox_line(d, rel, line) is False
    assert (d / rel).read_text().count(BASE) == 1, (d / rel).read_text()


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"ok {fn.__name__}")
    print(f"{len(fns)} passed")
