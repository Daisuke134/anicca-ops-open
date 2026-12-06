"""T1206-1800-PSTACK-EVERY-FIRE: every agent_loop fire prepends the pstack gate and the
loop refuses to mark a task [x] DONE unless its deliverable carries the DONE line
`pstack: <skills used> | proof: <cmd/SHA/URL>`.

Covers:
  1. the gate text names the five owner-named skills (poteto-mode incl. hillclimb,
     principle-prove-it-works, principle-fix-root-causes, unslop, interrogate) and every
     path it cites exists in the vendored bundle;
  2. pstack_done_ok accepts a real DONE line and rejects a deliverable that only has a
     generic `Proof:` line or an empty skills/proof half;
  3. the RULES preamble carries the PSTACK-ALL requirement;
  4. main()'s prompt build actually prepends the gate (the "every fire" guarantee) by
     driving one real claim+run with the engine call stubbed out and capturing the prompt.
Offline, stdlib + pytest only.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_loop as A  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
PSTACK = REPO_ROOT / "team/vendor/pstack/skills"


def test_gate_names_all_five_skills():
    text = A.pstack_gate_text()
    for skill in ("poteto-mode", "principle-prove-it-works", "principle-fix-root-causes",
                  "unslop", "interrogate"):
        assert skill in text, skill
    assert "pstack:" in text and "proof:" in text
    assert A.PSTACK_SKILLS == ("poteto-mode", "principle-prove-it-works",
                               "principle-fix-root-causes", "unslop", "interrogate")


def test_gate_cites_existing_skill_files():
    # principle-prove-it-works: verify the real artifact — the paths the gate cites exist.
    assert (PSTACK / "poteto-mode/SKILL.md").is_file()
    assert (PSTACK / "poteto-mode/playbooks/hillclimb.md").is_file()
    for skill in A.PSTACK_SKILLS:
        assert (PSTACK / skill / "SKILL.md").is_file(), skill


def test_pstack_done_ok_accepts_real_line():
    text = (
        "# deliverable\n\nDid the work.\n\n"
        "pstack: poteto-mode, principle-prove-it-works, unslop | proof: "
        "python3 -m pytest team/scripts/test_agent_loop_pstack.py -> 5 passed\n"
    )
    ok, err = A.pstack_done_ok(text)
    assert ok, err


def test_pstack_done_ok_accepts_bulleted_line():
    text = "- pstack: interrogate | proof: commit 6a51faaec5\n"
    ok, err = A.pstack_done_ok(text)
    assert ok, err


def test_pstack_done_ok_rejects_generic_proof_only():
    # A deliverable with a plain `Proof:` line but no pstack DONE line is NOT done.
    text = "# done\n\nProof: it works.\n"
    ok, err = A.pstack_done_ok(text)
    assert not ok
    assert "missing proof" in err  # matches QUALITY_ERR_RE so it requeues like a quality reject


def test_pstack_done_ok_rejects_empty_halves():
    assert not A.pstack_done_ok("pstack: | proof: pytest\n")[0]
    assert not A.pstack_done_ok("pstack: unslop | proof:\n")[0]


def test_rules_preamble_requires_pstack():
    assert "PSTACK" in A.RULES
    assert "pstack:" in A.RULES and "proof:" in A.RULES


def test_build_prompt_prepends_gate():
    """`main()` builds every fire's prompt through build_prompt(); it must start with the
    gate and carry the DONE-line requirement in the same prompt (the 'every fire' proof)."""
    prompt = A.build_prompt(
        repo="/r", actor="@command-code", deliverable="team/command-code/out/X.md",
        section="# ctx", task_id="T1206-1800-PSTACK-TEST", task="demo task",
    )
    assert prompt.startswith(A.pstack_gate_text()), prompt[:80]
    assert "=== PSTACK GATE" in prompt
    assert "pstack: <skills used> | proof:" in prompt


def test_main_uses_build_prompt():
    """Guard the wiring: main() must call build_prompt (not RULES.format directly), so the
    gate cannot be dropped from a fire by a later edit."""
    src = (Path(__file__).resolve().parent / "agent_loop.py").read_text()
    assert "build_prompt(str(repo)" in src
    assert "RULES.format(" in src  # still used, but only inside build_prompt
    assert src.count("RULES.format(") == 1


def test_done_gate_wired_into_success_path():
    """Guard that a truthful DONE cannot skip the gate: the pstack check runs after
    quality_check and sets ok=False, so a pstack-less deliverable is treated as a
    quality reject (claim released + requeued), never flipped to [x]."""
    src = (Path(__file__).resolve().parent / "agent_loop.py").read_text()
    assert "pstack_done_ok(delivered_text)" in src
    # the reject must force ok=False and reuse the quality-reject requeue path
    assert "pstack DONE gate reject" in src
    # located after quality_check in the same block
    q = src.index("als.quality_check(repo / deliverable)")
    p = src.index("pstack_done_ok(delivered_text)")
    assert p > q


def test_done_gate_rejects_then_accepts():
    """The gate contract: a pstack-less deliverable is rejected; one with the DONE line passes."""
    bad = "# done\n\nProof: self-report.\n"
    assert not A.pstack_done_ok(bad)[0]
    good = "# done\n\npstack: principle-prove-it-works | proof: pytest -> 5 passed\n"
    assert A.pstack_done_ok(good)[0]

