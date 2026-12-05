#!/usr/bin/env python3
"""Contract test for team/scripts/pstack_install_check.py (RULE PSTACK-ALL).

Offline, stdlib only. Proves:
  * the vendored pstack bundle validates (60 skills, 4 mandatory + hillclimb);
  * the validator is sensitive: a bundle missing a skill's `description`
    is rejected (a harness that cannot fail proves nothing);
  * a valid synthetic bundle is accepted.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pstack_install_check as pic  # noqa: E402


def _skill(d: Path, slug: str, description: str | None = "ok") -> None:
    d.mkdir(parents=True, exist_ok=True)
    fm = f"---\nname: {slug}\n"
    if description is not None:
        fm += f"description: {description}\n"
    fm += "---\n# x\n"
    (d / "SKILL.md").write_text(fm, encoding="utf-8")


def test_real_bundle_validates():
    errors, n = pic.validate_skills(pic.VENDORED)
    assert errors == [], errors
    assert n >= 60, n
    assert pic.check_mandatory(pic.VENDORED) == []


def test_valid_synthetic_accepted():
    with tempfile.TemporaryDirectory() as td:
        _skill(Path(td) / "good-skill", "good-skill")
        errors, n = pic.validate_skills(Path(td))
        assert errors == [], errors
        assert n == 1


def test_broken_skill_rejected():
    with tempfile.TemporaryDirectory() as td:
        _skill(Path(td) / "bad-skill", "bad-skill", description=None)
        errors, _ = pic.validate_skills(Path(td))
        assert any("bad-skill: missing frontmatter description" in e for e in errors)


def test_name_slug_mismatch_rejected():
    with tempfile.TemporaryDirectory() as td:
        _skill(Path(td) / "dir-name", "other-name")
        errors, _ = pic.validate_skills(Path(td))
        assert any("!=" in e for e in errors)


def test_selftest_passes():
    assert pic.selftest() == []


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"{len(fns)}/{len(fns)} passed")
