#!/usr/bin/env python3
"""clientwork_eval_loop.py - Client Work (proposal) forecast ledger + zero-LLM scorer.

2026-12-08 @pickle, 成田さん 「You have to really really get better at building evals man on a loop」.
Extends the #1562 self-simulation design (forecast before the result, score after) to the Client Work
lane: every proposal is logged BEFORE (or at) submission with the two probabilities the lane actually
needs - a reply within 48h and a win within 14d - and scored against what really happened.

Ledger (append-only on the forecast side): team/research/clientwork-forecast-ledger.csv
  forecast_id, created_at_jst, platform, job_id, proposal_url, bid_amount, has_mock,
  p_reply_48h, p_win_14d, predicted_outcome, rationale, resolved_at_jst,
  actual_replied_48h, actual_won_14d, source_evidence

Rules this script enforces (see team/research/CLIENTWORK-FORECAST-LEDGER-README.md):
  1. The forecast columns are written once, before the outcome, and never edited afterwards.
  2. Resolution (resolved_at_jst / actual_replied_48h / actual_won_14d / source_evidence) is filled
     exactly once, with evidence; --resolve refuses to overwrite an already-resolved row.
  3. No skill is claimed on fewer than 20 resolved rows: below that the summary says 判定保留.
  4. Every number printed is computed from the CSV; nothing is estimated or invented.

Commands (stdlib, no model, no network):
  python3 team/scripts/clientwork_eval_loop.py --summary [--json]
  python3 team/scripts/clientwork_eval_loop.py --check-due [--fail-if-due] [--json]
  python3 team/scripts/clientwork_eval_loop.py --add --platform P --job-id J --url U \
      --bid "BRL 2400" --mock N --p-reply 0.15 --p-win 0.04 --rationale "..." [--at "YYYY-MM-DD HH:MM"]
  python3 team/scripts/clientwork_eval_loop.py --resolve CWF-... --replied Y --won N \
      --evidence "https://..." [--at "YYYY-MM-DD HH:MM"]

Exit codes: 0 ok; 2 bad arguments / refused write; 3 ledger invalid (header or values);
            4 --check-due found overdue rows and --fail-if-due was given.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_LEDGER = REPO / "team" / "research" / "clientwork-forecast-ledger.csv"
JST = dt.timezone(dt.timedelta(hours=9))

COLUMNS = [
    "forecast_id", "created_at_jst", "platform", "job_id", "proposal_url", "bid_amount", "has_mock",
    "p_reply_48h", "p_win_14d", "predicted_outcome", "rationale", "resolved_at_jst",
    "actual_replied_48h", "actual_won_14d", "source_evidence",
]
# columns 1-11 are the forecast (written once); 12-15 are the resolution (filled once).
FORECAST_COLS = COLUMNS[:11]

DUE_H = 48         # reply horizon
WIN_H = 14 * 24    # win horizon
MIN_SAMPLE = 20    # #1562: no skill claim below 20 scored rows
Z95 = 1.959963984540054

PREDICTED_OUTCOMES = ("win", "reply_no_win", "no_reply")


# ---------------------------------------------------------------- time helpers
def now_jst() -> dt.datetime:
    return dt.datetime.now(JST).replace(second=0, microsecond=0)


def parse_jst(s: str, field: str = "time") -> dt.datetime:
    """Parse 'YYYY-MM-DD HH:MM' (JST) or an ISO timestamp with an offset."""
    s = (s or "").strip()
    if not s:
        raise ValueError(f"{field}: empty")
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field}: unparsable timestamp {s!r} (want 'YYYY-MM-DD HH:MM')") from None
    if d.tzinfo is None:
        d = d.replace(tzinfo=JST)
    return d.astimezone(JST)


def fmt(d: dt.datetime) -> str:
    return d.astimezone(JST).strftime("%Y-%m-%d %H:%M")


# ------------------------------------------------------------ statistics (pure)
def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for k successes out of n (0-1)."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def brier(pairs: list[tuple[float, int]]) -> float | None:
    if not pairs:
        return None
    return sum((p - y) ** 2 for p, y in pairs) / len(pairs)


def binary_metrics(rows: list[dict], p_key: str, y_key: str) -> dict:
    """Accuracy/Brier of the probability column against the 0/1 outcome column."""
    pairs: list[tuple[float, int]] = []
    for r in rows:
        p, y = r[p_key], r[y_key]
        if p is None or y is None:
            continue
        pairs.append((float(p), int(y)))
    n = len(pairs)
    out: dict = {"n": n, "positives": sum(y for _, y in pairs)}
    if not n:
        out.update(base_rate=None, hit_rate=None, hits=None, wilson=[None, None],
                   brier=None, brier_base=None, skill=None, majority_accuracy=None,
                   mean_p=None)
        return out
    base = out["positives"] / n
    hits = sum(1 for p, y in pairs if (1 if p >= 0.5 else 0) == y)
    lo, hi = wilson(hits, n)
    b = brier(pairs)
    bb = base * (1 - base)  # Brier of the constant base-rate (climatology) forecast
    out.update(
        base_rate=base,
        hit_rate=hits / n,
        hits=hits,
        wilson=[lo, hi],
        brier=b,
        brier_base=bb,
        skill=(1 - b / bb) if bb else None,
        majority_accuracy=max(base, 1 - base),
        mean_p=sum(p for p, _ in pairs) / n,
    )
    return out


def calibration(rows: list[dict], p_key: str, y_key: str, bins: int = 5) -> list[dict]:
    buckets = {i: [] for i in range(bins)}
    for r in rows:
        p, y = r[p_key], r[y_key]
        if p is None or y is None:
            continue
        i = min(bins - 1, int(float(p) * bins))
        buckets[i].append((float(p), int(y)))
    out = []
    for i, pairs in buckets.items():
        if not pairs:
            continue
        out.append({
            "bucket": f"{i / bins:.1f}-{(i + 1) / bins:.1f}",
            "n": len(pairs),
            "mean_p": sum(p for p, _ in pairs) / len(pairs),
            "observed": sum(y for _, y in pairs) / len(pairs),
        })
    return out


def by_mock(rows: list[dict], p_key: str, y_key: str) -> dict:
    groups = {}
    for tag in ("Y", "N"):
        sub = [r for r in rows if (r["has_mock"] or "").upper() == tag]
        groups[tag] = binary_metrics(sub, p_key, y_key)
    return groups


def mock_rule_metrics(rows: list[dict], y_key: str) -> dict:
    """Baseline: predict 'reply/win' iff a mock/sample was attached."""
    usable = [r for r in rows if (r["has_mock"] or "").upper() in ("Y", "N") and r[y_key] is not None]
    n = len(usable)
    if not n:
        return {"n": 0, "accuracy": None, "brier": None, "brier_base": None}
    preds = [(1.0 if r["has_mock"].upper() == "Y" else 0.0, r[y_key]) for r in usable]
    hits = sum(1 for p, y in preds if int(p) == y)
    base = sum(y for _, y in preds) / n
    b = brier(preds)
    bb = base * (1 - base)
    return {"n": n, "accuracy": hits / n, "brier": b, "brier_base": bb,
            "skill": (1 - b / bb) if bb else None}


# ------------------------------------------------------------------- CSV access
class LedgerError(Exception):
    pass


def read_rows(path: Path) -> tuple[list[dict], list[str]]:
    """Return (parsed rows, problems). Parsed rows keep both the raw strings and _parsed values."""
    if not path.exists():
        return [], [f"ledger not found: {path}"]
    problems: list[str] = []
    rows: list[dict] = []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        if header != COLUMNS:
            missing = [c for c in COLUMNS if c not in header]
            extra = [c for c in header if c not in COLUMNS]
            problems.append(f"header mismatch: missing={missing} extra={extra} (order matters)")
            return [], problems
        seen: set[str] = set()
        for lineno, raw in enumerate(reader, start=2):
            row = {c: (raw.get(c) or "").strip() for c in COLUMNS}
            fid = row["forecast_id"]
            if not fid:
                problems.append(f"line {lineno}: empty forecast_id")
                continue
            if fid in seen:
                problems.append(f"line {lineno}: duplicate forecast_id {fid}")
            seen.add(fid)
            try:
                row["_created"] = parse_jst(row["created_at_jst"], "created_at_jst")
            except ValueError as e:
                problems.append(f"line {lineno} ({fid}): {e}")
                continue
            ok = True
            for col in ("p_reply_48h", "p_win_14d"):
                try:
                    v = float(row[col])
                except ValueError:
                    problems.append(f"line {lineno} ({fid}): {col} not a number: {row[col]!r}")
                    ok = False
                    continue
                if not 0.0 <= v <= 1.0:
                    problems.append(f"line {lineno} ({fid}): {col} outside [0,1]: {v}")
                    ok = False
                row["_" + col] = v
            if row["has_mock"].upper() not in ("Y", "N", ""):
                problems.append(f"line {lineno} ({fid}): has_mock must be Y/N, got {row['has_mock']!r}")
                ok = False
            for col in ("actual_replied_48h", "actual_won_14d"):
                v = row[col].upper()
                if v not in ("Y", "N", ""):
                    problems.append(f"line {lineno} ({fid}): {col} must be Y/N or empty, got {row[col]!r}")
                    ok = False
                    continue
                row["_" + col] = {"Y": 1, "N": 0, "": None}[v]
            if row["predicted_outcome"] and row["predicted_outcome"] not in PREDICTED_OUTCOMES:
                problems.append(f"line {lineno} ({fid}): predicted_outcome {row['predicted_outcome']!r} "
                                f"not one of {PREDICTED_OUTCOMES}")
                ok = False
            if row["resolved_at_jst"]:
                try:
                    parse_jst(row["resolved_at_jst"], "resolved_at_jst")
                except ValueError as e:
                    problems.append(f"line {lineno} ({fid}): {e}")
                    ok = False
            if ok:
                rows.append(row)
    return rows, problems


def write_rows(path: Path, rows: list[dict]) -> None:
    """Atomic rewrite of the ledger with the fixed column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".ledger-", suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS, quoting=csv.QUOTE_MINIMAL,
                               lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in COLUMNS})
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# ------------------------------------------------------------------- reporting
def due_rows(rows: list[dict], now: dt.datetime) -> tuple[list[dict], list[dict]]:
    due48, due14 = [], []
    for r in rows:
        age_h = (now - r["_created"]).total_seconds() / 3600
        if r["_actual_replied_48h"] is None and age_h >= DUE_H:
            due48.append({**r, "_age_h": age_h})
        if r["_actual_won_14d"] is None and age_h >= WIN_H:
            due14.append({**r, "_age_h": age_h})
    due48.sort(key=lambda r: r["_created"])
    due14.sort(key=lambda r: r["_created"])
    return due48, due14


def verdict(metrics: dict, mock: dict, label: str) -> str:
    """Human sentence following the #1562 claim rule (pre-registered, not adjustable)."""
    n = metrics["n"]
    if n < MIN_SAMPLE:
        return (f"{label}: 判定保留 (resolved n={n} < {MIN_SAMPLE}) — 数字は出すが『効く』とは言わない "
                f"(#1562 rule: {MIN_SAMPLE}件未満は主張しない)")
    if metrics["hit_rate"] is None:
        return f"{label}: 判定不能 (no resolved rows)"
    lo = metrics["wilson"][0]
    beats_majority = metrics["hit_rate"] > metrics["majority_accuracy"]
    mc = mock.get("accuracy")
    beats_mock = mc is None or metrics["hit_rate"] > mc
    if lo > 0.5 and beats_majority and beats_mock:
        return (f"{label}: 主張可 (n={n}, 的中率 {metrics['hit_rate']:.0%}, Wilson下限 {lo:.1%} > 50%, "
                f"多数派 {metrics['majority_accuracy']:.0%}・モック基準 {mc if mc is None else f'{mc:.0%}'} を上回る)")
    return (f"{label}: 主張できない (n={n}, 的中率 {metrics['hit_rate']:.0%}, Wilson下限 {lo:.1%}, "
            f"多数派 {metrics['majority_accuracy']:.0%}, モック基準 {mc if mc is None else f'{mc:.0%}'}) "
            f"— random/baseline と区別できない")


def build_summary(rows: list[dict], now: dt.datetime, ledger: Path, problems: list[str]) -> dict:
    reply = binary_metrics(rows, "_p_reply_48h", "_actual_replied_48h")
    win = binary_metrics(rows, "_p_win_14d", "_actual_won_14d")
    due48, due14 = due_rows(rows, now)
    return {
        "ledger": str(ledger),
        "generated_at_jst": fmt(now),
        "rows": len(rows),
        "problems": problems,
        "reply_48h": {
            **reply,
            "resolved": reply["n"],
            "pending_due": len(due48),
            "pending_not_due": sum(1 for r in rows if r["_actual_replied_48h"] is None) - len(due48),
            "calibration": calibration(rows, "_p_reply_48h", "_actual_replied_48h"),
            "by_mock": by_mock(rows, "_p_reply_48h", "_actual_replied_48h"),
            "mock_rule": mock_rule_metrics(rows, "_actual_replied_48h"),
            "verdict": verdict(reply, mock_rule_metrics(rows, "_actual_replied_48h"), "48h返信"),
        },
        "win_14d": {
            **win,
            "resolved": win["n"],
            "pending_due": len(due14),
            "calibration": calibration(rows, "_p_win_14d", "_actual_won_14d"),
            "by_mock": by_mock(rows, "_p_win_14d", "_actual_won_14d"),
            "mock_rule": mock_rule_metrics(rows, "_actual_won_14d"),
            "verdict": verdict(win, mock_rule_metrics(rows, "_actual_won_14d"), "14d受注"),
        },
        "platforms": sorted({r["platform"] for r in rows if r["platform"]}),
    }


def _pct(v, digits: int = 1) -> str:
    return "-" if v is None else f"{v * 100:.{digits}f}%"


def _num(v, digits: int = 3) -> str:
    return "-" if v is None else f"{v:.{digits}f}"


def _base_line(m: dict) -> str:
    if not m["n"]:
        return "    base rate (実測率): - (解決済み0)"
    return (f"    base rate (実測率): {_pct(m['base_rate'])}  ({m['positives']}/{m['n']} resolved rows)"
            f"   平均予測 {_num(m['mean_p'], 3)}")


def render_summary(s: dict) -> str:
    r, w = s["reply_48h"], s["win_14d"]
    out = [
        f"CLIENTWORK-EVAL {s['generated_at_jst']} JST — {s['ledger']}",
        f"rows logged: {s['rows']}   platforms: {', '.join(s['platforms']) or '-'}",
        "",
        f"[1] 48h返信  resolved {r['resolved']} / logged {s['rows']}"
        f"  (due未解決 {r['pending_due']}, 期限前 {max(0, r['pending_not_due'])})",
        _base_line(r),
        f"    的中率 (p_reply>=0.5 を『返信あり』と読む): {_pct(r['hit_rate'])}"
        f"  Wilson95 [{_pct(r['wilson'][0])}, {_pct(r['wilson'][1])}]",
        f"    Brier {_num(r['brier'])}   baseline(常に実測 base rate) {_num(r['brier_base'])}"
        f"   skill {_num(r['skill'])}  (1=完璧, 0=base rateと同じ, <0=悪い)",
        f"    多数派だけ当てる基準: {_pct(r['majority_accuracy'])}"
        f"   モック有無だけで当てる基準: {_pct(r['mock_rule'].get('accuracy'))}"
        f" (n={r['mock_rule'].get('n')})",
        "",
        f"[2] 14d受注   resolved {w['resolved']} / logged {s['rows']}   (due未解決 {w['pending_due']})",
        _base_line(w),
        f"    的中率 (p_win>=0.5): {_pct(w['hit_rate'])}"
        f"  Wilson95 [{_pct(w['wilson'][0])}, {_pct(w['wilson'][1])}]",
        f"    Brier {_num(w['brier'])}   baseline {_num(w['brier_base'])}   skill {_num(w['skill'])}",
        "",
        "[3] モック有無別 (48h返信)",
    ]
    for tag, label in (("Y", "mock有"), ("N", "mock無")):
        g = r["by_mock"][tag]
        out.append(f"    {label}: resolved {g['n']}  実測返信率 {_pct(g['base_rate'])}"
                   f"  平均予測 {_num(g['mean_p'])}  Brier {_num(g['brier'])}")
    out += ["", "[4] 較正 (48h返信, 予測ビン別)"]
    if r["calibration"]:
        for c in r["calibration"]:
            out.append(f"    p {c['bucket']}: n={c['n']}  平均予測 {_num(c['mean_p'])}  実測 {_pct(c['observed'])}")
    else:
        out.append("    解決済み0 — 較正は出せない")
    out += ["", "[5] 判定 (#1562 pre-registered rule)"]
    out.append("    " + r["verdict"])
    out.append("    " + w["verdict"])
    if s["problems"]:
        out += ["", f"[!] ledger problems ({len(s['problems'])}):"]
        out += [f"    {p}" for p in s["problems"][:20]]
    return "\n".join(out)


def render_due(d48: list[dict], d14: list[dict], now: dt.datetime) -> str:
    out = [f"CLIENTWORK-EVAL --check-due {fmt(now)} JST"]
    out.append(f"48h返信が未解決で期限超過: {len(d48)} 行")
    for r in d48:
        out.append(f"  {r['forecast_id']}  {r['platform']} {r['job_id']}  created {r['created_at_jst']}"
                   f"  age {r['_age_h']:.0f}h  {r['proposal_url']}")
    out.append(f"14d受注が未解決で期限超過: {len(d14)} 行")
    for r in d14:
        out.append(f"  {r['forecast_id']}  {r['platform']} {r['job_id']}  created {r['created_at_jst']}"
                   f"  age {r['_age_h']:.0f}h  {r['proposal_url']}")
    if d48 or d14:
        out.append("次の1件を実行: 実際の返信/受注を確認し "
                   "--resolve <forecast_id> --replied Y|N --won Y|N --evidence <URL/画面> で1行を閉じる"
                   "（予測列は書き換えない）")
    return "\n".join(out)


# ------------------------------------------------------------------- mutations
def next_id(rows: list[dict], now: dt.datetime) -> str:
    stem = f"CWF-{now.strftime('%Y%m%d-%H%M')}"
    existing = {r["forecast_id"] for r in rows}
    i = 1
    while f"{stem}-{i:02d}" in existing:
        i += 1
    return f"{stem}-{i:02d}"


def cmd_add(args, path: Path) -> int:
    rows, problems = read_rows(path)
    if problems and not path.exists():
        rows, problems = [], []
    elif problems:
        print("REFUSED: ledger is invalid; fix it before adding rows:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 3
    at = parse_jst(args.at) if args.at else now_jst()
    p_reply = float(args.p_reply)
    p_win = float(args.p_win)
    for name, v in (("p_reply_48h", p_reply), ("p_win_14d", p_win)):
        if not 0.0 <= v <= 1.0:
            print(f"REFUSED: {name} must be within [0,1], got {v}", file=sys.stderr)
            return 2
    if args.predicted_outcome not in PREDICTED_OUTCOMES:
        print(f"REFUSED: --predicted-outcome must be one of {PREDICTED_OUTCOMES}", file=sys.stderr)
        return 2
    if p_win >= 0.5 and args.predicted_outcome != "win":
        print("REFUSED: p_win_14d >= 0.5 but --predicted-outcome is not 'win'", file=sys.stderr)
        return 2
    if p_reply >= 0.5 and args.predicted_outcome == "no_reply":
        print("REFUSED: p_reply_48h >= 0.5 but --predicted-outcome is 'no_reply'", file=sys.stderr)
        return 2
    if p_win > p_reply:
        print("REFUSED: p_win_14d cannot exceed p_reply_48h (a win needs a reply)", file=sys.stderr)
        return 2
    if not (args.rationale or "").strip():
        print("REFUSED: --rationale is required (the one-line reason the forecast was made)", file=sys.stderr)
        return 2
    if (args.mock or "").upper() not in ("Y", "N"):
        print("REFUSED: --mock must be Y or N", file=sys.stderr)
        return 2
    row = {
        "forecast_id": next_id(rows, at),
        "created_at_jst": fmt(at),
        "platform": args.platform.strip(),
        "job_id": args.job_id.strip(),
        "proposal_url": args.url.strip(),
        "bid_amount": (args.bid or "").strip(),
        "has_mock": args.mock.upper(),
        "p_reply_48h": f"{p_reply:.2f}",
        "p_win_14d": f"{p_win:.2f}",
        "predicted_outcome": args.predicted_outcome,
        "rationale": " ".join(args.rationale.split()),
        "resolved_at_jst": "",
        "actual_replied_48h": "",
        "actual_won_14d": "",
        "source_evidence": "",
    }
    rows.append({**row, "_created": at, "_p_reply_48h": p_reply, "_p_win_14d": p_win,
                 "_actual_replied_48h": None, "_actual_won_14d": None})
    write_rows(path, rows)
    print(f"ADDED {row['forecast_id']}  {row['platform']} {row['job_id']}"
          f"  p_reply={row['p_reply_48h']} p_win={row['p_win_14d']}  created {row['created_at_jst']}")
    return 0


def cmd_resolve(args, path: Path) -> int:
    rows, problems = read_rows(path)
    if problems:
        print("REFUSED: ledger is invalid; fix it before resolving rows:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        return 3
    target = next((r for r in rows if r["forecast_id"] == args.resolve), None)
    if target is None:
        print(f"REFUSED: no row with forecast_id {args.resolve}", file=sys.stderr)
        return 2
    replied = (args.replied or "").upper()
    won = (args.won or "").upper() if args.won != "-" else ""
    if replied not in ("Y", "N"):
        print("REFUSED: --replied must be Y or N (use --won - while the 14d outcome is still open)",
              file=sys.stderr)
        return 2
    if won not in ("Y", "N", ""):
        print("REFUSED: --won must be Y, N, or - (still open)", file=sys.stderr)
        return 2
    if won == "Y" and replied != "Y":
        print("REFUSED: a win without a reply is not a valid outcome", file=sys.stderr)
        return 2
    if not (args.evidence or "").strip():
        print("REFUSED: --evidence is required (URL or screen where the result was read)", file=sys.stderr)
        return 2
    already = target["_actual_replied_48h"] is not None or target["_actual_won_14d"] is not None
    if already and not args.allow_refill:
        print(f"REFUSED: {args.resolve} is already resolved "
              f"(replied={target['actual_replied_48h'] or '-'} won={target['actual_won_14d'] or '-'} "
              f"at {target['resolved_at_jst'] or '-'}). Forecast rows are immutable and a row resolves once; "
              f"if the earlier fill was wrong, pass --allow-refill and say why in --evidence.", file=sys.stderr)
        return 2
    before = {c: target[c] for c in FORECAST_COLS}
    at = parse_jst(args.at) if args.at else now_jst()
    if at < target["_created"]:
        print("REFUSED: resolved_at is before created_at", file=sys.stderr)
        return 2
    target["resolved_at_jst"] = fmt(at)
    target["actual_replied_48h"] = replied
    target["actual_won_14d"] = won
    target["source_evidence"] = " ".join(args.evidence.split())
    target["_actual_replied_48h"] = {"Y": 1, "N": 0}.get(replied)
    target["_actual_won_14d"] = {"Y": 1, "N": 0}.get(won)
    for c in FORECAST_COLS:  # never touch the forecast
        assert target[c] == before[c], f"forecast column {c} changed"
    write_rows(path, rows)
    print(f"RESOLVED {args.resolve}: replied={replied} won={won or '-'} at {target['resolved_at_jst']}")
    if won == "":
        print("  14d outcome still open: run --resolve again once it is known (or --check-due will list it).")
    return 0


# ------------------------------------------------------------------------ main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Client Work forecast ledger: add / resolve / score proposals")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--summary", action="store_true")
    g.add_argument("--check-due", action="store_true")
    g.add_argument("--add", action="store_true")
    g.add_argument("--resolve", metavar="FORECAST_ID")
    ap.add_argument("--ledger", default=os.environ.get("CLIENTWORK_EVAL_LEDGER", str(DEFAULT_LEDGER)))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-if-due", action="store_true")
    ap.add_argument("--now", help="pin the clock, 'YYYY-MM-DD HH:MM' JST or ISO with offset")
    ap.add_argument("--at", help="timestamp for --add / --resolve (default now)")
    # --add
    ap.add_argument("--platform")
    ap.add_argument("--job-id")
    ap.add_argument("--url", default="")
    ap.add_argument("--bid", default="", help='currency + amount, e.g. "BRL 2400" / "JPY 8000"')
    ap.add_argument("--mock", help="Y/N: was a mock/sample/prototype attached to the proposal?")
    ap.add_argument("--p-reply", dest="p_reply")
    ap.add_argument("--p-win", dest="p_win")
    ap.add_argument("--predicted-outcome", dest="predicted_outcome", default="no_reply")
    ap.add_argument("--rationale", default="")
    # --resolve
    ap.add_argument("--replied", help="Y/N within 48h")
    ap.add_argument("--won", help="Y/N within 14d, or - while open")
    ap.add_argument("--evidence", default="")
    ap.add_argument("--allow-refill", action="store_true")
    args = ap.parse_args(argv)

    path = Path(args.ledger)
    now = parse_jst(args.now) if args.now else now_jst()

    if args.add:
        missing = [k for k in ("platform", "job_id", "p_reply", "p_win", "mock") if not getattr(args, k)]
        if missing:
            print(f"REFUSED: --add needs {', '.join('--' + m.replace('_', '-') for m in missing)}", file=sys.stderr)
            return 2
        return cmd_add(args, path)
    if args.resolve:
        return cmd_resolve(args, path)

    rows, problems = read_rows(path)
    if args.check_due:
        d48, d14 = due_rows(rows, now)
        if args.json:
            print(json.dumps({
                "generated_at_jst": fmt(now), "rows": len(rows), "problems": problems,
                "due_48h": [{"forecast_id": r["forecast_id"], "platform": r["platform"],
                             "job_id": r["job_id"], "created_at_jst": r["created_at_jst"],
                             "age_h": round(r["_age_h"]), "proposal_url": r["proposal_url"]} for r in d48],
                "due_14d": [{"forecast_id": r["forecast_id"], "platform": r["platform"],
                             "job_id": r["job_id"], "created_at_jst": r["created_at_jst"],
                             "age_h": round(r["_age_h"]), "proposal_url": r["proposal_url"]} for r in d14],
            }, ensure_ascii=False, indent=1))
        else:
            print(render_due(d48, d14, now))
        if problems:
            return 3
        return 4 if (args.fail_if_due and (d48 or d14)) else 0

    s = build_summary(rows, now, path, problems)
    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=1))
    else:
        print(render_summary(s))
    return 3 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
