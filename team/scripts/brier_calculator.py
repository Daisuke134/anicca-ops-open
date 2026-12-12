#!/usr/bin/env python3
"""Append-only pre-intervention prediction lock + Brier score over real rows.

Why this exists
---------------
Every owned surface measures outcomes (SNS impressions, notification opens,
client-dialog replies), and most predict something first. But the two are almost
never *joined under one rule*: a prediction that is not locked before the
intervention, with a timestamp and model version, cannot be scored honestly —
editing it afterwards is just curve fitting. So the only useful unit is the pair
Stimulus -> PredictedResponse (locked) -> Intervention -> RealOutcome.

This tool makes that pair first-class and scores it with the Brier rule
``(p_pred - y_obs)**2`` (Murphy 1973; proper scoring rule, lower is better,
0.0 = perfect). It never rewrites a locked prediction: ``lock`` only appends, and
``score`` reads a separate outcomes file so the lock stays immutable.

Subcommands
-----------
  lock      Append one pre-intervention prediction record (immutable).
  score     Brier over locks joined to an outcomes file.
  score --source client-dialog
            Brier over the client-dialog rows that already exist in the repo
            (terminal real_outcome only; 'pending' is never scored as a negative).
  inventory Complete-pair counts per owned surface, straight from the real files.

Usage
-----
  python3 team/scripts/brier_calculator.py inventory
  python3 team/scripts/brier_calculator.py lock --surface x_post --stimulus-id 2120 \
      --intervention-id 2120 --p 0.30 --outcome-def likes_gt_median --model-version m-v2
  python3 team/scripts/brier_calculator.py score --locks team/metrics/prediction-locks.jsonl \
      --outcomes team/metrics/prediction-outcomes.jsonl
  python3 team/scripts/brier_calculator.py score --source client-dialog

Stdlib only. No secrets, no network.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOCKS_DEFAULT = ROOT / "team/metrics/prediction-locks.jsonl"
OUTCOMES_DEFAULT = ROOT / "team/metrics/prediction-outcomes.jsonl"
SRL = ROOT / "team/data/stimulus-response-log.jsonl"
CLIENT_DIALOG = ROOT / "team/data/client-dialog-interventions.jsonl"
PRESIM_LOG = ROOT / "team/metrics/presim-log.csv"

# real_outcome values in client-dialog-interventions.jsonl that are terminal
CLIENT_TERMINAL = {"replied", "client_engaged", "ghosted"}
CLIENT_POSITIVE = {"replied", "client_engaged"}


def _now_jst():
    import datetime
    jst = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(jst).strftime("%Y-%m-%d %H:%M JST")


def _lock_id(surface, intervention_id, outcome_def):
    h = f"{surface}|{intervention_id}|{outcome_def}".encode()
    return "pl_" + hashlib.sha256(h).hexdigest()[:16]


def _read_jsonl(path):
    p = pathlib.Path(path)
    if not p.exists():
        return []
    out = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{p}:{i}: not JSON: {e}")
    return out


def brier(p_pred, y_obs):
    """Brier score for one forecast. p in [0,1]; y in {0,1}."""
    p = float(p_pred)
    y = float(y_obs)
    if not (0.0 <= p <= 1.0):
        raise ValueError(f"p_pred out of [0,1]: {p}")
    if y not in (0.0, 1.0):
        raise ValueError(f"y_obs must be 0 or 1: {y}")
    return (p - y) ** 2


def mean_brier(pairs):
    """pairs: list of (p_pred, y_obs). Returns (mean, n) or (None, 0)."""
    vals = [brier(p, y) for p, y in pairs]
    return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)


# --------------------------------------------------------------------------- lock
def cmd_lock(args):
    locks_path = pathlib.Path(args.locks)
    existing = _read_jsonl(locks_path)
    lid = _lock_id(args.surface, args.intervention_id, args.outcome_def)
    for rec in existing:
        if rec.get("lock_id") == lid:
            raise SystemExit(
                f"REFUSED: lock_id {lid} already locked (append-only, no overwrite)."
            )
    p = float(args.p)
    if not (0.0 <= p <= 1.0):
        raise SystemExit(f"REFUSED: --p must be within [0,1], got {p}")
    rec = {
        "lock_id": lid,
        "created_at_jst": args.created_at or _now_jst(),
        "surface": args.surface,
        "stimulus_id": args.stimulus_id,
        "intervention_id": args.intervention_id,
        "p_pred": p,
        "outcome_definition": args.outcome_def,
        "model_version": args.model_version,
        "note": args.note,
    }
    line = json.dumps(rec, ensure_ascii=False)
    if args.dry_run:
        print(f"DRY-RUN would append to {locks_path}:\n{line}")
        return 0
    locks_path.parent.mkdir(parents=True, exist_ok=True)
    with locks_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(f"LOCKED {lid} -> {locks_path}")
    return 0


# -------------------------------------------------------------------------- score
def _outcomes_index(outcomes_path):
    """Map both lock_id and intervention_id -> y_obs from an outcomes file."""
    idx = {}
    for rec in _read_jsonl(outcomes_path):
        y = rec.get("y_obs", rec.get("y"))
        if y is None:
            continue
        if rec.get("lock_id"):
            idx[("lock_id", rec["lock_id"])] = y
        if rec.get("intervention_id"):
            idx[("intervention_id", rec["intervention_id"])] = y
    return idx


def cmd_score(args):
    if args.source == "client-dialog":
        return _score_client_dialog(args)

    locks = _read_jsonl(args.locks)
    idx = _outcomes_index(args.outcomes)
    rows, pairs, unresolved = [], [], 0
    for rec in locks:
        y = idx.get(("lock_id", rec.get("lock_id")))
        if y is None:
            y = idx.get(("intervention_id", rec.get("intervention_id")))
        if y is None:
            unresolved += 1
            continue
        p = rec["p_pred"]
        rows.append({"lock_id": rec.get("lock_id"), "surface": rec.get("surface"),
                     "p_pred": p, "y_obs": y, "brier": brier(p, y)})
        pairs.append((p, y))
    mean, n = mean_brier(pairs)
    _emit(rows, mean, n, unresolved, args)
    return 0


def _score_client_dialog(args):
    """Score the client-dialog rows that already exist (no new predictions)."""
    rows_raw = _read_jsonl(args.path)
    rows, pairs, skipped = [], [], []
    for r in rows_raw:
        pred = r.get("predicted") or {}
        if "p_reply_48h" not in pred:
            continue
        outcome = r.get("real_outcome")
        if outcome not in CLIENT_TERMINAL:
            skipped.append(r.get("id"))
            continue
        p = float(pred["p_reply_48h"])
        y = 1.0 if outcome in CLIENT_POSITIVE else 0.0
        rows.append({"id": r.get("id"), "platform": r.get("platform"),
                     "p_pred": p, "real_outcome": outcome, "y_obs": y,
                     "brier": brier(p, y)})
        pairs.append((p, y))
    mean, n = mean_brier(pairs)
    # Lock status is honestly unknown: the row carries no locked_before_execution.
    locked_flag = sum(bool(r.get("locked_before_execution")) for r in rows_raw)
    if not args.json:
        print(f"source=client-dialog rows={len(rows_raw)} "
              f"scored={n} skipped_nonterminal={len(skipped)} "
              f"locked_before_execution_rows={locked_flag}")
    _emit(rows, mean, n, len(skipped), args)
    return 0


def _emit(rows, mean, n, unresolved, args):
    if args.json:
        print(json.dumps({"mean_brier": mean, "n": n,
                          "unresolved": unresolved, "rows": rows},
                         ensure_ascii=False, indent=1))
        return
    for r in rows:
        key = r.get("lock_id") or r.get("id")
        print(f"  {key:<22} p={r['p_pred']:.3f} y={r['y_obs']:.0f} "
              f"brier={r['brier']:.4f} {r.get('surface') or r.get('real_outcome','')}")
    if mean is None:
        print("RESULT mean_brier=UNMEASURED n=0 "
              f"unresolved={unresolved} (no locked prediction joined to a terminal outcome)")
    else:
        print(f"RESULT mean_brier={mean:.4f} n={n} unresolved={unresolved}")


# ---------------------------------------------------------------------- inventory
def _count_client_dialog():
    rows = _read_jsonl(CLIENT_DIALOG)
    both = [r for r in rows if (r.get("predicted") or {}) and r.get("real_outcome")]
    terminal = [r for r in both if r.get("real_outcome") in CLIENT_TERMINAL]
    locked = sum(bool(r.get("locked_before_execution")) for r in rows)
    return {"rows": len(rows), "predicted_and_outcome": len(both),
            "terminal_scorable": len(terminal),
            "locked_before_execution": locked}


def _count_srl():
    rows = _read_jsonl(SRL)
    resolved = [r for r in rows if r.get("status") == "resolved"
                and r.get("real_response") not in (None, {}, [])]
    has_pred = [r for r in rows
                if r.get("predicted") not in (None, {}, [])
                or r.get("predicted_outcome") not in (None, "")]
    both = [r for r in has_pred if r.get("real_response") not in (None, {}, [])]
    return {"rows": len(rows), "resolved_with_outcome": len(resolved),
            "with_prediction": len(has_pred), "complete_pairs": len(both)}


def _count_presim():
    p = pathlib.Path(PRESIM_LOG)
    if not p.exists():
        return {"rows": 0, "complete_pre_and_post": 0}
    lines = [l for l in p.read_text().splitlines()
             if l.strip() and not l.lstrip().startswith(("<<<<<<<", "=======", ">>>>>>>"))]
    rdr = list(csv.DictReader(lines))

    def num(v):
        try:
            float(v)
            return True
        except (TypeError, ValueError):
            return False

    complete = [r for r in rdr if num(r.get("pred_impr")) and num(r.get("actual_impr"))
                and r.get("backend") != "connect_baseline_loo"]
    return {"rows": len(rdr), "complete_pre_and_post": len(complete)}


def cmd_inventory(args):
    inv = {
        "stimulus_response_log": _count_srl(),
        "client_dialog_interventions": _count_client_dialog(),
        "presim_x_reach": _count_presim(),
        "manager_decision_journal": {"repo_readable_rows": 0, "note": "writer in anicca repo; no repo-readable export (#1503)"},
        "ios_notification": {"repo_readable_rows": 0, "note": "same journal; no pre-lock of p_open; identity split (delivery_id 3/6 join)"},
        "bluesky_jetstream": {"complete_pairs": 0, "note": "worker draft; predicted_outcome locked, outcome pending (none_yet)"},
        "in_app_chat": {"complete_pairs": 0, "note": "no writer"},
        "x_messaging": {"complete_pairs": 0, "note": "no writer"},
    }
    brier_scorable_now = 0  # no surface has a *locked* prob + terminal outcome joined yet
    inv["_summary"] = {
        "brier_scorable_complete_pairs_now": brier_scorable_now,
        "closest_existing": f"client-dialog terminal_scorable="
                            f"{inv['client_dialog_interventions']['terminal_scorable']} (lock status unknown)",
    }
    print(json.dumps(inv, ensure_ascii=False, indent=1))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    lk = sub.add_parser("lock", help="append one pre-intervention prediction")
    lk.add_argument("--surface", required=True)
    lk.add_argument("--stimulus-id", required=True)
    lk.add_argument("--intervention-id", required=True)
    lk.add_argument("--p", required=True, help="predicted probability in [0,1]")
    lk.add_argument("--outcome-def", required=True)
    lk.add_argument("--model-version", required=True)
    lk.add_argument("--note", default=None)
    lk.add_argument("--created-at", default=None)
    lk.add_argument("--locks", default=str(LOCKS_DEFAULT))
    lk.add_argument("--dry-run", action="store_true")
    lk.set_defaults(func=cmd_lock)

    sc = sub.add_parser("score", help="Brier over locks joined to outcomes")
    sc.add_argument("--locks", default=str(LOCKS_DEFAULT))
    sc.add_argument("--outcomes", default=str(OUTCOMES_DEFAULT))
    sc.add_argument("--source", choices=["client-dialog"], default=None)
    sc.add_argument("--path", default=str(CLIENT_DIALOG))
    sc.add_argument("--json", action="store_true")
    sc.set_defaults(func=cmd_score)

    iv = sub.add_parser("inventory", help="complete-pair counts per surface")
    iv.set_defaults(func=cmd_inventory)
    return ap


def main(argv):
    args = build_parser().parse_args(argv[1:])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
