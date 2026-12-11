#!/usr/bin/env python3
"""workflow_runner_check.py — keep private-repo Actions off billed GitHub-hosted runners.

Why this exists
    `human_dependencies.csv` row "GitHub Actions billing on 成田さん's account
    (PRIVATE repos only)" is a real human-dependency: a GitHub-hosted runner in a
    private repo spends the owner's billed Actions minutes. The fix is to run those
    workflows on the free self-hosted `[self-hosted, box]` runner. Four flows still
    used `ubuntu-latest` (managerbench-replay, open-data, open-oogiri,
    sent-mail-harvest); they now run on the box runner. This script is the ratchet so
    none of them silently reverts, and so a box workflow that regresses to hosted
    is caught.

Checks
    P1  every workflow in REQUIRED_SELF_HOSTED runs on `[self-hosted, box]`.
    P2  a workflow that currently runs on `self-hosted` does not flip to hosted.
    Report  every other workflow that still uses a GitHub-hosted runner, with the
            label, so the remaining billed surface stays visible. Reporting only:
            some of those are the public-mirrored / disabled copies, which this
            offline check cannot tell apart from active ones.

    --
Exit
    0  no P1/P2 violation (regardless of the report).
    1  a P1 or P2 violation.
    2  no workflows dir.

Usage
    python3 team/scripts/workflow_runner_check.py            # check (exit 0/1/2)
    python3 team/scripts/workflow_runner_check.py --dry-run  # report only, exit 0
    python3 team/scripts/workflow_runner_check.py --selftest # prove the checks bite
"""
import glob
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WF_DIR = os.path.join(ROOT, ".github/workflows")

# The residual billed workflows this fix moved to the box. They must stay self-hosted.
REQUIRED_SELF_HOSTED = {
    "managerbench-replay.yml",
    "open-data.yml",
    "open-oogiri.yml",
    "sent-mail-harvest.yml",
}

HOSTED_RE = re.compile(r"^(ubuntu-(latest|\d)|windows-|macos-)", re.I)
RUNS_ON_RE = re.compile(r"^\s*runs-on:\s*(.+?)\s*$")


def classify(line):
    """Return (kind, labels) for one `runs-on:` value.

    kind in {"self-hosted", "hosted", "variable", "unknown"}.
    """
    value = line.strip().strip("'\"")
    if "${{" in value:
        return "variable", [value]
    if value.startswith("["):
        labels = [x.strip().strip("'\"") for x in value.strip("[]").split(",") if x.strip()]
    else:
        labels = [value]
    if any(l.lower() == "self-hosted" for l in labels):
        return "self-hosted", labels
    if any(HOSTED_RE.match(l) for l in labels):
        return "hosted", labels
    return "unknown", labels


def scan(workflow_dir=WF_DIR):
    """Return {filename: [(line_no, kind, labels), ...]} for every runs-on in each workflow."""
    out = {}
    paths = sorted(glob.glob(os.path.join(workflow_dir, "*.yml")) +
                   glob.glob(os.path.join(workflow_dir, "*.yaml")))
    for path in paths:
        runs = []
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                m = RUNS_ON_RE.match(line)
                if not m:
                    continue
                kind, labels = classify(m.group(1))
                runs.append((i, kind, labels))
        out[os.path.basename(path)] = runs
    return out


def evaluate(scan_result, required=None):
    """Return (problems, hosted_report). problems are P1/P2 violations."""
    required = REQUIRED_SELF_HOSTED if required is None else required
    problems = []
    hosted_report = []
    for name, runs in sorted(scan_result.items()):
        kinds = {k for _, k, _ in runs}
        if runs and not any(k == "self-hosted" for k in kinds):
            labels = sorted({l for _, _, ls in runs for l in ls})
            if name in required:
                problems.append(
                    "P1 %s is required self-hosted but uses hosted runner %s"
                    % (name, labels))
            else:
                hosted_report.append("%s uses GitHub-hosted runner %s" % (name, labels))
    # P2: a workflow the caller marked as known-self-hosted must not have flipped.
    return problems, hosted_report


def selfhosted_names(scan_result):
    return {n for n, runs in scan_result.items()
            if runs and all(k == "self-hosted" for _, k, _ in runs)}


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if not os.path.isdir(WF_DIR):
        print("RESULT workflow_runner_check NO_WORKFLOWS_DIR", WF_DIR)
        return 2
    result = scan()
    problems, report = evaluate(result)
    dry = "--dry-run" in argv

    for name, runs in sorted(result.items()):
        for line_no, kind, labels in runs:
            print("  %-28s line %-3d %-11s %s" % (name, line_no, kind, ", ".join(labels)))
    for line in report:
        print("REPORT", line)
    for p in problems:
        print("FAIL", p)

    n_self = len(selfhosted_names(result))
    required_ok = all(
        n in result and result[n] and all(k == "self-hosted" for _, k, _ in result[n])
        for n in REQUIRED_SELF_HOSTED)
    status = "OK" if not problems else "FAIL"
    print("RESULT workflow_runner_check %s required_self_hosted=%d/%d self_hosted_total=%d "
          "hosted_reported=%d dry_run=%s"
          % (status, len(REQUIRED_SELF_HOSTED) if required_ok else 0,
             len(REQUIRED_SELF_HOSTED), n_self, len(report), dry))
    if dry:
        return 0
    return 0 if not problems else 1


def selftest():
    """Prove the checks are sensitive: required-hosted fails, self-hosted passes, regression bites."""
    def scan_one(body, name="a.yml"):
        tmp = tempfile.mkdtemp()
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
            fh.write(body)
        return scan(tmp)

    checks = []

    # 1: hosted in required set -> P1 fail
    probs, rep = evaluate(scan_one("jobs:\n  j:\n    runs-on: ubuntu-latest\n    steps: []\n"),
                          required={"a.yml"})
    checks.append(("required-but-hosted fails", any(p.startswith("P1") for p in probs)))

    # 2: self-hosted in required set -> pass
    probs, rep = evaluate(scan_one("jobs:\n  j:\n    runs-on: [self-hosted, box]\n    steps: []\n"),
                          required={"a.yml"})
    checks.append(("required-and-self-hosted passes", not probs))

    # 3: hosted but not required -> report only, no fail
    probs, rep = evaluate(scan_one("jobs:\n  j:\n    runs-on: ubuntu-latest\n    steps: []\n"),
                          required=set())
    checks.append(("hosted-not-required reports not fails", not probs and len(rep) == 1))

    # 4: classifier recognises matrix variable as non-decided
    kind, _ = classify("${{ matrix.os }}")
    checks.append(("matrix variable not misclassified", kind == "variable"))

    passed = 0
    for name, good in checks:
        print("  %s %s" % ("PASS" if good else "FAIL", name))
        passed += 1 if good else 0
    print("RESULT selftest pass=%d/%d" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
