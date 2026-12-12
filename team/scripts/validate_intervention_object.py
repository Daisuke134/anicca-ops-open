#!/usr/bin/env python3
"""Validate + map every surface's rows onto the one InterventionObject.

Unified object: Stimulus -> PredictedResponse (locked) -> Intervention -> RealOutcome.
Field names align with canonical InterventionEvent v1.0.0 (PR #1899/#1935) where the
surface writes them. Fields no surface writes are marked MISSING, never invented.
Usage: python3 validate_intervention_object.py [--surface NAME] [file.jsonl]
"""
import hashlib, json, sys, pathlib

SURFACES = ("manager_decision_journal", "bluesky_jetstream_intervention_event",
            "client_dialog_interventions", "in_app_chat", "x_messaging")


def _miss(*names):
    return list(names)

def _obj(surface, stimulus, predicted, intervention, real):
    o = {
        "object_version": "1.0",
        "object_id": "io_" + hashlib.sha256(
            f"{surface}|{stimulus.get('stimulus_id')}|{intervention.get('intervention_id')}"
            .encode()).hexdigest()[:16],
        "source_surface": surface,
        "stimulus": stimulus, "predicted_response": predicted,
        "intervention": intervention, "real_outcome": real,
    }
    validate_object(o)
    return o

# --- surface mappers: read only fields the surface actually writes ---

def map_jetstream(row):
    """Canonical InterventionEvent (PR #1935 draft, s06_social_streams)."""
    if row.get("intervention", {}).get("predicted_outcome") is not None:
        pred_status, probs = "mapped", row["intervention"]["predicted_outcome"]
    else:
        pred_status, probs = "missing", None
    outcome = row.get("outcome", {})
    real_status = "pending" if outcome.get("measurement_method") in (None, "none_yet") else "mapped"
    return _obj(
        "bluesky_jetstream_intervention_event",
        {"status": "mapped", "stimulus_id": row["stimulus"]["stimulus_id"],
         "timestamp_utc": row["stimulus"]["timestamp_utc"],
         "actor_id": row["stimulus"].get("actor_id"),
         "source_channel": row["stimulus"].get("source_channel"),
         "modality": row["stimulus"].get("modality"),
         "raw_hash": row["stimulus"].get("raw_hash"),
         "consent_scope": row["stimulus"].get("consent_scope"),
         "context_ref": row["stimulus"].get("context_ref"),
         "missing_fields": []},
        {"status": pred_status, "probabilities": probs,
         "locked_before_execution": True,
         "alternatives_considered": row["intervention"].get("simulated_alternatives_count"),
         "missing_fields": [] if pred_status == "mapped" else _miss("probabilities")},
        {"status": "mapped", "intervention_id": row["intervention"]["intervention_id"],
         "action_type": row["intervention"].get("action_type"),
         "policy_version": row["intervention"].get("policy_version"),
         "timestamp_utc": row["intervention"].get("timestamp_utc"),
         "missing_fields": []},
        {"status": real_status,
         "observed_outcome": outcome.get("obsession_pattern_shifted"),
         "missing_fields": [] if real_status == "mapped" else _miss("observed_outcome", "shift_magnitude")},
    )

def map_client_dialog(row):
    """team/data/client-dialog-interventions.jsonl (platform client work)."""
    predicted = row.get("predicted") or {}
    has_pred = bool(predicted)
    timing = row.get("timing", {})
    return _obj(
        "client_dialog_interventions",
        {"status": "mapped", "stimulus_id": row.get("id"),
         "timestamp_utc": None, "source_channel": row.get("platform"),
         "context_ref": (row.get("context") or "")[:120] or None,
         "missing_fields": _miss("timestamp_utc", "actor_id", "raw_hash", "consent_scope")},
        {"status": "mapped" if has_pred else "missing",
         "locked_before_execution": None,
         "predicted_outcome": predicted.get("predicted_outcome"),
         "probabilities": {k: predicted[k] for k in predicted if k != "predicted_outcome"},
         "missing_fields": [] if has_pred else _miss("probabilities", "predicted_outcome")},
        {"status": "mapped", "intervention_id": row.get("id"),
         "action_type": (row.get("intervention") or {}).get("type"),
         "policy_version": None,
         "timestamp_utc": None,
         "missing_fields": _miss("policy_version", "timestamp_utc")},
        {"status": "mapped" if row.get("real_outcome") else "missing",
         "observed_outcome": row.get("real_outcome"),
         "resolved_at": timing.get("resolved_at_jst"),
         "missing_fields": []},
    )

def map_manager_journal(row):
    """/manager/decisions journal line (contract: files/manager-intervention-log-schema-2026-12-07.md).

    The journal writes stimulus.assigned_probability/message_id/policy_version, fallback,
    backend and the event enum. It writes NO predicted fields and NO intervention taxonomy.
    """
    stim = row.get("stimulus") or {}
    events = [e for e in row.get("observations", []) if isinstance(e, dict)]
    return _obj(
        "manager_decision_journal",
        {"status": "mapped", "stimulus_id": stim.get("message_id"),
         "timestamp_utc": row.get("decision_point_at"),
         "actor_id": row.get("person_id"),
         "assigned_probability": stim.get("assigned_probability"),
         "missing_fields": _miss("source_channel", "modality", "raw_hash",
                                 "consent_scope", "context_ref")},
        {"status": "missing",
         "missing_fields": _miss("predicted_outcome", "probabilities",
                                 "locked_before_execution", "alternatives_considered")},
        {"status": "mapped", "intervention_id": row.get("delivery_id"),
         "policy_version": stim.get("policy_version"),
         "action_type": row.get("backend"),
         "missing_fields": _miss("what_was_done", "timestamp_utc")},
        {"status": "mapped" if events else "pending",
         "events": [e.get("event") for e in events if e.get("event")],
         "missing_fields": [] if events else _miss("events")},
    )

def map_unwritten(surface, row=None):
    """in_app_chat / x_messaging: no writer exists in the repo today."""
    del row
    m = {"status": "missing", "missing_fields": ["all"]}
    return _obj(surface, m, {"status": "missing", "missing_fields": ["all"]},
                {"status": "missing", "intervention_id": None, "missing_fields": ["all"]},
                {"status": "missing", "missing_fields": ["all"]})


MAPPERS = {
    "bluesky_jetstream_intervention_event": map_jetstream,
    "client_dialog_interventions": map_client_dialog,
    "manager_decision_journal": map_manager_journal,
    "in_app_chat": map_unwritten,
    "x_messaging": map_unwritten,
}

_TOP_REQUIRED = ["object_version", "object_id", "source_surface",
                 "stimulus", "predicted_response", "intervention", "real_outcome"]
_PARTS = ["stimulus", "predicted_response", "intervention", "real_outcome"]

def validate_object(o, errors=None):
    """Dependency-free structural check matching team/ontology/intervention-object.schema.json."""
    errs = errors if errors is not None else []
    for k in _TOP_REQUIRED:
        if k not in o:
            errs.append(f"top: missing required {k}")
    if o.get("object_version") != "1.0":
        errs.append("top: object_version must be '1.0'")
    if not (isinstance(o.get("object_id"), str) and o["object_id"].startswith("io_")):
        errs.append("top: object_id must be io_*")
    if o.get("source_surface") not in SURFACES:
        errs.append(f"top: source_surface must be one of {SURFACES}")
    for part in _PARTS:
        p = o.get(part)
        if not isinstance(p, dict):
            errs.append(f"{part}: not an object"); continue
        if p.get("status") not in ("mapped", "missing", "pending"):
            errs.append(f"{part}: bad status")
        if p.get("status") == "missing" and not p.get("missing_fields"):
            errs.append(f"{part}: status=missing requires missing_fields naming the gap")
        if part == "intervention" and p.get("status") == "missing" and "intervention_id" not in p:
            errs.append("intervention: missing card must still carry intervention_id=null")
    return errs

def map_row(surface, row=None):
    if surface in ("in_app_chat", "x_messaging"):
        return map_unwritten(surface)
    return MAPPERS[surface](row)

def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    surface = "client_dialog_interventions"
    path = None
    for a in argv[1:]:
        if a.startswith("--surface"):
            surface = a.split("=", 1)[1]
        elif not a.startswith("--"):
            path = a
    if path:
        rows = [json.loads(l) for l in pathlib.Path(path).read_text().splitlines() if l.strip()]
        out = [map_row(surface, r) for r in rows]
        print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])
        return 0
    print(__doc__)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
