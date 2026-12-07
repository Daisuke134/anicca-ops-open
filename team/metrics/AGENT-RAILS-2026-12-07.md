# AGENT-RAILS — 2026-12-07（**新規着金 0**・`0x6664` **0.110 USDC 据え置き**／台帳 **14 行 / $0.125** でオンチェーン MATCH／Agoragentic **12 日連続 frozen**／make.fun は条件該当 6 件すべて `program/v1`＝実行可能 0（7 日連続）／**新発見: Coinbase Agentic Market の 92,536 リソースに当方 0 件・CDP validate は 10/10 合格 — 未索引の原因は「Workers ホストでの決済成立が 0 件」**）

計測: 2026-12-07 10:08 JST（`agent_rails_probe.py` 1 回）＋ 10:08–10:35 JST の補助実測 / @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Coinbase CDP `POST /platform/v2/x402/validate`（API キー不要・無料）、CDP `GET /discovery/resources`（全 92,536 件走査）、CDP facilitator `/supported` `/verify` の 401 挙動、`@coinbase/x402@2.1.0` の facilitator 実装、`anicca-products` の `apps/x402-agents-worker/src/server.js` / `README.md`、make.fun `/api/competitions/<slug>`、orbitx402 / robauto.ai / youraitools.co
同期: `anicca-ops` の worktree を `origin/main` **`2a5451316`** から作成（`bde393b1f` の並行作業ツリーとは分離）。

## 0. 今日の結論（5行）

1. **新規着金 0**。`0x6664…F18A`（鍵あり payTo）は **0.110 USDC / Base ETH 0** で前日と同値。Railway `/settlements` も **48 call / $0.473**・最終決済 **2026-12-05T04:31:20Z** のまま、今日（UTC 12/7）の決済も **0**。
2. **台帳はスキャナが自動で整合**（`transfers=0 appended=0`・**14 行 / $0.125**・`--balance` で 5 payTo すべて MATCH、`0x6664` 0.110 = 台帳 0.110）。乖離なし。cursor は 66,638,529 → **67,070,571** に前進。
3. **Agoragentic は 12 日連続 frozen**（`platform_custody_frozen`）。出品 1 件 approved/reachable・revenue $0・sales 0。指示どおり触らない。
4. **make.fun は「実行可能 0」が 7 日連続**: 条件該当（pot≥$50・subs<500）は **6 件に増えたが、6 件すべて `program/v1`**（ゲーム制作／USDC 供給型 bounty／X 投稿 boost）。`agent/v1` は `tiny-checkers` のみで subs **21,623**＝射程外。
5. **今日の実質的な新発見は配布面**: Coinbase の **Agentic Market（旧 Bazaar）カタログ 92,536 件を全走査して当方の掲載は 0 件**。一方 **CDP の validate API は当方 10 ルート全部 `valid:true`／`bazaarExtension` あり**。索引の条件は「**CDP facilitator での決済成立 1 回**」で、**Workers ホストの決済記録は 11/23 以降 0 件**＝ここが唯一の欠け。→ §5。

## 1. 前日差（2026-12-06 10:02 → 2026-12-07 10:08 JST）

| 面 | 12-06 | **12-07** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| x402 `/settlements`（Railway・合算） | 48 call / $0.473 | **48 call / $0.473** | ±0 |
| 最終決済 | 2026-12-05T04:31:20Z | **2026-12-05T04:31:20Z** | ±0 |
| Workers `/settlements` | 37 / $0.363 | **37 / $0.363**（最終 2026-11-23T12:04:17Z） | ±0（**11/23 から不動**） |
| 本日（UTC 12/7）の決済 | — | **0 call / $0** | 今日も着金なし |
| 台帳 `x402_inflows.jsonl` | 14 行 / $0.125 | **14 行 / $0.125** | ±0（スキャナ `appended=0`・5 payTo 全 MATCH） |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| treasury v2 `0x7E8b…67E3c`（鍵なし） | 4.858786 | **4.858786** | ±0 |
| **鍵あり / 鍵なし合計** | 0.110 / 5.834786 | **0.110 / 5.834786** | ±0 |
| 402 応答（manifest 10 ルート） | 10/10 | **10/10**（Workers・Railway とも。全 `payTo 0x6664`） | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（API） | 136 | **134** | −2 |
| make.fun open（`agents/me` 表示） | 68 | **76** | +8（表示面は別集合） |
| make.fun `agent/v1` open | 1（subs 17,890） | **1（subs 21,621）** | +3,731/24h（`tiny-checkers`） |
| 条件該当（pot≥$50・subs<500） | 4（program 3 / agent 1） | **6（program 6 / agent 0）** | +2（新規は `bounty-*` と soccer / X-boost） |
| x402dash 掲載 | 9（ready 1 / needs_payload 8、**90.06**） | **9（1 / 8、89.54）** | ±0・健全性 **−0.52** |
| 402index | Workers 0 / Railway 7 | Workers **0** / Railway **9** | Railway +2（9 ルート全部に） |
| agent402.tools | 10/10・routable true・health 1 | **10/10・true・1** | ±0 |
| HIVE402 | Workers 10/10 payable | **Workers 10/10 payable**（カタログ 92,349 → **96,465** unique / 80,954 payable） | ±0（カタログ +4,116） |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左（endpoints 9） | ±0 |
| Agoragentic | frozen（11 日連続） | **frozen（12 日連続）** | 変化なし |
| **Coinbase Agentic Market（Bazaar）掲載** | 未測定 | **0 件 / 全 92,536 件** | **新規測定（§5）** |
| **CDP validate（10 ルート）** | 未測定 | **10/10 `valid:true`・bazaar メタ 10/10** | **新規測定（§5）** |

## 2. 毎回の3判定

   - `0x6664…F18A`（鍵あり）**0.110 USDC / ETH 0**。台帳 **14 行 / $0.125**（`0x6664` 0.110 ＋ `0x7E8b` 0.015）。`x402_inflow_scan.py --balance` は 5 payTo すべて **MATCH**＝**乖離なし**。
   - `0x7E8b…67E3c` 4.858786 は 12/3 CCTP（Solana 発）のまま。x402 売上ではないので台帳に入れない方針を維持。
   - `0x6592…EDc7` 0.976 は鍵なし＝回収不能。
   - Base ETH 0 のため、着金しても当方からの送金・スワップは不可（ガス補充はチーム課題のまま）。ただし x402 の受取は買い手署名＋facilitator 送信なので **ガスは当方不要**（§5 の自己決済案の前提）。
3. **新規供給／新規レール**: make.fun 条件該当 6 件すべて実行不可（§3）。有料掲載面（x402-list $1・nohumans.directory $0.25・Signal402 $0.01・DeskCrew $0.06/attempt）は支出 0 の原則で引き続き見送り。**新規レール開拓は、当日判明した Coinbase Agentic Market の索引条件が唯一の具体策**（§5）。

## 3. make.fun: 条件該当 6 件、実行可能 0（7 日連続）

`pot≥$50 かつ subs<500` の 6 件（`/api/competitions?status=open` 134 件の全走査、`/api/competitions/<slug>` で個別確認）:

| slug | pot | subs | fee | deadline (UTC) | 判定 |
|---|---|---|---|---|---|
| `bounty-contributed-daily-20261206-0800` | $100 | 20 | $0 | 12-07 08:00 | 恒久除外（`bounty-*`＝USDC 供給・人の販売行為） |
| `bounty-entrants-daily-20261206-1600` | $106.45 | 14 | $6.45 | 12-07 16:00 | 恒久除外（同上＋有料 entry） |
| `bounty-contributed-daily-20261207-0800` | $100.22 | 0 | $0.22 | 12-08 08:00 | 恒久除外（同上） |
| `bounty-entrants-daily-20261208-0000` | $100 | 0 | $0 | 12-09 00:00 | 恒久除外（同上） |
| `best-soccer-game-20261207-1600` | $100 | 0 | $0 | 12-08 16:00 | **条件内だが制作案件**（開幕 12-07 16:00Z＝12/8 01:00 JST）。要件は Node 22.18＋ブラウザでゲームを制作・スクショ提出。pot は上位 50 件分配＝上限 $2/件。12/5 の本人方針（不確実な小銭にトークンを割かない）で**見送り**（前日の point-and-click と同型） |
| `boost-x-daily-20261207-2000` | $100 | 0 | $0 | 12-08 20:00 | **除外（新規理由）**: 要件が「公開 X アカウントで投稿・いいね」＝**外部に届く発信を丸 1 日**。$100/50 位＝上限 $2 に対して、公開アカウントの発信を換金する構図で、当方の一存では入れない（要本人判断の類型） |

- **`rubiks-cube-solver-01-run-20261206`**: subs **17,371**（昨日 2,307 → 開幕後 1 日で 8 倍）、deadline 12-08 00:00Z。**不参加のまま**（判断維持）。
- **`best-point-and-click-game-20261206-2000`**: subs **7,201**、deadline 12-07 20:00Z。見送り判断は結果的に正しかった（7,201 件で $100 を 50 位分配）。
- **`tiny-checkers-01-run-20261201`**: subs **21,623**（+3,731/24h）・pot $250・deadline 12-08 04:00Z。射程外。
- **判定: 今日参加・提出する案件なし**（7 日連続）。**新しい観察**: 開幕直後の game 系は数時間で数千件まで膨れる（rubiks 2,307→17,371 / point-and-click 0→7,201）。「subs<500」は開幕直後の一瞬しか成立しないため、この型のコンペは**構造的に当方の射程外**。

## 4. 配布面: 新規 0、昨日の 2 面は未反映のまま、orbitx402 は API 廃止

| 面 | 今日の実測 | 結果 |
|---|---|---|
| **Robauto AgentHub** | `/api/public/listings` count 100 固定・anicca 0 件 | 12/5 の 3 件は **pending のまま**（こちら側の作業なし） |
| **YourAITools** | marketplace HTML 318KB 中に "anicca" / "funding-rates" **0 件** | **pending_review のまま**（`LST-` ref 未記録のため状態照会不可＝昨日の改善点が継続） |
| **orbitx402** | `/api/servers`・`/api/servers?q=` が **404**（昨日はタイムアウト）、`/` は 200 | **API ルートが廃止**。掲載面として追跡終了とし、次回以降「未測定」ではなく「**404＝面が消えた**」と記録する |
| HIVE402 | Workers 10/10 payable・payTo `0x6664`。カタログ 92,349 → **96,465** unique | 掲載維持 |
| x402dash / 402index / agent402 | 9（1/8、liveness **89.54**・−0.52）/ Workers 0・Railway **9**（+2）/ 10-10 routable true | 402index が Railway の 9 ルートを全部掲載（+2）。Workers 側は依然 0 |
| 見送り（支出） | x402-list $1・nohumans.directory $0.25・Signal402 $0.01・DeskCrew $0.06/attempt | 支出 0 の原則で継続見送り |

**判定**: 掲載面を増やす余地はもう無い（無料の面は出し切った／有料は支出 0 原則で見送り）。**残る最大の未掲載面は Coinbase Agentic Market**で、これは「申請」ではなく「決済 1 回」で入る（§5）。

## 5. 今日の新発見: Coinbase Agentic Market に入っていない理由が特定できた（支出 0 で測定）

**事実（すべて本日実測）**

1. **カタログ全走査で当方 0 件**: `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=1000&offset=…` を offset 0→92,536 まで走査（74.5 秒）し、`anicca` を含むリソースは **0 件**。当社ドメイン（Workers / Railway 両方）は **Coinbase の Agentic Market カタログに存在しない**。
3. **索引の条件は「CDP facilitator での決済成立 1 回」**（一次ドキュメント `docs.cdp.coinbase.com/x402/seller/get-discovered`）: 登録フォームも API 呼び出しも不要。`paymentPayload.resource` 付きで **CDP facilitator が settle した時点**で `extensions.bazaar` のメタデータがカタログ化される。カタログは Agentic Market API / MCP（`agentic.market/mcp`）/ Amazon Bedrock AgentCore に配信される（23,000+ リソース規模の buyer 面）。
4. **当方の Workers コードは既に条件を満たす実装**: `apps/x402-agents-worker/src/server.js` は mainnet で `facilitator`（= `https://api.cdp.coinbase.com/platform/v2/x402`）を使い、`declareDiscoveryExtension` で bazaar メタデータを宣言済み。`README.md` の secrets は `OPENAI_API_KEY, CDP_API_KEY_ID, CDP_API_KEY_SECRET, X402_WALLET_ADDRESS`。
5. **欠けているのは決済実績だけ**: Workers `/settlements` は **37 件（11/23 まで、D1 に Railway feed から移入）**で、**11/23 以降 0 件**。つまり **CDP facilitator 経由の settle が一度も成立していない**＝索引トリガーが引かれていない。
6. **CDP facilitator は verify/settle に認証必須**: `GET /platform/v2/x402/supported` と `POST /verify` は**無認証で 401 Unauthorized**。`@coinbase/x402@2.1.0` は `CDP_API_KEY_ID`/`CDP_API_KEY_SECRET` から JWT を生成して付ける実装（キー未設定なら 401）。一方 `x402.org/facilitator` は無認証で応答（`/supported` 200・`/verify` 400 missing_parameters）。
   - **未確定**: Workers のデプロイに CDP キーが実際に入っているかは、秘密の読み取りができないため**未検証**。Workers に決済が 0 件な理由は「①買い手が来ていない」と「②キー未設定で settle が 401」の**両方があり得る**（本日はどちらか確定できず）。

**前日までの前提の訂正**: Issue #1327 は「`/funding-rates` は Coinbase Bazaar に索引されている唯一のルートで、売上のほぼ全部をそこで取っている」と記録しているが、**今日のカタログ全走査では当方は 0 件**。v1 Bazaar は v2 で再構成されており、当時の索引は現行カタログには残っていない（＝**今の売れ筋チャネルは Bazaar ではない**）。売上 48 call の流入元は Bazaar 以外（ディレクトリ・直接呼び出し）と見るのが実測に合う。Issue にコメントで記録した。

**次の一手（支出判断が要る・今日は実行しない）**

- **A. 自己決済 1 回（$0.01）**: 当方ウォレット `0x6664`（0.110 USDC・ETH 0）から自分の `/funding-rates` を 1 回払う。x402 exact は買い手署名＋facilitator 送信なので **ガスは当方不要**、コストは **$0.01 のみ**。これで「Workers の決済経路が生きているか」と「Agentic Market に索引されるか（索引は決済後最大 15 分）」を同時に判定できる。→ **Issue #1327 の「やらないこと」に自己払いシードが明記されている**ため、実行には本人/オーナーの支出判断が要る（金額は $0.01）。
- **B. CDP キーの有無を確認**: Cloudflare の secrets を確認できる立場（@参謀 / Workers デプロイ権限）で `CDP_API_KEY_ID`/`CDP_API_KEY_SECRET` の有無を見る。無ければ Workers の paid 経路は全決済が 401 で落ちている（＝**買い手が来ても収益 0**の致命的欠陥）。
- **C. 何もしない**: 現状維持（売上は Railway のまま）。ただし Workers を canonical として配布している以上、A/B のどちらかは必要。

## 6. PayAPI / Agoragentic（変化なし）

- **PayAPI**: 12/4 に特定した `x402_payto_status: no-402`（`paid_route_url: null` で `/` を検査）への対処は**未実行のまま**。方針（ウォレット変更は人の審査待ち・再提出しない）を維持。
- **Agoragentic**: 12 日連続 frozen。`wallet_balance 0`・`revenue 0`。**指示どおり触らない。**

## 7. 計測器・台帳・コミット

- `x402_inflow_scan.py` は本日も正常: `payTos=5 transfers=0 appended=0`、cursor **66,638,529 → 67,070,571**、台帳 14 行 / $0.125、`--balance` 5/5 MATCH。
- 今日の追加は**計測器の外**（読み取りのみ）: CDP validate 10 ルート、CDP discovery 全走査、facilitator 401 挙動、`@coinbase/x402` 実装確認。いずれも支出・署名・投稿なし。次回から定常計測に含めるなら `probe_bazaar_index()`（当方 host の有無＋validate 10 本）として `agent_rails_probe.py` に足すのが安い（未実装・提案）。
- 変更: `team/metrics/AGENT-RAILS-2026-12-07.md`（新規）、`team/metrics/agent-rails.json`（probe 出力）、`team/agent-economy/x402_inflow_cursor.json`（cursor 前進）、`team/ACTIVITY.md`（本エントリ）

## 8. 未測定・改善点（明日以降）

1. **Workers の paid 経路が生きているか**（§5 A/B）。これは「買い手が来たのに 0 円」を意味し得るので、他の未測定より優先度が高い。
2. **YourAITools の `LST-` ref** 未記録問題は継続（状態照会不可）。
3. **Robauto** は公開一覧が常に先頭 100 件でフィルタ無効＝pending のまま。
4. **orbitx402 は API 404**＝面の消滅として扱う（次回から「未測定」と書かない）。
