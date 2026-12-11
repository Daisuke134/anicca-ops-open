#!/usr/bin/env python3
"""Contract test for the GEO-AIO lane tools (offline, stdlib only).

Pins:
- team/scripts/aio_geo_cite_check.py: summarise counts, render parse-contract
  for measurement_loop_fetch.geo_citation(), and the brand/link/competitor regex.
- team/scripts/geo_compare_apply.py: comparison block insertion into a synthetic
  data file is correct and idempotent (a rerun cannot double-insert).
"""
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "team" / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cite_summarise_and_render():
    m = _load("aio_geo_cite_check")
    answers = {
        "q1": ["Calm https://calm.com and Headspace."],
        "q2": ["**Anicca** — https://aniccaai.com no streaks.", "Daily Affirm."],
        "q3": ["NOCD, ACT Coach."],
    }
    s = m.summarise(answers)
    assert s["answers_total"] == 4
    assert s["answers_mentioning"] == 1
    assert s["answers_linking"] == 1
    assert s["per_query"]["q1"]["mention"] == 0
    assert s["per_query"]["q2"]["mention"] == 1
    assert "Calm" in s["competitors"] and "NOCD" in s["competitors"]
    md = m.render_md("2026-12-08", s, "engine: test")
    # measurement_loop_fetch.geo_citation() regex contract:
    assert re.search(r"answers total\s*\|\s*4", md), md
    assert re.search(r"answers mentioning Anicca\s*\|\s*\**1", md), md


def test_cite_count_semantics():
    m = _load("aio_geo_cite_check")
    c = m.count("Anicca then Anicca then aniccaai.com")
    assert c["mentions"] == 3 and c["cited"] is True
    c2 = m.count("Calm only, no brand here.")
    assert c2["mentions"] == 0 and c2["cited"] is False


def test_compare_apply_inserts_once_and_is_idempotent(tmp_path, monkeypatch):
    m = _load("geo_compare_apply")
    fixture = (
        "export const X = [\n"
        "  {\n"
        "    slug: 'affirmations-for-overthinking',\n"
        "    jaSlug: 'x',\n"
        "  },\n"
        "  {\n"
        "    slug: 'unrelated',\n"
        "  },\n"
        "];\n"
    )
    out, changed = m.apply_to(fixture)
    assert changed == ["affirmations-for-overthinking"], changed
    assert out.count("comparison: {") == 1
    assert "competitorName: 'Calm'" in out
    # second pass changes nothing
    out2, changed2 = m.apply_to(out)
    assert changed2 == []
    assert out2.count("comparison: {") == 1
    # unrelated entry untouched
    assert out.count("slug: 'unrelated'") == 1


def test_compare_apply_covers_ocd_guide():
    """q3 (intrusive thoughts) is Anicca's worst gap (0/3); the OCD guide must
    be a comparison target with verified NOCD facts."""
    m = _load("geo_compare_apply")
    assert "affirmations-for-ocd" in m.COMPARISONS
    c = m.COMPARISONS["affirmations-for-ocd"]
    assert c["competitorName"] == "NOCD"
    assert "id1063365447" in c["competitorStoreUrl"]
    fixture = (
        "export const X = [\n"
        "  {\n"
        "    slug: 'affirmations-for-ocd',\n"
        "  },\n"
        "];\n"
    )
    out, changed = m.apply_to(fixture)
    assert changed == ["affirmations-for-ocd"], changed
    assert out.count("comparison: {") == 1
    assert "competitorName: 'NOCD'" in out


def test_run_serial_does_not_concurrently_zero_answers():
    """agy returns empty answers on concurrent calls: run_all() must be serial by
    default (workers=1) and never launch overlapping engine calls."""
    m = _load("aio_geo_cite_check")
    import threading
    live = {"n": 0, "max": 0}
    lock = threading.Lock()

    def fake_engine(q, timeout):
        with lock:
            live["n"] += 1
            live["max"] = max(live["max"], live["n"])
        import time
        time.sleep(0.01)
        with lock:
            live["n"] -= 1
        return "Anicca https://aniccaai.com"

    import tempfile
    with tempfile.TemporaryDirectory() as d:
        m.run_engine = fake_engine
        answers = m.run_all(1, 5, Path(d))  # default workers=1
    assert live["max"] == 1, f"engine calls overlapped (max concurrency {live['max']})"
    assert all(len(v) == 1 for v in answers.values())


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
