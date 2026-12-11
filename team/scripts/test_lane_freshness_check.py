"""lane_freshness_check reads PEERREVIEW verdicts from the durable deliverable too.

T1207-0935-PEERREVIEW-W50 root cause: the box loop's guard_and_collect() reverts
every engine edit to team/ACTIVITY.md, so a peer reviewer can never land the
'PEERREVIEW <LANE> W<n> PASS|FAIL' ACTIVITY line the checker greps for. The verdict
only survives in team/<worker>/out/<ID>.md. review_lines() must read both, and
peer_status() must surface a verdict that lives only in a deliverable file.
"""
from __future__ import annotations

import json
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


# --- held-destination takeover suppression (T1208-0623-TAKEOVER-YOUTUBE) --------
# Root cause: @anicca-ai YouTube is a canonical hold (target_daily_limit 0, allowed
# posters [grok-sanbo]) but lane_freshness_check ignored holds and escalated it to a
# backup every 48h, producing four phantom TAKEOVER-YOUTUBE tasks no backup could run.

def _dest_file(tmp_path, holds, targets=None):
    p = tmp_path / "team" / "distribution" / "shortform" / "marketing-destinations.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"targets": targets or [], "holds": holds}), encoding="utf-8")
    return p


def test_load_holds_reads_canonical_file(tmp_path, monkeypatch):
    _dest_file(tmp_path, [{"platform": "youtube", "postiz_profile": "@anicca-ai",
                           "target_daily_limit": 0, "allowed_posters": ["grok-sanbo"]}])
    monkeypatch.setattr(L, "DESTINATIONS", str(tmp_path / "team/distribution/shortform/marketing-destinations.json"))
    holds = L.load_holds()
    assert holds["anicca-ai"]["target_daily_limit"] == 0
    assert holds["anicca-ai"]["allowed_posters"] == ["grok-sanbo"]


def test_load_holds_missing_file_is_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "DESTINATIONS", str(tmp_path / "nope.json"))
    assert L.load_holds() == {}


def test_lane_hold_only_for_zero_limit():
    held = {"anicca-ai": {"target_daily_limit": 0, "allowed_posters": ["grok-sanbo"]}}
    assert L.lane_hold({"profile": "anicca-ai"}, held) is not None
    # A non-held profile is not suppressed; a missing profile is not suppressed.
    assert L.lane_hold({"profile": "other"}, held) is None
    assert L.lane_hold({}, held) is None


def test_held_lane_is_not_due_but_nonheld_still_is(tmp_path, monkeypatch):
    """A stale held lane reports HELD (report-only) while a stale non-held lane stays DUE."""
    act = tmp_path / "team" / "ACTIVITY.md"
    act.parent.mkdir(parents=True)
    act.write_text("- 2026-12-08 09:00 JST | x | NOTE | nothing matching\n", encoding="utf-8")
    monkeypatch.setattr(L, "ROOT", str(tmp_path))
    monkeypatch.setattr(L, "ACTIVITY", str(act))
    monkeypatch.setattr(L, "_act_cache", None)
    monkeypatch.setattr(L, "now_jst", lambda: __import__("datetime").datetime(2026, 12, 8, 15, 0, tzinfo=L.JST))
    # Pin evidence to none so EVERY lane is UNMEASURED/overdue, isolating the hold logic
    # from the real repo's git history (a real tiktok-posts.jsonl commit would otherwise
    # make TIKTOK look fresh and mask the gate).
    monkeypatch.setattr(L, "evidence", lambda lane: (None, None))
    _dest_file(tmp_path, [{"platform": "youtube", "postiz_profile": "@anicca-ai",
                           "target_daily_limit": 0, "allowed_posters": ["grok-sanbo"]}])
    monkeypatch.setattr(L, "DESTINATIONS", str(tmp_path / "team/distribution/shortform/marketing-destinations.json"))
    monkeypatch.setattr(L, "liveness", lambda: {"grok-sanbo": "ALIVE*", "command-code": "ALIVE", "pickle": "ALIVE"})
    now, live, rows = L.evaluate()
    by = {r["lane"]["id"]: r for r in rows}
    assert by["YOUTUBE"]["held"] is True
    assert by["YOUTUBE"]["due"] is False, by["YOUTUBE"]["reasons"]
    assert by["TIKTOK"]["held"] is False
    assert by["TIKTOK"]["due"] is True, "the gate must not be weakened for a real publishing lane"


# --- owner-down but covered must not re-fire (T1209-0023-TAKEOVER-GEO-AIO) -------
# Root cause: GEO-AIO's owner @pickle is permanently STALE and evidence stays fresh
# (backups keep delivering). `due = overdue or owner_bad` marked the lane DUE on every
# hourly run even at age 0h, so each time a takeover line was closed the next run wrote
# a fresh identical one: four takeovers in ~20h for one unexecuted handoff. The dead
# man's switch is the absence of fresh evidence, not the owner's liveness.

def _geo_eval(tmp_path, monkeypatch, now, ev_time):
    import datetime as dt
    act = tmp_path / "team" / "ACTIVITY.md"
    act.parent.mkdir(parents=True)
    act.write_text("- 2026-12-07 09:00 JST | x | NOTE | nothing matching\n", encoding="utf-8")
    monkeypatch.setattr(L, "ROOT", str(tmp_path))
    monkeypatch.setattr(L, "ACTIVITY", str(act))
    monkeypatch.setattr(L, "_act_cache", None)
    monkeypatch.setattr(L, "now_jst", lambda: now)
    monkeypatch.setattr(L, "evidence", lambda lane: (ev_time, "test") if lane["id"] == "GEO-AIO" else (None, None))
    monkeypatch.setattr(L, "DESTINATIONS", str(tmp_path / "nope.json"))
    # pickle STALE, backups alive: the exact live shape that produced the phantom.
    monkeypatch.setattr(L, "liveness", lambda: {"pickle": "STALE", "command-code": "ALIVE", "fo": "ALIVE"})
    _, _, rows = L.evaluate()
    return {r["lane"]["id"]: r for r in rows}["GEO-AIO"]


def test_stale_owner_with_fresh_evidence_is_not_due(tmp_path, monkeypatch):
    import datetime as dt
    now = dt.datetime(2026, 12, 9, 1, 0, tzinfo=L.JST)
    r = _geo_eval(tmp_path, monkeypatch, now, dt.datetime(2026, 12, 9, 0, 30, tzinfo=L.JST))
    assert r["owner_status"] == "STALE"
    assert r["covered"] is True
    assert r["due"] is False, r["reasons"]
    assert any("COVERED" in s for s in r["reasons"]), r["reasons"]


def test_stale_owner_past_sla_is_still_due(tmp_path, monkeypatch):
    import datetime as dt
    # Evidence (floored to the lane's `since`) ages past the 72h SLA, so the gate stays.
    now = dt.datetime(2026, 12, 11, 12, 0, tzinfo=L.JST)
    r = _geo_eval(tmp_path, monkeypatch, now, dt.datetime(2026, 12, 7, 9, 30, tzinfo=L.JST))
    assert r["overdue"] is True
    assert r["due"] is True, "an actually-stale lane must still take over"



# --- ACTIVITY-only lane must not be handed to a box-loop engine (T1208-1523-CLIENT-INBOX) ---
# Root cause of the CLIENT-INBOX rc=124 loop: the lane's only evidence is the ACTIVITY regex
# `CLIENT-REPLIED|CLIENT-INBOX-CLEAR`, but the box agent_loop's guard_and_collect() reverts every
# engine edit to team/ACTIVITY.md (LEDGERS). @command-code is a box-loop engine, so as a backup it
# does the browser sweep, cannot land the evidence line, and the lane stays UNMEASURED and re-fires
# every 24h SLA. backup_satisfies_evidence() refuses that assignment so the fix cannot regress.

def test_client_inbox_lane_is_activity_only():
    lane = next(l for l in L.LANES if l["id"] == "CLIENT-INBOX")
    assert L.lane_act_only(lane) is True


def test_box_loop_engine_cannot_satisfy_activity_only_lane():
    lane = next(l for l in L.LANES if l["id"] == "CLIENT-INBOX")
    assert L.backup_satisfies_evidence(lane, "command-code") is False
    # A direct-commit agent (writes ACTIVITY itself) is the only valid backup.
    assert L.backup_satisfies_evidence(lane, "pickle") is True
    # A git-evidence lane is judged normally: box-loop engines remain eligible there.
    yt = next(l for l in L.LANES if l["id"] == "YOUTUBE")
    assert L.backup_satisfies_evidence(yt, "command-code") is True


def test_apply_takeovers_skips_box_loop_backup_for_activity_lane(tmp_path, monkeypatch):
    """With only box-loop backups live, an overdue ACTIVITY-only lane fires NO wake and reports it."""
    import datetime as dt
    import types
    now = dt.datetime(2026, 12, 9, 2, 0, tzinfo=L.JST)
    monkeypatch.setattr(L, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(L, "BLOCKERS", str(tmp_path / "BLOCKERS.md"))
    monkeypatch.setattr(L, "INBOX", str(tmp_path / "inbox"))
    (tmp_path / "inbox").mkdir()
    monkeypatch.setattr(L, "read", lambda p: "")
    monkeypatch.setattr(L, "all_inbox_text", lambda: {})
    monkeypatch.setattr(L, "load_state", lambda: {})
    writes = []
    monkeypatch.setattr(L, "append_inbox", lambda w, line, dry: writes.append((w, line)))
    lane = dict(id="CLIENT-INBOX", label="client", owner="grok-sanbo",
                backups=["command-code"], sla=24, ev=[("act", r"CLIENT-REPLIED|CLIENT-INBOX-CLEAR")],
                todo="reply to each unanswered client message")
    row = dict(lane=lane, due=True, reasons=["overdue"], out=None, short=False, backup=None)
    live = {"command-code": "ALIVE"}
    fired, _ = L.apply_takeovers(now, [row], live, dry=True, alert=False)
    assert writes == [], writes
    assert any(k == "NO-ELIGIBLE-BACKUP" and lid == "CLIENT-INBOX" for k, lid, _, _ in fired), fired
