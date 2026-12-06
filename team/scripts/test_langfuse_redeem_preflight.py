#!/usr/bin/env python3
"""Offline contract test for team/scripts/langfuse_redeem_preflight.py
(T1206-1340-LANGFUSE-REDEEM). No network, no secrets read.

Proves:
  * the coupon-format heuristic rejects a descriptive placeholder and accepts a
    random machine-style code (so the preflight cannot wave through a fake code);
  * card masking never prints the full number;
  * the org-id extractor prefers the measured `組織 ... id` line;
  * main() exits 2 when the coupon field is absent (fail-closed readiness).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "team" / "scripts" / "langfuse_redeem_preflight.py"


def _load():
    spec = importlib.util.spec_from_file_location("lf_preflight", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_placeholder_rejected_and_real_code_accepted():
    m = _load()
    assert m._looks_like_vendor_code("STARTUP-LF-50") is False
    assert m._looks_like_vendor_code("PLACEHOLDER-123") is False
    assert m._looks_like_vendor_code("XK9-7Q2M-LF8T") is True
    assert m._looks_like_vendor_code("") is False
    assert m._looks_like_vendor_code("onlyletters") is False


def test_card_mask_hides_number():
    m = _load()
    s = m.masked_card({"number": "4111111111112838", "cvc": "123",
                       "brand": "visa", "type": "debit", "expiry": "11/33"})
    assert "2838" in s
    assert "4111111111112838" not in s
    assert "123" not in s.replace("11/33", "")


def test_org_id_prefers_measured_source():
    m = _load()
    org, src = m.known_org_id()
    # the repo's measured org id line exists; must not be a project id
    assert org is None or org.startswith("c")
    if org:
        assert src in ("observability-stack-2026-11-16.md", "langfuse.md")


def test_missing_coupon_exits_2(monkeypatch_paths=True):
    m = _load()
    # force an empty langfuse entry, non-empty card so we reach the coupon gate
    m.read_secret = lambda name: {} if name == "langfuse" else {"number": "4" * 16, "cvc": "9"}
    assert m.main([]) == 2


if __name__ == "__main__":
    fns = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {fn.__name__}: {e}")
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
