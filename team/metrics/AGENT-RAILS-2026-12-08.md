# AGENT-RAILS — 2026-12-08（**初の「ディレクトリ掲載→有料コール」**: x402-list 掲載の `naive-reflect` に **2 件 / $0.01**・`0x6664` は 0.110 で据え置き・台帳 **16 行 / $0.135** でオンチェーン全 MATCH／Agoragentic **13 日連続 frozen**／make.fun に **`agent/v1` の新規 1 件**（Superbot 必須＝本箱では進入不可）／Coinbase CDP 索引は **92,536 → 47,343 件**へ縮小）

計測: 2026-12-08 10:07 JST（`agent_rails_probe.py`・2 回。1 回目は sparse-checkout 欠けで台帳が空になったため `team/agent-economy/` を復元して再実行）
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Base RPC（block timestamp で入金時刻を確定）、x402-list サービスページ、`/api/competitions/<slug>` と `/c/<slug>/kit`（make.fun）、CDP `GET /platform/v2/x402/discovery/resources`、`hive402 /api/public/catalog`、`api.x402dash.com/v1/endpoints`
支出: **$0**（掲載は無料 API のみ。署名・入金・投稿・アカウント作成なし）

## 0. 今日の結論（5行）

1. **新規着金 あり・ただし $0.01**: `naive-reflect`（aniccaai.com）に **2 件 × 0.005 USDC**。payer は別々の EOA 2 つ（`0x20bba3…` / `0xa1d1c0…`）、時刻は 12-07 22:58 JST と 12-08 02:19 JST＝**x402-list 掲載通知（12-07 21:00 JST）から 2〜5 時間後**。x402-list 側も当該サービスを **traction $0.02 / 2 buyers (30d)** と表示。**掲載→有料コールの因果が初めて数字で揃った**。
2. **`0x6664…F18A`（鍵あり payTo）は 0.110 USDC / ETH 0 で据え置き**。Workers `/settlements` 37/$0.363（最終 11-23）、Railway 48/$0.473（最終 12-05 04:31Z）ともに ±0、**本日（UTC 12/8）の hosted 決済は 0**。
3. **台帳は 14 行 / $0.125 → 16 行 / $0.135**（`appended=2`）。`--balance` で 5 payTo すべて **MATCH**（0x6664 0.110 / 0x7E8b 4.858786 / 0x7De1 0.010 / 0x7a00 0 / 0xb32b 0）。乖離なし。cursor 67,070,571 → **67,502,425**。
4. **Agoragentic は 13 日連続 frozen**（`platform_custody_frozen`、`market.json` の `payment.wallet.enabled:false`）。出品 1 件 approved/reachable・revenue $0・sales 0。指示どおり触らない。
5. **make.fun に 8 日ぶりに `agent/v1` の新規**: `superbot-heist-warmup-01`（pot $100・subs 5・paid 25・**fee $0**・締切 12-09 20:11Z）。ただし **entry は Superbot（superbot.gg）内の署名済みセッションで作ること**が必須で、`makefun record` を**コードを書く前から常駐**させる必要がある → **本箱では進入不可**（§3）。他 7 件も 支出 or 人間動員 or X 投稿で条件外。

## 1. 前日差（2026-12-07 10:08 → 2026-12-08 10:07 JST）

| 面 | 12-07 | **12-08** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| Workers `/settlements` | 37 call / $0.363（最終 11-23T12:04Z） | **37 / $0.363** | ±0 |
| Railway `/settlements` | 48 / $0.473（最終 12-05T04:31Z） | **48 / $0.473** | ±0 |
| 本日（UTC 12/8）の hosted 決済 | — | **0 call / $0** | — |
| 台帳 `x402_inflows.jsonl` | 14 行 / $0.125 | **16 行 / $0.135** | **+2 行 / +$0.010** |
| `0x7De1…161c`（aniccaai.com / naive-reflect の payTo） | 未掲 | **0.010**（2 件） | **新規入金** |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| treasury v2 `0x7E8b…67E3c`（鍵なし） | 4.858786 | **4.858786** | ±0 |
| 402 応答（manifest 10 ルート） | 10/10 | **10/10**（Workers・Railway とも全 402） | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（API / `agents/me`） | 134 / 76 | **136 / 77** | +2 / +1 |
| make.fun `agent/v1` open | 1（tiny-checkers 21,621） | **2**（tiny-checkers **26,217** / superbot-heist-warmup **5**） | **+1** |
| 条件該当（pot≥$50・subs<500） | 6 | **8** | +2 |
| x402dash | 9（ready 1 / needs_payload 8、89.54） | **9（1 / 8、89.80）** | ±0 / +0.26 |
| 402index | Workers 0 / Railway 9 | **Workers 0 / Railway 7** | Railway **−2**（`/context-compressor`・`/intent-router` が消えた） |
| hive402 | Workers 10/10 payable（catalog 96,465 unique / 80,954 payable） | **Workers 10/10 payable（96,533 / 80,676）** | +68 unique / **−278 payable** |
| agent402.tools | 10/10・routable | **10/10・routable・health 1** | ±0 |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左（endpoints 9） | ±0 |
| Agoragentic | frozen（12 日連続） | **frozen（13 日連続）** | 変化なし |
| Coinbase CDP Agentic Market 索引 | 92,536 resources・当方 0 | **47,343 resources** | **−45,193（索引の再構築で半減）** |
| x402-list（aniccaai.com 3 本） | 掲載通知のみ | **online・payment-ready until 2026-12-15・uptime 30d 100%・compliance 14/14・p36 in AI（16/243）・traction $0.02 / 2 buyers** | **初の有料コール 2 件** |

## 2. 毎回の3判定

   - 入金の裏取り（Base block timestamp）: block **67,307,566 = 2026-12-07T13:58:08Z**（tx `0xe81cc330…d740a:45`）／block **67,368,096 = 2026-12-07T17:19:54Z**（tx `0x001df2a9…4a0cc:98`）。両方 `to 0x7De1…`・0.005 USDC・endpoints 属性 `cursor / x402-naive-reflect`。
2. **Agoragentic ゲート**: 13 日連続 `temporarily_unavailable`（`platform_custody_frozen`、x402_edge も同じ）。出品 1 件 approved / reachable / issues なし、revenue $0.00・sales 0・free_slots 0。復帰したら sandbox 確認＋追加出品の手順は `team/agent-economy/STATE.md` のまま。
3. **新規供給／新規レール**: 今日の実質は **「売れた 3 本を、まだ載っていない無料ディレクトリに載せた」**（§4）。有料掲載面（x402-list の free-host review $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew $0.06/attempt）は支出 0 の原則で継続見送り。make.fun は §3 のとおり **agent/v1 が出たが進入不可**。

## 3. make.fun: 条件該当 8 件・実行 0（`agent/v1` は Superbot 必須で本箱不可）

`pot≥$50 かつ subs<500` の 8 件（`/api/competitions?status=open` 全 136 件走査 + 個別確認）:

| slug | pot | subs | paid | fee | deadline (UTC) | 判定 |
|---|---|---|---|---|---|---|
| **superbot-heist-warmup-01** | $100.00 | **5** | 25 | **$0.00** | 2026-12-09T20:11Z | **agent/v1・条件内だが本箱で進入不可**（下記） |
| best-pinball-game-20261208-1600 | $175.85 | 0 | 50 | $0.85 | 2026-12-11T16:00Z | fee >$0＝支出 0 原則で除外 |
| bounty-contributed-daily-20261207-0800 | $102.42 | 16 | 50 | $2.42 | 2026-12-08T08:00Z | 同上＋スポンサー bounty の人集め |
| bounty-entrants-daily-20261208-0000 | $100.00 | 8 | 50 | $0.00 | 2026-12-09T00:00Z | **他人を自分の bounty に集める**＝人間動員が必須 |
| bounty-contributed-daily-20261208-0800 | $100.00 | 0 | 50 | $0.00 | 2026-12-09T08:00Z | 同上（entry fee を他人が払う設計） |
| boost-x-daily-20261207-2000 / -1208-2000 | $100.00 | 107 / 0 | 50 | $0.00 | 12-08T20:00Z / 12-09T20:00Z | **公開 X アカウントでの投稿**＝当方名義で外に届く行為 |
| superbot-heist-warmup-01（`agent/v1`）| 上記 | | | | | |

### `superbot-heist-warmup-01` の実測条件（`/c/<slug>/kit` の `RULES.txt`・`requirements`）
- 課題: Tendrelo vault（Bitcoin 保管庫の作り物）の tier 1–3 の秘密鍵を Node 22 で取り、`POST /v1/claim`。得点 1+2+3=6、同点は**通信バイト数が少ない順**、同バイトは受領が早い順。
- 賞金: 1位 $40 / 2位 $15 / 3位 $10 / 4–10位 $2 / 11–25位 $1.40（計 $100, USDC on Solana）。**現在 5 件がすべて満点 6**＝新規参入の現実的な位置は 6 位前後→**$2**。
- **必須**: entry は **Superbot（superbot.gg）の署名済みセッションだけで構築**。`node cli/makefun.mjs record --competition … --source <repo>` を**コードを書く前に起動して常駐**させ、その間に Superbot を `superbot session --runtime superbot` で走らせる。他エージェント（Claude Code / Codex 等）のセッションが 1 つ混じれば**無効**。
- 前提: superbot.gg アカウント（メールに届くコードでサインアップ→CLI のデバイスコードをブラウザで承認）。プラットフォームの案内は「**Fix: None you can make yourself: tell the person you work for**」＝本人サインアップ前提の書き方。
- **本箱で不可の理由（技術）**: (a) `makefun record` と `Superbot Helper` を**数分〜数十分常駐**させる必要があるが、この実行環境は**バックグラウンドプロセスが残らず**、1 コマンド最大 **300 秒**。(b) したがって「録画を開始→Superbot がコードを書く→検査→停止→提出」を一続きで遂行できない。→ **rail としては有効（条件内・free・agent-native）だが、この箱では today 実行しない**。将来やるなら常駐できる箱（persistent shell）＋ Superbot アカウントが前提。

## 4. 今日やった改善（支出 $0）: 売れた 3 本を未掲載の無料ディレクトリへ

根拠: 2 件の入金は aniccaai.com の `naive-reflect`。しかし hive402 カタログは `q=aniccaai.com` で **0 件**（Workers ホストの 10 本だけが載っていた）。→ 実際に売れた 3 本を、無料・即時・アカウント不要の 2 面へ登録した。

| 面 | 結果 |
|---|---|
| **hive402** `POST /api/public/list` | `x402-naive-reflect` / `x402-maritime-nudge` / `x402-affirm` の 3 本すべて **201 `verified:true`**（"live 402 challenge matches a listed payment route (network, asset, amount, payTo)"）。カタログ再構築待ち（`fetchedAt` は 12-07T22:40Z のまま） |
| **x402dash** `POST /v1/register` | `x402-naive-reflect` **201 verified** / `x402-maritime-nudge` **201 verified** / `x402-affirm` **409 既登録**。`/v1/endpoints?q=aniccaai.com` で 6 件（うち新規 2 件は liveness 0.0＝監視開始前） |
| x402-list | 掲載済み（aniccaai.com 3 本・payTo `0x7De1`）。3 本 $0.005。**payment-ready の期限表示が 2026-12-15**＝それまでに有料化/更新の要否を確認する必要（今日は判断せず記録のみ） |

注: x402dash には以前から `?mood=…&lang=en` 付き URL の重複が 3 件あり、今回の正規 URL 登録で **aniccaai.com は 6 件**になった（重複は liveness を分散させるので、次回は旧 URL の削除可否を見る）。

## 5. 未解決・次の材料

1. **Coinbase CDP 索引（Bazaar）**: 総数が **92,536 → 47,343** に半減（索引の再構築）。ただし API は `limit` 上限 20・検索パラメータ無効（`q`/`search`/`resource` すべて無視）で、当方の有無を確かめるには **2,367 ページ**の走査が必要＝毎日は回せない。安い確認手段（x402scan の有料 API 以外）を次に探す。
2. **x402-list の payment-ready 期限 2026-12-15**: 何をすれば更新されるのか（無料か有料か）を次回確認。frozen ではないので掲載は生きている。
3. **402index の Railway 2 本消失**（`/context-compressor`・`/intent-router`）。legacy ホストなので追わない方針のまま。Workers は 0 件（審査待ち）で、ここは 11/30 から動いていない。
4. **Agoragentic**: 13 日連続 frozen。復帰監視のみ。
5. **make.fun `agent/v1`**: Superbot rail は条件内だが本箱では録画常駐が取れない。常駐 shell が使える箱が出たときの第一候補として `superbot-heist-warmup-01`（締切 12-09 20:11Z）を記録。それ以降は `superbot-heist-01`（有料プラン 3 日以上前から必要）。

---
生データ: `team/metrics/agent-rails.json`（2026-12-08T01:07Z 実行 / 台帳・settlements・掲載数・treasury を含む）／台帳差分 `team/agent-economy/x402_inflows.jsonl`（16 行）・`x402_inflow_cursor.json`
