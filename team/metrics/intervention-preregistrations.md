# 介入予測 事前登録台帳（intervention preregistrations）

投稿・対外行動の前に、代替案比較→人口ツイン予測→最良案選択をここへ事前登録する。
形式は `team/scripts/intervention_ledger.py` のスキーマ（検証: `--check`）。
予測は公開前に固定し、後から書き換えない（訂正は新 intervention_id）。
公開されたら、公開ジョブが同じ行を posts-ledger へ移し（published_at を実公開時刻に確定）、
+24h で同じ intervention_id の追記行に actual_* / diff / next を埋める。
未公開の行は接続率watchdog（`team/scripts/sim_gate_watchdog.py`）の分母（公開済み行動）に入らない。
sim_gate PASS 行は `team/metrics/SIM-GATE-LEDGER.jsonl`（action_id = intervention_id）。

## 2026-12-13 最初の閉ループ実走（IG @anicca.en 次の新規枠）

- intervention_id: int-20261213-instagram-anicca.en-2100-01 | surface: instagram/anicca.en | who: EN夜間反芻層（S1夜宣言/S2不安反芻） | moment: 23時就寝前スクロール、今日の失敗を再生している瞬間 | dukkha: 今日の失敗・会話の再生への執着（obsession） | winner: https://www.instagram.com/p/DcTGanfBAhn/ | simulation_id: sim-20261213-01 | alternatives: A案A13型マスコット中心Repeat3回+yesコメントCTA/予測like536.3per10k; B案A14型日付フック保存宣言カルーセル/予測like502.9per10k; C案A15型宣言1文ロック画面CTA/予測like480.3per10k | selection_reason: 人口ツイン2000エージェント順位A>B>C、Aがlike/save/share/comment/dl全指標1位 | pred_registered_at: 2026-12-13T12:10:00+09:00 | published_at: 2026-12-14T21:00:00+09:00 | pred_views_24h: 300 | pred_saves_24h: 6 | pred_dl_conv_24h: 0.00143 | actual_views_24h: | actual_saves_24h: | actual_dl_24h: | diff: | next: マスコット中心素材の制作→投稿方向ゲート通過後にのみ予約。published_atは計画枠であり未予約・未公開（FAIL-CLOSED）。+24h実測でactual行を追記しpopulation_twin.py diffを実行
