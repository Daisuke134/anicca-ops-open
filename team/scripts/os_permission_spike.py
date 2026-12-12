#!/usr/bin/env python3
"""OS-level permissioned access spike (Issue #1902, Data Gap 02).

OS-agnostic half of the design in docs/design/os-permissioned-access-1902.md:
the consent gate, the per-modality on-device buffer, revocation-clear, and the
stimulus-response event validator. The native iOS/Android API calls are not
compiled here; this proves the state machine and schema that both platforms share.

  --selftest   run assertions, print RESULT and exit 0/1
  --demo       print a stimulus-response record and a revocation proof
"""

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone

MODALITIES = {"mic", "screen", "notification", "accessibility", "usage", "app_ui"}
RESPONSE_TYPES = {"tap", "dismiss", "timeout", "speech", "keystroke_count", "none"}
REQUIRED = {
    "schema_version", "event_id", "intervention_id", "stimulus", "response",
    "timestamp_iso", "timestamp_mono_ms", "consent_ref", "consent_scope",
    "device_local", "policy_basis",
}
RAW_TEXT_KEYS = {"text", "transcript", "keystrokes", "content"}


def validate_event(event):
    """Return a list of schema errors. Empty list means valid."""
    errors = []
    if not isinstance(event, dict):
        return ["event is not an object"]
    missing = REQUIRED - set(event)
    if missing:
        errors.append("missing fields: " + ",".join(sorted(missing)))
    extra = set(event) - REQUIRED
    if extra:
        errors.append("unknown fields: " + ",".join(sorted(extra)))
    for key in RAW_TEXT_KEYS:
        if key in event or key in (event.get("stimulus") or {}):
            errors.append("raw user text field not allowed: " + key)
    if event.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")
    stim = event.get("stimulus")
    if not isinstance(stim, dict):
        errors.append("stimulus must be an object")
        stim = {}
    modality = stim.get("modality")
    if modality not in MODALITIES:
        errors.append("stimulus.modality invalid")
    if not stim.get("ref"):
        errors.append("stimulus.ref required")
    resp = event.get("response")
    if not isinstance(resp, dict):
        errors.append("response must be an object")
        resp = {}
    if resp.get("type") not in RESPONSE_TYPES:
        errors.append("response.type invalid")
    latency = resp.get("latency_ms")
    if latency is not None and (not isinstance(latency, int) or latency < 0):
        errors.append("response.latency_ms must be a non-negative integer or null")
    if event.get("consent_scope") not in MODALITIES:
        errors.append("consent_scope invalid")
    if modality and event.get("consent_scope") != modality:
        errors.append("consent_scope does not cover stimulus.modality")
    if not isinstance(event.get("device_local"), bool):
        errors.append("device_local must be boolean")
    return errors


class ConsentGate:
    """Per-modality consent. Grant is explicit; revoke clears the buffer immediately."""

    def __init__(self):
        self.granted = {}          # modality -> consent_ref
        self.send_to_backend = False
        self.buffer = []           # list of events, on-device only
        self.revocations = []      # audit trail

    def grant(self, modality, consent_ref=None):
        if modality not in MODALITIES:
            raise ValueError("unknown modality: " + modality)
        self.granted[modality] = consent_ref or ("consent-" + uuid.uuid4().hex[:8])

    def enable_send(self):
        self.send_to_backend = True

    def revoke(self, modality):
        """Stop capture and delete that modality's on-device buffer in one action."""
        self.granted.pop(modality, None)
        kept = [e for e in self.buffer if (e.get("stimulus") or {}).get("modality") != modality]
        removed = len(self.buffer) - len(kept)
        self.buffer = kept
        self.revocations.append({"modality": modality, "deleted_events": removed})
        return removed

    def revoke_all(self):
        removed = len(self.buffer)
        self.granted.clear()
        self.buffer = []
        self.send_to_backend = False
        self.revocations.append({"modality": "*", "deleted_events": removed})
        return removed

    def record(self, event):
        """Accept an event only when its modality is consented and it validates."""
        modality = (event.get("stimulus") or {}).get("modality")
        if modality not in self.granted:
            return False, "no consent for modality " + str(modality)
        errors = validate_event(event)
        if errors:
            return False, "; ".join(errors)
        if event.get("consent_scope") != modality:
            return False, "consent_scope mismatch"
        self.buffer.append(event)
        return True, "buffered on device"

    def flush_for_transmission(self):
        """Only a separate, explicit send opt-in lets buffered events leave the device."""
        if not self.send_to_backend:
            return []
        out = list(self.buffer)
        self.buffer = []
        return out


def make_event(modality, response_type="tap", latency_ms=1200, consent_ref="consent-demo"):
    return {
        "schema_version": "1.0",
        "event_id": uuid.uuid4().hex,
        "intervention_id": "demo-intervention-1",
        "stimulus": {
            "modality": modality,
            "ref": "sha256:" + uuid.uuid4().hex,
            "summary": "redacted summary, no user text",
        },
        "response": {"type": response_type, "value": "ack", "latency_ms": latency_ms},
        "timestamp_iso": datetime.now(timezone.utc).isoformat(),
        "timestamp_mono_ms": int(datetime.now(timezone.utc).timestamp() * 1000),
        "consent_ref": consent_ref,
        "consent_scope": modality,
        "device_local": True,
        "policy_basis": {"mic": "mic_runtime_prompt", "screen": "replaykit_user_start"}.get(
            modality, "own_app_event"
        ),
    }


def selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    gate = ConsentGate()
    ev = make_event("mic")
    check("valid event passes schema", validate_event(ev) == [])

    missing = dict(ev)
    del missing["event_id"]
    check("missing field rejected", any("missing" in e for e in validate_event(missing)))

    raw = make_event("mic")
    raw["stimulus"]["text"] = "user said something"
    check("raw text rejected", any("raw user text" in e for e in validate_event(raw)))

    malformed = {"schema_version": "1.0", "stimulus": "not-an-object", "response": "nope"}
    check("malformed shape does not crash", any("stimulus must be an object" in e for e in validate_event(malformed)))

    ok, why = gate.record(ev)
    check("event rejected without consent", ok is False and "no consent" in why)

    gate.grant("mic", "consent-A")
    ok, why = gate.record(ev)
    check("event accepted with consent", ok is True and len(gate.buffer) == 1)

    bad_scope = make_event("mic")
    bad_scope["consent_scope"] = "screen"
    ok, why = gate.record(bad_scope)
    check("scope mismatch rejected", ok is False)

    check("transmission blocked without send opt-in", gate.flush_for_transmission() == [])
    check("buffer kept after blocked flush", len(gate.buffer) == 1)

    gate.grant("screen", "consent-B")
    gate.record(make_event("screen"))
    check("second modality buffered", len(gate.buffer) == 2)

    removed = gate.revoke("mic")
    check("revoke deletes only that modality", removed == 1 and len(gate.buffer) == 1)
    ok, why = gate.record(make_event("mic"))
    check("revoked modality blocked", ok is False)

    gate.enable_send()
    flushed = gate.flush_for_transmission()
    check("send opt-in transmits buffer", len(flushed) == 1)

    gate.revoke_all()
    check("revoke_all clears buffer", gate.buffer == [] and gate.send_to_backend is False)

    passed = sum(1 for _, ok in checks if ok)
    failed = len(checks) - passed
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"RESULT selftest pass={passed} fail={failed}")
    return 0 if failed == 0 else 1


def demo(out_path):
    lines = []
    gate = ConsentGate()
    gate.grant("mic", "consent-demo-mic")
    ev = make_event("mic", "tap", 1500, "consent-demo-mic")
    ok, why = gate.record(ev)
    lines.append("record mic -> " + str(ok) + " (" + why + ")")
    lines.append("on-device buffer size after record = " + str(len(gate.buffer)))
    lines.append("stimulus-response event = " + json.dumps(ev, sort_keys=True))
    lines.append("transmission without opt-in = " + str(gate.flush_for_transmission()))
    removed = gate.revoke("mic")
    lines.append("user revokes mic -> deleted " + str(removed) + " buffered events")
    lines.append("on-device buffer size after revoke = " + str(len(gate.buffer)))
    before = len(gate.buffer)
    gate.record(make_event("mic", "tap", 900, "consent-demo-mic"))
    lines.append("record after revoke -> buffer " + str(before) + " -> " + str(len(gate.buffer)))
    text = "\n".join(lines)
    print(text)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("wrote " + out_path)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.demo:
        return demo(args.out)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
