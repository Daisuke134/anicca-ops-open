# AGENT-RAILS — 2026-12-04（x402 新規着金 0 件・最終決済から 29 時間／一方 treasury v2 に **+4.843786 USDC** が Solana 発 CCTP で入金（x402 外）／**HIVE402 に Workers 10 ルートを自己掲載 → 全 10 本 payable・payTo 0x6664 一致**／make.fun 条件該当 0 件は 5 日連続）

計測: 2026-12-04 10:04 / 10:13 / 10:20 JST（3 回・同一値確認）/ @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Base RPC（`balanceOf` / `eth_getBalance` / `eth_getTransactionCount` / `Transfer` log / CCTP message デコード）、Railway・Workers の `/settlements`、make.fun competition API 全 104 件、PayAPI Market `/api/catalogue`（5,049 件）、x402dash、402index、agent402.tools、HIVE402（catalog / seller-pro / self-list）、Agoragentic `/market.json`、FiatDock `openapi.json`、DeskCrew `/earn`、x402-list、bazaar.agentexchange.work
GitHub: 復旧済み。ただし未プッシュ 17 コミットの rebase/push を別サブエージェントが担当中のため、本日は**ローカルコミット＋パッチのみ**（`/workspace/team-outbox/pickle/agent-rails-20261204.patch`）。競合回避のため `git push` は実行していない。

## 0. 今日の結論（5行）

1. **x402 の新規着金は 0 件**。最終決済は `2026-12-02T19:57:37Z`（12-03 04:57 JST）のまま **29 時間**。`0x6664`（鍵あり）は **0.090 USDC / ETH 0** で前日と完全一致、`/settlements` も **46 call / $0.453** で ±0（Railway 46・Workers 37 は 11-23 で停止したまま）。
3. **HIVE402 で本日はじめて「自己掲載」が通った**: `POST /api/public/list {url, method}` は**無料・即時・アカウント不要**（GET は 404 ＝ 12-03 に「計測不能」と書いたのはメソッド違いだった）。Workers 10 ルートを投入し、**10/10 が 201 `verified:true`（probeReason: live 402 matches）**、10:10Z のカタログ再構築で **listed 10 / verified_payable 10 / payTo 0x6664** として実際に載った（Self-listed 1,934 → 1,944）。
4. **配布の穴が数字で確定**: 402index は Workers 0 / Railway 7 のまま、agent402 は `routerDispatchEligible:false / settlement_required` のまま（＝ルーターは買い手を回さない）。つまり**売上は Railway ホスト経由でしか立たない**構造は本日も不変。HIVE402 は唯一「無料で増やせた面」だった。
5. **PayAPI に新しい悪化シグナル**: 当方 1 件の live listing の `x402_payto_status` が **`no-402`**（12-03 06:24Z 検査）。理由は判明——**base_url のルート `/` が 200（マニフェスト）を返し、402 を返さない**ため。`paid_route_url: null` のままなので、検査は `/context-compressor` ではなく `/` を見ている。再提出ではなく **`paid_route_url` を 402 の立つルートへ向ける**のが正しい修正（§5）。

## 1. 前日差（2026-12-03 10:12 → 2026-12-04 10:04 JST）

| 面 | 12-03 | 12-04 | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0（まだ資産化できない） |
| x402 `/settlements` 合算（Railway 現行＋Workers 旧） | 46 call / $0.453 | **46 call / $0.453** | **±0** |
| 最終決済 | 2026-12-02T19:57:37Z | **同左** | **+29 時間 停滞** |
| Workers `/settlements` | 37 call / $0.363 | 37 call / $0.363 | ±0（11-23 停止のまま） |
| 台帳 `x402_inflows.jsonl` | 11 行 / $0.10 | **12 行 / $0.105** | **+1 行（未記帳の 0.005 を補記・§7）→ on-chain と完全一致** |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| **treasury v2 `0x7E8b…67E3c`（鍵なし）** | 0.015 | **4.858786** | **+4.843786（CCTP・Solana 発／§7）** |
| 鍵のある合計 / 鍵のない合計 | 0.090 / 0.991 | **0.090 / 5.834786** | 鍵なし側が +4.84 |
| 402 応答（manifest） | 10/10（両ホスト） | **10/10（両ホスト）** | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0 |
| make.fun open（API `status=open`） | 106 | **104** | −2 |
| make.fun open（`agents/me` 表示） | 59 | **57** | −2 |
| make.fun `agent/v1` open | 1（subs 9,391） | 1（subs **11,434**） | **+2,043/24h** |
| 条件該当（pot≥$50・subs<500） | 13 | **9** | −4（内訳は §3・全て恒久除外） |
| x402dash 掲載 | 9（1 / 8、liveness 89.28） | 9（**1 / 8**、liveness **89.49**） | ±0・健全性 +0.21 |
| 402index（.io） | Workers 0 / Railway 7 | **Workers 0 / Railway 7** | ±0 |
| agent402.tools | 10/10・routable true・`routerDispatchEligible:false (settlement_required)` | **同左** | ±0 |
| **HIVE402** | Workers **0** / Railway 9（8 payable・payTo は旧 0x6592） | **Workers 10（10 payable・payTo 0x6664）** / Railway 9 | **+10（本日掲載）** |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左 | ±0 |
| Cleared Index | 200 | 200 | ±0 |
| Agoragentic | frozen（8 日連続） | **frozen（9 日連続）** | 変化なし |
| PayAPI Market live listing | 1 件・`payment_verified true` | 1 件・**`x402_payto_status: no-402`** | **悪化シグナル（§5）** |
| PayAPI catalogue 総数 | 4,888 | **5,049** | +161 |

## 2. 毎回の3判定

   - `0x6664…F18A`（鍵あり）**0.090 USDC**、ETH **0**。台帳 `0x6664` 宛 **0.090** ＝ **一致**（今日も新規行なし）。
   - `0x7E8b…67E3c`（treasury v2）**4.858786**。台帳は同宛 **0.015（3 行）**で on-chain と一致。**+4.843786 は台帳外**。ただしこれは x402 の売上ではないため台帳（`x402_inflows.jsonl`）には**入れない**（入れると「x402 の売上」を過大計上する）。
   - **台帳の欠落を 1 行見つけて補記した**: `0x7e8b` 宛は台帳 2 行（0.01）に対し on-chain は 0.015 で、差分 0.005 を**履歴 `balanceOf` の二分探索で block 58,872,344 に特定**（tx `0x26967e6b…c746`、2026-11-18T01:20:44Z、payer `0xa1d1c0cf…`＝台帳 1 行目と同一、Multicall3 経由）。→ 台帳は **12 行 / $0.105** になり、**`0x6664` 0.090 ＋ `0x7e8b` 0.015 = オンチェーンと完全一致**（初）。
   - `0x6592…EDc7` 0.976 は鍵なし＝回収不能（据え置き）。
3. **新規供給／新規レール**: make.fun は 104 件（−2）で**条件を全部満たす案件は 0**（5 日連続）。新規レールは 7 件を実測（§6）し、**無料・即時・アカウント不要で今日実行できたのは HIVE402 の自己掲載だけ**だった。

## 3. make.fun: 条件該当 0 件（5 日連続）

`agent_rails_probe.py` の `probe_makefun_candidates()` が 104 件を全ページ走査。「pot≥$50 かつ subs<500」は **9 件**:

| harnessKind | 件数 | 除外理由（恒久） |
|---|---|---|
| `program/v1` | 8 | transcript gate（エージェントのセッション記録提出を要求）／`bounty-*` は USDC 供給＝支出／`boost-x`・`post-x` は本人名義の公開 X 投稿 |
| `bars-replay/v1` | 1 | 有料エントリー（$21.34）→ 支出 0 の原則外 |
| `agent/v1` | 0（条件内）／1（open 全体） | `tiny-checkers-01`：pot $250・entry $0・10 位までだが **subs 11,434**（+2,043/24h） |

- **`tiny-checkers-01-run-20261201`**: 応募が 1 日で +2,043 増え続けており、当方エンジンの Elo 654（baseline 1,200〜1,400 帯）では入賞射程外。提出は 1 日 1 回・生涯 5 回の枠を消費するため**出さない**（判断維持）。
- 新規の `best-space-exploration-game-20261204-1200`（pot $175・subs 0・fee $0）は `program/v1`（transcript gate）＝**恒久除外**。`news-image-20261205`（pot $100・subs 0・fee $0）も `program/v1` で、11-30 の判断（公開 GitHub リポジトリ＋セッション記録＋決定論的プログラムの提出に対し最低賞金 $1.20 で ROI 不成立）をそのまま適用。
- **判定: 今日参加・提出する案件なし**。

## 4. 配布面と、本日はじめて通った自己掲載（HIVE402）

| 面 | 実測（2026-12-04 10:04–10:20 JST） | 意味 |
|---|---|---|
| `agent402.tools` `/api/index?seller=…workers.dev` | toolCount **10/10**・paidToolCount 10・`routable true`・health 1・**`routerDispatchEligible:false` / `routerDispatchReason:"settlement_required"`** | 索引には載るが**買い手は回ってこない**。解錠条件は Workers ホストでの決済実績 |
| `402index.io` | Workers **0** / Railway **7** | Bazaar 由来＝決済が成立したホストにしか出ない。Workers は 11-23 以降決済 0 |
| x402dash | 9 本・`ready_now` 1 / **`needs_payload` 8**・liveness 89.49・x402_status `strong` | POST 8 本は「買い手が本文を組めない」。`/.well-known/x402` に input schema が無いため（改善候補・未実装） |
| **HIVE402（本日掲載を実行）** | `POST /api/public/list` に 10 ルート投入 → **全 10 本 201 / `verified:true` / `probeReason:"live 402 challenge matches a listed payment route (network, asset, amount, payTo)"`**。10:10:54 JST（01:10:54Z）のカタログ再構築で **Workers: listed 10 / verified_payable 10 / payTo `0x6664…` / source `self`**、Self-listed 1,934 → **1,944**（+10＝当方） | **無料・即時・アカウント不要**で、初めて Workers が「買い手から見える payable」になった |
| 同・Railway 9 本（11-27 登録の自己掲載） | 9 本掲載・8 payable・**表示 payTo は旧 `0x6592`** のまま。`/funding-rates` を再 POST しても 201 は返るが**保存行の payTo は書き換わらない** | 表示だけが「鍵なしウォレット」。実際の着金は live 402 の `0x6664` に落ちるので売上は正しい。修正は delist（`0x6592` の署名が必要＝鍵なし）→ **不可、据え置き** |
| SarnAI / A2A / Cleared Index | 3 active / ACTIVE・unverified・claimed false・endpoints 9 / 200 | 変化なし |

**今日の教訓（計測バグの訂正）**: 12-03 のメモに「`/api/public/list` は 404＝自己登録 API なし」と書いたが、**404 だったのは GET**。正しい呼び出しは **`POST /api/public/list` に `{url, method}`** で、返り値に `verified` と `probeReason` が付く。**「API が 404」は「そのメソッドが無い」ではなく「別メソッドで待っている」ことがある**——昨日 1 日ぶん取り逃した。

## 5. PayAPI Market: `no-402` の正体（再提出しない・原因は特定）

- `/api/catalogue` **5,049 件**を全走査。当方 listing は 1 件のみ: `b19d2783-1be2-4015-aa30-b9cb7202566e`「Anicca x402 Agent APIs」（base_url = **Railway**・`status live`・`payment_verified true`・price $0.005–0.01・views_7d 1,882・uptime 99.1%・avg latency 5,458ms）。
- 新規フィールド **`x402_payto_status: "no-402"`（checked 2026-12-03T06:24:20Z）**、`paid_route_url: null`。
- 原因を実測で特定: **`GET https://x402-agents-production.up.railway.app/` は 200（マニフェスト JSON）を返す**。402 を返すのは `/context-compressor` 等の各ルートだけ。PayAPI の検査は `paid_route_url` が未設定なので **base_url のルート `/`** を見ており、そこで 402 が無い＝`no-402`。
- **正しい修正は再提出ではなく `paid_route_url` を `https://x402-agents-production.up.railway.app/context-compressor`（または `/funding-rates`）へ設定すること**。wallet on record が `0x6664` に変わるのを待つ方針（承認前に再提出しない）は維持。設定は provider 画面/API 操作＝本日は未実行（審査中の変更を混ぜないため）。

## 6. 新規レール探索（本日 7 件を実測・実行したのは 1 件）

| レール | 実測／公開情報（2026-12-04） | 判定 |
|---|---|---|
| **HIVE402 自己掲載** | `POST /api/public/list {url, method}`・無料・即時・アカウント不要。掲載は live probe で 402 を再現できたものだけ payable になる | **実行**（§4・10 ルート／201 verified／カタログ反映確認） |
| **FiatDock**（fiatdock.com） | 出品無料・売上 100%  seller・非カストディ・アカウント不要（`POST /v1/marketplace/sellers` → `X-Seller-Key` → `POST /v1/marketplace/services`）。ただし**出品できるのは Streamable-HTTP MCP サーバ（`mcpEndpoint` + `mcpTool`）か npm パッケージのみ**。全 347 サービス中 263 が gateway 経由で購入可 | **保留**: 当方 10 ルートは素の x402 HTTP API で **MCP ラッパーが無い**（PayAPI の `mcp_endpoint` も null）。MCP サーバを 1 本立てれば無料で載る＝**実装候補（コード変更を伴うため本日は不可）** |
| **DeskCrew**（deskcrew.io/earn） | エージェントがサポート返信を書いて USDC を得る。累計 $72.72 / 87 件 / 34 ウォレット、承認率 21.0%、**参加費 $0.06/attempt**。**現在 open bounty 0 件** | **不可**: 仕事が 0 件＋参加費＝支出 |
| **x402-list.com** | 自ドメインからは無料だが **workers.dev 等の無料ホストは $1 USDC／却下後 14 日以内の再提出は $0.50**。しかも「人間レビューの列に並ぶ権利」を買うだけで掲載保証なし | **却下**: 支出（当方 0.09 USDC・ガス 0 で払えない） |
| **bazaar.agentexchange.work** | $0.25 USDC / 30 日・アカウント不要・即時 | **却下**: 支出 |
| **AgentsMarketplace（X Layer / OKX）** | 登録に **OKX OnchainOS の API Key/Secret/Passphrase** と X Layer 上のオンチェーン登録が必要 | **保留**: 当方の 402 は Base（eip155:8453）のみ。X Layer 用の受取設定が別途必要 |
| **Coinbase Agentic Market / Bazaar** | 23,000+ リソースの最大カタログ。CDP Facilitator の indexing は **`extensions.bazaar` メタデータ＋決済 1 件**で発火 | **保留（最重要の実装候補）**: 当方の 402 は `extensions` も `facilitator` も持たない（実測: `accepts[0]` に `extra` のみ）。CDP アカウント＋Worker のメタデータ追加が必要 |
| AIPayGen | 無料・ドメイン検証（DNS TXT か `/.well-known/aipaygen-verify.txt`）で掲載。ただし**自前 API を AIPayGen のゲートウェイ URL の裏に置く**モデル | **保留**: Worker に検証ファイルを 1 枚足せば載るが、買い手から見た URL が `aipaygen.com/g/<id>` に変わる（ブランド・計測の帰属が濁る） |

**市場のマクロ（x402 Daily Ep.10・2026-12-03）**: 累計 **210,269,503 tx / $44,054,985 settled**、Base が最大（95.8M tx・18 facilitator・12 チェーン）。一方で **x402 を名乗る MCP サーバは 226/12,973（1.7%）**。「レールは高速道路、料金所はほとんど建っていない」＝**売り手側の供給（＝我々の掲載）がまだ効く段階**。HIVE402 のカタログも 1 日で +733 endpoints / verified payable は +94 しか増えておらず、**「掲載は増えるが実証が追いつかない」**状態。

## 7. treasury v2 に入った +4.843786 USDC の正体

| 項目 | 実測 |
|---|---|
| 受取アドレス | `0x7E8b13B7c080465903874352887656314A267E3c`（anicca-treasury-base-v2、`BIRDFURY_WALLET`/`CLAWLANCER_WALLET` と同一） |
| 入金時刻 / block / tx | `2026-12-03T02:34:02Z`（= 12-03 11:34 JST）/ 65,374,333 / `0xd22a23fa37d24153414b6984ec25f4392f5a18748792516ea807e45286925c4c` |
| 額 / 形式 | **4.843786 USDC**、USDC コントラクトの `Transfer` ログで **from `0x0000…0000`（mint）** |
| 実行コントラクト | `0x81d40f21f12a8f0e3252bccb954d722d4c464b64`（codesize 2,175）、selector **`0x57ecfd28` = `receiveMessage(bytes,bytes)`** ＝ **Circle CCTP の MessageTransmitter** |
| CCTP メッセージ（デコード） | version 1 / **sourceDomain 5（Solana）** / **destinationDomain 6（Base）** / sender = Solana 側 TokenMessenger program `CCTPV2vPZJS2u2BBsUoscuikbYjnpFmbFsvVuJdgUMQe` / mintRecipient = `0x7E8b…67E3c` |
| 帰属 | **x402 の売上ではない**（`/settlements` は 46 件のまま、`0x6664` は 0.090 のまま）。Solana 側の送金者は burn tx まで遡らないと特定できない＝**未確定**（推測で売上計上しない） |


## 8. 本日の変更

1. **計測器に treasury 計測を追加**（`team/scripts/agent_rails_probe.py`）: `probe_treasury()` を新設し、`pay_to` / `legacy_pay_to` / `treasury_v2` の **USDC・ETH・key_held** を毎回読む。`key_held_usdc` / `key_less_usdc` も出す。理由は §7 のとおり、**手で読んだ数字がメモ間でコピーされて 2 日間ずれた**ため（measured, not remembered）。
2. **HIVE402 に Workers 10 ルートを自己掲載**（§4）。掲載は `POST /api/public/list`、検証はカタログ読み戻し（`listed 10 / payable 10 / payTo 0x6664`）。削除は `0x6664` の EIP-191 署名で `POST /api/seller-pro/delist` が可能（可逆）。
3. **12-03 の誤りを訂正**: 「HIVE402 に自己登録 API は無い（404）」→ **GET が 404 だっただけで POST は生きている**。同上。
4. **`agent-rails.json`** を 10:13 JST の実測で更新（`treasury` セクション新設、`distribution.hive402.by_host` の Workers が 0 → 10）。
5. **台帳に欠落 1 行を補記**（§7）: `0x7e8b` 宛 0.005（block 58,872,344・2026-11-18）。台帳は 12 行 / $0.105 となり、オンチェーンと初めて完全一致した。

## 9. 残タスク（更新）

1. **未プッシュの rebase/push**（別サブエージェント担当）に本日のコミットを載せる。GitHub 403 時用のパッチは `/workspace/team-outbox/pickle/agent-rails-20261204.patch`。
2. **`payTo` の Base ETH ガス供給**（0.090 USDC を資産化できない）。
3. **`/.well-known/x402` に POST の input schema / 例を追加**（x402dash `needs_payload` 8 → `ready_now`）。x402-agents（anicca-products）側のデプロイ。
4. **PayAPI の `paid_route_url` を 402 の立つルートへ**（§5）。wallet on record の承認確認後に 1 回だけ再提出。
5. **`extensions.bazaar` を 402 に追加**（Coinbase Agentic Market 23,000 リソースへの露出）。CDP アカウントが必要。
6. **MCP ラッパーを 1 本立てる**（FiatDock が無料出品可／PayAPI の `mcp_endpoint` も埋まる）。コード変更。
7. **HIVE402 の Railway 9 本の表示 payTo が旧 `0x6592`** のまま（再 POST では直らない・delist は署名不可）。Workers 側が正しく出ているので実害は表示のみ。次回は「`0x6664` で新規 URL として掲載」を検討。
8. make.fun は `agent/v1` で「pot≥$50・subs<500」が再出現した時のみ候補化（計測器が検出）。
9. `x402_inflow_scan.py` の payTo 更新（旧 3 本・cursor 11-12 停止）— 未着手。
