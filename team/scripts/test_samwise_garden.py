"""Contract tests for samwise_garden.py (no network, no repo writes).

Each test plants one weed in a temp tree and asserts the matching check fires;
the clean-tree test asserts the garden stays quiet, so the checks are not just
"always red".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import samwise_garden as g


def make_tree(tmp_path: Path) -> Path:
    (tmp_path / "team/scripts").mkdir(parents=True)
    (tmp_path / "team/state/samwise").mkdir(parents=True)
    (tmp_path / "team/FEATURE-MAP.md").write_text("- [loop](team/scripts/agent_loop.py)\n", encoding="utf-8")
    (tmp_path / "team/scripts/agent_loop.py").write_text("X = 'plain'\n", encoding="utf-8")
    (tmp_path / "team/RULES.md").write_text("# rules\n\nplain prose\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# agents\n\nplain prose\n", encoding="utf-8")
    (tmp_path / "team/TEAM-STANDARD.md").write_text("# standard\n\nplain prose\n", encoding="utf-8")
    return tmp_path


def zero_baseline(tmp_path: Path) -> Path:
    p = tmp_path / "team/state/samwise/baseline.json"
    p.write_text(
        json.dumps(
            {"checks": {"W1d_doc_debt": 0, "W2_duplicate_defs": {}, "W3_suppressions": 0, "W4_band_aids": 0}}
        ),
        encoding="utf-8",
    )
    return p


def test_selftest_passes():
    assert g.selftest() == []


def test_clean_tree_has_no_weeds(tmp_path):
    root = make_tree(tmp_path)
    zero_baseline(root)
    assert g.run(root, g.load_baseline(root / g.BASELINE_REL)) == []
    assert g.main(["--root", str(root)]) == 0


def test_feature_map_dead_link_is_a_weed(tmp_path):
    root = make_tree(tmp_path)
    (root / "team/FEATURE-MAP.md").write_text("- [gone](team/scripts/ghost.py)\n", encoding="utf-8")
    zero_baseline(root)
    weeds = g.run(root, g.load_baseline(root / g.BASELINE_REL))
    assert any(w["check"] == "W1" and "ghost.py" in w["what"] for w in weeds)
    assert g.main(["--root", str(root)]) == 1


def test_prompt_path_must_resolve(tmp_path):
    root = make_tree(tmp_path)
    (root / "team/scripts/agent_loop.py").write_text(
        'GATE = "read team/vendor/pstack/skills/missing/SKILL.md"\n', encoding="utf-8"
    )
    assert any(w["check"] == "W1" for w in g.check_contract(root))


def test_runtime_artifact_absence_is_not_drift(tmp_path):
    root = make_tree(tmp_path)
    (root / "team/scripts/agent_loop.py").write_text('RUNS = "team/benchmark/agent-runs.jsonl"\n', encoding="utf-8")
    assert g.check_contract(root) == []


def test_missing_checker_citation_flagged_but_fenced_example_skipped(tmp_path):
    root = make_tree(tmp_path)
    (root / "team/RULES.md").write_text(
        "Use `team/scripts/nope.py` first.\n\n```\nfiles: team/scripts/a.py\n```\n", encoding="utf-8"
    )
    weeds = g.check_promises(root)
    assert len(weeds) == 1 and "nope.py" in weeds[0]["what"]


def test_third_copy_of_helper_is_a_weed(tmp_path):
    root = make_tree(tmp_path)
    for i in range(3):
        (root / f"team/scripts/copy{i}.py").write_text("def gather():\n    return 1\n", encoding="utf-8")
    assert "gather" in g.duplicate_defs(root)
    assert any(w["check"] == "W2" for w in g.run(root, {"checks": {}}))


def test_two_copies_are_not_a_weed(tmp_path):
    root = make_tree(tmp_path)
    for i in range(2):
        (root / f"team/scripts/copy{i}.py").write_text("def gather():\n    return 1\n", encoding="utf-8")
    assert "gather" not in g.duplicate_defs(root)


def test_same_name_with_different_bodies_is_not_a_copy(tmp_path):
    root = make_tree(tmp_path)
    bodies = ["    return 1\n", "    return 'x'\n", "    raise SystemExit(2)\n"]
    for i, body in enumerate(bodies):
        (root / f"team/scripts/getter{i}.py").write_text("def get():\n" + body, encoding="utf-8")
    assert "get" not in g.duplicate_defs(root)


def test_new_suppression_raises_above_baseline(tmp_path):
    root = make_tree(tmp_path)
    zero_baseline(root)
    assert g.run(root, g.load_baseline(root / g.BASELINE_REL)) == []
    (root / "team/scripts/x.py").write_text("try:\n    pass\nexcept Exception" + ": pass\n", encoding="utf-8")
    weeds = g.run(root, g.load_baseline(root / g.BASELINE_REL))
    assert any(w["check"] == "W3" for w in weeds)


def test_new_band_aid_comment_raises_above_baseline(tmp_path):
    root = make_tree(tmp_path)
    zero_baseline(root)
    (root / "team/scripts/x.py").write_text("y = 1  # HA" + "CK: split marker\n", encoding="utf-8")
    weeds = g.run(root, g.load_baseline(root / g.BASELINE_REL))
    assert any(w["check"] == "W4" for w in weeds)


def test_doc_debt_is_counted_but_not_blocking(tmp_path):
    """Three docs are edited by many agents hourly: debt is reported, not gated."""
    root = make_tree(tmp_path)
    zero_baseline(root)
    (root / "AGENTS.md").write_text("[gone](team/does-not-exist.md)\n", encoding="utf-8")
    assert g.count_doc_debt(root)[0] == 1
    assert g.run(root, g.load_baseline(root / g.BASELINE_REL)) == []
    report = g.render_report(root, [], g.load_baseline(root / g.BASELINE_REL), 1)
    assert "doc debt" in report


def test_baseline_roundtrip(tmp_path):
    root = make_tree(tmp_path)
    (root / "team/scripts/copy0.py").write_text("def gather():\n    return 1\n", encoding="utf-8")
    assert g.main(["--root", str(root), "--write-baseline"]) == 0
    data = json.loads((root / g.BASELINE_REL).read_text(encoding="utf-8"))
    assert data["pin"] == "samwise-garden/1"
    assert "W1d_doc_debt" in data["checks"]
    assert g.main(["--root", str(root)]) == 0


def test_report_written(tmp_path):
    root = make_tree(tmp_path)
    zero_baseline(root)
    out = root / "report.md"
    g.main(["--root", str(root), "--report", str(out)])
    assert "samwise garden report" in out.read_text(encoding="utf-8")
