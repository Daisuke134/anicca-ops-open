#!/usr/bin/env python3
"""cred_route_check.py — ratchet for team/state/CRED-EXIT-ROUTES.json.

The human_dependency metric only rises when a credential row is actually moved
off 成田さん. A registry that names a route is useful only if it cannot silently
drift from the real inventory, cite a dead official doc, or point at a tool that
does not exist. This is the POTETO-GARDEN ratchet for T1209-1142-GM-PRO.

Checks (offline unless --net):
  P1 the registry file parses and has the required top-level keys.
  P2 each row has the required fields (inventory_row, account, agent_owned_route,
     doc_urls, steps, remaining_step, status, owner_agent).
  P3 each row's inventory_row still exists in team/HUMAN-CRED-INVENTORY.md and is
     STILL a non-done row. A row that was migrated (status starts "done") must be
     removed from the registry, or this fails -> the registry cannot lag reality.
  P4 each named tool path in `tool` exists on disk (when it looks like a path).
  P5 (--net) each doc_url returns a 2xx.

Usage:
  python3 team/scripts/cred_route_check.py            # offline checks (P1-P4)
  python3 team/scripts/cred_route_check.py --net      # also check doc URLs (P5)
  python3 team/scripts/cred_route_check.py --selftest # prove the checker is sensitive
Exit 0 iff every selected check passed.
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(ROOT, "team/state/CRED-EXIT-ROUTES.json")
INV = os.path.join(ROOT, "team/HUMAN-CRED-INVENTORY.md")

REQUIRED_KEYS = {"updated", "metric", "target", "rows"}
REQUIRED_ROW = {"inventory_row", "account", "agent_owned_route", "doc_urls",
                "steps", "remaining_step", "status", "owner_agent"}


def inventory_rows(path=INV):
    """Return {service: status_lower} for every inventory table row (before '## ')."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.rstrip("\n")
            if s.startswith("## "):
                break
            if not s.startswith("| ") or s.startswith("| Service") or s.startswith("|---"):
                continue
            cells = [c.strip() for c in s.strip().strip("|").split("|")]
            if len(cells) >= 6:
                out[cells[0]] = cells[-1].lower()
    return out


def check(reg_path=REG, inv_path=INV, net=False):
    """Return (ok, list_of_problem_strings). Never raises on a bad registry."""
    problems = []
    try:
        with open(reg_path, encoding="utf-8") as fh:
            reg = json.load(fh)
    except Exception as e:
        return False, ["P1 registry unreadable: %s: %s" % (type(e).__name__, e)]

    missing_top = REQUIRED_KEYS - set(reg)
    if missing_top:
        problems.append("P1 registry missing top-level keys: %s" % sorted(missing_top))

    inv = inventory_rows(inv_path) if os.path.exists(inv_path) else {}
    rows = reg.get("rows", []) if isinstance(reg.get("rows"), list) else []
    if not rows:
        problems.append("P2 registry has no rows")

    for i, row in enumerate(rows):
        tag = "row[%d]=%r" % (i, row.get("inventory_row", "?"))
        miss = REQUIRED_ROW - set(row)
        if miss:
            problems.append("P2 %s missing fields: %s" % (tag, sorted(miss)))
            continue
        svc = row["inventory_row"]
        # P3 drift: the cited inventory row must exist and still be non-done
        if svc not in inv:
            problems.append("P3 %s: inventory_row not found in HUMAN-CRED-INVENTORY.md "
                            "(registry cites a row that no longer exists)" % tag)
        elif inv[svc].startswith("done"):
            problems.append("P3 %s: inventory row is now status=%r (done) - remove it "
                            "from the registry, the human step is gone" % (tag, inv[svc]))
        # P4 the named tool must exist if it looks like a repo path
        tool = row.get("tool")
        if tool:
            guess = tool.split(" (")[0].strip()
            if guess.startswith("team/") and not os.path.exists(os.path.join(ROOT, guess)):
                problems.append("P4 %s: tool path %r does not exist" % (tag, guess))

    if net:
        for i, row in enumerate(rows):
            for url in row.get("doc_urls", []):
                try:
                    req = urllib.request.Request(url, method="GET")
                    req.add_header("User-Agent", "cred-route-check/1")
                    with urllib.request.urlopen(req, timeout=20) as r:
                        code = r.status
                except Exception as e:
                    problems.append("P5 row[%d] %s -> %s: %s" % (i, url, type(e).__name__, e))
                    continue
                if not (200 <= code < 300):
                    problems.append("P5 row[%d] %s -> HTTP %s" % (i, url, code))

    return (len(problems) == 0), problems


def _write(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def selftest():
    """Prove the checker is sensitive: a valid registry passes, three breakages fail."""
    import tempfile

    inv_lines = ["| Service | a | b | c | d | State |", "|---|---|---|---|---|---|",
                 "| KeptRow | x | x | x | x | TODO |",
                 "| DoneRow | x | x | x | x | DONE (read) |"]
    tmp = tempfile.mkdtemp()
    inv = os.path.join(tmp, "inv.md")
    with open(inv, "w", encoding="utf-8") as fh:
        fh.write("\n".join(inv_lines) + "\n")

    good = {"updated": "2026-12-09", "metric": "human_dependency", "target": "0",
            "rows": [{"inventory_row": "KeptRow", "account": "a",
                      "agent_owned_route": "api", "doc_urls": ["https://example.com"],
                      "steps": ["s"], "remaining_step": "r", "status": "partially_removed",
                      "owner_agent": "@x"}]}
    p = os.path.join(tmp, "good.json")
    _write(p, good)
    ok, probs = check(p, inv, net=False)
    results = [("valid registry passes", ok and not probs)]

    # break 1: cite a row marked DONE
    bad = json.loads(json.dumps(good))
    bad["rows"][0]["inventory_row"] = "DoneRow"
    p2 = os.path.join(tmp, "bad_done.json")
    _write(p2, bad)
    ok2, probs2 = check(p2, inv, net=False)
    results.append(("DONE-row citation fails", (not ok2) and any("P3" in x for x in probs2)))

    # break 2: cite a row that does not exist
    bad2 = json.loads(json.dumps(good))
    bad2["rows"][0]["inventory_row"] = "GhostRow"
    p3 = os.path.join(tmp, "bad_ghost.json")
    _write(p3, bad2)
    ok3, probs3 = check(p3, inv, net=False)
    results.append(("ghost-row citation fails", (not ok3) and any("P3" in x for x in probs3)))

    # break 3: named tool path does not exist
    bad3 = json.loads(json.dumps(good))
    bad3["rows"][0]["tool"] = "team/scripts/does_not_exist_xyz.py"
    p4 = os.path.join(tmp, "bad_tool.json")
    _write(p4, bad3)
    ok4, probs4 = check(p4, inv, net=False)
    results.append(("missing tool path fails", (not ok4) and any("P4" in x for x in probs4)))

    passed = 0
    for name, good_ in results:
        print("  %s %s" % ("PASS" if good_ else "FAIL", name))
        passed += 1 if good_ else 0
    ok_all = passed == len(results)
    print("RESULT selftest pass=%d/%d" % (passed, len(results)))
    return 0 if ok_all else 1


def main(argv):
    net = "--net" in argv
    if "--selftest" in argv:
        return selftest()
    ok, problems = check(net=net)
    for p in problems:
        print("FAIL", p)
    print("RESULT cred_route_check %s rows=%d net=%s"
          % ("OK" if ok else "FAIL", _count_rows(), net))
    return 0 if ok else 1


def _count_rows():
    try:
        with open(REG, encoding="utf-8") as fh:
            return len(json.load(fh).get("rows", []))
    except Exception:
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
