#!/usr/bin/env python3
"""R-20 pre-release gate: reproducibility + license verification (#1874).

Checks only repo-readable facts. A release claim is BLOCKED while any
condition fails; this script never publishes anything.
Exit 0 = all conditions pass, 2 = BLOCKED.
"""
import argparse
import json
import pathlib
import sys


def check(root: pathlib.Path) -> list[dict]:
    def read(rel):
        p = root / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None

    results = []

    def add(name, ok, detail):
        results.append({"check": name, "pass": bool(ok), "detail": detail})

    add("root_license", any((root / n).exists() for n in ("LICENSE", "LICENSE.md", "COPYING")),
        "root LICENSE/COPYING present" if any((root / n).exists() for n in ("LICENSE", "LICENSE.md", "COPYING"))
        else "no root LICENSE in anicca-ops (gh api license = 404 on 2026-12-13)")

    card = read("team/data-lab/MANAGER-MODEL-CARD.md") or ""
    add("model_card_complete", "TODO" not in card,
        "model card has no TODO" if "TODO" not in card
        else f"MANAGER-MODEL-CARD.md still has {card.count('TODO')} TODO (checkpoint/license/data-rights)")

    for v in ("manager-v2", "manager-v3"):
        c = read(f"team/bench/cards/{v}.md") or ""
        add(f"{v}_adapter_license", "adapter license | TODO" not in c,
            f"{v} adapter license declared" if "adapter license | TODO" not in c
            else f"{v} card: adapter license TODO (base-model license unconfirmed in card)")

    hf = read("files/hf-release/manager-v0/README.md") or ""
    add("hf_v0_namespace_real", "ANICCA/manager-v0" not in hf,
        "HF namespace is real" if "ANICCA/manager-v0" not in hf
        else "HF v0 card still uses placeholder namespace ANICCA/manager-v0")
    add("hf_v0_training_code_present", (root / "manager-v0-work").exists(),
        "manager-v0-work/ present" if (root / "manager-v0-work").exists()
        else "HF v0 card cites manager-v0-work/ which is absent from anicca-ops (repro path broken)")

    lic = read("team/data-lab/LICENSE-DRAFT.md") or ""
    add("data_licence_final", bool(lic) and "DRAFT" not in lic.splitlines()[2] if len(lic.splitlines()) > 2 else False,
        "data licence final" if lic and "not yet been applied" not in lic
        else "data licence is DRAFT, not applied to aniccaai.com/data/license, contact TODO")

    champ = read("team/bench/colab/CHAMPION.json") or "{}"
    try:
        integrity = json.loads(champ).get("adapter_integrity", "")
    except json.JSONDecodeError:
        integrity = "unparseable CHAMPION.json"
    add("champion_adapter_intact", "truncated" not in integrity and "mid-stream" not in integrity,
        "champion adapter intact" if "mid-stream" not in integrity
        else "champion (manager-v3) adapter.tgz truncated mid-stream; not publishable")

    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    results = check(pathlib.Path(args.root))
    for r in results:
        print(f"{'PASS' if r['pass'] else 'BLOCK'} {r['check']}: {r['detail']}")
    blocked = [r for r in results if not r["pass"]]
    print(f"verdict: {'PROMOTE-eligible' if not blocked else 'BLOCKED'} ({len(results)-len(blocked)}/{len(results)} pass)")
    sys.exit(0 if not blocked else 2)


if __name__ == "__main__":
    main()
