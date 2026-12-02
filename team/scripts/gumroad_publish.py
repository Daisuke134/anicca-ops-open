#!/usr/bin/env python3
"""gumroad_publish.py — CC-4 / SHARED-CATALOG §2 T5.

Creates the 10 Gumroad products in team/revenue/gumroad/products.json as DRAFTS,
then publishes them, then creates the $9/mo membership product.

Auth: the seller token is read ONLY from $GUMROAD_ACCESS_TOKEN and passed to the
`gumroad` CLI through its environment. The value is never printed, logged, or written.

Usage
  python3 team/scripts/gumroad_publish.py --check        # token + CLI + auth state
  python3 team/scripts/gumroad_publish.py --dry-run      # print the exact CLI calls, no writes
  python3 team/scripts/gumroad_publish.py --drafts       # create drafts only, print product ids
  python3 team/scripts/gumroad_publish.py --publish      # publish the drafts listed in state file
  python3 team/scripts/gumroad_publish.py --all          # drafts then publish (the full T5 step)

Every command is non-interactive (--json --no-input --non-interactive) per
team/skills/platforms/gumroad.md §3.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "team/revenue/gumroad/products.json"
STATE = ROOT / "team/revenue/gumroad/published.json"


def gumroad_bin() -> str | None:
    return shutil.which("gumroad") or (
        str(Path.home() / ".local/bin/gumroad")
        if (Path.home() / ".local/bin/gumroad").exists()
        else None
    )


def base_args() -> list[str]:
    return ["--json", "--no-input", "--non-interactive"]


def run(args: list[str], token: str, dry: bool) -> tuple[int, dict | None]:
    exe = gumroad_bin()
    if not exe:
        print("ERROR: gumroad CLI not found (install: curl -fsSL https://gumroad.com/install-cli.sh | bash)")
        return 127, None
    cmd = [exe, *args, *base_args()]
    if dry:
        cmd.insert(1, "--dry-run")
    env = dict(os.environ, GUMROAD_ACCESS_TOKEN=token)
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    out = p.stdout.strip()
    try:
        data = json.loads(out) if out else None
    except json.JSONDecodeError:
        data = {"_raw": out}
    return p.returncode, data


def listing_copy(path: str) -> dict:
    """Pull Title / shortDescription / detailedDescription from a LISTING.md."""
    text = (ROOT / path).read_text(encoding="utf-8")
    sections: dict[str, list[str]] = {}
    cur = None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections.setdefault(cur, [])
        elif cur:
            sections[cur].append(line)
    def grab(key: str) -> str:
        return "\n".join(l for l in sections.get(key, []) if l.strip()).strip()
    return {
        "title": grab("Title"),
        "short": grab("shortDescription"),
        "detailed": grab("detailedDescription"),
    }


def build_create_args(item: dict, kind: str) -> list[str]:
    copy = listing_copy(item["listing"])
    name = item.get("name") or copy["title"]
    args = ["products", "create", "--name", name, "--draft"]
    if item.get("price") not in (None, ""):
        args += ["--price", str(item["price"])]
    if kind == "membership":
        args += ["--type", "membership", "--subscription-duration", item["subscription_duration"]]
    else:
        args += ["--type", "digital"]
    if item.get("custom_permalink"):
        args += ["--custom-permalink", item["custom_permalink"]]
    if copy["short"]:
        args += ["--custom-summary", copy["short"][:300]]
    if copy["detailed"]:
        args += ["--description", copy["detailed"]]
    for t in item.get("tags", []):
        args += ["--tag", t]
    files = item.get("bundle_of") or ([item["skill"]] if item.get("skill") else [])
    for f in files:
        args += ["--file", str(ROOT / f), "--file-name", Path(f).parent.name + ".md"]
    return args


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"products": {}, "membership": {}}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_check(token: str) -> int:
    print("cli:", gumroad_bin() or "MISSING")
    print("token:", "present" if token else "MISSING ($GUMROAD_ACCESS_TOKEN)")
    if not token:
        print("BLOCKED: no seller token. Mint it via `gumroad auth login` or the browser lane, then store it.")
        return 2
    rc, data = run(["user"], token, dry=False)
    ok = bool(data and data.get("success"))
    print("auth:", "OK" if ok else f"FAIL rc={rc}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--drafts", action="store_true")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()

    token = os.environ.get("GUMROAD_ACCESS_TOKEN", "").strip()
    if a.check:
        return cmd_check(token)

    if not token and not a.dry_run:
        print("BLOCKED: $GUMROAD_ACCESS_TOKEN is not set. Run --check for details. Nothing was written.")
        return 2

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    state = load_state()

    items = [("product", p) for p in manifest["products"]]
    items.append(("membership", manifest["membership"]))

    if a.dry_run:
        for kind, item in items:
            print("#", kind, item["id"] if "id" in item else "membership")
            print(" ", " ".join(build_create_args(item, kind)))
        print("# then: gumroad products publish <id>  (per product)")
        return 0

    if a.drafts or a.all:
        for kind, item in items:
            key = item.get("id", "membership")
            if key in state["products"]:
                print("skip existing", key, state["products"][key]["id"])
                continue
            rc, data = run(build_create_args(item, kind), token, dry=False)
            pid = None
            if isinstance(data, dict):
                pid = (data.get("product") or {}).get("id") or data.get("id")
            state["products"][key] = {"id": pid, "rc": rc, "raw_ok": bool(data and data.get("success", True))}
            print("draft", key, "->", pid, "rc", rc)
            save_state(state)

    if a.publish or a.all:
        for key in list(state["products"]):
            rec = state["products"][key]
            if not rec.get("id"):
                continue
            if rec.get("published"):
                continue
            rc, data = run(["products", "publish", rec["id"]], token, dry=False)
            rec["published"] = bool(data and data.get("success", True)) if isinstance(data, dict) else False
            rec["rc_publish"] = rc
            print("publish", key, rec["id"], "rc", rc)
            save_state(state)

    print("state:", STATE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
