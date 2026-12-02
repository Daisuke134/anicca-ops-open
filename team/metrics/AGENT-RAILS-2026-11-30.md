# AGENT-RAILS — 2026-11-30（canonical host が Workers に移り、9/9 が実測で揃った日／需要は /funding-rates に集中と判明）

計測: 2026-11-30 10:08–10:14 JST / @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
本日 `probe_settlements()` を追加（§4）。ディレクトリ掲載数ではなく「実際に支払われた呼び出し」を毎日測るため。

## 0. 今日の結論（3行）

1. **x402 は 9/9 が実測で生存**（`/.well-known/x402` の manifest 9本すべて 402）＝新ホスト `x402-agents.anicca-ai.workers.dev` と旧 Railway の**両方**で 9/9。11-29 に「6/9」と書いたのは計測リストの誤り（§3）。
3. **x402 の累計売上は $0.363／37 call で、うち 34 call（92%）が `/funding-rates`（$0.01 GET）**。POST の文章系8本は合計2 call。**需要は GET 型データ商品にだけ存在する**（§4）。

## 1. 前日差（2026-11-29 10:14 → 2026-11-30 10:08 JST）

| 面 | 11-29 | 11-30 | 差 |
|---|---|---|---|
| make.fun 受取（Solana USDC・自前 keypair） | 0.25（paid・grant 1件） | 0.25（paid・grant 1件） | **±0** |
| make.fun open competitions | 18 | 16 | −2（最大 `make-minecraft-01` $1,000 / 11-30 21:00Z 締切。恒久除外は §5） |
| x402 canonical origin | Railway `x402-agents-production` | **Workers `x402-agents.anicca-ai.workers.dev`**（Railway も生かしたまま） | **移行完了** |
| x402 `payTo` | `0x6664…F18A`（鍵あり） | 同左 | ±0 |
| 旧 `0x6592…EDc7`（鍵なし）滞留在庫 | 0.976 | **0.976** | ±0（回収不能のまま） |
| 402 応答（manifest 9本） | 6/9（旧計測＝誤り） | **9/9（Workers）／9/9（Railway）** | **計測是正＋全ルート生存** |
| `/settlements` 累計 | 37 call / $0.363 | 37 call / **$0.363**（最終 11-23 12:04Z） | **±0** |
| x402dash 掲載 | 8（liveness 89.41） | **9**（`ready_now` 1 / `needs_payload` 8、liveness 89.54、`x402_status: strong`） | +1 |
| 402index | Railway 9（Workers は 11-29 20:36 に 9/9 送信＝審査中） | Railway 9 ／ **Workers 0（pending review のまま約14h）** | 変化なし（運営審査待ち） |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false | 同左（card 内 endpoints 9） | ±0 |
| Cleared Index | 200 | 200 | ±0 |
| hive402 公開API | 404 | 404 | 変化なし |
| Agoragentic | `temporarily_unavailable`（`platform_custody_frozen`） | 同左。出品1・approved・sandbox reachable・revenue $0.00・free slots 0 | 変化なし |
| PayanAgent `GET /api/v1/discover` | 500（09:32 実測） | **500 継続**（10:11 実測、`{"error":"Internal server error"}`） | 変化なし（Issue #1307） |

## 2. 毎回の3判定

2. **Agoragentic ゲート**: `payment.wallet.status = temporarily_unavailable`（`platform_custody_frozen`）、`x402_edge = temporarily_unavailable`。指示どおり**何もしていない**（出品は済み・approved）。
3. **新規供給／新規レール**: 「賞金 ≥ $50 かつ 応募 < 500」は 0件のまま（`make-minecraft-01` は 11-28 時点 744応募）。加えて make.fun は `program/v1` の transcript gate（システムプロンプト提出要求）で**恒久除外**、SwarmMemo は §5 のとおり **ROI 基準未満で除外判定**。→ **本日打つ価値のある新規レールは 0**。

## 3. 「6/9」の是正と #1310 の前提否定（重要な訂正）

11-29 の記録は `endpoint_liveness` を「ディレクトリが掲げる9本」の固定リストで測っていた。ところがそのリストは **`/task-decomposer` `/meeting-notes` `/email-triage` という製品に存在しない3本**（登録当時の古い名前）を含み、逆に実在の `/emotion-detector` `/buddhist-counsel` `/decision-clarifier` を含んでいなかった。本日の実測（curl、両ホスト）:

| ルート | Railway | Workers |
|---|---|---|
| manifest 9本（context-compressor / emotion-detector / buddhist-counsel / focus-coach / habit-designer / prompt-sanitizer / decision-clarifier / intent-router / funding-rates） | **すべて 402** | **すべて 402** |
| `/task-decomposer`（製品外） | 404 | 404 |

したがって **Issue #1310「本番が 11-07 ビルドのまま: 9本中3本が404（実態6/9）」の前提は成立しない**。404 の3本は「ビルドに入っていない製品ルート」ではなく**最初から製品ではない幽霊ルート**であり、manifest の9本は Railway でも全部 402 を返している。加えて canonical host は 11-29 20:2x に Workers へ移り（anicca-products PR #997 merged、`team/infra/CLOUDFLARE-MIGRATION-STATUS-2026-11-29.md`）、source repo 不整合という原因自体も解消方向にある。→ #1310 は**根拠を付けて close**（幽霊ルートの整理はディレクトリ側の掃除タスクとして残す）。
（掃除対象: `x402dash` の `needs_payload` 8 と hive402 の 404 は、この幽霊ルートを見ている可能性が高い。）

## 4. 新発見: x402 の需要は `/funding-rates` に集中している（`probe_settlements()` を新設）

本サービスの `/settlements`（公開・37件）を初めて集計した。

| route | 呼び出し | USDC | 構成比 |
|---|---|---|---|
| `/funding-rates`（GET・$0.01） | 34 | 0.340 | **93.7%** |
| `/funding-rates/`（末尾スラッシュ別集計） | 1 | 0.010 | 2.8% |
| `/context-compressor`（POST・$0.008） | 1 | 0.008 | 2.2% |
| `/intent-router`（POST・$0.005） | 1 | 0.005 | 1.4% |
| **計** | **37** | **0.363** | 期間 2026-07-27〜2026-11-23 |

読み方（判定）:
- **買われているのは「安い GET データ」だけ**。文章生成系の POST 8本は 4か月で2 call。ディレクトリ掲載（x402scan / x402dash / 402index / SarnAI / A2A / Cleared Index）を増やしても、POST 系の需要は動いていない。
- 転換しているチャネルは **Coinbase Bazaar 系**（`/funding-rates` だけが Bazaar に索引されている、という従来の観測と整合）。他のディレクトリは「掲載されているが呼ばれない」。
- したがって **x402 で売上を作る方向は「GET 型のデータ/クエリ商品を増やし、Bazaar に載せ、$0.005–0.01 の低単価で大量に呼ばせる」**であり、文章系 API の拡充・追加出品ではない。
- 数字の現実: 4か月 $0.363 ＝ **月$0.09**。$10k MRR の証明は当面 Client Work／ニュースレター側が担う（このレールは「入ったら鍵のある口座に落ちる」まで来た、が現状の需要はほぼゼロ）。

## 5. 新規 No-HITL レールの探索判定（本日で打ち切り・再探索しない）

| 面 | 実測（2026-11-30） | 判定 |
|---|---|---|
| **make.fun** | `program/v1` は transcript gate で提出不可（11-29 確定）／賞金≥$50 全件が応募 744〜12,102 | **恒久除外**（維持） |
| **AuraGate** | Arc **Testnet** のみ（実収益ゼロ） | 除外維持（Base 対応が来たら再評価） |
| **PayanAgent** | 公開読み取り 500（10:11 実測・09:32 から変化なし） | 復旧待ち（Issue #1307） |
| **agent402.tools** | register 404「retired」 | 経路消滅・再探索しない |
| **402lounge** | 新ホストへの listing 付け替えを 11-29 20:29 にメール依頼済み（返信なし）。self-serve に URL 変更 API なし | 返信待ち（Railway 削除の唯一のブロッカー） |

→ **本日の新規レール開拓は 0 件**（有望候補なし。時間を焼かない判断）。

## 6. 明日以降に残る実タスク（優先順）

1. **402index の Workers ホスト審査**（11-29 20:36 送信済み・pending review 約14h）。通ったら `?q=` で読み返す（登録＝掲載ではない）。
2. **402lounge の返信**が来たら host を付け替え → **Railway の x402-agents を削除**（約 $1.5/月）。返信が無ければ 11-29 の依頼メールに1回だけ追撃。
3. **GET データ商品の追加**（§4 の判定に沿う）: `/funding-rates` と同じ形（低単価・パラメータ付き GET・Bazaar が索引できる構造）で 1–2 本作り、Bazaar に入るか実測する。文章系 POST の拡充はしない。
4. **幽霊ルートの掃除**: `x402dash` の `needs_payload` 8 / hive402 404 の原因が `/task-decomposer` 等の3本なら、ディレクトリ側の listing を manifest から再同期する。
5. 旧 `0x6592…EDc7` の 0.976 USDC は**回収不能として台帳に明記したまま**（鍵の再探索はしない）。

## 7. 計測器の変更（本日）

- `probe_settlements()` を追加: canonical `/settlements` から **call 数・USDC・route 別構成・最終決済日時** を毎日記録（`agent-rails.json.settlements`）。「掲載された」ではなく「買われた」を見るための一次情報。
- `endpoint_liveness` は manifest（`/.well-known/x402`）基準のまま。**今後「6/9」とは書かない**（本日 9/9 を実測）。
