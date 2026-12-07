"""Contract test for youtube_lane_probe.check_automated_rail (offline, no network, no CDP).

The blind spot this pins (T1207-1023-TAKEOVER-YOUTUBE): the probe reported provider rails
(Postiz/API/Studio) but never the box cron's slot_runner checkout, so a checkout stranded on a
non-main branch with uncommitted conflict paths read as "Studio ALIVE" while the scheduled path
died for five days. These tests build real git checkouts in tmp dirs and assert the check names
the exact blocker, and that main+clean reads healthy.
"""
import importlib.util
import datetime as dt
import json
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


# --- check_queue: fresh runway for the next 2 JST days (T1208-0023-TAKEOVER-YOUTUBE) ---
# The recurring blackout: the probe read queue ok=True whenever any item was queued, so four
# items dated six days ago (all destined for skipped_stale) read as a healthy queue. These pin
# that a stale-only queue is not ok, and that >= 2 fresh items on each of the next 2 days is.

# "now" = 2026-12-08 05:30 JST, so the two measured days are 12-09 and 12-10.
NOW = dt.datetime(2026, 12, 8, 5, 30, tzinfo=dt.timezone(dt.timedelta(hours=9)))


def _write_queue(tmp_path, monkeypatch, m, items):
    q = tmp_path / "direct-queue.json"
    q.write_text(json.dumps({"items": items}))
    monkeypatch.setattr(m, "QUEUE", q)


def _yt(i, due, status="queued"):
    return {"id": f"y{i}", "platform": "youtube", "status": status, "due_jst": due,
            "file": "", "title": "t", "account": "@anicca-ai"}


def test_stale_only_queue_is_not_ok(tmp_path, monkeypatch):
    m = _load()
    # All items are 6 days in the past -> neither 12-09 nor 12-10 has fresh inventory.
    _write_queue(tmp_path, monkeypatch, m, [
        _yt(0, "2026-12-01 03:00"), _yt(1, "2026-12-01 11:15"),
        _yt(2, "2026-12-02 03:00"), _yt(3, "2026-12-02 11:15")])
    out = m.check_queue(now=NOW)
    assert out["ok"] is False, out
    assert out["low_days"] == ["2026-12-09", "2026-12-10"]
    assert "fresh runway" in out["blocker"]


def test_two_fresh_items_per_day_is_ok(tmp_path, monkeypatch):
    m = _load()
    _write_queue(tmp_path, monkeypatch, m, [
        _yt(0, "2026-12-09 03:00"), _yt(1, "2026-12-09 11:15"),
        _yt(2, "2026-12-10 03:00"), _yt(3, "2026-12-10 11:15")])
    out = m.check_queue(now=NOW)
    assert out["ok"] is True, out
    assert out["blocker"] is None
    assert out["fresh_per_day"] == {"2026-12-09": 2, "2026-12-10": 2}


def test_one_day_low_is_not_ok(tmp_path, monkeypatch):
    m = _load()
    _write_queue(tmp_path, monkeypatch, m, [
        _yt(0, "2026-12-09 03:00"), _yt(1, "2026-12-09 11:15"),
        _yt(2, "2026-12-10 03:00")])  # 12-10 has only 1
    out = m.check_queue(now=NOW)
    assert out["ok"] is False
    assert out["low_days"] == ["2026-12-10"]
