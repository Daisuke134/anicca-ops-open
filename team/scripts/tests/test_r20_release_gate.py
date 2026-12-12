import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from r20_release_gate import check


def _seed(root, *, complete=False):
    (root / "team/data-lab").mkdir(parents=True)
    (root / "team/bench/cards").mkdir(parents=True)
    (root / "team/bench/colab").mkdir(parents=True)
    (root / "files/hf-release/manager-v0").mkdir(parents=True)
    if complete:
        (root / "LICENSE").write_text("Apache-2.0\n")
        (root / "manager-v0-work").mkdir()
    (root / "team/data-lab/MANAGER-MODEL-CARD.md").write_text(
        "card complete\n" if complete else "License: TODO\n")
    for v in ("manager-v2", "manager-v3"):
        (root / f"team/bench/cards/{v}.md").write_text(
            "| adapter license | apache-2.0 |\n" if complete
            else "| Language, funding, and adapter license | TODO — confirm |\n")
    (root / "files/hf-release/manager-v0/README.md").write_text(
        "anicca-agent/manager-v0\n" if complete else "ANICCA/manager-v0\n")
    (root / "team/data-lab/LICENSE-DRAFT.md").write_text(
        "# Licence\n\nfinal\n" if complete
        else "# Licence (draft)\n\n> DRAFT. not yet been applied\n")
    (root / "team/bench/colab/CHAMPION.json").write_text(
        '{"adapter_integrity": "ok"}' if complete
        else '{"adapter_integrity": "gzip ends mid-stream"}')


def test_incomplete_repo_is_blocked(tmp_path):
    _seed(tmp_path)
    results = check(tmp_path)
    assert results and not any(r["pass"] for r in results)


def test_complete_repo_passes(tmp_path):
    _seed(tmp_path, complete=True)
    results = check(tmp_path)
    assert all(r["pass"] for r in results), results
