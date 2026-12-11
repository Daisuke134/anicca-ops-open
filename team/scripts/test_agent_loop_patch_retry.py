"""agent_loop retries a patch that will not apply on fresh origin/main, and never
loses the engine's diff (T1201-2230-PATCH-REBASE).

Five DONE runs were thrown away as BLOCKED between 20:54 and 22:03 JST because
`git apply --index --3way` failed on a fresh `origin/main` and the loop gave up on
the first attempt. Measured causes:

  * a previous BLOCKED stub already sat at the deliverable path, so the engine's
    "new file" hunk became an add/add conflict with no merge base. Retrying cannot
    fix that; the stale stub has to go first.
  * a concurrent agent appended to a shared .md, so the 3-way apply left a real
    conflict there.

These tests use real git repositories, because the thing under test is git's apply
behaviour.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402
import agent_loop_support as als  # noqa: E402

DELIVERABLE = "team/command-code/out/T1201-2132-MGR-EPOCHS3.md"
DOC = "team/TEAM-STANDARD.md"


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
    (repo / "team").mkdir()
    (repo / DOC).write_text("# TEAM-STANDARD\n\n- line one\n- line two\n- line three\n")
    (repo / "team/bench").mkdir()
    (repo / "team/bench/engine.py").write_text("def f():\n    return 1\n")
    _commit(repo, "base")
    return repo


def _capture_engine_patch(repo: Path, roadblock) -> Path:
    """Run `roadblock` on a clean base tree, then capture the engine's diff as a patch
    file (what guard_and_collect does in the loop)."""
    roadblock(repo)
    patch = _git(repo, "add", "-A")
    assert patch.returncode == 0, patch.stderr
    diff = _git(repo, "diff", "--cached", "--binary").stdout
    assert diff.strip(), "roadblock produced no change"
    _git(repo, "reset", "-q")
    pf = repo.parent / "engine.patch"
    pf.write_text(diff)
    return pf


def test_patch_new_file_paths_only_reports_new_files():
    text = (
        f"diff --git a/{DELIVERABLE} b/{DELIVERABLE}\nnew file mode 100644\n"
        "--- /dev/null\n+++ b/x\n"
        "diff --git a/team/bench/engine.py b/team/bench/engine.py\n"
        "--- a/team/bench/engine.py\n+++ b/team/bench/engine.py\n"
    )
    assert A.patch_new_file_paths(text) == [DELIVERABLE]


def test_drop_stale_blocked_stubs_removes_only_our_stub(tmp_path):
    repo = tmp_path / "r"
    (repo / "team/command-code/out").mkdir(parents=True)
    stub = repo / DELIVERABLE
    stub.write_text("# BLOCKED — T1201-2132-MGR-EPOCHS3\n\n- rc: 0\n")
    real = repo / "team/command-code/out/T1201-0000-REAL.md"
    real.write_text("# Real deliverable\n\nProof: done.\n")
    pf = tmp_path / "e.patch"
    pf.write_text(
        f"diff --git a/{DELIVERABLE} b/{DELIVERABLE}\nnew file mode 100644\n"
        f"diff --git a/{real.relative_to(repo)} b/{real.relative_to(repo)}\nnew file mode 100644\n"
    )
    # A real deliverable is never deleted; only our own BLOCKED stub is.
    assert A.drop_stale_blocked_stubs(repo, pf) == [DELIVERABLE]
    assert not stub.exists()
    assert real.exists()


def test_retry_recovers_when_stale_blocked_stub_blocks_add_add(tmp_path):
    """The measured 20:54→22:03 loss: a BLOCKED stub at the deliverable path."""
    repo = _init(tmp_path)

    def engine(r):
        (r / DELIVERABLE).parent.mkdir(parents=True, exist_ok=True)
        (r / DELIVERABLE).write_text("# MGR-EPOCHS3\n\nReal work.\n\nProof: x\n")
        (r / DOC).write_text((r / DOC).read_text() + "- engine appended\n")
        (r / "team/bench/engine.py").write_text("def f():\n    return 2\n")

    pf = _capture_engine_patch(repo, engine)

    # The loop's own earlier failure left a BLOCKED stub on origin/main.
    (repo / DELIVERABLE).write_text("# BLOCKED — T1201-2132-MGR-EPOCHS3\n\n- rc: 0\n")
    _commit(repo, "previous attempt wrote BLOCKED stub")

    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert ok, err
    assert any("BLOCKED stub" in n for n in notes), notes
    # The engine's real work landed, not the stub.
    assert (repo / DELIVERABLE).read_text().startswith("# MGR-EPOCHS3")
    assert (repo / "team/bench/engine.py").read_text() == "def f():\n    return 2\n"
    assert not _git(repo, "ls-files", "--unmerged").stdout.strip()
    assert _git(repo, "diff", "--cached", "--quiet").returncode == 1  # work is staged


def test_retry_settles_concurrent_doc_edit_but_keeps_engine_deliverable(tmp_path):
    """A concurrent agent changed the shared doc: keep origin's doc, keep the engine's
    deliverable and code."""
    repo = _init(tmp_path)

    def engine(r):
        (r / DELIVERABLE).parent.mkdir(parents=True, exist_ok=True)
        (r / DELIVERABLE).write_text("# MGR-EPOCHS3\n\nReal work.\n\nProof: x\n")
        (r / "team/bench/engine.py").write_text("def f():\n    return 3\n")

    pf = _capture_engine_patch(repo, engine)

    # Concurrent change in the middle of the shared doc: not append-only, so
    # resolve_append_conflicts must refuse and the settle path must run.
    (repo / DOC).write_text("# TEAM-STANDARD\n\n- EDITED BY ANOTHER AGENT\n- line two\n- line three\n")
    (repo / DELIVERABLE).write_text("# BLOCKED — T1201-2132-MGR-EPOCHS3\n\n- rc: 0\n")
    _commit(repo, "concurrent agent edited the shared doc")

    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert ok, err
    assert (repo / DELIVERABLE).read_text().startswith("# MGR-EPOCHS3")
    assert (repo / "team/bench/engine.py").read_text() == "def f():\n    return 3\n"
    assert "EDITED BY ANOTHER AGENT" in (repo / DOC).read_text()
    assert not A.CONFLICT_MARKER_RE.search((repo / DOC).read_text())


def test_retry_refuses_code_conflict_rather_than_fiat_merging(tmp_path):
    """Broken merged code is worse than an honest BLOCKED."""
    repo = _init(tmp_path)

    def engine(r):
        (r / "team/bench/engine.py").write_text("def f():\n    return 99\n")

    pf = _capture_engine_patch(repo, engine)

    (repo / "team/bench/engine.py").write_text("def f():\n    return 12345\n")
    _commit(repo, "concurrent code change")

    ok, err, _ = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert not ok
    assert "code conflict" in err, err
    assert not _git(repo, "ls-files", "--unmerged").stdout.strip()


def test_empty_patch_is_rejected(tmp_path):
    repo = _init(tmp_path)
    pf = tmp_path / "empty.patch"
    pf.write_text("")
    ok, err, _ = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert not ok and "empty patch" in err


def test_applying_nothing_is_not_success(tmp_path):
    """Regression (measured on the real CSV-RESCUE patch): `git apply` can fail with
    "Falling back to direct application", leave zero unmerged paths and stage nothing.
    That must be a failure, never a DONE commit with no work in it."""
    repo = _init(tmp_path)
    # Hunk targets a file/context that does not exist at those lines: no conflicts,
    # nothing applied.
    pf = tmp_path / "noop.patch"
    pf.write_text(
        "diff --git a/team/metrics/missing.csv b/team/metrics/missing.csv\n"
        "--- a/team/metrics/missing.csv\n"
        "+++ b/team/metrics/missing.csv\n"
        "@@ -95,1 +95,2 @@\n"
        " context-that-is-not-there\n"
        "+added line\n"
    )
    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert not ok, (ok, notes)
    assert "nothing" in err or "no conflicts" in err, err
    assert not _git(repo, "ls-files", "--unmerged").stdout.strip()
    assert not _git(repo, "diff", "--cached", "--name-only").stdout.strip()
    assert not (repo / "team/metrics/missing.csv").exists()


def test_keep_patch_in_repo_lands_the_diff_for_recovery(tmp_path):
    repo = _init(tmp_path)
    pf = tmp_path / "e.patch"
    pf.write_text(f"diff --git a/{DELIVERABLE} b/{DELIVERABLE}\n+work\n")
    rel = A.keep_patch_in_repo(repo, pf, "team/command-code/out", "T1201-2132-MGR-EPOCHS3")
    assert rel == DELIVERABLE.replace(".md", ".patch")
    assert (repo / rel).read_text().strip().endswith("+work")


def test_keep_patch_in_repo_skips_empty_patch(tmp_path):
    repo = _init(tmp_path)
    pf = tmp_path / "e.patch"
    pf.write_text("   \n")
    assert A.keep_patch_in_repo(repo, pf, "team/command-code/out", "T1201-X") == ""
    assert not (repo / "team/command-code/out/T1201-X.patch").exists()


def test_keep_patch_redacts_secret_like_content(tmp_path):
    repo = _init(tmp_path)
    pf = tmp_path / "e.patch"
    fake = "sk-" + "a" * 30
    pf.write_text(f"diff --git a/x b/x\n+{fake}\n")
    rel = A.keep_patch_in_repo(repo, pf, "team/command-code/out", "T1201-Y")
    body = (repo / rel).read_text()
    assert fake not in body and "[REDACTED]" in body


def test_append_only_conflict_still_resolves_without_retry(tmp_path):
    """Existing behaviour must not regress: an append-only conflict resolves first try."""
    repo = _init(tmp_path)

    def engine(r):
        (r / DOC).write_text((r / DOC).read_text() + "- engine appended\n")

    pf = _capture_engine_patch(repo, engine)
    (repo / DOC).write_text((repo / DOC).read_text() + "- other appended\n")
    _commit(repo, "another agent appended to the same doc")

    ok, err, notes = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert ok, err
    text = (repo / DOC).read_text()
    assert "engine appended" in text and "other appended" in text
    assert "append-only conflicts resolved" in notes


def test_guard_and_collect_preserves_crlf_patch_for_git_apply(tmp_path):
    """Regression (T1209-1156-GM-PRO): REVENUE-BY-SOURCE.csv uses CRLF. Capturing
    `git diff --cached --binary` with `text=True` stripped `\\r`, so `git apply --3way`
    failed with no conflicts to settle. `guard_and_collect` must preserve raw CRLF."""
    repo = _init(tmp_path)
    csv_path = repo / "team/finance/REVENUE-BY-SOURCE.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_bytes(b"date,platform,amount\r\n2026-11-01,Coconala,5000\r\n")
    _commit(repo, "add crlf csv")

    csv_path.write_bytes(
        b"date,platform,amount\r\n2026-11-01,Coconala,5000\r\n2026-11-30,CrowdWorks,689\r\n"
    )
    deliv = repo / DELIVERABLE
    deliv.parent.mkdir(parents=True, exist_ok=True)
    deliv.write_text("# Deliverable\n\nUpdated CRLF ledger.\n\nProof: ok\n")

    patch = A.guard_and_collect(repo, DELIVERABLE, "ok")
    assert "\r\n" in patch

    pf = tmp_path / "crlf.patch"
    with pf.open("w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(patch)

    _git(repo, "reset", "-q", "--hard", "HEAD")
    _git(repo, "clean", "-qfd")

    ok, err, _ = A.apply_engine_patch(repo, pf, DELIVERABLE)
    assert ok, err
    assert b"2026-11-30,CrowdWorks,689\r\n" in csv_path.read_bytes()
