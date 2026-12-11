import json
from datetime import timedelta
from pathlib import Path

import proactive_pick as pp

LANES = {"dedupe_hours": 24, "workers": {"gemini": {"prefix": "GM", "lane": "research", "metrics": ["a_metric", "b_metric"],
         "plays": {"a_metric": ["play-a: do a"], "b_metric": ["play-b: do b"]}}}}


def setup(tmp: Path, scores: dict) -> None:
    (tmp / "team/config").mkdir(parents=True)
    (tmp / "team/benchmark").mkdir(parents=True)
    (tmp / "team/inbox").mkdir(parents=True)
    (tmp / "team/config/proactive-lanes.json").write_text(json.dumps(LANES))
    (tmp / "team/benchmark/latest.json").write_text(json.dumps({
        "weights": {"a_metric": 10, "b_metric": 10},
        "metrics": {k: {"score": v} for k, v in scores.items()}}))
    (tmp / "team/ACTIVITY.md").write_text("")


def test_picks_weakest_weighted_metric(tmp_path):
    setup(tmp_path, {"a_metric": 80, "b_metric": 5})
    got = pp.pick(tmp_path, "gemini")
    assert got["tag"] == "PRO:b_metric/play-b" and got["task_id"].endswith("-GM-PRO")


def test_skips_play_claimed_in_activity_or_open_in_inbox(tmp_path):
    setup(tmp_path, {"a_metric": 80, "b_metric": 5})
    ts = pp.now().strftime("%Y-%m-%d %H:%M")
    (tmp_path / "team/ACTIVITY.md").write_text(f"- {ts} JST | @gemini | CLAIM | T1 PRO:b_metric/play-b\n")
    assert pp.pick(tmp_path, "gemini")["tag"] == "PRO:a_metric/play-a"
    (tmp_path / "team/inbox/opencode.md").write_text("- [~] @x T2 PRO:a_metric/play-a — CLAIMED\n")
    assert pp.pick(tmp_path, "gemini") is None


def test_skips_recently_done_inbox_play_even_without_activity_tag(tmp_path):
    setup(tmp_path, {"a_metric": 80, "b_metric": 5})
    recent = (pp.now() - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M")
    (tmp_path / "team/inbox/gemini.md").write_text(
        f"- [x] @gemini T1209-1650-GM-PRO: PROACTIVE self-pick PRO:b_metric/play-b — DONE gemini@box-s4 {recent} JST\n"
    )
    assert pp.pick(tmp_path, "gemini")["tag"] == "PRO:a_metric/play-a"


def test_allows_done_inbox_play_after_dedupe_window_even_with_future_body_date(tmp_path):
    setup(tmp_path, {"a_metric": 80, "b_metric": 5})
    old = (pp.now() - timedelta(hours=30)).strftime("%Y-%m-%d %H:%M")
    (tmp_path / "team/inbox/gemini.md").write_text(
        f"- [x] @gemini T1208-1000-GM-PRO: PROACTIVE self-pick PRO:b_metric/play-b (target 2099-01-01 00:00) — DONE gemini@box {old} JST\n"
    )
    assert pp.pick(tmp_path, "gemini")["tag"] == "PRO:b_metric/play-b"


def test_fail_inbox_play_cools_down_then_recovers(tmp_path):
    setup(tmp_path, {"a_metric": 80, "b_metric": 5})
    recent_fail = (pp.now() - timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M")
    (tmp_path / "team/inbox/gemini.md").write_text(
        f"- [!] @gemini T1209-1648-GM-PRO: PROACTIVE self-pick PRO:b_metric/play-b (fail gemini@box-s4 {recent_fail} rc=3)\n"
    )
    assert pp.pick(tmp_path, "gemini")["tag"] == "PRO:a_metric/play-a"

    old_fail = (pp.now() - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
    (tmp_path / "team/inbox/gemini.md").write_text(
        f"- [!] @gemini T1209-1216-GM-PRO: PROACTIVE self-pick PRO:b_metric/play-b (fail gemini@box-s4 {old_fail} rc=3)\n"
    )
    assert pp.pick(tmp_path, "gemini")["tag"] == "PRO:b_metric/play-b"


def test_list_backlog_items_reloads_proactive_pick_from_disk(tmp_path):
    import agent_loop_support as als

    scripts = tmp_path / "team/scripts"
    scripts.mkdir(parents=True)
    (tmp_path / "team/inbox").mkdir(parents=True)
    (tmp_path / "team/inbox/gemini.md").write_text("# inbox\n", encoding="utf-8")
    engines = {"gemini": {"inbox": "team/inbox/gemini.md", "actor": "@gemini", "out": "team/gemini/out"}}
    pp_file = scripts / "proactive_pick.py"
    pp_file.write_text(
        "def pick(repo, worker):\n"
        "    return {'task_id': 'T1209-1713-GM-PRO', 'body': '@gemini T1209-1713-GM-PRO: first'}\n",
        encoding="utf-8",
    )
    first = als.list_backlog_items(tmp_path, "gemini", engines, limit=1)
    assert first == [("T1209-1713-GM-PRO", "@gemini T1209-1713-GM-PRO: first")]

    # Simulate a task landing a fix to proactive_pick.py inside the same running Python process.
    pp_file.write_text("def pick(repo, worker):\n    return None\n", encoding="utf-8")
    second = als.list_backlog_items(tmp_path, "gemini", engines, limit=1)
    assert second == []

