#!/usr/bin/env python3
"""Inventory the instruction corpus: bytes, lines, heading blocks, duplicates.

Deterministic, offline, stdlib only. Powers team/state/PROSE-AUDIT-*.md and the
hillclimb metric "root instruction bytes". Never reads credential values.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TARGETS = [
    "team/RULES.md",
    "team/CULTURE.md",
    "team/LOOPS.md",
    "team/DELEGATION-DEFAULT.md",
    "team/playbooks/DELEGATION-DEFAULT.md",
    "team/inbox/command-code.md",
]

HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")
DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
RULE_NAME_RE = re.compile(r"\bRULE\s+([A-Z0-9][A-Z0-9-]+)")


def norm_key(title):
    """Normalise a heading to compare near-duplicate rule titles."""
    t = title.lower()
    t = re.sub(r"\b20\d{2}-\d{2}-\d{2}\b", "", t)
    t = re.sub(r"t\d{4}u?", "", t)
    t = re.sub(r"[（(].*?[)）]", "", t)
    t = re.sub(r"[^a-z0-9]+", "-", t)
    return t.strip("-")


def blocks(path):
    """Split a markdown file into heading blocks with byte sizes."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    heads = []
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2).strip()))
    out = []
    for idx, (start, level, title) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        body = "".join(lines[start:end])
        low = body.lower()
        if "superseded" in low or "— removed" in title or "置き換" in body or "上書き" in title:
            klass = "delete"
        elif "team/scripts/" in body or ".github/workflows" in body:
            klass = "enforce"
        else:
            klass = "keep"
        out.append(
            {
                "title": title,
                "level": level,
                "start_line": start + 1,
                "end_line": end,
                "bytes": len(body.encode("utf-8")),
                "key": norm_key(title),
                "has_date": bool(DATE_RE.search(title)),
                "has_jst": "JST" in title,
                "class": klass,
            }
        )
    # preamble before the first heading (RULES.md starts with bullet rules)
    if heads:
        pre = "".join(lines[: heads[0][0]])
        if pre.strip():
            out.insert(
                0,
                {
                    "title": "(preamble)",
                    "level": 0,
                    "start_line": 1,
                    "end_line": heads[0][0],
                    "bytes": len(pre.encode("utf-8")),
                    "key": "(preamble)",
                    "has_date": False,
                    "has_jst": False,
                    "class": "keep",
                },
            )
    return out


def file_stat(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return {"path": rel, "exists": False}
    raw = open(p, "rb").read()
    return {
        "path": rel,
        "exists": True,
        "bytes": len(raw),
        "lines": raw.count(b"\n"),
        "blocks": blocks(p),
    }


def skills_inventory():
    base = os.path.join(ROOT, "team", "skills")
    rows = []
    if not os.path.isdir(base):
        return {"count": 0, "bytes": 0, "files": []}
    for dirpath, _dirs, files in os.walk(base):
        for name in files:
            if name != "SKILL.md":
                continue
            p = os.path.join(dirpath, name)
            rel = os.path.relpath(p, ROOT)
            rows.append({"path": rel, "bytes": os.path.getsize(p)})
    rows.sort(key=lambda r: r["bytes"], reverse=True)
    return {"count": len(rows), "bytes": sum(r["bytes"] for r in rows), "files": rows}


def inbox_inventory():
    base = os.path.join(ROOT, "team", "inbox")
    rows = []
    if not os.path.isdir(base):
        return {"count": 0, "bytes": 0, "files": []}
    for name in sorted(os.listdir(base)):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            rows.append({"path": "team/inbox/" + name, "bytes": os.path.getsize(p)})
    return {"count": len(rows), "bytes": sum(r["bytes"] for r in rows), "files": rows}


def build():
    files = [file_stat(t) for t in TARGETS]
    root = sum(f.get("bytes", 0) for f in files if f["exists"] and not f["path"].startswith("team/inbox/"))
    skills = skills_inventory()
    inbox = inbox_inventory()

    dup_map = {}
    for f in files:
        for b in f.get("blocks", []):
            if b["key"] in ("", "(preamble)"):
                continue
            dup_map.setdefault(b["key"], []).append({"path": f["path"], "title": b["title"], "bytes": b["bytes"]})
    duplicates = {k: v for k, v in dup_map.items() if len(v) > 1}
    dup_bytes = sum(sum(x["bytes"] for x in rows[1:]) for rows in duplicates.values())

    jst_missing = []
    for f in files:
        for b in f.get("blocks", []):
            if b["has_date"] and not b["has_jst"]:
                jst_missing.append({"path": f["path"], "title": b["title"], "line": b["start_line"]})

    return {
        "root_bytes": root,
        "root_files": files,
        "skills": {"count": skills["count"], "bytes": skills["bytes"]},
        "inbox": {"count": inbox["count"], "bytes": inbox["bytes"], "top": inbox["files"][:10]},
        "duplicate_heading_bytes_after_first": dup_bytes,
        "duplicate_groups": len(duplicates),
        "duplicates": dict(sorted(duplicates.items(), key=lambda kv: -sum(x["bytes"] for x in kv[1]))[:30]),
        "dated_headings_without_jst": jst_missing,
    }


def md_report(data):
    lines = ["# Prose audit (generated by team/scripts/prose_inventory.py)", ""]
    lines.append(f"- root_bytes: **{data['root_bytes']}**")
    lines.append(f"- skills: {data['skills']['count']} files, {data['skills']['bytes']} bytes")
    lines.append(f"- inbox: {data['inbox']['count']} files, {data['inbox']['bytes']} bytes (append-only log, not instructions)")
    lines.append(f"- date headings without JST: {len(data['dated_headings_without_jst'])}")
    lines.append("")
    for f in data["root_files"]:
        if not f["exists"]:
            lines.append(f"## {f['path']} — MISSING")
            continue
        counts = {}
        for b in f["blocks"]:
            counts[b["class"]] = counts.get(b["class"], 0) + 1
        lines.append(f"## {f['path']} ({f['bytes']} bytes, {len(f['blocks'])} blocks)")
        lines.append("")
        lines.append("class counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        lines.append("")
        lines.append("| line | bytes | class | heading |")
        lines.append("|---|---:|---|---|")
        for b in sorted(f["blocks"], key=lambda b: -b["bytes"]):
            title = b["title"].replace("|", "\\|")[:110]
            lines.append(f"| {b['start_line']} | {b['bytes']} | {b['class']} | {title} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--md-out")
    a = ap.parse_args()
    data = build()
    if a.md_out:
        with open(a.md_out, "w", encoding="utf-8") as f:
            f.write(md_report(data))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    if a.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    print(f"root_bytes={data['root_bytes']}")
    print(f"skills={data['skills']['count']} skills_bytes={data['skills']['bytes']}")
    print(f"inbox={data['inbox']['count']} inbox_bytes={data['inbox']['bytes']}")
    print(f"duplicate_groups={data['duplicate_groups']} duplicate_bytes_after_first={data['duplicate_heading_bytes_after_first']}")
    print(f"dated_headings_without_jst={len(data['dated_headings_without_jst'])}")
    for f in data["root_files"]:
        if f["exists"]:
            print(f"  {f['path']}: {f['bytes']} bytes, {f['lines']} lines, {len(f['blocks'])} blocks")
        else:
            print(f"  {f['path']}: MISSING")
    return 0


if __name__ == "__main__":
    sys.exit(main())
