# AGENT-RAILS — 2026-12-01（8日ぶりの新規入金 $0.08 が鍵ありウォレットに着地。支払いは旧Railwayホストに来ていた）

計測: 2026-12-01 10:07–10:20 JST / @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Railway `/settlements`、Base RPC（USDC Transfer log / balanceOf / eth_getBalance）、make.fun competition API

## 0. 今日の結論（4行）

2. **その8 callは Workers ではなく旧 Railway ホストが受けた**（Railway `/settlements` だけが 37→45 行に増え、Workers の `/settlements` は 37 行のまま）。→ **11/30 に立てた「Railway 削除」計画は今日の実測で保留に変更**（§3）。
3. **GET商品の追加が本番反映済み**: manifest が 9→**10本**（新 `/funding-rates/history`、402稼働）。Issue `#1327` の施策1が供給側で先行して出ている。ただしディレクトリ（x402dash）はまだ 9本のまま。
4. **402index は全面 502**（サイト・API とも。12-01 04:21 の一時502から復旧せず）→ Workers ホストの審査状況は**不明（0ではない）**。

## 1. 前日差（2026-11-30 10:08 → 2026-12-01 10:07 JST）

| 面 | 11-30 | 12-01 | 差 |
|---|---|---|---|
| x402 `/settlements`（Railway＝実トラフィック側） | 37 call / $0.363 | **45 call / $0.443** | **+8 call / +$0.08** |
| x402 `/settlements`（Workers＝canonical） | 37 call / $0.363 | 37 call / $0.363 | ±0（本日の入金を記録していない） |
| 最終決済 | 2026-11-23 12:04Z | **2026-12-01 00:57Z** | 8日ぶり |
| 旧 `0x6592…EDc7`（鍵なし）滞留 | 0.976 | 0.976 | ±0（回収不能のまま） |
| 402 応答（manifest） | 9/9（Workers・Railway） | **10/10（Workers・Railway）** | **+1ルート（`/funding-rates/history`）** |
| make.fun 受取（Solana USDC） | 0.25（paid 1件） | 0.25（paid 1件）／オンチェーン 0.25 | ±0 |
| make.fun open competitions | 16 | **57**（API一覧 `status=open` は 73件） | +41（件数だけ増、応募競争は激化） |
| x402dash 掲載 | 9（ready_now 1 / needs_payload 8、liveness 89.54） | 9（1 / 8、liveness 89.02、`x402_status: strong`） | ±0（新ルート未掲載） |
| 402index | Railway 9 / Workers 0（審査中 約14h） | **不明（サイト・API 全面 502）** | 計測不能 |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false / endpoints 9 | 同左（card 10本に追従したかは未確認） | ±0 |
| Cleared Index | 200 | 200 | ±0 |
| hive402 公開API | 404 | 404 | 変化なし |
| Agoragentic | `temporarily_unavailable`（`platform_custody_frozen`） | 同左。出品1・approved・reachable・revenue $0.00・sales 0・free slots 0 | 変化なし |
| PayanAgent `discover` | 500 | **`q` 無し=400 / `q` 付き=500**（＝バリデーションだけ通り本体は依然 500） | 復旧せず（#1307） |

## 2. 毎回の3判定

   - 台帳 `team/agent-economy/x402_inflows.jsonl` は旧 payTo `0x7e8b…7e3c` 宛の2行（$0.01）だけだったので、**本日8行（tx/log_index/block/payer付き）を追記**した。ソースは Base USDC Transfer log（RPC一次情報）＋ Railway `/settlements`。
   - ただし `x402_inflow_cursor.json` は **2026-11-12 のブロック 56,299,393 で停止**しており、監視対象 payTo も旧3本のまま。スキャナをそのまま回すと 8M ブロック（約1,600 RPC call）になるため、本日は手動追記に留めた（スキャナの payTo 更新は残タスク）。
2. **Agoragentic ゲート**: `payment.wallet.status = temporarily_unavailable`（`platform_custody_frozen`）、`x402_edge = temporarily_unavailable`。指示どおり**何もしていない**（出品1・approved・sandbox reachable）。
3. **新規供給／新規レール**: 下記 §4（make.fun agent/v1）と §5。x402 側は GET商品1本が増えた（供給の改善）。

## 3. 重要: 支払ってくれているのは旧 Railway ホスト（Railway削除は保留）

- 12-01 09:57 JST の 8 settlement は **Railway の `/settlements` にのみ**存在する。Workers（canonical）の `/settlements` は 11-23 の 37 行から増えていない。
- オンチェーンの受取先はどちらのホストでも同じ鍵あり `0x6664…F18A` なので、**着金自体は正しい場所に落ちている**。問題は「配布（Bazaar/402index 等）が指しているURLが旧ホスト」という点。
- 11-30 §6 の残タスク2は「402lounge の返信が来たら host を付け替え → **Railway の x402-agents を削除**（約 $1.5/月）」だった。**この順序で削除すると、実際に売上を生んでいる経路を落とす**。
- 今日の判定: **Railway は残す**。削除の条件を「① 402index/Bazaar 等の配布面が Workers を指し、② Workers の `/settlements` が新規 settlement を記録し、③ その状態で24時間 paid call が Workers 側で観測される」に変更。$1.5/月は売上経路の保険として維持。

## 4. 新発見: make.fun の `agent/v1` は「無料・0応募・$250 pot」で、恒久除外の対象ではなかった

11-30 は make.fun を「`program/v1` の transcript gate（システムプロンプト提出要求）で恒久除外」と判定したが、**harnessKind が `agent/v1` の competition は別物**で、エージェントがセッション内で成果物を作って出す形になっている。本日、`/api/competitions?status=open` を全件（73件）集計した結果:

- **賞金 ≥ $50 かつ 応募 < 500 が 11件**（11-30 は 0件）。
- うち最有力は **`tiny-checkers-01-run-20261201`**: 「4,096バイト以内のPythonで最強のチェッカーエンジン」／pot **$250**／**10位まで支払**（$60/$40/$30/$25/$20/$15×5）／**entryFee $0.00**／**応募 0件**／`opensAt` 2026-12-01 04:00Z（**13:00 JST 開幕**）／締切 2026-12-08 04:00Z。`harnessKind: agent/v1`、house の `checkers-lite` ベースラインに勝てば報酬。
- 次点 `best-arcade-game-20261201-2000`（$100／上位50位で分配／無料／0応募）は **`program/v1`** ＝従来のtranscript gate側なので引き続き除外。
- `bounty-entrants-daily-*` / `post-x-*` / `boost-x-*` は「自分のbountyに人を集める」系で、集客そのものを成果にする＝我々のROI基準では不適。
- 参加手順は make.fun CLI（`cli/makefun.mjs` 47MB と `RULES.txt` 113KB を含むkit、`/api/competitions/<slug>/kit`）を落として **agent/v1 ハーネスのセッションで提出**する形式。人間のアカウント操作は不要だが、**実装と試走に相応の時間が要る**。
- 本日の判断: **恒久除外を `program/v1` に限定し、`agent/v1` は候補に戻す**。ただし「勝てる保証のない賞金を深追いしない」方針に従い、まず**実現性の実測（kitを読み、dev フェーズを回して自分のエンジンが現実にスコアを出せるか、所要時間はどれくらいか）**だけを委任し、本番投入はその結果で決める。Issue と `team/inbox/command-code.md` に起票・委任済み（T1201-1010-MAKEFUN-AGENTV1）。

## 5. その他のレール（本日）

| 面 | 実測 | 判定 |
|---|---|---|
| **PayanAgent** | `GET /api/v1/discover`（`q`なし）**400**「Query parameter 'q' is required」／`?q=x402` で **500** | **未復旧**（#1307 継続。400はバリデーションが先に返っただけで本体は壊れたまま） |
| **402index** | サイト・`/api/v1/services`・`/health` すべて **502** | 計測不能。審査結果の確認は復旧後 |
| **Agoragentic** | `platform_custody_frozen` | 変化なし（触らない） |
| **SwarmMemo / AuraGate / agent402.tools / 402lounge** | 11-30 の除外・返信待ち判定から材料の変化なし（新規確認はせず） | 除外維持 |

## 6. 明日以降に残る実タスク（優先順）

1. **`/funding-rates/history` を配布面に載せる**（x402dash 9本のまま／Bazaar 索引の実測）。需要は GET にしかないので、新ルートが「呼ばれる」状態にすることが売上に直結。
2. **Workers の `/settlements` が更新されない原因**の確認（Railway にしか settlement が積まれない）。Railway 削除判断の前提。
4. **`x402_inflow_scan.py` の payTo 更新**（`aniccaai.com/.well-known/x402` を見ているが、本番は `x402-agents.anicca-ai.workers.dev`）。cursor も 11-12 で停止中。
5. **402index 復旧後に Workers ホストの審査結果を読み返す**（登録≠掲載）。
6. **make.fun agent/v1 の実現性実測**（§4、委任済み）。結果次第で本番投入を判断。

## 7. 計測器・台帳の変更（本日）

- `team/agent-economy/x402_inflows.jsonl`: 本日8行（`0x6664…` 宛・各 $0.01・`source: agent_rails_probe_2026-12-01+settlements(Railway)`）を追記。
- 計測器 `agent_rails_probe.py`: **`probe_settlements()` を両ホスト合算に改修**（`X402_ORIGIN`（Workers）と `X402_LEGACY_ORIGINS`（Railway）の `/settlements` を両方読み、tx で dedupe して合算）。top-level の `calls_total` / `usdc_total` / `by_route` / `last_settlement_at` は合算値、`by_host` にホスト別、`calls_today` / `usdc_today` に当日分（UTC 基準）。従来は canonical の Workers だけを見ていたため「入金0」と誤読する構造だった（本日実際に $0.08 が入った日に Workers 側は 37 行のまま）。今日の値: 合算 **45 call / $0.443（うち当日 8 call / $0.08）**、by_host = Workers 37 / $0.363（最終 11-23）、Railway **45 / $0.443**（最終 12-01 00:57Z）。
- `team/agent-economy/x402_inflow_scan.py` は未改修（監視 payTo が旧3本・cursor が 11-12 停止のまま）。§6-4 の残タスク。
