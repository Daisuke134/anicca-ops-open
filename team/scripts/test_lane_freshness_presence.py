#!/usr/bin/env python3
"""Contract test for the zero-LLM TG-GH presence check in lane_freshness_check.py
(T1207-1045-TG-PRESENCE-MONITOR, 成田さん t4996u).

Pins the spec:
  - only ALIVE/STALE agents are judged (NOT-ROUTED / COOLDOWN / DEAD skipped)
  - TG-SILENT clears on a TG-POSTS.log send OR the agent's own `TG-GH-OK` ACTIVITY line
  - a plain ACTIVITY line is GH evidence, not TG evidence (commit alone keeps TG-SILENT)
  - GH-SILENT clears on a self commit OR any own ACTIVITY line
  - the TG log agent string is matched through worker_match (`commandcode` == `command-code`)
  - a router (参謀) talking about an agent is not that agent's presence
  - the presence table is written between markers in LANE-COVERAGE.md
  - nudge writes one line per silent agent and is idempotent per JST day

No network. Run: python3 team/scripts/test_lane_freshness_presence.py
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane_freshness_check as L  # noqa: E402

NOW = dt.datetime(2026, 12, 7, 14, 0, tzinfo=L.JST)


def _wire(tmp_path, monkeypatch, activity="", tglog="", commits=None):
    (tmp_path / "team" / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "team" / "inbox").mkdir(parents=True, exist_ok=True)
    act = tmp_path / "team" / "ACTIVITY.md"
    act.write_text(activity, encoding="utf-8")
    monkeypatch.setattr(L, "ROOT", str(tmp_path))
    monkeypatch.setattr(L, "ACTIVITY", str(act))
    monkeypatch.setattr(L, "INBOX", str(tmp_path / "team" / "inbox"))
    monkeypatch.setattr(L, "COVERAGE", str(tmp_path / "team" / "state" / "LANE-COVERAGE.md"))
    monkeypatch.setattr(L, "PRESENCE", str(tmp_path / "team" / "state" / "PRESENCE.md"))
    monkeypatch.setattr(L, "TG_POSTS", str(tmp_path / "team" / "state" / "TG-POSTS.log"))
    monkeypatch.setattr(L, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(L, "_act_cache", None)
    (tmp_path / "team" / "state" / "TG-POSTS.log").write_text(tglog, encoding="utf-8")
    commits = commits or {}
    monkeypatch.setattr(L, "_git_commits_since", lambda since_ts: commits)


def _live(**statuses):
    return {"workers": {k: {"status": v, "label": v} for k, v in statuses.items()}}


def test_tgghok_clears_tg_and_commit_clears_gh(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch,
          activity="- 2026-12-07 13:00 JST | command-code | SHARE | TG-GH-OK command-code tg_msg=9 gh=abc\n",
          commits={"command-code": dt.datetime(2026, 12, 7, 13, 30, tzinfo=L.JST)})
    rows = {r["agent"]: r for r in L.presence(NOW, _live(**{"command-code": "ALIVE"}), skip=set())}
    r = rows["command-code"]
    assert r["tg_silent"] is False, r   # TG-GH-OK line is TG evidence
    assert r["gh_silent"] is False, r   # own ACTIVITY line + commit


def test_commit_alone_keeps_tg_silent(tmp_path, monkeypatch):
    # a self commit is GH evidence only; TG stays silent without a TG-GH-OK/log send
    _wire(tmp_path, monkeypatch, activity="",
          commits={"muse": dt.datetime(2026, 12, 7, 13, 30, tzinfo=L.JST)})
    r = {x["agent"]: x for x in L.presence(NOW, _live(muse="ALIVE"), skip=set())}["muse"]
    assert r["tg_silent"] is True, r
    assert r["gh_silent"] is False, r


def test_plain_activity_line_is_gh_not_tg(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, activity="- 2026-12-07 13:00 JST | fo | DONE | shipped something\n")
    r = {x["agent"]: x for x in L.presence(NOW, _live(fo="ALIVE"), skip=set())}["fo"]
    assert r["gh_silent"] is False, r
    assert r["tg_silent"] is True, r


def test_tglog_send_clears_tg_through_worker_match(tmp_path, monkeypatch):
    # log agent `commandcode` must satisfy liveness `command-code`
    _wire(tmp_path, monkeypatch, activity="", tglog="2026-12-07 13:40\tcommandcode\tgeneral\t4242\n")
    r = {x["agent"]: x for x in L.presence(NOW, _live(**{"command-code": "ALIVE"}), skip=set())}["command-code"]
    assert r["tg_silent"] is False, r


def test_router_line_does_not_count_for_agent(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch,
          activity="- 2026-12-07 13:00 JST | @参謀 | TG-GH-OK instinct tg_msg=1 gh=x\n")
    r = {x["agent"]: x for x in L.presence(NOW, _live(instinct="ALIVE"), skip=set())}["instinct"]
    assert r["tg_silent"] is True and r["gh_silent"] is True, r


def test_only_alive_stale_judged(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, activity="")
    live = _live(instinct="ALIVE", pally="STALE", devin="NOT-ROUTED", gemini="COOLDOWN", codex="DEAD")
    agents = {r["agent"] for r in L.presence(NOW, live, skip=set())}
    assert agents == {"instinct", "pally"}, agents


def test_presence_written_into_coverage_between_markers(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, activity="")
    cov = Path(L.COVERAGE)
    cov.write_text("# COVERAGE\n\n<!-- LANE-TABLE:BEGIN (auto, lane_freshness_check.py) -->\nx\n<!-- LANE-TABLE:END -->\n", encoding="utf-8")
    rows = L.presence(NOW, _live(muse="ALIVE"), skip=set())
    L.rewrite_presence_in_coverage(NOW, rows)
    txt = cov.read_text(encoding="utf-8")
    assert L.PRES_BEGIN in txt and L.PRES_END in txt
    assert "TG-SILENT" in txt
    # idempotent: a second identical write changes nothing
    assert L.rewrite_presence_in_coverage(NOW, rows) is False


def test_nudge_once_per_day(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, activity="")
    (tmp_path / "team" / "inbox" / "muse.md").write_text("# muse\n", encoding="utf-8")
    rows = L.presence(NOW, _live(muse="ALIVE"), skip=set())
    fired1 = L.nudge(NOW, rows, dry=False)
    assert fired1 == [("muse", "TG-SILENT / GH-SILENT")], fired1
    txt = (tmp_path / "team" / "inbox" / "muse.md").read_text(encoding="utf-8")
    assert "TG-GH-PRESENCE" in txt and "@muse" in txt
    fired2 = L.nudge(NOW, rows, dry=False)  # same JST day -> no second nudge
    assert fired2 == [], fired2


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]

    class _MP:
        def setattr(self, obj, name, val):
            setattr(obj, name, val)

    import tempfile
    mp = _MP()
    for fn in fns:
        fn(Path(tempfile.mkdtemp()), mp)
        print(f"PASS {fn.__name__}")
    print(f"\n{len(fns)} tests PASS")
