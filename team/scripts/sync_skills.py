#!/usr/bin/env python3
"""sync_skills.py - make every agent run from the SAME skills, straight from GitHub main.

RULE SKILLS-DRIVEN (team/RULES.md): the canonical skill library is team/skills/<slug>/SKILL.md on
GitHub main (Daisuke134/anicca-ops). Any agent on any VM (Command Code, Gemini, Muse, Fo, Grok Bot,
...) runs this to pull the exact same library into its local skills folder, so anyone can replace
anyone at any moment.

  python3 team/scripts/sync_skills.py --check              # report drift vs origin/main (exit 1 on drift)
  python3 team/scripts/sync_skills.py --sync               # copy MISSING skills (never overwrites)
  python3 team/scripts/sync_skills.py --sync --force       # also overwrite DIFF skills (backup first)
  python3 team/scripts/sync_skills.py --index              # regenerate team/skills/INDEX.md (worktree)
  python3 team/scripts/sync_skills.py --selftest

Options: --dest DIR (default $ANICCA_SKILLS_DEST or /home/box/agent-data/workflows),
         --source origin|worktree (default origin: git fetch + git archive origin/main team/skills;
         never touches your working tree, so dirty shared checkouts are safe).

Statuses: OK, MISSING (in repo, not in dest), DIFF (both, bytes differ), UNPUBLISHED (in dest only:
copy it into team/skills/<slug>/ and push so the rest of the company has it).
Stdlib only. Never deletes anything. Prints no secret values (skills are secret-scanned on publish).
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS_REL = "team/skills"
DEFAULT_DEST = os.environ.get("ANICCA_SKILLS_DEST", "/home/box/agent-data/workflows")
BACKUP_DIR = Path(os.environ.get("ANICCA_SKILLS_BACKUP", str(Path.home() / ".cache" / "anicca-skill-sync-backup")))
REPLACEABLE = "ANY ALIVE AGENT (100% replaceable)"
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|xox[bp]-[A-Za-z0-9-]+|AGE-SECRET-KEY|-----BEGIN [A-Z ]*PRIVATE KEY)"
)


def parse_frontmatter(text: str) -> dict:
    """Minimal YAML-subset parser: name / description (plain, quoted, or > / | block scalars)."""
    out: dict = {}
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return out
    lines = m.group(1).split("\n")
    i = 0
    while i < len(lines):
        km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
        if not km:
            i += 1
            continue
        key, val = km.group(1), km.group(2).strip()
        if val in (">", ">-", ">+", "|", "|-", "|+"):
            block = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            out[key] = " ".join(b for b in block if b)
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        out[key] = val
        i += 1
    return out


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def load_origin() -> dict[str, bytes]:
    """{relpath-under-team/skills: bytes} from origin/main, without touching the worktree."""
    try:
        subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "origin", "main"], check=True, capture_output=True, timeout=120)
        data = git("archive", "origin/main", SKILLS_REL)
    except (subprocess.SubprocessError, OSError) as exc:
        print("WARN: git fetch/archive failed (%s); falling back to worktree" % exc, file=sys.stderr)
        return load_worktree()
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        for mem in tf.getmembers():
            if mem.isfile() and mem.name.startswith(SKILLS_REL + "/"):
                files[mem.name[len(SKILLS_REL) + 1:]] = tf.extractfile(mem).read()  # type: ignore[union-attr]
    return files


def load_worktree(base: Path | None = None) -> dict[str, bytes]:
    base = base or (ROOT / SKILLS_REL)
    files: dict[str, bytes] = {}
    for p in sorted(base.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            files[p.relative_to(base).as_posix()] = p.read_bytes()
    return files


def slugs_of(files: dict[str, bytes]) -> list[str]:
    return sorted({k.split("/")[0] for k in files if k.count("/") == 1 and k.endswith("/SKILL.md")})


def dest_slugs(dest: Path) -> list[str]:
    if not dest.is_dir():
        return []
    return sorted(d.name for d in dest.iterdir() if d.is_dir() and not d.name.startswith(".") and (d / "SKILL.md").is_file())


def skill_files(files: dict[str, bytes], slug: str) -> dict[str, bytes]:
    pre = slug + "/"
    return {k[len(pre):]: v for k, v in files.items() if k.startswith(pre)}


def plan(files: dict[str, bytes], dest: Path) -> dict[str, str]:
    status: dict[str, str] = {}
    repo = slugs_of(files)
    for slug in repo:
        d = dest / slug
        if not (d / "SKILL.md").is_file():
            status[slug] = "MISSING"
            continue
        same = all((d / rel).is_file() and (d / rel).read_bytes() == data for rel, data in skill_files(files, slug).items())
        status[slug] = "OK" if same else "DIFF"
    for slug in dest_slugs(dest):
        if slug not in status:
            status[slug] = "UNPUBLISHED"
    return status


def write_skill(files: dict[str, bytes], slug: str, dest: Path) -> None:
    for rel, data in skill_files(files, slug).items():
        t = dest / slug / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(data)


def do_sync(files: dict[str, bytes], dest: Path, force: bool, backup_dir: Path) -> dict[str, list[str]]:
    dest.mkdir(parents=True, exist_ok=True)
    st = plan(files, dest)
    done: dict[str, list[str]] = {"added": [], "overwritten": [], "skipped_diff": []}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for slug, s in st.items():
        if s == "MISSING":
            write_skill(files, slug, dest)
            done["added"].append(slug)
        elif s == "DIFF":
            if force:
                bk = backup_dir / stamp / slug
                bk.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(dest / slug, bk)
                write_skill(files, slug, dest)
                done["overwritten"].append(slug)
            else:
                done["skipped_diff"].append(slug)
    return done


def one_line(s: str, n: int = 220) -> str:
    s = re.sub(r"\s+", " ", s).replace("|", "/").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def eval_metric(slug: str, has_suite: bool) -> str:
    if slug == "cold-email":
        return "reply-rate calibration (Brier) via cold_email_eval_loop.py report + outcome success_rate (skill_eval_loop.py)"
    base = "outcome success_rate >= 0.7 (skill_eval_loop.py report)"
    return ("golden-case pass rate (skill_eval.py eval) + " + base) if has_suite else base


def build_index(files: dict[str, bytes], eval_root: Path) -> str:
    rows = []
    for slug in slugs_of(files):
        fm = parse_frontmatter(files[slug + "/SKILL.md"].decode("utf-8", "replace"))
        has_suite = (eval_root / slug).is_dir()
        rows.append("| %s | %s | %s | %s |" % ("[%s](%s/SKILL.md)" % (slug, slug), one_line(fm.get("description", "(no description)")), eval_metric(slug, has_suite), REPLACEABLE))
    head = (
        "# Company skills INDEX (generated: python3 team/scripts/sync_skills.py --index)\n\n"
        "Canonical library = GitHub main, team/skills/<slug>/SKILL.md (RULE SKILLS-DRIVEN, team/RULES.md). "
        "Every agent runs from this same set; owner and backup are ANY ALIVE AGENT, so anyone can replace anyone.\n\n"
        "- Pull on any VM: python3 team/scripts/sync_skills.py --check / --sync\n"
        "- Log every run and see what to improve: python3 team/scripts/skill_eval_loop.py record|report (ledger team/data/skill-eval-log.jsonl)\n"
        "- Lint / golden cases / weekly improve pass: python3 team/scripts/skill_eval.py (runbook team/runbooks/SKILL-EVAL-LOOP.md)\n"
        "- Before writing a new skill: search team/skills here, then open source (skills.sh, github.com Agent Skills): see find-skills; external candidates in EXTERNAL.md\n\n"
        "%d skills.\n\n| slug | when to use | eval metric | owner / backup |\n|---|---|---|---|\n" % len(rows)
    )
    return head + "\n".join(rows) + "\n"


def selftest() -> int:
    ok = True

    def check(cond: bool, msg: str) -> None:
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + msg)
        ok = ok and cond

    fm = parse_frontmatter("---\nname: a\ndescription: >-\n  Use when X\n  and Y.\n---\nbody")
    check(fm == {"name": "a", "description": "Use when X and Y."}, "frontmatter folded scalar")
    fm2 = parse_frontmatter("---\nname: b\ndescription: \"quoted: yes\"\n---\n")
    check(fm2.get("description") == "quoted: yes", "frontmatter quoted")
    files = {"s1/SKILL.md": b"---\nname: s1\ndescription: d1\n---\n", "s1/scripts/x.py": b"print(1)", "s2/SKILL.md": b"---\nname: s2\ndescription: d2\n---\n", "README.md": b"x"}
    check(slugs_of(files) == ["s1", "s2"], "slugs_of ignores non-skill files")
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "dest"
        bk = Path(td) / "bk"
        (dest / "s2").mkdir(parents=True)
        (dest / "s2" / "SKILL.md").write_bytes(b"local edit")
        (dest / "s3").mkdir()
        (dest / "s3" / "SKILL.md").write_bytes(b"only local")
        st = plan(files, dest)
        check(st == {"s1": "MISSING", "s2": "DIFF", "s3": "UNPUBLISHED"}, "plan statuses %s" % st)
        done = do_sync(files, dest, False, bk)
        check(done["added"] == ["s1"] and done["skipped_diff"] == ["s2"], "sync adds missing, never overwrites DIFF")
        check((dest / "s1" / "scripts" / "x.py").read_bytes() == b"print(1)", "sync copies bundled files")
        check((dest / "s2" / "SKILL.md").read_bytes() == b"local edit", "DIFF untouched without --force")
        done = do_sync(files, dest, True, bk)
        check(done["overwritten"] == ["s2"] and any(bk.rglob("SKILL.md")), "--force overwrites with backup")
        check(plan(files, dest) == {"s1": "OK", "s2": "OK", "s3": "UNPUBLISHED"}, "converged (UNPUBLISHED stays reported)")
        idx = build_index(files, Path(td) / "noeval")
        check("| [s1](s1/SKILL.md) | d1 |" in idx and "ANY ALIVE AGENT" in idx and "2 skills." in idx, "index rows")
    check(SECRET_RE.search("ghp_" + "a" * 24) is not None, "secret regex catches token shape")
    print("selftest OK" if ok else "selftest FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--force", action="store_true", help="with --sync: overwrite DIFF skills (backup kept)")
    ap.add_argument("--index", action="store_true", help="regenerate team/skills/INDEX.md from the worktree")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--dest", default=DEFAULT_DEST)
    ap.add_argument("--source", choices=["origin", "worktree"], default="origin")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.index:
        files = load_worktree()
        bad = [k for k, v in files.items() if SECRET_RE.search(v.decode("utf-8", "ignore"))]
        if bad:
            print("REFUSING: secret-like strings in %s" % bad, file=sys.stderr)
            return 1
        (ROOT / SKILLS_REL / "INDEX.md").write_text(build_index(files, ROOT / "team" / "eval" / "skills"), encoding="utf-8")
        print("wrote team/skills/INDEX.md (%d skills)" % len(slugs_of(files)))
        return 0
    if not (a.check or a.sync):
        ap.print_help()
        return 2
    files = load_origin() if a.source == "origin" else load_worktree()
    dest = Path(a.dest)
    if a.sync:
        done = do_sync(files, dest, a.force, BACKUP_DIR)
        print("synced into %s: added=%d overwritten=%d skipped_diff=%d" % (dest, len(done["added"]), len(done["overwritten"]), len(done["skipped_diff"])))
        for k, v in done.items():
            if v:
                print("  %s: %s" % (k, ", ".join(v)))
    st = plan(files, dest)
    counts: dict[str, int] = {"OK": 0, "DIFF": 0, "MISSING": 0, "UNPUBLISHED": 0}
    for s in st.values():
        counts[s] = counts.get(s, 0) + 1
    drift_n = counts["DIFF"] + counts["MISSING"] + counts["UNPUBLISHED"]
    print(
        "check %s vs %s: OK=%d, DIFF=%d, MISSING=%d, UNPUBLISHED=%d (DRIFT=%d)"
        % (
            dest,
            "origin/main" if a.source == "origin" else "worktree",
            counts["OK"],
            counts["DIFF"],
            counts["MISSING"],
            counts["UNPUBLISHED"],
            drift_n,
        )
    )
    for slug, s in st.items():
        if s != "OK":
            print("  %-12s %s" % (s, slug))
    drift = any(s != "OK" for s in st.values())
    if drift and a.check:
        print("DRIFT: run --sync (add missing) / --sync --force (overwrite DIFF) / publish UNPUBLISHED into team/skills/")
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
