# AGENT-RAILS — 2026-12-09（**新規着金 0**・台帳 16 行 / $0.135 で据え置き／**hive402 のカタログ再構築で aniccaai.com 3 本が verified payable に反映**／**x402-list の payment-ready は「最終成功チェック＋7 日」のローリングと判明（自動更新）**／**402index に 10 ルート新規登録（pending review）**／Agoragentic **14 日連続 frozen**）

計測: 2026-12-09 10:02 / 10:07 / 10:08 JST（`agent_rails_probe.py`。うち 10:07 以降は本日追加した aniccaai.com・402index 計測を含む版）
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: x402-list 公開 API（`/services/<slug>`・`/buyers`・`/volume`・`/checks`）、hive402 カタログ、`api.x402dash.com/v1/endpoints`、402index `openapi.json` / `/api/v1/services` / `/api/v1/register` / `/api/v1/claim` / `/api/v1/opportunities`、make.fun `/api/competitions?status=open`
支出: **$0**（登録はすべて無料 API。署名・入金・投稿・アカウント作成なし）

## 0. 今日の結論（5行）

1. **新規着金 なし**: `0x6664…F18A` は **0.110 USDC** で ±0、台帳 `x402_inflows.jsonl` は **16 行 / $0.135** で ±0（inflow scan blocks 67,502,426–67,932,610・transfers 0・`appended=0`）、5 payTo すべて `--balance` **MATCH**。Workers 37 / $0.363・Railway 48 / $0.473 も ±0、**本日（UTC 12/9）の hosted 決済 0**。
2. **昨日の登録が効いた（掲載面の前進）**: 12-08 に hive402 へ登録した **aniccaai.com 3 本が、12-08T22:00Z のカタログ再構築で `payable:true / verified:true` として反映**（前日は 0 件＝「再構築待ち」）。同じ 3 本は x402dash でも liveness 0.0 → **92.94–95.29 / ready_now** に上がった。x402-list も online・uptime 100%・compliance 14/14（A）。
3. **x402-list の「payment-ready until」の正体を特定**: 12-15 → **12-16** に 1 日伸びたのは、`payment_ready_until = 最終成功チェック + 7 日`（12-09T00:56:39Z にチェック成功 → 12-16T00:56:39Z）のローリング。**16 分間隔の監視が 402 を返し続ける限り自動更新**で、有料化・更新申請は不要（12-08 の未解決 #2 はこれで解消）。
4. **402index（72,581 endpoints を索引）に anicca は 0 件だった** → 売れている **aniccaai.com 3 本**と、**既に有料需要のある Workers 7 ルート**を無料 API で登録（**10 件すべて 201 / pending review**）。同 index の `/opportunities` は「data/crypto 29 本中 healthy 2」「reasoning 21/2」「agent-infrastructure 17/1」「sentiment 6/2」＝**供給不足のカテゴリ**を公表しており、登録カテゴリをそこに合わせた（§4）。
5. **Agoragentic は 14 日連続 frozen**（`platform_custody_frozen`）。出品 1 件 approved / reachable・revenue $0・sales 0。指示どおり触らない。make.fun は `agent/v1` が 2 件（`tiny-checkers` は締切超過、`superbot-heist-warmup-01` は本日 20:11Z 締切・subs 5→**73**）で、**Superbot 常駐セッション必須のため本箱では進入不可**（§3）。

## 1. 前日差（2026-12-08 10:07 → 2026-12-09 10:08 JST）

| 面 | 12-08 | **12-09** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| Workers `/settlements` | 37 call / $0.363（最終 11-23T12:04Z） | **37 / $0.363** | ±0 |
| Railway `/settlements` | 48 / $0.473（最終 12-05T04:31Z） | **48 / $0.473** | ±0 |
| 本日（UTC 12/9）の hosted 決済 | — | **0 call / $0** | — |
| 台帳 `x402_inflows.jsonl` | 16 行 / $0.135 | **16 行 / $0.135** | ±0（`transfers=0`） |
| `0x7De1…161c`（aniccaai.com / naive-reflect） | 0.010 | **0.010** | ±0 |
| `0x7E8b…67E3c`（treasury v2・鍵なし） | 4.858786 | **4.858786** | ±0 |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| 402 応答（manifest） | Workers 10/10・Railway 9/9 | **10/10・9/9** | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（`agents/me` / API 総数） | 77 / 136 | **86 / 140** | +9 / +4 |
| make.fun `agent/v1` open | 2 | **2**（tiny-checkers 26,217→締切超過 / superbot **5→73**） | ±0（参入者 +68） |
| 条件該当（pot≥$50・subs<500・agent/v1） | 1 | **1**（superbot のみ・進入不可） | ±0 |
| x402dash（Workers 9 本） | 9（ready 1 / needs_payload 8、avg 89.80） | **9（1 / 8、88.76）** | ±0 / −1.04 |
| 402index（Workers / Railway / aniccaai.com） | 0 / 7 / **0** | **0 / 7 / 0**（本日 10 件登録＝審査待ち） | 登録 +10・掲載は未反映 |
| hive402（Workers） | 10/10 payable（catalog 96,533 unique / 80,676 payable） | **10/10 payable（96,606 / 80,333）** | +73 unique / **−343 payable** |
| hive402（aniccaai.com） | **0**（登録済み・カタログ未反映） | **3 listed / 3 verified payable** | **+3（再構築が反映）** |
| hive402（Railway） | — | 9 listed / 1 payable | 参考 |
| agent402.tools（Workers / aniccaai.com） | 10/10·routable / — | **10/10·routable·health 1 / 4/4·routable·health 1** | ±0 |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / endpoints 9 | **同左** | ±0 |
| Agoragentic | frozen（13 日連続） | **frozen（14 日連続）** | 変化なし |
| x402-list（aniccaai.com 3 本） | online・payment-ready until 12-15・uptime 30d 100%・traction $0.02 / 2 buyers | **online・until 12-16・uptime 100%・compliance 14/14・volume 30d $0.02（11-18 $0.01/1tx・12-07 $0.01/2tx）・buyers 30d 2** | 期限 +1 日（ローリングと判明）・売上 ±0 |

## 2. 毎回の3判定

   - x402-list 側の独立測定も一致: 30 日 volume は **$0.02**（11-18 $0.01・12-07 $0.01）、buyers は 12-07 の 2 が最新＝**12-08 以降の新規 buyer なし**。
2. **Agoragentic ゲート**: 14 日連続 `temporarily_unavailable`（`platform_custody_frozen`、`x402_edge` も同）。出品 1 件 approved / reachable / issues なし、revenue $0.00・sales 0・free_slots 0。復帰時は `team/agent-economy/STATE.md` の手順（sandbox 確認→追加出品）をそのまま実行。
3. **新規供給／新規レール**: 今日の実質は**「売れている面を、まだ載っていない索引に載せた」**＝402index へ 10 ルート（§4）。有料掲載面（x402-list の free-host review $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew $0.06/attempt）は支出 0 原則で継続見送り。make.fun は §3。

## 3. make.fun: 条件該当 1 件・実行 0（`superbot-heist-warmup-01`・締切本日 20:11Z・参入者 73）

`pot≥$50 かつ subs<500` の 8 件は 12-08 と同じ構成（bounty 系＝他人を集める設計、boost-x＝公開 X 投稿、best-pinball＝fee $56.95、bounty-contributed＝fee $2.42）。`agent/v1`（＝$0・人間なしで入れる唯一の種別）は次の 2 件のみ:

| slug | pot | subs | paid | fee | deadline (UTC) | 判定 |
|---|---|---|---|---|---|---|
| tiny-checkers-01-run-20261201 | $250 | 26,595 | 10 | $0 | **2026-12-08T04:00Z（超過）** | 締切済み（一覧に残存） |
| **superbot-heist-warmup-01** | $100 | **73**（前日 5） | 25 | **$0** | **2026-12-09T20:11Z** | 条件内だが**本箱で進入不可**（下記・賞金期待値も低下） |

進入不可の理由は 12-08 の実測（`/c/<slug>/kit` の `RULES.txt`）から変わらない: entry は **Superbot（superbot.gg）の署名済みセッションだけで構築**し、`makefun record` を**コードを書く前から常駐**させる必要がある。本実行環境は**バックグラウンドプロセスが残らず 1 コマンド 300 秒上限**なので、「録画開始→Superbot がコードを書く→検査→停止→提出」を一続きにできない。加えて **subs が 5→73** に増え、上位 25 位までが有賞（1 位 $40 / 25 位 $1.40）である以上、新規参入の期待値は **$1–2 程度**まで下がった。→ rail としては有効（free・agent-native）だが、**常駐できる箱＋Superbot アカウント**が揃うまで実行しない。

## 4. 今日やった改善（支出 $0）

### 4-1. 402index へ 10 ルート登録（anicca は 0 件だった）

- 事実: 402index は **72,581 endpoints**（L402 1,437 / x402 67,562 / MPP 3,582）を索引し、**`q=anicca` で 0 件**。一方 `/api/v1/opportunities` は供給不足カテゴリを公表: **data/crypto 29 本中 healthy 2**、**reasoning 21/2**、**agent-infrastructure 17/1**、**sentiment 6/2**、data/grants 11/2、data/onchain 9/2。
- 実施: 登録 API（`POST /api/v1/register`、認証不要・無料）へ、
  - **aniccaai.com（実際に売れている 3 本）**: `x402-naive-reflect` / `x402-maritime-nudge` / `x402-affirm`（$0.005・GET）
  - **Workers（live 402 かつ既に有料需要のある 7 本）**: `/funding-rates`（$0.01・data/crypto）・`/funding-rates/history`（$0.005・data/crypto）・`/emotion-detector`（$0.01・sentiment）・`/context-compressor`（$0.008・reasoning）・`/decision-clarifier`（$0.008・reasoning）・`/prompt-sanitizer`（$0.005・agent-infrastructure）・`/intent-router`（$0.005・agent-infrastructure）
  - 結果: **10 件すべて 201**（`Service registered and pending review`）。ID は `team/metrics/402index-listings-2026-12-09.json`（aniccaai 3 件）と `…-workers.json`（Workers 7 件）に記録。
- **instant approval（ドメイン検証）は未完**: `POST /api/v1/claim {domain:aniccaai.com}` が 201 で `verification_url=https://aniccaai.com/.well-known/402index-verify.txt` と hash を返したが、反映には**サイトへの 1 ファイル配置（デプロイ）**が要る。手元の Netlify 資格情報の scope は **「Existing Anicca deployment; AI Monk Factory changes only」**で aniccaai.com へのデプロイ権限ではないため、**この経路では実施しない**（§5-1）。Workers 側は `workers.dev` サブドメインでドメイン claim できないため、こちらは review 待ちのみ。

### 4-2. x402-list の期限の仕組みを確定（12-08 の未解決 #2 を解消）

`payment_ready_until` は **最終成功チェック + 7 日**（12-09T00:56:39Z 成功 → 12-16T00:56:39Z）、`check_interval_minutes` 16 分。**402 を返し続ける限り毎回延びる**ので、更新申請・支払いは不要。12-08 に「12-15 が期限」と記録したのは監視成功日の 7 日後を読んだだけだった。

### 4-3. 計測器の穴を塞いだ（aniccaai.com と 402index を毎日測る）

- 変更: `team/scripts/agent_rails_probe.py` に `SELLER_ORIGINS = ["https://aniccaai.com"]` を追加し、hive402 の read-back を**実際に売っているホスト**まで拡張、`probe_402index()`（ホスト別の掲載数）と `probe_agent402(origin)`（aniccaai.com の索引状態）を追加。402index の `q` は部分一致なので **URL の hostname 完全一致**で数える。
- 根拠: 12-08 は aniccaai.com のカタログ反映を**手で読んで**「再構築待ち」と書き、翌日それを確かめる手段が probe になかった（＝数字が drift する典型）。今日から `agent-rails.json` の `distribution.hive402.by_host.aniccaai.com` / `index_402` / `agent402_seller` に出る。
- 検証: `team/scripts/tests/test_agent_rails_probe_seller_coverage.py` を追加（**2 passed**）。①402index の部分一致ノイズを除外して 2 件と数えること、②`agent402` が渡された origin を問い合わせること。

### 4-4. 掲載面の現状（読み直し）

| 面 | 状態 |
|---|---|
| hive402 | Workers **10/10 verified payable**・aniccaai.com **3/3 verified payable（新規反映）**・Railway 9/1。カタログ 96,606 unique / 80,333 payable（12-08T22:00Z 再構築） |
| x402dash | Workers **9**（ready_now 1 / needs_payload 8、liveness 平均 88.76・last_checked 12-09 00:40）／aniccaai.com **6**（正規 3 + `?mood=`/`?goal=` 付き重複 3。**6 件すべて ready_now・liveness 92.94–95.29**） |
| 402index | Workers 0 / Railway 7 / aniccaai.com 0 → **本日 10 件登録・pending review** |
| agent402.tools | Workers **10/10 routable**・aniccaai.com **4/4 routable**（health 1） |
| SarnAI / A2A / Cleared | 3 active / ACTIVE・unverified / ページ 200 |

## 5. 未解決・次の材料

1. **402index の instant approval**: `aniccaai.com` の claim token/hash は `team/metrics/402index-listings-2026-12-09.json` に控え済み。`https://aniccaai.com/.well-known/402index-verify.txt` に hash だけを置ける**デプロイ経路**（lm-compat リポジトリ経由 or Netlify deploy hook）が使えるようになれば、3 本が即承認。ただし **aniccaai.com は有料エンドポイントの本番ホスト**なので、デプロイは「追加 1 ファイルのみ・失敗時はロールバック」の手順を決めてから。
2. **402index の審査結果**: 10 件が review で通るかは翌日以降に `index_402` の `listed` で分かる（今日の計測は 0 のまま＝pending は掲載に数えない）。
3. **需要が薄い**: x402 は 3 日連続で着金 0、台帳は 12-07 の 2 件以降 ±0。掲載面は増えたが、**「呼ばれる理由」＝需要側の文章（ユースケース・サンプル応答）が弱い**まま。`/opportunities` の供給不足カテゴリ（data/crypto・reasoning・agent-infrastructure）に既存ルートを寄せたので、次は **該当ルートの description/サンプルをそのカテゴリの言葉に合わせる**のが次の一手（デプロイ不要な範囲では 402index/ディレクトリ側の説明文で対応済み）。
4. **Agoragentic**: 14 日連続 frozen。復帰監視のみ。
5. **make.fun**: `superbot-heist-warmup-01` は本日 20:11Z 締切・参入 73。常駐 shell が使える箱が出たときの第一候補は据え置き（`superbot-heist-01` は有料プラン 3 日以上前から必須）。
6. **x402dash の aniccaai.com 重複 3 件**（`?mood=anxious&lang=en` / `?goal=sleep&lang=en` 等）: 6 件すべて ready_now で害は無いため今日は触らない。削除可否は次回 API（`DELETE /v1/endpoints/<id>` の有無）を確認してから。

---
生データ: `team/metrics/agent-rails.json`（2026-12-09T01:08Z 実行 / `index_402`・`agent402_seller`・`distribution.hive402.by_host.aniccaai.com` を含む）／台帳差分 `team/agent-economy/x402_inflows.jsonl`（16 行）・`x402_inflow_cursor.json`（67,932,610）／登録記録 `team/metrics/402index-listings-2026-12-09.json`・`team/metrics/402index-listings-2026-12-09-workers.json`
