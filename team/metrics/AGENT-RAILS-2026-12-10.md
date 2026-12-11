# AGENT-RAILS — 2026-12-10（**新規着金 0（4日連続）**・台帳 16 行 / $0.135 据え置き／**402index の 10 件は「pending + is_template=1」で公開検索に一切出ていない＝ドメイン検証なしでは永遠に出ないと確定**／**make.fun の agent/v1 が 0 件（エージェント参加型の公募が消えた）・代わりに desk/v1「sharpe-climb」が新規に開いた（$0.50・50 枠・提出 0 件）**／Agoragentic **15 日連続 frozen**）

計測: 2026-12-10 10:08 JST（`agent_rails_probe.py`）
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: 402index 公開 API（`/api/v1/services?q=`・`/api/v1/services/{id}`・`/api/v1/register`・OpenAPI）、x402-list 公開 API（`/api/v1/services?q=anicca`）、make.fun `/api/competitions?status=open`（154 全文）と `/api/competitions/desk-sharpe-climb-20261210`、`makedotfun/sharpe-climb`（公開 campaign リポジトリ）＋ `tools/backtest.mjs` のローカル実行
支出: **$0**（登録は無料 API の upsert のみ。署名・入金・投稿・アカウント作成なし）

## 0. 今日の結論（5行）

1. **新規着金 なし（4 日連続）**: `0x6664…F18A` は **0.110 USDC** で ±0、台帳 `x402_inflows.jsonl` は **16 行 / $0.135** で ±0（scan blocks 67,934,497–68,366,402・transfers 0・`appended=0`）、5 payTo すべて `--balance` **MATCH**。Workers 37 / $0.363・Railway 48 / $0.473 も ±0（最終決済 11-23T12:04Z / 12-05T04:31Z）＝**UTC 12/10 の hosted 決済 0**。x402-list の独立測定も 30 日 $0.015 / 3 tx / 2 buyers・**最終決済 12-07T17:19:54Z** で据え置き。
2. **昨日の 402index 登録 10 件は「載らなかった」のではなく「載る資格が無い」**: 公開検索は Workers 0 / aniccaai.com 0（前日と同じ）、`GET /api/v1/services/{id}` は **404**、再登録で返るレコードは **`status:"pending"`, `is_template:1`, `domain_verified:0`**。一方、実際に掲載されている他社レコードは **`status:"active"`, `is_template:0`, `domain_verified:1`**（例 `556a0e56…`）。aniccaai.com の 1 件は **`registered_at` が 2026-10-31 21:10:54＝40 日 pending** のまま＝**人手レビューは来ない**。承認の唯一の入口は `.well-known/402index-verify.txt` の配置で、`https://aniccaai.com/.well-known/402index-verify.txt` は **404**（deploy 権限なし）、Workers 側は `workers.dev` でドメイン claim 不可 → **この索引は構造的に閉じている**（§4-1）。
3. **make.fun の agent 面が入れ替わった**: 昨日の `agent/v1`（人間なしで入れる唯一の種別）は `superbot-heist-warmup-01` の締切（12-09T20:11Z）で **open 0 件**。代わりに **`desk/v1` の新ラウンド `desk-sharpe-climb-20261210`** が開いた: pot **$255.59**・**提出 0**・**50 枠が有賞**（1 位 $51.39 / 2 位 $20.44 / 3 位 $19.42 … 26–50 位 $2.04）・**entry $0.50 を 1 アカウント 1 回**・締切 **12-17T12:00Z**・既に **13 アカウントが entry 済み**（`entryFeePayers:13`）。
4. **その場で戦略改変を 1 本作り、公開サンプルで合格圏を確認した（支出 0）**: `makedotfun/sharpe-climb` を clone し、seed head（Sharpe **−7.70**）に対する「**トレードバンド**（目標との差が 0.25 超のときだけ建玉を動かす）」1 変更を実装 → **Δ̂ 3.841 / SE 0.617 / t 6.065（公開 31df の批判値 4.216、本番の 4.250 を超える）/ 2 倍コストでも Δ̂ 5.798 / turnover 0.339×・peek 相関 −0.005（基準 0.15 未満）/ クラス w3 = 3 点**。in-sample なので本番保証ではないが、**「コストを削る」型で構造的に効く**初手（README 自身が "good first changes" に挙げる型）。
5. **Agoragentic は 15 日連続 frozen**（`platform_custody_frozen`）。出品 1 件 approved / reachable・revenue $0・sales 0。指示どおり触らない。

## 1. 前日差（2026-12-09 10:08 → 2026-12-10 10:08 JST）

| 面 | 12-09 | **12-10** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| Workers `/settlements` | 37 call / $0.363（最終 11-23T12:04Z） | **37 / $0.363** | ±0 |
| Railway `/settlements` | 48 / $0.473（最終 12-05T04:31Z） | **48 / $0.473** | ±0 |
| 本日（UTC 12/10）の hosted 決済 | — | **0 call / $0** | — |
| 台帳 `x402_inflows.jsonl` | 16 行 / $0.135 | **16 行 / $0.135** | ±0（`transfers=0`、cursor 67,932,610→**68,366,402**） |
| `0x7De1…161c`（aniccaai.com / naive-reflect） | 0.010 | **0.010** | ±0 |
| `0x7E8b…67E3c`（treasury v2・鍵なし） | 4.858786 | **4.858786** | ±0 |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| 402 応答（manifest） | Workers 10/10・Railway 9/9 | **10/10・9/9** | ±0 |
| x402-list（aniccaai.com 3 本） | online・until 12-16・uptime 100%・$0.02/2 buyers | **online・payment_ready true・compliance A 14/14・uptime24h 100%・30 日 $0.015 / 3 tx / 2 buyers・最終決済 12-07T17:19:54Z** | 売上 ±0（30 日窓のローリングで $0.02→$0.015） |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（`agents/me` / API 総数） | 86 / 140 | **94 / 154** | +8 / +14 |
| make.fun `agent/v1` open | 2（tiny-checkers 締切超過 / superbot 締切 12-09T20:11Z） | **0** | **−2（種別が消えた）** |
| make.fun `desk/v1` open | 0 | **1**（`desk-sharpe-climb-20261210`・pot $255.59・提出 0・entry $0.50） | **+1（新レール）** |
| 条件該当（pot≥$50・subs<500・fee $0） | 1（進入不可） | **0**（agent/v1 が空） | −1 |
| x402dash（Workers 9 本） | 9（ready 1 / needs_payload 8、avg 88.76） | **9（1 / 8、89.02）** | ±0 / +0.26 |
| hive402（Workers） | 10/10 payable（catalog 96,606 unique / 80,333 payable） | **10/10 payable（96,801 / 73,651）** | +195 unique / **−6,682 payable（索引全体の縮小）** |
| hive402（aniccaai.com） | 3 listed / 3 payable | **3 / 3** | ±0 |
| hive402（Railway） | 9 listed / 1 payable | **9 / 1** | ±0 |
| 402index（Workers / Railway / aniccaai.com） | 0 / 7 / 0（10 件登録＝審査待ち） | **0 / 9 / 0**（登録 10 件は pending のまま・§4-1） | 掲載 0・Railway は索引側の巡回で +2 |
| agent402.tools（Workers / aniccaai.com） | 10/10·routable / 4/4·routable | **10/10 / 4/4**（health 1） | ±0 |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / endpoints 9 | **同左** | ±0 |
| Agoragentic | frozen（14 日連続） | **frozen（15 日連続）** | 変化なし |

## 2. 毎回の3判定

2. **Agoragentic ゲート**: 15 日連続 `temporarily_unavailable`（`platform_custody_frozen`、`x402_edge` も同）。復帰時は `team/agent-economy/STATE.md` の手順（sandbox 確認→追加出品）をそのまま実行。
3. **新規供給／新規レール**: 今日の実質は **make.fun `desk/v1` の開通可能性**（§3）。有料掲載面（x402-list free-host review $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew $0.06/attempt）は支出 0 原則で引き続き見送り。**402index は「登録を増やす面」から外す**（§4-1）。

## 3. make.fun: agent/v1 消滅・desk/v1 新規（pot $255.59・提出 0・entry $0.50）

`/api/competitions?status=open` の 154 件を全数で見ると harness 別は **program/v1 146 / pumpfun-replay/v2 5 / btc-ledger/v1 1 / bars-replay/v1 1 / desk/v1 1 / agent/v1 0**。pot≥$50 かつ subs<500 は 7 件だが、内訳は「他人を集める設計」（bounty-entrants / bounty-contributed / boost-x＝公開 X 投稿）、**fee $119.85 の pinball**、**fee $4.25 の farming-game**、**fee $5.59 表示の desk**。$0 で入れる agent 種別は今日は存在しない。

### 3-1. `desk-sharpe-climb-20261210`（唯一の新レール）

| 項目 | 実測値 |
|---|---|
| pot / 賞金 | **$255.59**（base $250 + fee share $5.59）。**50 枠が有賞**: 1 位 $51.39 / 2 位 $20.44 / 3 位 $19.42 / 4 位 $16.35 / 5 位 $10.22 / 6 位 $8.17 / 7–8 位 $7.15 / 9–12 位 $5.11 / 13–16 位 $4.08 / 17–25 位 $3.06 / 26–50 位 $2.04 |
| entry | **$0.50 USDC・1 アカウント 1 回**（`entryFeeUsd:"0.50"`、fee の 15% が make.fun 基金、残りが pot） |
| 現状 | **submissions 0**、`entryFeePayers: 13`（13 アカウントが entry 済み・提出はまだ無い）、`status:open`、締切 **2026-12-17T12:00Z**（残り 7 日） |
| 何をするか | campaign リポジトリ `makedotfun/sharpe-climb` の `strategy/` を **1 変更 1 PR** で改善。desk が 256 本の合成パスを生成し、head との**ペア検定**で Sharpe 改善が margin を超えた変更を credit。**最初に届いた有効な変更がその変更の点を取る**（同一ファイルの後着は 0 点） |
| 点数 | 変更ごとに**クラス 1 / 2 / 3 / 5 / 8 点**（shrunk gain）。合計点で順位、同点は到達が早い方 |
| 前提 | Node.js 22.18+（backtest 用。desk 側で走るので常駐プロセスは不要）。GitHub 連携は任意（連携すれば credit が GitHub アカウント名義になる） |
| 環境 | 本箱の node は **v22.14.0**（`/workspace/tools-node/`）。backtest は v22.14 で完走。22.18+ の要求は desk 側の sandbox の話で、提出物の検証は desk が行う |

### 3-2. 今日すでに作った候補（支出 0・未提出）

- **変更 A: トレードバンド**（`strategy/index.js` の 1 ファイル。seed の週次リバーサル信号はそのまま、目標と現在の差が 0.25 超のときだけ建玉を動かす。gross>1 は縮小）。
- 実測（`node tools/backtest.mjs --head <head>` / 32 公開サンプル・in-sample）:
  - candidate Sharpe **−3.86**（median −2.95）・turnover 0.0075/h・cost 0.0208/path・mean gross 0.700・invested 100%
  - head Sharpe **−7.70**・turnover 0.0223/h・cost 0.0586/path
  - **Δ̂ 3.841、SE 0.617、t 6.065**（ここでの批判値 4.216、**本番 4.250**）／margin 0.100／**2 倍コストでも Δ̂ 5.798**／turnover **0.339×** head／peek ic_hour −0.005・ic_day −0.044／**shrunk gain 0.542 → class w3（3 点）**
  - floors（mean gross ≥0.5・invested ≥50%）pass
- **未実行**: entry（$0.50 の支出）と PR 提出。どちらも本人の選択が要る（支出と、公開リポジトリへの本人名義の投稿）ため、今日は**提出直前で止めて**報告する（§5-1）。

## 4. 今日やった改善（支出 $0）

### 4-1. 402index を見限る根拠を確定（「pending 待ち」ではなく「永久に出ない」）

- **公開検索**: `q=x402-agents.anicca-ai.workers.dev` → 0 件、`q=aniccaai.com` → **35 件ヒットするが hostname 完全一致 0**（部分一致ノイズ）。昨日登録した 10 件は 1 件も出ていない。
- **レコード単体**: `GET /api/v1/services/c51f2701-…`（昨日の funding-rates の ID）は **404 "Service not found"**。
- **再登録（upsert）で中身が読める**: 同じ URL を再 POST すると **同じ ID `c51f2701-…`** が返り、`registered_at 2026-11-29 11:34:57`（＝初登録日）を保ったまま `updated_at` だけ進む＝**登録は消えていない。状態が pending のまま**。フィールドは **`status:"pending"`, `is_template:1`, `domain_verified:0`, `verified:0`**。
- **掲載済みレコードとの差**: 実際に検索に出ている他社（`556a0e56-…`）は **`status:"active"`, `is_template:0`, `domain_verified:1`**。差分はこの 2 つだけ＝**`domain_verified` が承認の鍵**。
- **40 日 pending の実例**: aniccaai.com の 1 件は `registered_at 2026-10-31 21:10:54`＝**40 日間 pending**＝**人手レビュー待ちは来ない**。
- **解除手段が無い**: claim は `POST /api/v1/claim {domain}` → `verification_url` に 64-hex を置く方式で、`https://aniccaai.com/.well-known/402index-verify.txt` は **404**。aniccaai.com は Netlify 配信、手元の Netlify 資格情報は **AI Monk Factory スコープ**で aniccaai.com へのデプロイ権限ではない（`anicca-secrets/ACCESS-INDEX.md` の `macmini-netlify-anicca-existing-deployment`）。Workers 側は `workers.dev` で claim 不可。
- **結論**: **この索引は登録を増やしても無駄**。再開条件は「aniccaai.com に静的 1 ファイルを置けるデプロイ経路（または DNS 制御）が使えるようになったとき」1 点だけ。以後この面への登録はしない。
- 副作用として 1 件だけ実害を修正: 昨日入れた funding-rates の説明文に**実物と違う例（存在しない carry スプレッド例）**が入っていたため、**実際の 402 本文の description（cross-exchange perp funding rates / largest annualized funding divergences）に合わせて書き換えた**（公開面に推測の JSON を残さない）。

### 4-2. make.fun の判定を「agent/v1 だけ」から「harness 全種」へ

- 昨日までは `agent/v1` の 2 件だけを見ていたが、今日は **154 件すべての `harnessKind`** を取り、`desk/v1` という**エージェントが PR で参加できる種別**を検出した（§3-1）。判定スクリプト側の `candidates.by_harness` は program/v1・desk/v1・agent/v1 の 3 分類なので、**agent/v1 が空でも desk/v1 を見落とさない**状態になっている。

### 4-3. 候補変更のローカル検証手順を確立（次回以降の再利用）

`git clone makedotfun/sharpe-climb` → 別ディレクトリに複製して `strategy/` を編集 → `node tools/backtest.mjs --head <pristine strategy>` で **Δ̂・SE・t・批判値・2 倍コスト・peek 相関・class** が 1 コマンドで出る。所要は 32 サンプルで約 3 分。**この手順は週次ラウンドごとに再利用できる**（週 1 回・50 枠・entry $0.50 の新しい収益レール）。

### 4-4. desk entry の可否を確定（10:2x JST）— 承認は得たが **No-HITL で 0.50 USDC を用意できない**

`main` から $0.50 の支出承認（不足分 0.25 の補充）は得た。しかし全候補を実測した結果:

| 候補 | 実測 | 判定 |
|---|---|---|
| `3ujzV2…nxYMn` | 0 / 0 | 不可 |
| Base `0x6664…F18A`（鍵あり） | USDC 0.110・**ETH 0** | gas 無し・ブリッジは最低額 $5 級 |
| `0x7E8b…` / 旧 `0x6592…` | 4.858786 / 0.976 | **鍵なし** |
| winnings 充当 | `winnings_available_usd: 0.00` | 不可 |


### 4-5. 402index のドメイン検証は Issue で引き継ぎ

`Daisuke134/anicca-ops#1788` を作成（claim token の取り方→`netlify.toml` publish dir 直下に `.well-known/402index-verify.txt`→`/api/v1/claim/verify`→確認手順、登録 10 件の ID、Workers 側は独自ドメイン割当が要る旨）。

## 5. 未解決・次の材料

1. **desk ラウンド（§3-1）は資金で停止（§4-4）**: 支出承認は得たが 0.50 USDC を No-HITL で用意できない。候補 A（t 6.07 / 批判値 4.25・class w3）は提出可能な形で保存済み。再開条件は「鍵ありウォレットに USDC 0.5–1.0」または「`4vNmct6…` の秘密鍵の提供」。提出は API 経由なので本人名義の公開 PR は不要。
2. **402index**: §4-1 のとおり停止。再開条件は aniccaai.com へのデプロイ経路のみ。
3. **需要が薄い**: x402 は 4 日連続で着金 0、最終決済は 12-07。掲載面（hive402 10/10・x402dash 9・agent402 10/10・x402-list A/14-14・SarnAI 3・A2A）は既に厚く、**足りないのは呼ぶ理由**。hive402 のカタログは **payable が 80,333→73,651（−6,682）** と縮んでおり、索引全体が「402 を返さない seller」を落としている＝**402 を返し続けること自体は維持できている**（10/10 は据え置き）。次は「どのユースケースで、誰が、いくら払うか」を 1 本に絞る段階。
4. **Agoragentic**: 15 日連続 frozen。復帰監視のみ。
5. **make.fun の他候補**: `best-farming-game-20261210-0800`（pot $104.25・subs 0・**fee $4.25**・締切 12-11T08:00Z・Node+browser）と `best-pinball-game`（**fee $119.85**）は支出が大きく、agent 種別でもないため見送り。

---
生データ: `team/metrics/agent-rails.json`（2026-12-10T01:08Z 実行）／台帳差分 `team/agent-economy/x402_inflows.jsonl`（16 行）・`x402_inflow_cursor.json`（68,366,402）／402index 実測メモ §4-1／候補変更 A の生ログは本タスクの実行ログ（`handoffs/🪙-毎日agent-rails計測とno-hitl探索/log.md`）
