#!/usr/bin/env python3
"""Offline contract tests for team/scripts/daily_company_score.sh (T1209-1713-GM-PRO)."""
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DAILY_SCRIPT = ROOT / "team/scripts/daily_company_score.sh"


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=True,
    )


def _make_stub_company_score(extra_dirty_file: str | None = None) -> str:
    extra = ""
    if extra_dirty_file:
        extra = f'    (b / {extra_dirty_file!r}).write_text("dirty\\n", encoding="utf-8")\n'
    return (
        "#!/usr/bin/env python3\n"
        "import argparse, csv, json\n"
        "from pathlib import Path\n"
        "ap = argparse.ArgumentParser()\n"
        "ap.add_argument('--out')\n"
        "ap.add_argument('--history', action='store_true')\n"
        "a = ap.parse_args()\n"
        "b = Path('team/benchmark')\n"
        "data = {'overall': 27.1, 'generated_at': '2026-12-09T17:30:00+09:00'}\n"
        "if a.out:\n"
        "    Path(a.out).write_text(json.dumps(data) + '\\n', encoding='utf-8')\n"
        "(b / 'agent-efficiency.json').write_text('{\"updated\": 1}\\n', encoding='utf-8')\n"
        "(b / 'agent-tokens.json').write_text('{\"tokens\": 123}\\n', encoding='utf-8')\n"
        "(b / 'delegation-coverage.json').write_text('{\"coverage\": 0.1}\\n', encoding='utf-8')\n"
        "(b / 'iteration-speed.json').write_text('{\"score\": 61.8}\\n', encoding='utf-8')\n"
        "if a.history:\n"
        "    with (b / 'history.csv').open('a', newline='', encoding='utf-8') as f:\n"
        "        csv.writer(f, lineterminator='\\n').writerow(['2026-12-09T17:30:00+09:00', 27.1])\n"
        f"{extra}"
    )


def _init_fixture_repos(tmp_path: Path, extra_dirty_file: str | None = None) -> tuple[Path, Path, Path]:
    bare = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "-b", "main", str(bare))

    main_wt = tmp_path / "main-wt"
    _git(tmp_path, "clone", str(bare), str(main_wt))
    _git(main_wt, "config", "user.name", "Test Runner")
    _git(main_wt, "config", "user.email", "test@anicca.local")

    bench = main_wt / "team/benchmark"
    scripts = main_wt / "team/scripts"
    bench.mkdir(parents=True, exist_ok=True)
    scripts.mkdir(parents=True, exist_ok=True)

    (bench / "latest.json").write_text('{"overall": 30.7}\n', encoding="utf-8")
    (bench / "history.csv").write_text("generated_at,overall\n2026-12-08T04:02:44+09:00,26.8\n", encoding="utf-8")
    (bench / "agent-efficiency.json").write_text('{"updated": 0}\n', encoding="utf-8")
    (bench / "agent-tokens.json").write_text('{"tokens": 0}\n', encoding="utf-8")
    (bench / "delegation-coverage.json").write_text('{"coverage": 0.0}\n', encoding="utf-8")
    (bench / "iteration-speed.json").write_text('{"score": 36.2}\n', encoding="utf-8")
    if extra_dirty_file:
        (bench / extra_dirty_file).write_text("clean\n", encoding="utf-8")
    (scripts / "company_score.py").write_text(_make_stub_company_score(extra_dirty_file), encoding="utf-8")

    _git(main_wt, "add", ".")
    _git(main_wt, "commit", "-m", "init benchmark fixture")
    _git(main_wt, "push", "-u", "origin", "main")

    wt = tmp_path / "daily-score-wt"
    return bare, main_wt, wt


def _run_daily(main_wt: Path, wt: Path) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "ANICCA_OPS_MAIN": str(main_wt),
        "DAILY_SCORE_WT": str(wt),
        "SKIP_PUBLISH": "1",
        "DAILY_SCORE_PUSH_RETRIES": "2",
        "DAILY_SCORE_PUSH_SLEEP": "0",
    }
    return subprocess.run(
        ["bash", str(DAILY_SCRIPT)],
        text=True,
        capture_output=True,
        env=env,
        timeout=30,
    )


def test_daily_company_score_commits_all_six_files_and_pushes(tmp_path: Path) -> None:
    bare, main_wt, wt = _init_fixture_repos(tmp_path)
    res = _run_daily(main_wt, wt)
    assert res.returncode == 0, f"stderr={res.stderr}\nstdout={res.stdout}"
    assert not wt.exists(), "temporary worktree should be cleaned up on exit"

    log = _git(bare, "log", "-1", "--pretty=%s", "main").stdout.strip()
    assert "benchmark: daily company score 27.1 + agent efficiency" == log

    changed = set(_git(bare, "show", "--name-only", "--pretty=", "main").stdout.splitlines())
    assert changed == {
        "team/benchmark/latest.json",
        "team/benchmark/history.csv",
        "team/benchmark/agent-efficiency.json",
        "team/benchmark/agent-tokens.json",
        "team/benchmark/delegation-coverage.json",
        "team/benchmark/iteration-speed.json",
    }

    hist = subprocess.run(
        ["git", "show", "main:team/benchmark/history.csv"],
        cwd=bare,
        capture_output=True,
        check=True,
    ).stdout
    assert b"\r\n" not in hist
    assert b"2026-12-09T17:30:00+09:00,27.1\n" in hist


def test_daily_company_score_fails_closed_on_unstaged_tracked_file(tmp_path: Path) -> None:
    bare, main_wt, wt = _init_fixture_repos(tmp_path, extra_dirty_file="unexpected-side-effect.json")
    before_sha = _git(bare, "rev-parse", "main").stdout.strip()
    res = _run_daily(main_wt, wt)
    assert res.returncode != 0
    assert "unexpected-side-effect.json" in res.stderr
    assert not wt.exists()
    assert _git(bare, "rev-parse", "main").stdout.strip() == before_sha


def test_daily_company_score_fails_closed_when_push_is_rejected(tmp_path: Path) -> None:
    bare, main_wt, wt = _init_fixture_repos(tmp_path)
    hook = bare / "hooks/pre-receive"
    hook.write_text("#!/usr/bin/env bash\necho 'rejected by test hook' >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    before_sha = _git(bare, "rev-parse", "main").stdout.strip()
    res = _run_daily(main_wt, wt)
    assert res.returncode != 0
    assert "could not push daily company score commit" in res.stderr
    assert not wt.exists()
    assert _git(bare, "rev-parse", "main").stdout.strip() == before_sha


def test_company_score_history_writer_uses_lf() -> None:
    src = (ROOT / "team/scripts/company_score.py").read_text(encoding="utf-8")
    assert 'csv.writer(f, lineterminator="\\n")' in src


def test_daily_company_score_rebases_cleanly_when_origin_advances(tmp_path: Path) -> None:
    bare, main_wt, wt = _init_fixture_repos(tmp_path)
    peer = tmp_path / "peer-wt"
    _git(tmp_path, "clone", str(bare), str(peer))
    _git(peer, "config", "user.name", "Peer")
    _git(peer, "config", "user.email", "peer@anicca.local")

    # Replace stub company_score.py so that during execution another commit lands on origin/main.
    base_stub = _make_stub_company_score()
    hook_code = (
        "import subprocess\n"
        f"peer = {str(peer)!r}\n"
        f"with open({str(peer / 'concurrent.txt')!r}, 'w', encoding='utf-8') as cf:\n"
        "    cf.write('concurrent\\n')\n"
        "subprocess.run(['git', '-C', peer, 'add', 'concurrent.txt'], check=True)\n"
        "subprocess.run(['git', '-C', peer, 'commit', '-q', '-m', 'concurrent peer commit'], check=True)\n"
        "subprocess.run(['git', '-C', peer, 'push', '-q', 'origin', 'main'], check=True)\n"
    )
    (main_wt / "team/scripts/company_score.py").write_text(base_stub + hook_code, encoding="utf-8")
    _git(main_wt, "add", "team/scripts/company_score.py")
    _git(main_wt, "commit", "-m", "add concurrent push hook in stub")
    _git(main_wt, "push", "origin", "main")
    _git(peer, "pull", "--ff-only", "origin", "main")

    res = _run_daily(main_wt, wt)
    assert res.returncode == 0, f"stderr={res.stderr}\nstdout={res.stdout}"
    subjects = _git(bare, "log", "-2", "--pretty=%s", "main").stdout.splitlines()
    assert subjects == [
        "benchmark: daily company score 27.1 + agent efficiency",
        "concurrent peer commit",
    ]

