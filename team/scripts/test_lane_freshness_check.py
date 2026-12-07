"""lane_freshness_check reads PEERREVIEW verdicts from the durable deliverable too.

T1207-0935-PEERREVIEW-W50 root cause: the box loop's guard_and_collect() reverts
every engine edit to team/ACTIVITY.md, so a peer reviewer can never land the
'PEERREVIEW <LANE> W<n> PASS|FAIL' ACTIVITY line the checker greps for. The verdict
only survives in team/<worker>/out/<ID>.md. review_lines() must read both, and
peer_status() must surface a verdict that lives only in a deliverable file.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane_freshness_check as L  # noqa: E402


def _setup(tmp_path, monkeypatch):
    act = tmp_path / "team" / "ACTIVITY.md"
    act.parent.mkdir(parents=True)
    act.write_text("- 2026-12-07 09:00 JST | x | NOTE | nothing matching\n", encoding="utf-8")
    out = tmp_path / "team" / "pickle" / "out"
    out.mkdir(parents=True)
    monkeypatch.setattr(L, "ROOT", str(tmp_path))
    monkeypatch.setattr(L, "ACTIVITY", str(act))
    monkeypatch.setattr(L, "_act_cache", None)
    return out


def test_verdict_in_deliverable_is_read(tmp_path, monkeypatch):
    out = _setup(tmp_path, monkeypatch)
    (out / "T1207-0935-PEERREVIEW-W50.md").write_text(
        "# PEERREVIEW W50\n\nPEERREVIEW THREADS W50 FAIL muse silent 5d\n", encoding="utf-8")
    res = L.peer_status([])
    assert res.get("THREADS") == "FAIL W50", res


def test_verdict_in_activity_still_read(tmp_path, monkeypatch):
    out = _setup(tmp_path, monkeypatch)
    act = Path(L.ACTIVITY)
    act.write_text("- 2026-12-07 09:00 JST | pickle | NOTE | PEERREVIEW SEO-GSC W50 PASS fresh\n", encoding="utf-8")
    monkeypatch.setattr(L, "_act_cache", None)
    res = L.peer_status([])
    assert res.get("SEO-GSC") == "PASS W50", res


def test_absent_verdict_is_not_invented(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    (tmp_path / "team" / "pickle" / "out" / "x.txt").write_text("no verdict here\n", encoding="utf-8")
    assert L.peer_status([]) == {}
