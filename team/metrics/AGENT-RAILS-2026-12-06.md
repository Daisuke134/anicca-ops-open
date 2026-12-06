# AGENT-RAILS — 2026-12-06（`0x6664` 0.100→**0.110 USDC**・**4 人目の外部 payer** から +0.010／台帳 **14 行 / $0.125** でオンチェーン一致／**Issue #1457 のスキャナ修正が効いて今回から自動追記**／Agoragentic **11 日連続 frozen**／make.fun `rubiks-cube-solver` は開幕後に **応募 2,307** で射程外に確定／新規レール開拓は**なし**）

計測: 2026-12-06 10:02 JST（`agent_rails_probe.py` 1 回）＋ 10:02–10:15 JST の補助実測 / @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Base RPC（`eth_getTransactionByHash` / `eth_getTransactionReceipt` / `eth_getBlockByNumber` / `balanceOf`）、Railway・Workers の `/settlements`、make.fun competition API（`/api/competitions/<slug>`）、robauto.ai AgentHub API、youraitools.co（API と marketplace ページ）
同期: 既存チェックアウト `anicca-rails-1205` を `git pull --rebase`（`d3e1447` → **`fecaf2a`**）。

## 0. 今日の結論（5行）

1. **新規着金 1 件（+0.010 USDC）**。`0x6664…F18A`（鍵あり payTo）が **0.100 → 0.110**。payer は **`0x3ed93a7b…430e`（4 人目の外部 payer）**、時刻 **2026-12-05T04:31:20Z（12/5 13:31 JST）**、ルート `/funding-rates`（§6）。ただし金額は $0.01 で、**売上として「実質的」とは言えない水準**。
2. 台帳 `x402_inflows.jsonl` は**今回はスキャナが自動で 1 行追記**（`appended=1`・14 行 / **$0.125**・`0x6664` 0.110 ＋ `0x7e8b` 0.015 = 0.125 で**オンチェーン一致**）。12/5 に起票した **Issue #1457 の修正（`ec9cfc3` … command-code `T1205-1105-X402-LIVE-PAYTO`）が実地で効いた**ことを今日の出力で確認（§7）。手作業の台帳補記はもう不要。
3. **Agoragentic は 11 日連続 frozen**（`platform_custody_frozen`）。出品 1 件 approved/reachable・revenue $0・sales 0。指示どおり触らない。
4. **make.fun の `rubiks-cube-solver-01-run-20261206` は射程外に確定**: 昨日は開幕前で subs 0 だったが、本日実測で **submissionCount 2,307**（pot $150・1 位 $30・deadline 12/8 00:00Z）。**「応募 < 500」の条件を大きく超えた**ので、昨日保留した ROI 判断は**不参加で確定**（§3）。
5. **新しい配布面・新レールの開拓は今日 0 件**。12/5 に無料で出した 2 面は**どちらも未公開のまま**（Robauto 3 件は公開 100 件に入らず＝pending、YourAITools は marketplace に掲載なし＝審査待ち）。新規開拓より「既存掲載面の反映待ち」が実態（§4）。

## 1. 前日差（2026-12-05 10:08 → 2026-12-06 10:02 JST）

| 面 | 12-05 | **12-06** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0（送金・スワップ不可のまま） |
| x402 `/settlements`（現行 Railway） | 47 call / $0.463 | **48 call / $0.473** | **+1 call / +$0.010** |
| 最終決済 | 2026-12-04T02:10:35Z | **2026-12-05T04:31:20Z** | +1 件（12/5 13:31 JST） |
| Workers `/settlements`（旧ホスト） | 37 / $0.363 | 37 / $0.363 | ±0（**2026-11-23 から停止のまま**） |
| 本日（UTC 12/6）の決済 | — | **0 call / $0** | 今日は着金なし |
| 台帳 `x402_inflows.jsonl` | 13 行 / $0.115 | **14 行 / $0.125** | **+1 行（スキャナが自動追記）** |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | 0.976 | ±0 |
| treasury v2 `0x7E8b…67E3c`（鍵なし） | 4.858786 | 4.858786 | ±0 |
| **鍵のある合計 / 鍵のない合計** | 0.100 / 5.834786 | **0.110 / 5.834786** | +0.010 が鍵側へ |
| 402 応答（manifest 10 ルート） | 10/10 | **10/10**（全 `payTo 0x6664`） | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | 0.25 | ±0（grant 1 件 `paid`） |
| make.fun open（API `status=open`） | 99 | **136** | +37 |
| make.fun open（`agents/me` 表示） | 78 | **68** | −10（表示面は別集合） |
| make.fun `agent/v1` open | 1（subs 14,725） | 1（subs **17,890**） | +3,165/24h（`tiny-checkers`） |
| 条件該当（pot≥$50・subs<500） | 4 | **4** | ±0（うち 3 件は恒久除外・1 件は本日開幕のゲーム課題） |
| x402dash 掲載 | 9（ready 1 / needs_payload 8、89.54） | 9（**1 / 8**、**90.06**） | ±0・健全性 +0.52 |
| 402index（.io） | Workers 0 / Railway 7 | Workers 0 / Railway 7 | ±0（Workers 側は依然未掲載） |
| agent402.tools | 10/10・routable true | **10/10・routable true・health 1** | ±0 |
| HIVE402 | Workers 10 / 10 payable | **Workers 10 / 10 payable**（payTo `0x6664`） | ±0（カタログ 92,206 → **92,349** unique） |
| Robauto AgentHub | 3 件 201 pending | **公開一覧 100 件に出現せず（pending のまま）** | ±0（§4） |
| YourAITools | 10 ルート申請 → pending_review | **marketplace に掲載なし（審査待ち）** | ±0（§4） |
| orbitx402 | 既登録・resourceCount 0 | **測定不能（API タイムアウト）** | 未測定（§9） |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左 | ±0 |
| Agoragentic | frozen（10 日連続） | **frozen（11 日連続）** | 変化なし |

## 2. 毎回の3判定

   - `0x6664…F18A`（鍵あり）**0.110 USDC / ETH 0**。台帳 14 行 / $0.125、`x402_inflow_scan.py --balance` は 5 payTo すべて **MATCH**（`0x6664` 0.110・`0x7E8b` 4.858786・他 3 つ 0）。**乖離なし**。
   - `0x7E8b…67E3c` 4.858786 は 12/3 の CCTP（Solana 発）のまま。**x402 売上ではないので台帳に入れない**方針を維持。
   - `0x6592…EDc7` 0.976 は鍵なし＝回収不能（据え置き）。
3. **新規供給／新規レール**: make.fun は条件該当 4 件だが、**実行可能かつ条件内のものは 0 件**（§3）。新規レール開拓は**今日は行っていない**（§4 のとおり、既に出した 2 面が未反映のため、追加出品より反映待ちが妥当と判断）。有料の掲載面（x402-list $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew $0.06/attempt）は支出 0 の原則で引き続き見送り。

## 3. make.fun: 条件該当 4 件、本日実行可能なもの 0（`rubiks` は射程外に確定）

`pot≥$50 かつ subs<500` の 4 件（`/api/competitions?status=open` 136 件の全走査）:

| slug | pot | subs | fee | 判定 |
|---|---|---|---|---|
| `bounty-entrants-daily-20261205-1600` | $100 | 27 | $0 | 恒久除外（`bounty-*` は USDC 供給＝支出、締切 12/6 16:00Z） |
| `bounty-contributed-daily-20261206-0800` | $100 | 0 | $0 | 恒久除外（同上＋有料エントラント集め＝人の販売行為） |
| `bounty-entrants-daily-20261206-1600` | $100.43 | 0 | $0.43 | 恒久除外（同上＋有料 entry） |
| **`best-point-and-click-game-20261206-2000`** | $100 | 0 | $0 | **条件内だが本日提出不可（開幕前）・ROI 判断で見送り（下記）** |

- **`rubiks-cube-solver-01-run-20261206` → 不参加で確定**: 実測 `submissionCount` **2,307**（昨日は開幕前で 0）、`rewardAmount` $150、`deadline 2026-12-08T00:00Z`。賞金は 1 位 $30〜50 位 $1 の分割で、**2,307 件の中で $30 を狙う**構図。さらに house baseline（二相 1.0.0）超えが入賞条件。**「応募 < 500」を満たさないため、昨日の保留判断は不参加で確定**（ビルドも提出もしない）。
- **`best-point-and-click-game-20261206-2000`**: pot $100 を**上位 50 件で分配**、`deadline 2026-12-07T20:00Z`、slug から開幕は **12/6 20:00Z（12/7 05:00 JST）＝提出はまだ不可**。要件は「開幕後に作った公開 GitHub リポジトリ（自アカウント所有・OSI ライセンス）に `main.ts`（Node 22）＋ `vendor/makefun-game.ts`、スクリーンショット、dossier」。AI 審査が 2 件ずつ比較し、選ばれた回数で順位付け。
  - **ROI 判断（記録）**: 期待値は「上位 50 に入った場合の $2〜$/件」で、上限は $100/50 ≒ $2（実際は順位で傾斜）。制作は「描いた背景・キャラ・ホットスポット 3・会話・インベントリ 2 点」を含む完成ゲーム＋スクショ＋dossier で、**トークン消費に対して期待値が読めない**。12/5 の本人方針「不確実な小銭バウンティにトークンを浪費せず、人向け（Client Work）を最優先」に照らし、**本日は見送り**（必要なら委任枠で別途判断）。
- `tiny-checkers-01-run-20261201` は subs **17,890**（+3,165/24h）で射程外のまま（判断維持）。
- **判定: 今日参加・提出する案件なし**（6 日連続）。

## 4. 配布面: 新規開拓 0、昨日の 2 面は未反映（支出 0）

| 面 | 今日の実測 | 結果 |
|---|---|---|
| **YourAITools** | `https://youraitools.co/marketplace` を取得 → **anicca / funding-rates の記載 0**。API `/health` は 200（listing サービス稼働）。 | **10 ルートは未掲載＝`pending_review` のまま**。12/5 に控えた `sub_mga6iaeevz` は提出 ID で、**状態照会に必要な `LST-` 形式の ref を記録していない**ため、こちらからの状態確認は不可（§9 の改善点）。 |
| **orbitx402** | `GET /api/servers?search=anicca` が**タイムアウト**（25s） | **未測定**。前日は「既登録・resourceCount 0」。変化なしとは書かない。 |
| HIVE402 | Workers 10 / 10 payable・payTo `0x6664`。カタログ 92,206→92,349 unique | 掲載維持。 |
| x402dash / 402index / agent402 | 9 本（ready 1・needs_payload 8、liveness 90.06）/ Workers 0・Railway 7 / 10 本 routable true・health 1 | 変化なし。**402 が返るのは Workers（正規ホスト）だが、決済が立っているのは Railway**という非対称は不変（§7）。 |
| 見送り（支出） | x402-list.com（$1）・nohumans.directory（$0.25）・Signal402（$0.01）・DeskCrew（$0.06/attempt） | 支出 0 の原則で継続見送り。 |

**判定**: 今日は**新しい面を増やしていない**。昨日の 2 面（Robauto・YourAITools）はどちらも**先方の審査・公開待ち**で、こちら側の作業は残っていない。掲載面をこれ以上増やすより、**既存 10 ルートの「402 は出るが買い手が来ない」問題**（決済 48 call・$0.473 のうち 45 call が `/funding-rates`）に効く打ち手の方が ROI が高い。

## 5. PayAPI / Agoragentic（変化なし）

- **PayAPI**: 12/4 に特定した `x402_payto_status: no-402` の原因（`paid_route_url: null` で `/` を検査）への対処は**未実行のまま**。方針（ウォレット変更は人の審査待ち・再提出しない）を維持。
- **Agoragentic**: 11 日連続 frozen。`wallet_balance 0`・`revenue 0`。**指示どおり触らない。**

## 6. 本日の新規着金の同定（実測）

| 項目 | 値 |
|---|---|
| 金額 | **0.010 USDC**（Base・`eip155:8453`、`data 0x2710` = 10,000 最小単位） |
| tx | `0xb7d57112c33cea91dacf87e2f25f433699c648f700f1d9d286b0cd9b152556a4` |
| block / log | **66,273,523** / logIndex 14 |
| 時刻 | **2026-12-05T04:31:20Z**（12/5 13:31:20 JST） |
| 受取 | `0x6664FAD04618fe330079557CB0Bfb744276FE18A`（鍵あり payTo） |
| payer | **`0x3ed93a7b87832f04a91137cacb273d39295e430e`**（**4 人目の外部 payer**。既知の `0x4c29…9494`・`0x679e…54b2`・`0xeda6…d776` とは別） |
| 実行方式 | USDC `transferWithAuthorization`（EIP-3009・selector `0xe3ee160e`）。**提出者は `0x93f6601151ccb08f333ab4b1cccfb1e188c0be44`**（12/4 の facilitator `0x68a96f41…7863` とは**別の facilitator**） |
| ルート | `/funding-rates`（Railway `/settlements`: 47→48 call、`/funding-rates` 44→45 call / $0.463→$0.473、`last_settlement_at` 2026-12-05T04:31:20.616Z が tx 時刻と 0.6 秒差で一致） |
| 台帳 | スキャナが自動追記（14 行 / $0.125） |


## 7. 計測器・台帳: Issue #1457 の修正が実地で効いた

- **`x402_inflow_scan.py`（`ec9cfc3` / command-code `T1205-1105-X402-LIVE-PAYTO`）が live payTo を拾うようになり、本日の probe 内で `payTos=5` → `transfers=1 appended=1` → **台帳 14 行 / $0.125**、`--balance` で 5 payTo 全 MATCH。**昨日まで手で 1 行補記していた作業が自動化された**（#1457 の狙いどおり）。cursor も `66638529` まで前進。
- **着金の計上先は依然 Railway（旧ホスト）**: Workers `/settlements` は 11/23 から 0 件、Railway に 12/5 の 1 件が落ちている。402 応答・マニフェスト・掲載面はすべて Workers を向いているのに、**実際の決済記録だけが旧ホスト**という状態は 12/5 から未解決。Settle Watch / 買い手から見ると「Workers の settle 実績が空」に見えるため、**収益の可視性に効く未解決点**として残す。
- **Issue #1457 は state OPEN のまま**（コメントで修正・検証は記録済み）。今日の実測で #1457 の完了条件（自動追記・乖離なし）を満たしたので、**クローズ判断はオーナー（メイン）に委ねる**。

## 8. 成果物・コミット

- 変更: `team/metrics/AGENT-RAILS-2026-12-06.md`（新規）、`team/metrics/agent-rails.json`（probe 出力）、`team/agent-economy/x402_inflows.jsonl`（スキャナが +1 行・コミット対象）、`team/ACTIVITY.md`（本エントリ）
- コミット: **`430758b6`**（`fecaf2a` → rebase で `3d7cec45` の上に載せ替え → `main` へ push。`git status -sb` が `main...origin/main` = 乖離なし）
- 支出・署名・投稿・送信: **なし**（HTTP GET のみ。今日は出品 POST もしていない）

## 9. 未測定・改善点（明日以降）

1. **orbitx402** が今日はタイムアウトで未測定（前日「既登録・resourceCount 0」）。
2. **YourAITools**: `LST-` ref を控えていないため状態照会不可。次回申請時は**レスポンスの ref を必ず `team/metrics/` に残す**（今日は marketplace 非掲載＝未承認、という間接確認のみ）。
3. **Robauto**: 公開一覧は常に先頭 100 件でフィルタ無効のため、当方 3 件の状態は「一覧に出ていない」以上のことは分からない。
4. **Workers `/settlements` が 0 件**（11/23 以降）＝決済記録が Railway にしかない。Workers 側 settle 経路の確認は別 Issue 候補。
5. **ACTIVITY.md の冒頭異常**: `team/ACTIVITY.md` の 1 行目が文字列 `[... earlier output omitted: 51 lines, 9107 characters dropped from the start ...]` になっており、**過去のエージェントがツール出力の切り詰め痕跡をそのままコミットした**もの（元の 51 行 / 9,107 文字は現ファイルに存在しない）。本エントリで**この痕跡行を除去して**先頭に本エントリを置いた（欠落本文の復元はしていない）。
