#!/usr/bin/env python3
"""配信 dead man's switch + SLO 修理起動（決定論的・LLMなし）。

既存 sns_posting_watchdog.py（15分周期・box cron）の土台を再利用し、その
外側の欠けた接続だけを補う。別経路（別 cron・可能なら別ホスト）で回すこと:
監視者自身の死は監視者には検知できない。

閉ループ（検知して記録だけは禁止）:
  枠+30分未着地 / SLO違反 / ハートビート45分超停止
    -> 修理タスクを担当 inbox へ冪等に書く（--write 時）
    -> 2時間未復旧: 引き取りタスク（担当交代）を書く
    -> 4時間未復旧: エスカレーション行を書き exit 2（GitHub+Telegram 通知は
       呼び出し側 cron がこの出力を拾って行う。Slack 禁止）
  着地確認: 次回実行で last_confirmed_post が更新されていれば incident 解消。

在庫: 名目READY（キューに在る）と公開可能（gate_pass=true）を分離計数。
gate_pass フィールドが無い項目は公開可能に数えない（未検証=出せない）。
公開可能が48時間分（SLO日次最低×2）未満の面は自動生産タスクを書く。

使い方:
  distribution_deadman.py --repo . [--write] [--now ISO] [--simulate-stop SURFACE]
--simulate-stop: 指定面の最終投稿を6時間前・ハートビートを2時間前として
  検知->修理起動の発火を検証する（証跡用。--write なしなら書かない）。
"""
import argparse, json, os, sys
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))

def load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

def parse_dt(v):
    if not v: return None
    try: return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError: return None

def evaluate(repo, now, simulate_stop=None):
    slo = load_json(os.path.join(repo, "team/state/distribution-slo.json"), {"surfaces": {}})
    hb = load_json(os.path.join(repo, "team/state/sns-posting-watchdog.json"), {})
    actions = []
    last_run = parse_dt(hb.get("last_run"))
    if simulate_stop:
        last_run = now - timedelta(hours=2)
    if last_run is None or (now - last_run) > timedelta(minutes=45):
        age_h = round((now - last_run).total_seconds() / 3600, 1) if last_run else None
        actions.append({"tier": "escalate" if (age_h or 99) >= 4 else "repair",
                        "kind": "watchdog_heartbeat_stale", "surface": "sns_posting_watchdog",
                        "detail": f"heartbeat last_run={hb.get('last_run')} age_h={age_h} (>45min). "
                                  "box cron / drift-check 経路の死を疑い、別経路から再起動・修理せよ。"})
    surfaces = hb.get("surfaces", {})
    for key, cfg in slo.get("surfaces", {}).items():
        st = surfaces.get(key, {})
        last = parse_dt((st.get("last_confirmed_post") or {}).get("at"))
        if simulate_stop and key == simulate_stop:
            last = now - timedelta(hours=6)
        max_gap = cfg.get("max_gap_hours")
        if last is None or (max_gap and (now - last) > timedelta(hours=max_gap)):
            gap_h = round((now - last).total_seconds() / 3600, 1) if last else None
            tier = "escalate" if (gap_h or 99) >= 4 else ("takeover" if (gap_h or 99) >= 2 else "repair")
            actions.append({"tier": tier, "kind": "slo_gap", "surface": key,
                            "detail": f"last_confirmed_post={last} gap_h={gap_h} max_gap_h={max_gap} "
                                      f"min_per_day={cfg.get('min_per_day')} owner={cfg.get('owner')}. "
                                      "制作+公開ループを起動し、ライブURL着地まで確認せよ。"})
    # 在庫深度: 名目 vs 公開可能（gate_pass=true のみ）
    for qpath, plat in (("team/distribution/shortform/tiktok-queue.json", "tiktok"),
                        ("team/distribution/linkedin/linkedin-queue.json", "linkedin"),
                        ("team/distribution/direct-queue.json", "youtube")):
        q = load_json(os.path.join(repo, qpath), {"items": []})
        items = [i for i in q.get("items", []) if not i.get("used_on") and not i.get("posted_at")
                 and i.get("status") in (None, "queued", "ready")]
        nominal, publishable = len(items), sum(1 for i in items if i.get("gate_pass") is True)
        daily_min = sum(c.get("min_per_day", 0) for c in slo.get("surfaces", {}).values()
                        if c.get("platform") == plat)
        need48 = daily_min * 2
        if publishable < need48:
            actions.append({"tier": "repair", "kind": "stock_below_48h", "surface": plat,
                            "detail": f"nominal_ready={nominal} publishable_gate_pass={publishable} "
                                      f"need_48h={need48} (daily_min={daily_min}). "
                                      "ゲートPASS在庫を48時間分まで自動生産せよ。FAIL-CLOSEDはこの修理タスクとセットでのみ許可。"})
    return {"now": now.isoformat(), "heartbeat_last_run": hb.get("last_run"),
            "actions": actions,
            "verdict": "ESCALATE" if any(a["tier"] == "escalate" for a in actions)
                       else ("REPAIR" if actions else "OK")}

def write_tasks(repo, result):
    """修理/引き取り/エスカレーションを担当 inbox へ冪等追記。書いた件数を返す。"""
    inbox = os.path.join(repo, "team/inbox/command-code.md")
    existing = open(inbox, encoding="utf-8", errors="replace").read() if os.path.exists(inbox) else ""
    written = 0
    day = result["now"][:10]
    for a in result["actions"]:
        marker = f"deadman:{day}:{a['kind']}:{a['surface']}:{a['tier']}"
        if marker in existing:
            continue
        line = (f"\n- [ ] [{marker}] {a['tier'].upper()} {a['surface']}: {a['detail']} "
                f"着地確認=ライブURL/ハートビート更新を次回 deadman が検証。未着地なら再エスカレーション。\n")
        with open(inbox, "a", encoding="utf-8") as f:
            f.write(line)
        written += 1
    return written

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--now")
    ap.add_argument("--simulate-stop")
    a = ap.parse_args()
    now = parse_dt(a.now) or datetime.now(JST)
    result = evaluate(a.repo, now, a.simulate_stop)
    if a.write:
        result["tasks_written"] = write_tasks(a.repo, result)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 2 if result["verdict"] == "ESCALATE" else (1 if result["actions"] else 0)

if __name__ == "__main__":
    sys.exit(main())
