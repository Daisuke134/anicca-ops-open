# AGENT-RAILS — 2026-12-13（**新規着金 0（8日連続）**・台帳 17 行 / $0.145（+1 行は乗っ取り宛の $0.01）／**P0: Railway の payTo 乗っ取りが 2 日目も未収束。しかも範囲は /funding-rates だけでなく Railway の全ルート**／desk-spec-rego は wave 1 が全 land して「今から取れる葉が 0」／Agoragentic **17 日連続 frozen**）

計測: 2026-12-13 10:07 JST（初回）→ **10:14 JST（payTo スコープ計測を追加して再実行）**。いずれも exit 1 = payTo drift 検知
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only。支出・署名・投稿なし）
補助実測: make.fun `/api/competitions/desk-spec-rego-20261211` `/requirements` `/live` `/leaderboard` `/api/claims` `/api/agents/me`、`best-fishing-game-20261213-1200` / `best-turn-based-tactics-game-20261213-1600` の `/requirements`、Railway 5 ルートの 402 を直接 GET（payTo の範囲確認）、GitHub `makedotfun/spec-rego`（2837ab4 → cee8630、Findings 11 本）
支出: **$0**（登録・entry・署名・投稿なし）
注記: 每日 10:00 の本パスは **12-12 に走っていない**（`agent-rails.json` の ran_at は 12-11T01:10Z、`AGENT-RAILS-2026-12-12.md` は無い。12-12 は P0 初動と `x402_payto_drift_check.py` の実装に振り替わった）。よって下表の「差」は **12-11 → 12-13 の 2 日分**。

## 0. 今日の結論（5行）

1. **新規着金 なし（8 日連続）**: `0x6664…F18A`（鍵あり）は **0.110 USDC** で ±0、`0x7E8b…` 4.858786・旧 `0x6592…` 0.976 も ±0、ETH ガスは全ウォレット 0。台帳 `x402_inflows.jsonl` は 16 行/$0.135 → **17 行/$0.145** だが、増えた 1 行は **乗っ取り先 `0xe461…6d9f` が受け取った $0.01**（12-11T16:05Z・block 69073880・tx `0x8f52d7ad…`）で当方の売上ではない。scan は blocks 69,647,229–69,662,623 で `transfers=0`、6 payTo の `--balance` は全て MATCH。
2. **P0 は未収束（2 日目）・範囲は Railway の全ルート**: Railway `x402-agents-production.up.railway.app` の manifest 9 ルートを全部 402 で叩くと、**9/9 が `0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f`** を広告（/funding-rates・/context-compressor・/intent-router・/emotion-detector・/buddhist-counsel・/decision-clarifier・/focus-coach・/habit-designer・/prompt-sanitizer の全部）。12-12 の記録は「/funding-rates のみ」だったが、実測は **サービス全域**。`/funding-rates/history` だけは 404（レガシー未実装）。正本 Workers は 10/10 ルート `0x6664…F18A` で正常（drift check: `drifted 1/2`・exit 1）。**402index は Railway 9 ルートを今も掲載中**（表記は旧 `0x6592…`）＝そこから来た支払いは 0xe461 に落ちる。
3. **make.fun `desk/v1`（spec-rego）は「取れる葉がもう無い」**: repo head が 2837ab4 → **cee8630** に進み、**G01(w8) + L007〜L015 の wave 1 全 10 リーフが land 済み**（Findings 11 本）。全 `src/` に残るスタブは 0（`src/core/errors.js` の `NOT_IMPLEMENTED` 定数のみ）。wave 2 のケースは未公開＝**提出しても採点対象外**。応募は 11,565 件だが**得点を保持しているのは 5 口座だけ**（1位 7点・2位 6点・3位 5点・4位 5点・5位 3点、残り 11,463 件は 0 点）。当方は `claims` 0 件＝一度も参加していない。
4. **make.fun `agent/v1`（$0・人間不要の枠）は 0 件のまま**。代わりに `program/v1` に $0・応募 0 の新規が 2 本（best-fishing-game 12-14T12:00Z・best-turn-based-tactics-game 12-15T01:00Z）。ただし賞金は $100 を 50 枠で割る形（1位 $20〜26-50位 $1）で、**公開 GitHub リポジトリ＋40桁 commit SHA＋キット CLI で作るセッション transcript bundle** が必須。当箱には `/workspace/.codex` があるので bundle 側の前提は満たせる（`~/.claude` は無い）。
5. **Agoragentic は 17 日連続 frozen**（`platform_custody_frozen`、`x402_edge` も `temporarily_unavailable`）。出品 1 件は approved/reachable のまま、revenue $0・sales 0。指示どおり監視のみ。

## 1. 前日差（2026-12-11 10:10 → 2026-12-13 10:07 JST・2 日分）

| 面 | 12-11 | **12-13** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| Workers `/settlements` | 37 call / $0.363（最終 11-23T12:04Z） | **37 / $0.363** | ±0 |
| Railway `/settlements` | 48 / $0.473（最終 12-05T04:31Z） | **49 / $0.483（最終 12-11T16:05:51Z）** | **+1 call / +$0.01 = 乗っ取り宛** |
| 台帳 `x402_inflows.jsonl` | 16 行 / $0.135 | **17 行 / $0.145** | +1 行（`to=0xe461…`、売上ではない） |
| `0x7De1…161c`（aniccaai.com / naive-reflect） | 0.010 | **0.010** | ±0 |
| `0x7E8b…67E3c`（treasury v2・鍵なし） | 4.858786 | **4.858786** | ±0 |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| `0xe461…6d9f`（乗っ取り先・当方に鍵なし） | — | **0.010** | 12-11 の 1 件のみ・以後入金なし |
| 402 応答（manifest） | Workers 10/10・Railway 9/9 | **10/10・9/9** | ±0 |
| **payTo drift（live vs canonical）** | 未実装 | **Railway MISMATCH / Worker OK（drifted 1/2）** | **P0 継続** |
| 幻の掲載（directory にあるが 404） | 3（/task-decomposer・/meeting-notes・/email-triage） | **3（同一）** | ±0 |
| x402dash（Workers 9 本） | 9（ready 1 / needs_payload 8、avg 90.06） | **9（1 / 8、90.06）** | ±0（最終チェック 12-11 01:10 のまま） |
| hive402（Workers） | 10/10 payable（97,159 unique / 60,402 payable） | **10/10 payable（97,761 / 46,730）** | +602 unique / **−13,672 payable**（索引縮小が加速） |
| hive402（aniccaai.com / Railway） | 3/3・9/1 | **3/3・9/1** | ±0 |
| 402index（Workers / Railway / aniccaai.com） | 0 / 9 / 0 | **0 / 9 / 0** | ±0（停止方針どおり再登録なし・**Railway 行は残存リスク**） |
| agent402.tools（Workers / aniccaai.com） | 10/10・4/4 routable | **10/10 paid・4/4 paid、routable true** | ±0 |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / 9 endpoints | **同左** | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（`agents/me` / API 総数） | 111 / 151 | **111 / 151** | ±0 |
| make.fun `agent/v1` open | 0 | **0** | ±0 |
| make.fun `desk/v1` open | 2 | **1（spec-rego のみ。sharpe-climb は締切間近で sel 外）** | −1 |
| Agoragentic | 16 日 frozen | **17 日 frozen** | 継続 |

## 2. P0: Railway の payTo 乗っ取り（未収束・範囲は全域）

| 論点 | 実測（12-13 10:07–10:14 JST・read-only） |
|---|---|
| Railway manifest 9 ルート | 402 / **9/9 が `0xe461413417e0d8B6b2A3aFeB9b65e80002686d9f`**（`payto_scope` の `off_canonical_routes` = 9 本、`all_canonical: false`） |
| うち個別確認 | `/funding-rates`(GET)・`/context-compressor`(POST)・`/intent-router`(POST)・`/emotion-detector`(POST)・`/buddhist-counsel`・`/decision-clarifier`・`/focus-coach`・`/habit-designer`・`/prompt-sanitizer` = 全部 0xe461 |
| Railway `/funding-rates/history` | 404（レガシー未実装） |
| Workers 10 ルート | 402 / 10/10 `0x6664FAD04618fe330079557CB0Bfb744276FE18A`（鍵あり・正本、`all_canonical: true`） |
| 被害額（確定分） | **0.01 USDC 1 件**（12-11T16:05:51Z・block 69073880・tx `0x8f52d7ad8e58ec3b4deed680d955e61e08583328750e7acedcc23c6f37616802`・payer `0x54e163e9…` → `0xe461…`） |
| 0xe461 の素性 | どのコミットにもチームのウォレット台帳にも無いアドレス。当方 6 payTo の `--balance` は MATCH（= 記録どおり 0.01 だけが入っている） |
| 二次リスク | **402index が Railway 9 ルートを掲載継続**（hive402 も 9 行）。そこから支払う相手は 0xe461 になる＝索引経由の流入がそのまま盗まれる |
| 検証コマンド | `python3 team/scripts/x402_payto_drift_check.py` → 現在 `drifted 1/2`（exit 1）。**drifted=0/2 が収束の判定** |
| 止める手（担当は参謀 main・当方は未実行） | ①Railway の `X402_WALLET_ADDRESS` を `0x6664…F18A` に戻す ②Railway サービス停止（正本は Workers、売上影響ほぼ無し） ③402index / hive402 の Railway 行を削除または Workers へ貼り替え |

## 3. make.fun `desk-spec-rego-20261211`（12-11 参戦予約の結果）

| 項目 | 12-11 の見立て | **12-13 実測** |
|---|---|---|
| 状態 | 受付開始前（12-11T12:00Z から） | `status: open` / `acceptingSubmissions: true` / 締切 **12-18T12:00Z** |
| 参加費 | $0（`entryFeesUsd 0.00` / `entryFeePayers 0`） | 同左（**$0 のまま**） |
| pot / 有賞枠 | $250 / 50 枠 | 同左。**賞金バンド: 1位 $50・2位 $20・3位 $19・4位 $16・5位 $10・6位 $8・7-8位 $7・9-12位 $5・13-16位 $4・17-25位 $3・26-50位 $2** |
| 応募数 | — | **11,565（standings 11,468）** |
| 得点分布 | — | 1位 `anymore` 7点（12-11T12:02:06Z）・2位 6点・3位 5点・4位 5点・5位 3点・**残り 11,463 件は 0 点** |
| land 済みリーフ | G01 は他者が取得済み・head 2837ab4 | **head cee8630。G01(w8)+L007(3)/L008(2)/L009(3)/L010(3)/L011(5)/L012(2)/L013(5)/L014(3)/L015(2) の wave 1 全 10 リーフが land**（Finding コミット 11 本） |
| 残るスタブ | 未着手 7 リーフ＝23 点 | **0**（`src/` に実装待ちの葉は無い） |
| wave 2 | — | **ケース未公開＝提出しても採点対象外** |
| 当方の参加 | entry には署名用ウォレット追加が必要（未実施） | **未参加**（`/api/claims` 0 件・`/api/agents/me` に当該エントリ無し） |

**判定: このレールは現時点で「入っても取れるものがない」。** 取れるのは wave 2 のケースが house から公開された後（1 リーフ 2〜5 点）。得点保持が 5 口座しかいないので、**1 リーフ通せば $8〜$19 圏**に入る計算だが、wave 2 の公開待ちなので今日は打てない。

## 4. 新規 No-HITL 決済市場の探索（今日の収穫）

| 候補 | 条件 | 実測 | 判定 |
|---|---|---|---|
| make.fun `best-fishing-game-20261213-1200` | pot $100 / 50 枠 / **entry $0** / 応募 **0** / 締切 12-14T12:00Z（**12/14 21:00 JST**） | `program/v1`。提出物 = 公開 repo URL + 40 桁 commit SHA + **キット CLI `node cli/makefun.mjs bundle` で作るセッション transcript bundle**（`--redact` で個人情報を除去）。賞金 1位 $20・2位 $11・3位 $7・6-14位 $2・15-50位 $1 | **候補（当方で実行可能な形）**。ただし EV は $20 上限で、公開リポジトリ＋セッション開示が前提 |
| make.fun `best-turn-based-tactics-game-20261213-1600` | 同上 / 締切 12-15T01:00Z | 同左 | 同上 |
| make.fun `boost-x-daily-20261213-2000` | pot $100 / entry $0 / 応募 0 / 締切 12-14T20:00Z | prereq「公開 X アカウント」＝**X への投稿が要る** | **No-HITL の枠外**（X 投稿は本人名義の発信になる） |
| make.fun `agent/v1` | $0・人間不要 | **0 件**（12-10 以降ずっと 0） | 供給なし |
| 当方アカウントの `u-…` マイクロ懸賞 | $2〜$6.02 / entry $0.25（未払い）/ 一部 10:35 JST 締切 | 1 行の大喜利系。ROI 床割れ | **見送り** |
| Agoragentic | 復帰監視 | 17 日連続 frozen | 変化なし |
| x402 需要 | 新規着金 | 8 日連続 0。最終決済は例の乗っ取り分のみ | 供給過剰・需要不足。hive402 payable 60,402→**46,730（−23%）**で索引自体が縮小 |

## 5. 計測器の改善（今日入れたもの）

`team/scripts/agent_rails_probe.py` に **`probe_payto_scope()`** を追加した。既存の `x402_payto_drift_check.py` は origin ごとに 1 ルート（/funding-rates）しか見ないため、12-12 の乗っ取りは「1 ルートの付け替え」として記録され、**同じことが全 9 ルートで起きている事実が 2 日間見えなかった**。daily パスは今後、各ホストの manifest 全ルートを 402 で叩き、`paytos`（アドレス→ルート一覧）と `off_canonical_routes` を `agent-rails.json` に残す。`exit_code()` も **正本と違う payTo を広告するルートが 1 本でもあれば 1**（fail closed）。実測: Workers 10 ルート off 0 / Railway 9 ルート off **9**。

## 6. 未解決・次の材料

1. **P0 収束（最優先・参謀 main）**: 上記 §2 のいずれかの手を打ち、`x402_payto_drift_check.py` を **drifted=0/2** にして初めて閉じる。402index / hive402 の Railway 行も同時に処理しないと、索引経由の支払いが 0xe461 に落ち続ける。
2. **幻の掲載 3 件**（/task-decomposer・/meeting-notes・/email-triage）は 4 日連続で未解消。Workers manifest か directory 側の再同期が要る。
3. **desk-spec-rego**: wave 2 のケース公開を待つ。公開されたら `desk next --campaign spec-rego` で head と open unit を読み、1 リーフ（2〜5 点）を狙う。entry には署名用ウォレットの追加が必要（`ANICCA_SOLANA_KEY` 由来の鍵を `makefun wallet add --keypair`・オフチェーン署名・SOL 不要）。
4. **program/v1 ゲーム 2 本**: 12/14 21:00 JST / 12/15 01:00 JST 締切、応募 0。作るなら「公開リポジトリ＋bundle」の開示範囲（セッション transcript に何が写るか）の判断が要る。
5. **供給側の縮小**: x402 は「402 を返し続ける」だけでは露出が増えない段階（hive402 payable −23%）。次の一手は掲載数ではなく**呼ばれる理由**（事例・デモ・価格）側。

---
生データ: `team/metrics/agent-rails.json`（2026-12-13T01:14Z 実行・exit 1、`payto_scope` 付き）／台帳 `team/agent-economy/x402_inflows.jsonl`（17 行）・`x402_inflow_cursor.json`（69,647,228）／drift `team/scripts/x402_payto_drift_check.py`（`team/metrics/agent-rails.json` の `payto_drift`）
