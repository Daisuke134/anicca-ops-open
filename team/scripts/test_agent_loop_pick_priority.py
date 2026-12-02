"""pick(): P0 lines beat newer non-P0 lines; among P0, oldest first."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402


def _run(monkeypatch, tmp_path, rows):
    (tmp_path / "team").mkdir()
    (tmp_path / "team/ACTIVITY.md").write_text("")
    inbox = tmp_path / "inbox.md"
    inbox.write_text("# Inbox\n" + "\n".join(r[0] for r in rows) + "\n")
    times = {i + 2: r[1] for i, r in enumerate(rows)}
    monkeypatch.setattr(A, "blame_times", lambda repo, rel: times)
    now = max(r[1] for r in rows) + 3600
    monkeypatch.setattr(A.time, "time", lambda: now)
    return A.pick(tmp_path, "inbox.md", 3650, 0)


def test_newest_first_without_priority(monkeypatch, tmp_path):
    got = _run(monkeypatch, tmp_path, [
        ("- [ ] @cc T1201-1000-OLD: a", 1000), ("- [ ] @cc T1201-1100-NEW: b", 2000)])
    assert got[1] == "T1201-1100-NEW"


def test_p0_beats_newer_and_fifo_among_p0(monkeypatch, tmp_path):
    got = _run(monkeypatch, tmp_path, [
        ("- [ ] @cc T1201-0900-P0B (P0, deadline NOW): x", 1500),
        ("- [ ] @cc T1201-0800-P0A (P0): y", 1000),
        ("- [ ] @cc T1201-1300-NEWEST: z", 9000)])
    assert got[1] == "T1201-0800-P0A"


def test_is_priority_markers():
    assert A.is_priority("T1 (P0): x") and A.is_priority("[P0] x") and A.is_priority("P0: x")
    assert not A.is_priority("T1 (deadline NOW): x") and not A.is_priority("SP0T check")


def test_secret_re_ignores_words_ending_in_sk():
    # 2026-12-01: BP-GIGS-R2 failed twice on "secret-like string" from slugs like task-/desk-/risk-...
    assert not A.SECRET_RE.search("see desk-research-gig-platforms-2026-12-01.md and task-queue-overflow-notes-x")
    assert A.SECRET_RE.search('key = "sk-' + "a" * 24 + '"')
    assert A.SECRET_RE.search("sk-proj-" + "B" * 30)


def test_superseded_by_does_not_close_replacement(tmp_path):
    import agent_loop as a
    (tmp_path / "team").mkdir()
    (tmp_path / "team/ACTIVITY.md").write_text("")
    lines = [
        "- [x] @cc T1201-1035-R6-PHONE-SPLIT old. SUPERSEDED: superseded by T1201-1300-R6-PHONE-SPLIT-2",
        "- [x] @cc T1201-1400-NEW-ONE supersedes T1201-1000-OLD-ONE",
    ]
    ids = a.closed_ids(tmp_path, lines)
    assert "T1201-1300-R6-PHONE-SPLIT-2" not in ids
    assert "T1201-1035-R6-PHONE-SPLIT" in ids
    assert "T1201-1000-OLD-ONE" in ids


def test_leading_p0_tag_line_is_pickable(tmp_path, monkeypatch):
    import agent_loop as a
    (tmp_path / "team").mkdir()
    (tmp_path / "team/ACTIVITY.md").write_text("")
    (tmp_path / "inbox.md").write_text(
        "- [ ] @codex T1201-1600-NEWER-PLAIN: newer\n"
        "- [ ] (P0 four-pillar carry, deadline NOW) @codex T1201-0945-NOTIF-OPEN-RATE: open rate\n"
    )
    monkeypatch.setattr(a, "blame_times", lambda repo, rel: {1: 2000.0, 2: 1000.0})
    monkeypatch.setattr(a.time, "time", lambda: 3000.0)
    got = a.pick(tmp_path, "inbox.md", 3, 0)
    assert got and got[1] == "T1201-0945-NOTIF-OPEN-RATE"
