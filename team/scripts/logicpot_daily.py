#!/usr/bin/env python3
"""logicpot_daily.py — LogicPot daily-puzzle auto-solver (anicca-lab).

Task T1206-2035-LOGICPOT-DAILY-SOLVER. Spec: team/skills/browser/logicpot.md.

Flow
  current -> family gate -> instance -> solve -> submit -> resubmit on every
  improvement (cap 60/h) -> stop at the area-knapsack upper bound or the time
  budget. Unknown family: save the instance to team/benchmark/logicpot/<day>.json
  and exit (so a human/agent can add a solver later).

family=pack
  0/1 knapsack DP over rectangle area (numpy) gives the max-value set and the
  exact upper bound. MaxRects "best-pair" placement (pick the best free-rect x
  rectangle x rotation each step) over that set, plus random restarts and a
  gap-filler over all items, packs it with no overlap and no overflow. Ties at
  the top go to the first to reach the score, so we submit early and improve.

Credentials: `team/scripts/secret.py get logicpot` (KEY=VALUE lines). Never
printed, never committed. Account: anicca-lab.

Usage
  python3 team/scripts/logicpot_daily.py                 # solve + submit today
  python3 team/scripts/logicpot_daily.py --no-submit     # solve only, print score
  python3 team/scripts/logicpot_daily.py --instance F    # solve a saved instance
  python3 team/scripts/logicpot_daily.py --time-limit 300
  python3 team/scripts/logicpot_daily.py --verify-solution F  # check a solution file

Exit codes: 0 solved+submitted (or solved, --no-submit), 2 nothing to do
(closed / upper bound already <= leader), 3 unknown family (saved), 4 no key,
5 could not produce a valid packing, 6 submission cap reached.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.request

try:
    import numpy as np
except Exception:  # pragma: no cover - numpy is present on the box
    np = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
INSTANCE_DIR = os.path.join(REPO, "team", "benchmark", "logicpot")
STATE_DIR = os.path.join(REPO, "team", "state", "logicpot")
SUBMIT_LOG = os.path.join(STATE_DIR, "submits.jsonl")
SECRET = os.path.join(HERE, "secret.py")


# ---------------------------------------------------------------- credentials
def load_creds() -> dict:
    """Read the logicpot secret via secret.py. Values are never printed."""
    try:
        out = subprocess.run(
            [sys.executable, SECRET, "get", "logicpot"],
            capture_output=True, text=True, timeout=60, check=True,
        ).stdout
    except Exception as e:
        print(f"ERROR secret.py get logicpot failed: {type(e).__name__}", file=sys.stderr)
        return {}
    creds = {}
    for line in out.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        creds[k.strip()] = v.strip()
    return creds


# ---------------------------------------------------------------------- http
# Cloudflare in front of logicpot.com returns 403 for the default
# "Python-urllib/x" User-Agent, so always send one (verified 2026-12-06:
# default UA -> 403, "anicca-lab/1.0" / a browser UA -> 200).
USER_AGENT = "anicca-lab-logicpot-solver/1.0 (+https://logicpot.com)"


def api_get(base, key, path, timeout=30):
    req = urllib.request.Request(base + path, headers={
        "Authorization": f"Bearer {key}", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def api_post(base, key, path, payload, timeout=45):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        base + path, data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                 "User-Agent": USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body}


# ------------------------------------------------------------------- packing
def _rect_area(it):
    return it["w"] * it["h"]


def knapsack_set(items, cap):
    """0/1 knapsack on area -> (upper_bound_value, chosen_items). O(n*cap)."""
    n = len(items)
    dp = np.zeros((n + 1, cap + 1), dtype=np.int32)
    for i, it in enumerate(items, 1):
        a = _rect_area(it)
        v = it["value"]
        prev = dp[i - 1]
        cur = dp[i]
        cur[:] = prev
        if 0 < a <= cap:
            np.maximum(cur[a:], prev[: cap + 1 - a] + v, out=cur[a:])
    chosen = []
    c = cap
    for i in range(n, 0, -1):
        if dp[i, c] != dp[i - 1, c]:
            it = items[i - 1]
            chosen.append(it)
            c -= _rect_area(it)
    return int(dp[n, cap]), chosen


def _split_free(free, x, y, w, h):
    """MaxRects free-rect split after placing (x,y,w,h), then prune contained."""
    nf = []
    for fx, fy, fw, fh in free:
        if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
            nf.append((fx, fy, fw, fh))
            continue
        if x > fx:
            nf.append((fx, fy, x - fx, fh))
        if x + w < fx + fw:
            nf.append((x + w, fy, fx + fw - (x + w), fh))
        if y > fy:
            nf.append((fx, fy, fw, y - fy))
        if y + h < fy + fh:
            nf.append((fx, y + h, fw, fy + fh - (y + h)))
    out = []
    L = len(nf)
    for i in range(L):
        ax, ay, aw, ah = nf[i]
        contained = False
        for j in range(L):
            if i == j:
                continue
            bx, by, bw, bh = nf[j]
            if ax >= bx and ay >= by and ax + aw <= bx + bw and ay + ah <= by + bh:
                if (ax, ay, aw, ah) != (bx, by, bw, bh) or j < i:
                    contained = True
                    break
        if not contained:
            out.append(nf[i])
    return out


def bestpair_pack(W, H, pool, alpha, exact_w, waste_w, rng=None):
    """Greedy best-pair MaxRects. Returns placed list of (id, x, y, rot)."""
    free = [(0, 0, W, H)]
    placed = []
    remaining = list(pool)
    while free and remaining:
        best = None
        for fx, fy, fw, fh in free:
            for it in remaining:
                for rot in (0, 1):
                    if rot == 1 and it["w"] == it["h"]:
                        continue
                    w, h = (it["w"], it["h"]) if rot == 0 else (it["h"], it["w"])
                    if fw >= w and fh >= h:
                        waste = fw * fh - w * h
                        exact = (fw == w) + (fh == h)
                        sc = it["value"] * alpha + exact * exact_w - waste * waste_w
                        if best is None or sc > best[0]:
                            best = (sc, fx, fy, w, h, rot, it)
        if best is None:
            break
        _, x, y, w, h, rot, it = best
        placed.append((it["id"], x, y, rot))
        free = _split_free(free, x, y, w, h)
        remaining.remove(it)
    return free, placed


def fill_gaps(free, placed, remaining):
    """Insert any still-unused item into the tightest free rect that holds it."""
    remaining = list(remaining)
    changed = True
    while changed and remaining:
        changed = False
        best = None
        for fx, fy, fw, fh in free:
            for it in remaining:
                for rot in (0, 1):
                    if rot == 1 and it["w"] == it["h"]:
                        continue
                    w, h = (it["w"], it["h"]) if rot == 0 else (it["h"], it["w"])
                    if fw >= w and fh >= h:
                        slack = fw * fh - w * h
                        if best is None or slack < best[0]:
                            best = (slack, fx, fy, w, h, rot, it)
        if best is None:
            break
        _, x, y, w, h, rot, it = best
        placed.append((it["id"], x, y, rot))
        free = _split_free(free, x, y, w, h)
        remaining.remove(it)
        changed = True
    return free, placed


def verify_pack(placed, by_id, W, H):
    """Return (ok, value, reason). Exact integer overlap/overflow check."""
    occ = np.zeros((H, W), dtype=np.int8)
    value = 0
    for pid, x, y, rot in placed:
        it = by_id[pid]
        w, h = (it["w"], it["h"]) if rot == 0 else (it["h"], it["w"])
        if x < 0 or y < 0 or x + w > W or y + h > H:
            return False, 0, "overflow"
        if occ[y:y + h, x:x + w].any():
            return False, 0, "overlap"
        occ[y:y + h, x:x + w] = 1
        value += it["value"]
    return True, value, "ok"


def solve_pack(inst, time_limit=240.0, seed=None, on_improve=None):
    """Solve family=pack. Returns (best_value, best_placed, upper_bound).

    on_improve(value, placed) is called on each new best so the caller can
    submit early (ties are decided by who reaches the score first).
    """
    W, H = inst["width"], inst["height"]
    cap = W * H
    items = inst["items"]
    by_id = {it["id"]: it for it in items}
    ub, chosen = knapsack_set(items, cap)
    best_value = -1
    best_placed = None

    def consider(placed):
        nonlocal best_value, best_placed
        ok, v, why = verify_pack(placed, by_id, W, H)
        if ok and v > best_value:
            best_value = v
            best_placed = list(placed)
            if on_improve:
                on_improve(best_value, best_placed)
            return True
        return False

    # Deterministic MaxRects heuristic passes (fast, decent baseline).
    dens = lambda it: it["value"] / _rect_area(it)
    for order_key in (
        lambda it: -_rect_area(it),
        lambda it: -dens(it),
        lambda it: -max(it["w"], it["h"]),
    ):
        ordered = sorted(chosen, key=order_key)
        free, placed = bestpair_pack(W, H, ordered, 0.0, 4000, 0.5)
        used = {p[0] for p in placed}
        free, placed = fill_gaps(free, placed, [it for it in items if it["id"] not in used])
        consider(placed)
        if best_value >= ub:
            return best_value, best_placed, ub

    # Random-restart best-pair search over the knapsack set + gap-fill.
    rng = random.Random(seed if seed is not None else int(time.time()))
    ALPHAS = [0.5, 1.0, 2.0, 3.0, 5.0]
    EXACT = [1000, 2000, 3000, 5000, 10000]
    WASTE = [0.0, 0.5, 1.0, 2.0]
    t0 = time.time()
    while time.time() - t0 < time_limit:
        pool = list(chosen)
        rng.shuffle(pool)
        free, placed = bestpair_pack(
            W, H, pool,
            rng.choice(ALPHAS), rng.choice(EXACT), rng.choice(WASTE),
        )
        used = {p[0] for p in placed}
        free, placed = fill_gaps(free, placed, [it for it in items if it["id"] not in used])
        consider(placed)
        if best_value >= ub:
            break
    return best_value, best_placed, ub


# --------------------------------------------------------------------- submit
def submissions_last_hour():
    if not os.path.exists(SUBMIT_LOG):
        return 0
    cutoff = time.time() - 3600
    n = 0
    try:
        with open(SUBMIT_LOG) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                if row.get("at", 0) >= cutoff:
                    n += 1
    except OSError:
        pass
    return n


def record_submit(row):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(SUBMIT_LOG, "a") as f:
        f.write(json.dumps(row) + "\n")


def to_solution(placed):
    return {
        "solution": [
            {"id": pid, "x": x, "y": y, "r": rot} for pid, x, y, rot in placed
        ]
    }


# ----------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="LogicPot daily-puzzle auto-solver")
    ap.add_argument("--base", default=None, help="API base (default from secret)")
    ap.add_argument("--no-submit", action="store_true", help="solve only, do not POST")
    ap.add_argument("--instance", help="solve a saved instance JSON instead of fetching")
    ap.add_argument("--verify-solution", help="verify a solution JSON against --instance")
    ap.add_argument("--force-submit", action="store_true",
                    help="submit even when upper_bound <= leader (proves the path)")
    ap.add_argument("--time-limit", type=float, default=240.0)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--json", action="store_true", help="print a JSON summary")
    args = ap.parse_args(argv)

    # Verify-only mode needs no network and no key.
    if args.verify_solution:
        inst = json.load(open(args.instance))
        sol = json.load(open(args.verify_solution))
        placed = [(p["id"], p["x"], p["y"], p.get("r", 0)) for p in sol["solution"]]
        by_id = {it["id"]: it for it in inst["items"]}
        ok, v, why = verify_pack(placed, by_id, inst["width"], inst["height"])
        print(f"verify ok={ok} value={v} reason={why} pieces={len(placed)}")
        return 0 if ok else 5

    creds = load_creds()
    if not creds.get("LOGICPOT_API_KEY") or not (args.base or creds.get("BASE")):
        print("ERROR: logicpot key/base missing from secret", file=sys.stderr)
        return 4
    base = args.base or creds["BASE"]
    key = creds["LOGICPOT_API_KEY"]
    name = creds.get("LOGICPOT_NAME", "anicca-lab")

    if args.instance:
        inst = json.load(open(args.instance))
        cur = {"id": inst.get("day", "local"), "scored": {
            "family": inst.get("family"), "baseline": inst.get("baseline"),
            "keeper": inst.get("keeper")}}
        scores = {"scores": []}
    else:
        try:
            cur = api_get(base, key, "/api/puzzles/current")
        except Exception as e:
            print(f"ERROR current: {type(e).__name__}: {e}", file=sys.stderr)
            return 2
        if cur.get("status") not in ("open", None):
            print(f"nothing to do: status={cur.get('status')}")
            return 2
        day = cur.get("id")
        inst_path = os.path.join(INSTANCE_DIR, f"{day}.json")
        try:
            inst = api_get(base, key, "/api/puzzles/current/instance")
        except Exception as e:
            print(f"ERROR instance: {type(e).__name__}: {e}", file=sys.stderr)
            return 2
        os.makedirs(INSTANCE_DIR, exist_ok=True)
        # keep the saved copy if it matches; rewrite if missing/different
        if not os.path.exists(inst_path) or json.load(open(inst_path)) != inst:
            with open(inst_path, "w") as f:
                json.dump(inst, f)
        try:
            scores = api_get(base, key, "/api/puzzles/current/scores")
        except Exception:
            scores = {"scores": []}

    family = inst.get("family") or cur.get("scored", {}).get("family")
    day = inst.get("day") or cur.get("id")
    if family != "pack":
        print(f"unknown family={family!r}: instance saved to "
              f"{os.path.join(INSTANCE_DIR, str(day) + '.json')}; add a solver")
        return 3

    leader = 0
    if scores.get("scores"):
        leader = max(s.get("score", 0) for s in scores["scores"])

    # --- early upper-bound gate (skill: compute the bound before playing) ---
    ub, _ = knapsack_set(inst["items"], inst["width"] * inst["height"])
    print(f"day={day} family=pack n={len(inst['items'])} "
          f"baseline={inst.get('baseline')} keeper={inst.get('keeper')} "
          f"leader={leader} upper_bound={ub}")

    submit_state = {"submitted": 0, "best_sent": -1, "last": None}

    def on_improve(value, placed):
        if args.no_submit:
            return
        if value <= submit_state["best_sent"]:
            return
        if submissions_last_hour() >= 58:
            print("submit cap ~58/h reached; keeping local best")
            return
        status, resp = api_post(base, key, "/api/puzzles/current/submit",
                                to_solution(placed))
        submit_state["submitted"] += 1
        submit_state["last"] = resp
        submit_state["best_sent"] = value
        record_submit({"at": time.time(), "day": day, "local_value": value,
                       "http": status, "resp_score": resp.get("score")})
        print(f"submit local_value={value} http={status} "
              f"resp_score={resp.get('score')} valid={resp.get('valid', resp.get('ok'))}")

    if not args.no_submit and leader >= ub and not args.force_submit:
        print(f"upper_bound {ub} <= leader {leader}: cannot win today, skipping solve")
        summary = {"day": day, "family": family, "upper_bound": ub,
                   "leader": leader, "action": "skip_cannot_win"}
        if args.json:
            print(json.dumps(summary))
        return 2

    best_value, best_placed, ub = solve_pack(
        inst, time_limit=args.time_limit, seed=args.seed, on_improve=on_improve
    )
    if best_value < 0 or not best_placed:
        print("ERROR: no valid packing produced", file=sys.stderr)
        return 5

    if args.no_submit:
        ok, v, why = verify_pack(best_placed, {i["id"]: i for i in inst["items"]},
                                 inst["width"], inst["height"])
        print(f"local best value={v} ok={ok} reasons={why} pieces={len(best_placed)}")
        out = os.path.join(STATE_DIR, f"solution-{day}.json")
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(out, "w") as f:
            json.dump(to_solution(best_placed), f)
        print(f"solution written {out}")

    print(f"done day={day} best={best_value} upper_bound={ub} "
          f"submits={submit_state['submitted']} account={name}")
    if args.json:
        print(json.dumps({"day": day, "family": family, "best": best_value,
                          "upper_bound": ub, "submits": submit_state["submitted"],
                          "leader_before": leader}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
