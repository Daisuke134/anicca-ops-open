"""Test: a sample row from each surface maps onto the one InterventionObject and validates.

Sample provenance:
- bluesky_jetstream: first live row of PR #1935 (ie_579de4b68a97c987, read from the PR diff 2026-12-13).
- client_dialog: real row cdi-298dcf306fa2 of team/data/client-dialog-interventions.jsonl (read 2026-12-13).
- manager_decision_journal: constructed strictly from the ingest contract documented in
  files/manager-intervention-log-schema-2026-12-07.md (the doc records no values).
- in_app_chat / x_messaging: no writer exists in the repo; the map must return MISSING cards.
Run: python3 team/scripts/test_validate_intervention_object.py
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from validate_intervention_object import map_row, validate_object, SURFACES

JETSTREAM = {
    "schema_version": "1.0.0", "source_id": "s06_social_streams", "status": "open",
    "event_id": "ie_579de4b68a97c987",
    "stimulus": {"stimulus_id": "stim_97b198cc0ca48361", "source_channel": "bluesky:jetstream",
                 "modality": "social", "timestamp_utc": "2026-12-12T16:30:51.796355Z",
                 "actor_id": "act_8bac9eeefbe5a478", "context_ref": "bsky:post:97b198cc0ca48361",
                 "raw_hash": "sha256:1cbe3967d075410faef17260564c4f7e7bca76fa3cf56d2054e19029c80f5cee",
                 "consent_scope": "none_public_data", "processing_tier": "server"},
    "intervention": {"intervention_id": "int_fc13cc6e1028debd", "action_type": "silence",
                     "policy_version": "bsky-jetstream-shadow-heuristic-v0",
                     "timestamp_utc": "2026-12-12T16:30:51.852228Z",
                     "predicted_outcome": {"p_harm": 0.0, "p_reply": 0.0, "p_shift": 0.05},
                     "simulated_alternatives_count": 4,
                     "what_was_done": "withheld (author_not_opted_in_shadow_only); no post sent"},
    "outcome": {"horizon": "24h", "measurement_method": "none_yet",
                "obsession_pattern_shifted": "unknown", "outcome_id": "out_a3f46f87ee917e50"},
}

CLIENT_DIALOG = {
    "id": "cdi-298dcf306fa2", "platform": "Lancers", "lang": "ja",
    "context": "platform=Lancers; bid=JPY 8000; mock_attached=Y; forecaster_rationale: backfill",
    "intervention": {"type": "proposal", "text": None, "text_source": None},
    "timing": {"sent_at_jst": "2026-12-07 10:22", "resolved_at_jst": "2026-12-09 11:56"},
    "real_outcome": "ghosted", "restraint_label": "speak_unrewarded",
    "predicted": {"p_reply_48h": 0.12, "p_win_14d": 0.03, "predicted_outcome": "no_reply"},
    "split": "train", "source": "team/research/clientwork-forecast-ledger.csv#CWF-20261207-1022-01",
}

MANAGER_JOURNAL = {
    "record_id": "r" * 64, "delivery_id": "dlv-test0001", "person_id": "act_0123abcd4567ef89",
    "stimulus": {"assigned_probability": 0.42, "message_id": "msg_test0001",
                 "policy_version": "manager-v1"}, "fallback": False, "backend": "manager-v1",
    "decision_point_at": "2026-12-13T03:00:00Z",
    "observations": [{"event": "notification_delivered", "observed_at": "2026-12-13T03:00:05Z"},
                     {"event": "responded", "observed_at": "2026-12-13T03:04:00Z"}],
}


def test_jetstream_full_object():
    o = map_row("bluesky_jetstream_intervention_event", JETSTREAM)
    assert validate_object(o) == [], validate_object(o)
    assert o["stimulus"]["status"] == "mapped"
    assert o["predicted_response"]["status"] == "mapped"
    assert o["predicted_response"]["probabilities"]["p_shift"] == 0.05
    assert o["real_outcome"]["status"] == "pending"  # measurement_method none_yet
    assert o["predicted_response"]["locked_before_execution"] is True


def test_client_dialog_full_object():
    o = map_row("client_dialog_interventions", CLIENT_DIALOG)
    assert validate_object(o) == [], validate_object(o)
    assert o["intervention"]["action_type"] == "proposal"
    assert o["predicted_response"]["probabilities"]["p_win_14d"] == 0.03
    assert o["real_outcome"]["observed_outcome"] == "ghosted"
    assert "timestamp_utc" in o["stimulus"]["missing_fields"]  # surface does not write it


def test_manager_journal_predicted_missing():
    o = map_row("manager_decision_journal", MANAGER_JOURNAL)
    assert validate_object(o) == [], validate_object(o)
    assert o["stimulus"]["assigned_probability"] == 0.42
    assert o["predicted_response"]["status"] == "missing"   # journal writes no prediction
    assert "predicted_outcome" in o["predicted_response"]["missing_fields"]
    assert o["intervention"]["intervention_id"] == "dlv-test0001"
    assert o["real_outcome"]["events"] == ["notification_delivered", "responded"]


def test_unwritten_surfaces_marked_missing():
    for surface in ("in_app_chat", "x_messaging"):
        o = map_row(surface)
        assert validate_object(o) == [], validate_object(o)
        assert o["stimulus"]["status"] == "missing"
        assert o["real_outcome"]["status"] == "missing"
        assert all(o[p]["missing_fields"] == ["all"] for p in
                   ("stimulus", "predicted_response", "intervention", "real_outcome"))


def test_all_surfaces_covered():
    assert set(SURFACES) == {"manager_decision_journal",
                             "bluesky_jetstream_intervention_event",
                             "client_dialog_interventions", "in_app_chat", "x_messaging"}


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print(f"PASS {fn.__name__}")
    print(f"OK {len(fns)}/{len(fns)}")
