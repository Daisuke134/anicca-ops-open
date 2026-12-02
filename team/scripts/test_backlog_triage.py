import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backlog_triage as b  # noqa: E402
import worker_capacity as wc  # noqa: E402


def test_digits_normalised_only_for_machine_families():
    assert b.dup_key("x402 service: web-research brief for $0.02 USDC") == b.dup_key("x402 service: web-research brief for $0.05 USDC")
    assert b.dup_key("[research P1.1] psych-3") != b.dup_key("[research P1.2] psych-4")


def test_area_runtime_first():
    assert b.area_of("self-improve: model-flagged: wallet low", []) == "runtime"
    assert b.area_of("[model/data] 実介入ログ", []) == "model"


def test_route_skips_cooldown_and_holds_without_ok_lane():
    snap = {"workers": [{"worker": "codex", "capacity": "NEAR_LIMIT"},
                        {"worker": "command-code", "capacity": "OK"},
                        {"worker": "gemini", "capacity": "COOLDOWN"}]}
    assert wc.route("implementation", snap) == "command-code"
    assert wc.route("multilingual", snap) == "command-code"
    for r in snap["workers"]:
        r["capacity"] = "COOLDOWN"
    assert wc.route("default", snap) is None
