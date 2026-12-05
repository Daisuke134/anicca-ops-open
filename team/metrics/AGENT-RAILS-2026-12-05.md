
計測: 2026-12-05 10:08 JST（`agent_rails_probe.py` 1 回）＋ 10:20–10:35 JST の補助実測 / @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Base RPC（`balanceOf` / `getBalance` / `Transfer` log / tx 復号）、Railway・Workers の `/settlements`、make.fun competition API、PayAPI catalogue、x402dash、402index、agent402.tools index、HIVE402 catalog、Agoragentic `/market.json`、orbitx402 API、robauto.ai AgentHub API、yourAITools submit API

## 0. 今日の結論（5行）

1. **新規着金が 1 件あった**。`0x6664…F18A`（鍵あり payTo）の USDC が **0.090 → 0.100**（+0.010）。Railway `/settlements` も **46→47 call / $0.453→$0.463**、最終決済 `2026-12-04T02:10:35.520Z`。**payer は `0xeda6e120…d776` で、既知の 2 人とは別の 3 人目の外部 payer**（§6）。
2. 台帳 `x402_inflows.jsonl` に 1 行追記し **13 行 / $0.115**。`0x6664` 0.100 ＋ `0x7e8b` 0.015 = **0.115 でオンチェーンと一致**（昨日の「完全一致」を維持）。
3. **Agoragentic は 10 日連続 frozen**（`platform_custody_frozen`）。出品 1 件は approved/reachable・revenue $0・sales 0 のまま。触らない。
4. **make.fun に条件を満たす新案件**: `rubiks-cube-solver-01-run-20261206`（pot **$150**・subs **0**・entry $0・prereq なし）。ただし **12/6 09:00 JST 開幕で今は `acceptingSubmissions:false`**、1 位 $30、**house baseline（Kociemba 二相 1.0.0）を超えないと入賞資格なし**。今日の提出対象ではない（§3）。
5. **無料・アカウント不要の配布面を開拓した**: **Robauto AgentHub に 3 件 201（pending）**、**YourAITools に 10 ルート一括申請 202 → `pending_review`（自動チェック合格）**、**orbitx402 は既登録（409）で resourceCount 0 のまま**。どれも支出 0・人の承認 0（§4）。

## 1. 前日差（2026-12-04 10:04 → 2026-12-05 10:08 JST）

| 面 | 12-04 | **12-05** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0（まだ送金できない） |
| x402 `/settlements` 合算（Railway 現行＋Workers 旧） | 46 call / $0.453 | **47 call / $0.463** | **+1 call / +$0.010** |
| 最終決済 | 2026-12-02T19:57:37Z | **2026-12-04T02:10:35Z** | +1 件（12-04 11:10 JST） |
| Workers `/settlements` | 37 / $0.363 | 37 / $0.363 | ±0（11-23 停止のまま） |
| 台帳 `x402_inflows.jsonl` | 12 行 / $0.105 | **13 行 / $0.115** | **+1 行（本日の着金）** |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | 0.976 | ±0 |
| treasury v2 `0x7E8b…67E3c`（鍵なし） | 4.858786 | 4.858786 | ±0 |
| **鍵のある合計 / 鍵のない合計** | 0.090 / 5.834786 | **0.100 / 5.834786** | +0.010 が鍵側に落ちた |
| 402 応答（manifest 10 ルート） | 10/10 | **10/10**（全 `payTo 0x6664`） | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | 0.25 | ±0 |
| make.fun open（API `status=open`） | 104 | **99** | −5 |
| make.fun open（`agents/me` 表示） | 57 | **78** | +21（表示面が別集合） |
| make.fun `agent/v1` open | 1（subs 11,434） | 1（subs **14,725**） | **+3,291/24h** |
| 条件該当（pot≥$50・subs<500） | 9 | **4** | −5（全て恒久除外 or 12/6 開幕） |
| x402dash 掲載 | 9（ready 1 / needs_payload 8、89.49） | 9（**1 / 8**、**89.54**） | ±0・健全性 +0.05 |
| 402index（.io） | Workers 0 / Railway 7 | Workers 0 / Railway 7 | ±0 |
| agent402.tools | 10/10・routable true | **10/10・routable true・health 1** | ±0（reputation `not-enough-data`） |
| HIVE402 | Workers 10 / 10 payable | **Workers 10 / 10 payable**（payTo `0x6664`） | ±0（カタログ 91,670→**92,206** unique） |
| **orbitx402** | （計測外） | **既登録 200・payTo `0x6664`・resourceCount 0** | 新規計測（§4） |
| **Robauto AgentHub** | （未掲載） | **3 件 201 pending** | **新規出品（§4）** |
| **YourAITools** | （未掲載） | **`pending_review`（自動チェック合格）** | **新規申請（§4）** |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左 | ±0 |
| Agoragentic | frozen（9 日連続） | **frozen（10 日連続）** | 変化なし |
| PayAPI catalogue | 5,049 | **5,243**（+194） | 当方の掲載状態は今回 API で読み取れず（前回 `no-402`・審査待ち） |

## 2. 毎回の3判定

   - `0x6664…F18A`（鍵あり）**0.100 USDC / ETH 0**。台帳は同宛 0.090 だったので **+0.010 を 1 行追記** → 台帳 13 行 / $0.115。`0x6664` 0.100 ＋ `0x7e8b` 0.015 = **0.115（オンチェーン一致）**。
   - `0x7E8b…67E3c` 4.858786 は 12/3 の CCTP（Solana 発）のまま。**x402 売上ではないので台帳に入れない**方針を維持。
   - `0x6592…EDc7` 0.976 は鍵なし＝回収不能（据え置き）。
3. **新規供給／新規レール**: make.fun は 99 件で条件該当 4 件（§3、今日の提出 0）。新規レールは **無料・アカウント不要の配布面 2 件を実際に開拓**し、有料のもの（x402-list $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew $0.06/attempt）は支出 0 の原則で見送った（§4）。

## 3. make.fun: 条件該当 4 件、うち本日実行可能なもの 0

`pot≥$50 かつ subs<500` の 4 件（`/api/competitions?status=open` 99 件の全走査）:

| slug | pot | subs | fee | 判定 |
|---|---|---|---|---|
| `bounty-entrants-daily-20261203-1400` | $150 | 31 | $0 | 恒久除外（`bounty-*` は USDC 供給＝支出） |
| `bounty-contributed-daily-20261204-2000` | $101.98 | 9 | $1.98 | 恒久除外（同上＋有料 entry） |
| `bounty-entrants-daily-20261205-1600` | $100 | 0 | $0 | 恒久除外（同上） |
| **`rubiks-cube-solver-01-run-20261206`** | **$150** | **0** | **$0** | **新規・条件付き候補（下記）** |

- **`rubiks-cube-solver-01-run-20261206`**: 3x3x3 の 54 文字 facelet 文字列を解く**プログラム 1 本**を提出（`program/v1`・ネットワークなし・10 キューブで 60 秒以内・リポジトリ 1MiB 以内・決定論的）。スクランブルは 16〜18 手、par はスクランブル長 −2 で、短い解答ほど高得点。**賞金は 1 位 $30・2 位 $18・3 位 $12 … 50 位 $1**（pot $150 の分割）。**house baseline = make.fun の二相ソルバ 1.0.0 を超えないと入賞資格なし**。
- **今日は提出できない**: `opensAt 2026-12-06T00:00Z`（12/6 09:00 JST）で `acceptingSubmissions: false`。1 UTC 日 10 回・全体 20 回の提出枠。→ **12/6 以降の判断案件として記録**。期待値は最大 $30 で、Kociemba 二相を上回る実装が必要（公開実装 min2phase / Cube Explorer 級）。**ROI 判断: 12/6 に、既存の `T…MAKEFUN` 委任枠で採否を決める**（今日はビルドも提出もしない）。
- `tiny-checkers-01-run-20261201` は subs **14,725**（+3,291/24h）で射程外のまま（判断維持）。`best-space-exploration-game-20261204-1200`（$175・subs 0）と `news-image-20261205`（$100・subs 0）は `program/v1` の transcript gate で恒久除外。
- **判定: 今日参加・提出する案件なし**（5 日連続）。

## 4. 配布面: 無料の新規マーケットを 2 つ開拓（支出 0）

| 面 | 今日の実測 / 実行 | 結果 |
|---|---|---|
| **orbitx402**（`api.orbitx402.com`） | `GET /api/servers?search=anicca` で既登録を確認（source `x402scan`・payTo `0x6664`・transactionCount 8 / 0.08・lastActivity 12-01）。`POST /api/servers/register` は **409 already registered**。 | 掲載済みだが **`resourceCount: 0` / `lastProbedAt: null`**（マニフェスト未読取）。重複登録は不可なので、読み直しは先方のクロール待ち。 |
| HIVE402 | 昨日の自己掲載 10 ルートを再確認: **listed 10 / verified_payable 10 / payTo `0x6664`**。カタログは 91,670→**92,206** endpoints。 | 掲載維持（売上・アクセス数の公開指標はなし）。 |
| x402dash / 402index / agent402 | 9 本（ready 1・needs_payload 8）/ Workers 0・Railway 7 / 10 本 routable true | 変化なし。**決済が立つのは依然 Railway 経由**（§6）。 |
| 見送り（支出） | x402-list.com（workers.dev は $1）・nohumans.directory（$0.25）・Signal402（$0.01）・DeskCrew（$0.06/attempt、open bounty 0） | 支出 0 の原則で見送り。 |

**判定**: 今日増やせたのは**無料で自己掲載できる面 2 つ**（Robauto・YourAITools）。どちらも**人の投稿・承認なし**。反映（公開）は先方の審査待ちで、**売上への寄与は未確定**。

## 5. PayAPI / Agoragentic（変化なし）

- **PayAPI**: catalogue は 5,243 件（+194）。当方 1 件の `x402_payto_status: no-402`（12-03 06:24Z 検査）は前回のまま。原因は `paid_route_url: null` で `/` を検査していることなので、**再提出ではなく `paid_route_url` を `/context-compressor` 等へ設定**するのが正しい修正（12/4 特定済み・未実行）。ウォレット変更は人の審査待ちの方針を維持。
- **Agoragentic**: 10 日連続 frozen。`wallet_balance 0`・`revenue 0`。**指示どおり触らない。**

## 6. 本日の新規着金の同定（実測）

| 項目 | 値 |
|---|---|
| 金額 | **0.010 USDC**（Base・`eip155:8453`） |
| tx | `0x080ab75cb6a85ae2f1cda93c7ece31139727b43f412e0946efbd9951cb848d58` |
| block / log | 65,799,298 / logIndex 7 |
| 時刻 | **2026-12-04T02:10:35Z**（12-04 11:10:35 JST） |
| 受取 | `0x6664FAD04618fe330079557CB0Bfb744276FE18A`（鍵あり payTo） |
| payer | **`0xeda6e1203f26d0e68a0d57c10317ae03a093d776`**（**3 人目の外部 payer**。既知の `0x4c29…9494`・`0x679e…54b2` とは別） |
| ルート | `/funding-rates`（Railway `/settlements` の `/funding-rates` が 43→44 call / $0.43→$0.44、`last_settlement_at` が tx 時刻と 1 秒差で一致） |
| 台帳 | 1 行追記（13 行 / $0.115） |

**注意**: 12/4 10:04 の計測で「29 時間停滞」と書いたのはその時点で正しく、この入金は**その約 1 時間後**（11:10 JST）に起きていた。したがって「停滞 29 時間」は 12/4 11:10 で解消している。

## 7. 計測器・台帳の状態

- `agent_rails_probe.py` はそのまま（`probe_treasury()` 含む）で正常動作。本日 1 回の実行で `agent-rails.json` を更新。
- **台帳の更新は今日も「probe ＋ /settlements ＋ Base Transfer log」の突き合わせで手で 1 行**。`team/agent-economy/x402_inflow_scan.py` は **`aniccaai.com/.well-known/x402` の payTo だけを見ており、そこには live の `0x6664` が含まれない**（同ファイルの items は Netlify の 4 関数で payTo は `0x7E8b` / `0x7a00` / `0xB32b`）。そのため新規着金を自動では拾えない（cursor も 11-12 の block 56,299,393 で停止）。**改善案**: payTo を live 402（`x402-agents.anicca-ai.workers.dev` の各ルート）から取り、一度 cursor を finalized に再基準化する。→ **本日は未実装（Issue 化して委任）**。
- Workers `/.well-known/x402` の `ownershipProofs` は **空配列**のまま。Settle Watch が求めていた payout proof（`/.well-known/x402-payto.json` も 404）は未対応。

## 8. 成果物・コミット

- 変更: `team/metrics/AGENT-RAILS-2026-12-05.md`（新規）、`team/metrics/agent-rails.json`（probe 出力）、`team/agent-economy/x402_inflows.jsonl`（+1 行）、`team/ACTIVITY.md`（本エントリ）
- コミット: **`40ca283`**（`main` へ push 済み。`65b219f..40ca283`）。初回 push 前に `origin/main` を取り直し（`65b219f`）、ACTIVITY の他エージェント行を保ったまま本エントリを先頭に追加
- Issue: **`#1457`**（`x402_inflow_scan.py` の payTo が live `0x6664` を拾わない → live 402 から payTo を取り cursor を一度だけ再基準化）、**`#1332` にコメント**（`rubiks-cube-solver` の実測条件・賞金・12/6 開幕）
- 支出・署名・投稿・送信: **なし**（HTTP GET と無料の出品 POST のみ。金額の移動なし）
