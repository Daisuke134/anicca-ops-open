import importlib.util
import os

SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workflow_runner_check.py")
_spec = importlib.util.spec_from_file_location("workflow_runner_check", SPEC)
wrc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wrc)


def test_real_repo_required_workflows_are_self_hosted():
    result = wrc.scan()
    problems, _ = wrc.evaluate(result)
    assert problems == [], problems
    for name in wrc.REQUIRED_SELF_HOSTED:
        assert name in result, "%s missing from .github/workflows" % name
        assert result[name], "%s has no runs-on" % name
        assert all(k == "self-hosted" for _, k, _ in result[name]), result[name]


def test_hosted_in_required_set_fails():
    fake = {"x.yml": [(5, "hosted", ["ubuntu-latest"])]}
    problems, _ = wrc.evaluate(fake, required={"x.yml"})
    assert any(p.startswith("P1") for p in problems)


def test_self_hosted_passes():
    fake = {"x.yml": [(5, "self-hosted", ["self-hosted", "box"])]}
    problems, report = wrc.evaluate(fake, required={"x.yml"})
    assert problems == []
    assert report == []


def test_hosted_not_required_reports_only():
    fake = {"y.yml": [(3, "hosted", ["ubuntu-latest"])]}
    problems, report = wrc.evaluate(fake, required=set())
    assert problems == []
    assert len(report) == 1


def test_classify():
    assert wrc.classify("ubuntu-latest")[0] == "hosted"
    assert wrc.classify("macos-14")[0] == "hosted"
    assert wrc.classify("[self-hosted, box]")[0] == "self-hosted"
    assert wrc.classify("${{ matrix.os }}")[0] == "variable"
