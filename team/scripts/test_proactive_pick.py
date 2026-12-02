import json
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
