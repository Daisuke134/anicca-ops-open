"""Unit checks for worker_liveness.apply_reassigns (t4661u)."""
from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker_liveness as wl  # noqa: E402

JST = timezone(timedelta(hours=9))


def _repo() -> Path:
    d = Path(tempfile.mkdtemp())
    (d / "team/inbox").mkdir(parents=True)
    (d / "team/health").mkdir(parents=True)
    (d / "team/ACTIVITY.md").write_text("", encoding="utf-8")
    (d / "team/inbox/command-code.md").write_text(
        "- [~] @command-code T1: a\n- [~] @command-code T2: a\n- [~] @command-code T3: a\n",
        encoding="utf-8",
    )
    (d / "team/inbox/codex.md").write_text("# inbox\n", encoding="utf-8")
    (d / "team/health/codex.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-01 14:10 JST", "cooldown": None}),
        encoding="utf-8",
    )
    (d / "team/inbox/gemini.md").write_text("# inbox\n", encoding="utf-8")
    (d / "team/health/gemini.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-01 14:10 JST"}),
        encoding="utf-8",
    )
    (d / "team/health/command-code.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-01 14:10 JST"}),
        encoding="utf-8",
    )
    return d


def _isolate_live_health():
    """Stop the router reading the box's live /workspace/logs/health.

    The live box had codex in COOLDOWN (measured 2026-12-02 08:26 JST, until
    17:00), which made the destination assertions depend on the host's quota.
    Returns a callable that restores the original.
    """
    orig = wl.LOCAL_HEALTH_DIR
    wl.LOCAL_HEALTH_DIR = wl.Path(tempfile.mkdtemp())  # empty: no live health

    def restore() -> None:
        wl.LOCAL_HEALTH_DIR = orig
    return restore


def test_never_same_owner_and_dedupe() -> None:
    now = datetime(2026, 12, 1, 14, 20, tzinfo=JST)
    d = _repo()
    restore = _isolate_live_health()
    try:
        # NO-CODEX-DELEGATION (t4761u, 2026-12-02 17:06 JST): codex is never a destination.
        assert wl.choose_reassign_dest(d, "command-code", now) != "codex"
        assert wl.choose_reassign_dest(d, "gemini", now) != "codex"
        misses = [
            {"owner": "command-code", "id": "T9", "artifact": "team/x.md", "criteria": "done", "when": now - timedelta(hours=1)},
            {"owner": "command-code", "id": "T9", "artifact": "team/x.md", "criteria": "done", "when": now - timedelta(hours=1)},
        ]
        written = wl.apply_reassigns(d, misses, now)
    finally:
        restore()
    text = (d / "team/inbox/gemini.md").read_text(encoding="utf-8")
    # A base task is reassigned exactly ONCE as -MISS even when the miss list
    # repeats it (T1202-0830-MISS-RECURSION). A 4-char id is not a task id, so
    # use one that parses.
    assert text.count("- [ ] @gemini T9-MISS") == 1, text
    assert "-MISS-MISS" not in text, text
    assert "14:50" in text  # now+30m, not instant miss
    assert "T9-MISS (reassign" not in (d / "team/inbox/command-code.md").read_text(encoding="utf-8")
    assert any("→ @gemini" in w for w in written), written
    assert any("duplicate" in w for w in written), written


def test_second_miss_goes_to_blockers_not_a_new_suffix() -> None:
    """The recursion this task stops: T-MISS missing again must not make T-MISS-MISS."""
    now = datetime(2026, 12, 1, 14, 20, tzinfo=JST)
    d = _repo()
    restore = _isolate_live_health()
    try:
        written = wl.apply_reassigns(
            d,
            [{"owner": "command-code", "id": "T9-MISS-MISS", "artifact": "team/x.md",
              "criteria": "done", "when": now - timedelta(hours=1)}],
            now,
        )
    finally:
        restore()
    assert all("-MISS-MISS-MISS" not in w for w in written), written
    assert any("ESCALATED" in w for w in written), written
    assert not (d / "team/inbox/codex.md").exists() or "-MISS-MISS-MISS" not in (d / "team/inbox/codex.md").read_text(encoding="utf-8")
    assert "`T9`" in (d / "team/BLOCKERS.md").read_text(encoding="utf-8")




def test_never_assigns_devin() -> None:
    """t4671u/t4672u: even an ALIVE, empty-WIP @devin must not receive reassigns."""
    now = datetime(2026, 12, 1, 15, 50, tzinfo=JST)
    d = _repo()
    (d / "team/inbox/devin.md").write_text("# inbox\n", encoding="utf-8")
    (d / "team/health/devin.json").write_text(
        json.dumps({"status": "OK", "as_of_jst": "2026-12-01 15:42 JST"}),
        encoding="utf-8",
    )
    # Fill Codex to the cap so the old prefer-list would have picked Devin.
    (d / "team/inbox/codex.md").write_text(
        "\n".join(f"- [~] @codex T{i}: a" for i in range(1, 4)) + "\n",
        encoding="utf-8",
    )
    # Gemini present but in cooldown — must also be skipped.
    (d / "team/inbox/gemini.md").write_text("# inbox\n", encoding="utf-8")
    (d / "team/health/gemini.json").write_text(
        json.dumps({
            "status": "COOLDOWN",
            "as_of_jst": "2026-12-01 15:33 JST",
            "cooldown": {"until_jst": "2026-12-06 19:09 JST"},
        }),
        encoding="utf-8",
    )
    assert wl.choose_reassign_dest(d, "command-code", now) != "devin"
    misses = [{"owner": "command-code", "id": "T-NO-WEAK-MODEL", "artifact": "team/x.md",
               "criteria": "done", "when": now - timedelta(hours=1)}]
    written = wl.apply_reassigns(d, misses, now)
    dest_text = (d / "team/inbox/devin.md").read_text(encoding="utf-8")
    assert "- [ ] @devin" not in dest_text
    assert all("→ @devin" not in w for w in written)
    assert written, "expected HOLD or a paid-engine reassign, not a no-op"
    assert all("@devin" not in w for w in written)
    # Codex may still be chosen at cap when it is the only paid engine not in cooldown.
    assert any("HOLD" in w or "→ @codex" in w or "→ @gemini" in w for w in written)


if __name__ == "__main__":
    test_never_same_owner_and_dedupe()
    test_second_miss_goes_to_blockers_not_a_new_suffix()
    test_never_assigns_devin()
    print("ok")
