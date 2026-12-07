"""Contract test for youtube_lane_probe.check_automated_rail (offline, no network, no CDP).

The blind spot this pins (T1207-1023-TAKEOVER-YOUTUBE): the probe reported provider rails
(Postiz/API/Studio) but never the box cron's slot_runner checkout, so a checkout stranded on a
non-main branch with uncommitted conflict paths read as "Studio ALIVE" while the scheduled path
died for five days. These tests build real git checkouts in tmp dirs and assert the check names
the exact blocker, and that main+clean reads healthy.
"""
import importlib.util
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def _load():
    spec = importlib.util.spec_from_file_location(
        "youtube_lane_probe", os.path.join(HERE, "youtube_lane_probe.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=True)


def _init_repo(path):
    """A repo with a local `origin` whose origin/main == local HEAD, so HEAD==origin/main."""
    src = path.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(src)], check=True)
    path.mkdir()
    _git(path, "init", "-q", "-b", "main")
    _git(path, "config", "user.email", "t@t.t")
    _git(path, "config", "user.name", "t")
    (path / "f.txt").write_text("a\n")
    _git(path, "add", "f.txt")
    _git(path, "commit", "-q", "-m", "init")
    _git(path, "remote", "add", "origin", str(src))
    _git(path, "push", "-q", "origin", "main")
    return path


def test_healthy_main_clean(tmp_path, monkeypatch):
    m = _load()
    repo = _init_repo(tmp_path / "wt")
    monkeypatch.setattr(m, "AUTOMATED_CHECKOUT", repo)
    out = m.check_automated_rail()
    assert out["ok"] is True, out
    assert out["on_main"] is True
    assert out["dirty_files"] == 0


def test_stranded_branch_is_blocked(tmp_path, monkeypatch):
    m = _load()
    repo = _init_repo(tmp_path / "wt")
    _git(repo, "checkout", "-q", "-b", "direct-runner")
    (repo / "f.txt").write_text("behind\n")
    _git(repo, "commit", "-qam", "local only")  # HEAD diverges from origin/main
    monkeypatch.setattr(m, "AUTOMATED_CHECKOUT", repo)
    out = m.check_automated_rail()
    assert out["ok"] is False
    assert out["on_main"] is False
    assert "cannot fast-forward" in out["blocker"]


def test_dirty_paths_are_blocked(tmp_path, monkeypatch):
    m = _load()
    repo = _init_repo(tmp_path / "wt")
    (repo / "f.txt").write_text("modified\n")  # uncommitted -> pull --rebase aborts
    monkeypatch.setattr(m, "AUTOMATED_CHECKOUT", repo)
    out = m.check_automated_rail()
    assert out["ok"] is False
    assert out["dirty_files"] >= 1
    assert "uncommitted" in out["blocker"].lower() or "conflict" in out["blocker"].lower()


def test_missing_checkout_is_blocked(tmp_path, monkeypatch):
    m = _load()
    monkeypatch.setattr(m, "AUTOMATED_CHECKOUT", tmp_path / "nope")
    out = m.check_automated_rail()
    assert out["ok"] is False
    assert "no git checkout" in out["blocker"]
