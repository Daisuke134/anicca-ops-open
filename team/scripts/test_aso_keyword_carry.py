#!/usr/bin/env python3
"""Offline contract test for team/scripts/aso_keyword_carry.py (T1207-0845-ASO-KEEP-AFFIRMATION).

Pins the pure carry math with no network:
  - terms() splits and lowercases, dropping blanks.
  - lost_terms() returns prev terms absent from cand, order preserved, and is empty when
    every term survives (so a correct 1.12.x does not false-alarm).
  - diff_maps() reports only regressed locales and treats a locale present in prev but
    absent from cand as fully lost.
  - locale values like ar-SA / zh-Hant survive as keys untouched.

Why: this guard exists so a version that drops affirmation keywords cannot reach review
unmeasured. If the math silently weakens, the guard stops seeing the exact regression the
task was created for.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("aso_keyword_carry", ROOT / "team" / "scripts" / "aso_keyword_carry.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def test_terms_normalizes():
    assert mod.terms("Selfcare, Confidence ,,") == ["selfcare", "confidence"]
    assert mod.terms("") == []
    assert mod.terms(None) == []


def test_lost_terms_detects_and_preserves_order():
    prev = "引き寄せ,セルフケア,ロック画面"
    cand = "ツイン,セルフケア,ルーティン"
    assert mod.lost_terms(prev, cand) == ["引き寄せ", "ロック画面"]


def test_lost_terms_none_when_all_survive():
    prev = "affirmation,manifestation"
    cand = "affirmation,manifestation,twin"
    assert mod.lost_terms(prev, cand) == []


def test_loss_is_case_and_space_insensitive():
    assert mod.lost_terms("Self Care", "self care") == []


def test_diff_maps_only_reports_regressed_and_missing_locale():
    prev = {"en-US": "a,b", "ja": "ロック画面", "de-DE": "ruhe"}
    cand = {"en-US": "a,b,c", "de-DE": ""}  # ja missing entirely, de-DE emptied
    out = mod.diff_maps(prev, cand)
    assert "en-US" not in out
    assert out["ja"] == ["ロック画面"]
    assert out["de-DE"] == ["ruhe"]


def test_diff_maps_clean_when_all_carry():
    prev = {"ar-SA": "توكيد,ثقة"}
    cand = {"ar-SA": "توكيد,ثقة,تأمل"}
    assert mod.diff_maps(prev, cand) == {}


if __name__ == "__main__":
    import traceback
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception:
                traceback.print_exc()
                print(f"FAIL {name}")
                failed += 1
    print(f"{'FAIL' if failed else 'PASS'} total failed={failed}")
    raise SystemExit(1 if failed else 0)
