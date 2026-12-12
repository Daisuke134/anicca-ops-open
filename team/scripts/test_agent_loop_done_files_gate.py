"""A DONE must own the diff it claims (T1212-2230-DONE-FILES-GATE).

Measured 2026-12-12: gemini wrote four `[x] DONE` lines today whose out files named
files that do not exist. The out file is engine prose, so its "Files Changed" section
was an unverified self-report. agent_loop now parses those paths after the patch lands
and requires each to be in the commit's `git diff --name-only`; anything else is
FAILED-NO-DIFF, never DONE.

The git-dependent cases use a real temp repository because the thing under test is
what the commit actually carries.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402

DELIVERABLE = "team/command-code/out/T1212-2230-DONE-FILES-GATE.md"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True)


def _commit(repo: Path, msg: str) -> None:
    _git(repo, "add", "-A")
    r = _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)
    assert r.returncode == 0, r.stderr


def _init(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    (repo / "team/bench").mkdir(parents=True)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 1\n")
    _commit(repo, "base")
    return repo


def _write(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


# --- parsing -----------------------------------------------------------------------

def test_parses_the_three_real_formats():
    text = (
        "# T\n\n"
        "## Files Changed\n\n"
        "- Created: `team/research/note.md`\n"
        "- Updated: [engine.py](file:///workspace/gemini-cron-wt-s2/team/bench/engine.py)\n"
        "- [team/inbox/delegation_registry.json]\n"
        "- Ran `python3 team/scripts/check.py --dry-run` (no file change)\n"
        "\n"
        "## Rulings\n\n"
        "- Mentioned `team/not/a/claim.md` in prose, not a change.\n"
    )
    got = A.claimed_files(text)
    assert "team/research/note.md" in got
    assert "team/inbox/delegation_registry.json" in got
    # file:// keeps its host-less absolute path; matching is suffix-based
    assert any(p.endswith("team/bench/engine.py") for p in got), got
    # a command string with spaces and a prose path outside the section are not claims
    assert not any("check.py" in p for p in got), got
    assert "team/not/a/claim.md" not in got, got


def test_no_files_changed_section_makes_no_claim():
    assert A.claimed_files("# T\n\n## Proof\n\n- `team/x.md`\n") == []


def test_bold_heading_and_numbered_items_parse():
    text = "**Files Changed**\n1. `team/a/b.md`\n2. `team/a/c.csv`\n**Proof**\n"
    assert A.claimed_files(text) == ["team/a/b.md", "team/a/c.csv"]


# --- commit membership -------------------------------------------------------------

def test_ghost_claim_is_missing_from_commit(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 2\n")
    _write(repo, DELIVERABLE, (
        "# T\n\n## Files Changed\n\n"
        "- Edited: `team/bench/engine.py`\n"
        "- Created: `team/bench/ghost.py`\n"
    ))
    missing, changed = A.missing_claimed_files(repo, DELIVERABLE)
    assert missing == ["team/bench/ghost.py"], (missing, changed)
    assert "team/bench/engine.py" in changed


def test_all_claims_present_is_clean(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 2\n")
    _write(repo, DELIVERABLE, "# T\n\n## Files Changed\n\n- Edited: `team/bench/engine.py`\n")
    missing, changed = A.missing_claimed_files(repo, DELIVERABLE)
    assert missing == []
    assert "team/bench/engine.py" in changed


def test_file_url_claim_matches_the_relative_commit_path(tmp_path):
    repo = _init(tmp_path)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 2\n")
    _write(repo, DELIVERABLE, (
        "# T\n\n## Files Changed\n\n"
        f"- Updated: [engine.py](file://{repo}/team/bench/engine.py)\n"
    ))
    missing, _ = A.missing_claimed_files(repo, DELIVERABLE)
    assert missing == []


def test_already_on_head_falls_back_to_patch_paths(tmp_path):
    """Nothing staged (a concurrent landing) must not read as 'claimed files missing'."""
    repo = _init(tmp_path)
    (repo / "team/bench/engine.py").write_text("def f():\n    return 2\n")
    _write(repo, DELIVERABLE, "# T\n\n## Files Changed\n\n- Edited: `team/bench/engine.py`\n")
    _commit(repo, "concurrent landing")
    assert not _git(repo, "diff", "--cached", "--name-only").stdout.strip()

    pf = tmp_path / "engine.patch"
    pf.write_text(
        "diff --git a/team/bench/engine.py b/team/bench/engine.py\n"
        "--- a/team/bench/engine.py\n"
        "+++ b/team/bench/engine.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def f():\n"
        "-    return 1\n"
        "+    return 2\n"
    )
    assert A.changed_files_in_commit(repo, pf) == {"team/bench/engine.py"}
    missing, _ = A.missing_claimed_files(repo, DELIVERABLE, pf)
    assert missing == []


# --- the FAILED-NO-DIFF deliverable ------------------------------------------------

def test_failed_no_diff_overwrites_the_engine_done(tmp_path):
    repo = _init(tmp_path)
    _write(repo, DELIVERABLE, (
        "# DONE — T\n\n## Files Changed\n\n- Created: `team/bench/ghost.py`\n\n"
        "pstack: poteto-mode | proof: git log -1\n"
    ))
    assert A.write_failed_no_diff(repo, DELIVERABLE, "T1", "gemini",
                                 ["team/bench/ghost.py"], {"team/bench/engine.py"})
    body = (repo / DELIVERABLE).read_text()
    assert "FAILED-NO-DIFF" in body
    assert "`team/bench/ghost.py`" in body          # the rejected claim is named
    assert "`team/bench/engine.py`" in body         # what the commit really carried
    assert "pstack: poteto-mode | proof" not in body  # the dishonest DONE text is gone
    assert "Proof:" in body


def test_failed_no_diff_stub_passes_quality_and_pstack_shape(tmp_path):
    """The replacement must be committable: >= min chars, a Proof line, no DONE claim."""
    repo = _init(tmp_path)
    _write(repo, DELIVERABLE, "# DONE\n\nstub\n")
    A.write_failed_no_diff(repo, DELIVERABLE, "T1", "gemini", ["team/x/ghost.md"], set())
    ok, err = A.als.quality_check(repo / DELIVERABLE)
    assert ok, err


def test_ok_cannot_be_done_when_ok_false():
    """The inbox line for a rejected gate must not read DONE."""
    ln = "- [~] T1 do the thing — CLAIMED gemini 2026-12-12 22:00 JST"
    out = A.transition_claim_line(ln, "gemini", False, 0, "team/gemini/out/T1.md", "2026-12-12 22:10")
    assert out and "DONE" not in out, out
    assert "[x]" not in out, out
