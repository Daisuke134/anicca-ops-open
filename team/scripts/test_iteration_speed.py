"""Unit tests for iteration_speed (synthetic clocks, no live git required)."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iteration_speed as isp

JST = isp.JST


def ts(s: str) -> dt.datetime:
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=JST)


def test_median_claim_and_artifact_against_sourced_clocks(tmp_path: Path):
    now = ts("2026-12-01 09:40")
    activity = "\n".join([
        "- 2026-12-01 09:05 JST | @codex | START | T1201-0001-FAST claim",
        "- 2026-12-01 09:20 JST | @codex | DONE | T1201-0001-FAST shipped Proof: sha",
        "- 2026-12-01 08:00 JST | @command-code | START | T1201-0002-SLOW claim",
        "- 2026-12-01 10:30 JST | @command-code | DONE | T1201-0002-SLOW late Proof: sha",
    ])
    first_seen = {
        "T1201-0001-FAST": ts("2026-12-01 09:00"),  # claimed in 5 min
        "T1201-0002-SLOW": ts("2026-12-01 07:00"),  # claimed in 60 min
    }
    claims = {
        "T1201-0001-FAST": ts("2026-12-01 09:05"),
        "T1201-0002-SLOW": ts("2026-12-01 08:00"),
    }
    commits = [
        {"sha": "a", "ts": ts("2026-12-01 09:21"), "worker": "codex",
         "subject": "codex: DONE T1201-0001-FAST (box)", "accepted": True, "ids": ["T1201-0001-FAST"]},
        {"sha": "b", "ts": ts("2026-12-01 09:06"), "worker": "codex",
         "subject": "codex: claim T1201-0001-FAST (box)", "accepted": False, "ids": ["T1201-0001-FAST"]},
        {"sha": "c", "ts": ts("2026-12-01 09:10"), "worker": "gemini",
         "subject": "gemini: health snapshot (box)", "accepted": False, "ids": []},
    ]
    d = isp.compute(
        tmp_path, now=now, activity_text=activity, commits=commits,
        first_seen=first_seen, claims=claims,
    )
    assert d["median_min_inbox_to_first_claim"] == 32.5  # median(5, 60)
    assert d["claim_samples"] == 2
    assert d["pct_claimed_within_10_min"] == 0.5
    # FAST done in 15 min, SLOW done at 10:30 is after now=09:40 so if we still
    # count ACTIVITY done in the file (future relative to now) — the done ts is
    # 10:30, after claim 08:00 = 150 min. compute() does not filter done by now.
    assert d["artifact_samples"] == 2
    assert d["median_min_claim_to_first_done"] == 82.5  # median(15, 150)
    assert d["pct_done_within_60_min"] == 0.5
    assert d["clocks_met_score"] == 50.0
    assert d["accepted_commits_24h"] == 1
    assert d["raw_commits_24h"] == 3
    assert d["activity_done_24h"] == 2
    assert d["active_workers_24h"] == 3  # codex, command-code (DONE), gemini (raw)


def test_is_accepted_subject():
    assert isp.is_accepted_subject("codex: DONE T1201-0001 (box)")
    assert not isp.is_accepted_subject("codex: claim T1201-0001 (box)")
    assert not isp.is_accepted_subject("commandcode: health snapshot (box)")
    assert not isp.is_accepted_subject("commandcode: FAIL T1201-0001 (box)")
    assert isp.is_accepted_subject("GB-100: add TEAM-STANDARD")


def test_norm_worker():
    assert isp.norm_worker("command-code (box loop)") == "command-code"
    assert isp.norm_worker("Grok Bot 参謀") == "sanbo"
    assert isp.norm_worker("@codex") == "codex"
    assert isp.norm_worker("X Operator") == "x-operator"


def test_as_score_metric_not_in_overall():
    now = ts("2026-12-01 09:40")
    d = isp.compute(
        Path("/tmp"), now=now, activity_text="", commits=[], first_seen={}, claims={},
    )
    m = isp.as_score_metric(d)
    assert m["in_overall_score"] is False
    assert m["score"] == 0.0
    assert "n/a" in m["value"]
