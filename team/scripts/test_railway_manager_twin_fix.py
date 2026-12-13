import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import railway_manager_twin_fix as fix


def make_transport(flag_unset=True, flag_value="1"):
    calls = []

    def t(q, v=None):
        calls.append(q)
        if "projects {" in q or "projects{" in q:
            return 200, {"data": {"projects": {"edges": [{"node": {"id": "PID", "name": "Anicca"}}]}}}
        if "project(id:$id)" in q:
            return 200, {"data": {"project": {
                "services": {"edges": [
                    {"node": {"id": "MP", "name": "manager-product"}},
                    {"node": {"id": "RLY", "name": "anicca"}},
                ]},
                "environments": {"edges": [{"node": {"id": "ENV", "name": "production"}}]},
            }}}
        if "variables(projectId" in q:
            if v["s"] == "MP":
                d = {"MANAGER_LLM_API_KEY": "k" * 73}
                if not flag_unset:
                    d["MANAGER_TWIN_ENABLED"] = flag_value
                return 200, {"data": {"variables": d}}
            return 200, {"data": {"variables": {
                "MANAGER_PRODUCT_URL": "https://manager-product-production.up.railway.app",
                "MANAGER_SERVICE_TOKEN": "s" * 64,
            }}}
        if "deployments(first" in q:
            return 200, {"data": {"deployments": {"edges": [{"node": {
                "id": "DEP", "status": "SUCCESS", "deploymentStopped": False,
                "createdAt": "2026-12-09T02:37:06.950Z",
                "meta": {"repo": "Daisuke134/anicca-manager-product", "branch": "main",
                         "commitHash": "2eb7089d6ffd52791e1608a316ab11da294b2f79"},
            }}]}}}
        if "serviceInstanceDeploy" in q:
            return 200, {"data": {"serviceInstanceDeploy": True}}
        return 200, {"data": {}}

    t.calls = calls
    t.mutations = lambda: [c for c in calls if "mutation" in c]
    return t


def make_http(passes=True, guest_token=True):
    calls = []

    def h(method, url, headers=None, body=None, timeout=75):
        calls.append((method, url))
        if url.endswith("/api/auth/guest"):
            if not guest_token:
                return 200, {"error": "no token"}
            return 200, {"token": "jwt-abc", "expires_at": 1}
        if url.endswith("/api/manager/twin") and method == "POST":
            return (200, {"profiles": 1, "memories": 2}) if passes else (503, {"detail": "twin memory unavailable"})
        if url.endswith("/api/manager/twin") and method == "GET":
            return (200, {"profiles": 1, "memories": 2}) if passes else (503, {"detail": "twin memory unavailable"})
        if url.endswith("/api/manager/health"):
            return (200, {"twin_available": True}) if passes else (200, {"status": "ok"})
        return 404, {}

    h.calls = calls
    return h


def test_check_healthy_exit0_and_reads_flag(capsys):
    t = make_transport(flag_unset=False, flag_value="1")
    rc = fix.run(["--check"], transport=t, http=make_http(passes=True))
    out = capsys.readouterr().out
    assert rc == 0
    assert "MANAGER_TWIN_ENABLED = 1" in out
    assert "pass=True" in out
    assert "Daisuke134/anicca-manager-product" in out
    assert not t.mutations(), "check must send no mutation"


def test_check_503_exit1_and_reports_detail(capsys):
    t = make_transport()
    rc = fix.run(["--check"], transport=t, http=make_http(passes=False))
    out = capsys.readouterr().out
    assert rc == 1
    assert "(unset -> old build: disabled)" in out
    assert "post=503" in out
    assert "detail=twin memory unavailable" in out


def test_check_masks_secret_values(capsys):
    t = make_transport()
    rc = fix.run(["--check", "--json"], transport=t, http=make_http(passes=True))
    out = capsys.readouterr().out
    assert rc == 0
    assert "k" * 73 not in out and "s" * 64 not in out
    assert "present(len=73)" in out and "present(len=64)" in out


def test_redeploy_dry_run_sends_nothing(capsys):
    t = make_transport()
    rc = fix.run(["--redeploy", "--dry-run"], transport=t, http=make_http(passes=True))
    out = capsys.readouterr().out
    assert rc == 0
    assert "DRY-RUN" in out
    assert not t.mutations(), "dry-run must send no mutation"


def test_redeploy_sends_service_instance_deploy_and_accepts(capsys):
    t = make_transport()
    rc = fix.run(["--redeploy", "--wait", "0"], transport=t, http=make_http(passes=True))
    out = capsys.readouterr().out
    assert rc == 0
    muts = t.mutations()
    assert len(muts) == 1 and "serviceInstanceDeploy" in muts[0] and "latestCommit:true" in muts[0]
    assert "pass=True" in out


def test_accept_passes(capsys):
    rc = fix.run(["--accept"], transport=make_transport(), http=make_http(passes=True))
    assert rc == 0
    assert "pass=True" in capsys.readouterr().out


def test_accept_fails_on_503(capsys):
    rc = fix.run(["--accept"], transport=make_transport(), http=make_http(passes=False))
    assert rc == 1
    assert "pass=False" in capsys.readouterr().out


def test_accept_fails_when_guest_token_missing():
    rep = fix.acceptance("http://x", http=make_http(guest_token=False))
    assert rep["pass"] is False
    assert rep["reason"] == "guest token not issued"


def test_mask():
    m = fix.mask({"MANAGER_SERVICE_TOKEN": "x" * 64, "MANAGER_TWIN_ENABLED": "1"})
    assert m["MANAGER_SERVICE_TOKEN"] == "present(len=64)"
    assert m["MANAGER_TWIN_ENABLED"] == "1"
