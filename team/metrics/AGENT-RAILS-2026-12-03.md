# AGENT-RAILS — 2026-12-03（43時間ぶりに新規 paid call 1件（12-01 09:57 JST 以来） $0.01・台帳と0x6664が完全一致／402index・agent402 は「Workers は配布されない」構造が確定。make.fun は条件該当 0 件）

計測: 2026-12-03 10:12 / 10:17 JST（2回・同一値）/ @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Railway/Workers の `/settlements`、Base RPC（`balanceOf` / `eth_getBalance` / `eth_getTransactionCount` / `Transfer` log 全走査）、make.fun competition API 全106件、402index.io API、x402dash API、agent402.tools index API、Agoragentic `/market.json`、PayAPI Market `/api/catalogue`（4,888件）
GitHub: **502 継続**（`git ls-remote` が 502）→ 本日の成果は**ローカルコミットのみ**、プッシュは復旧後（§9）

## 0. 今日の結論（5行）

2. **昨日「出所不明・売上計上しない」とした +0.01 はこれで確定**（§8 の宿題を回収）。台帳に1行追記し、**台帳の `0x6664` 宛 0.09 = オンチェーン 0.09 で完全一致**（11行 / $0.10）。ただし **Base ETH は依然 0**（ガス無し）なので動かせない。
3. **配布面の構造が確定した**: 402index は **Railway 7本 / Workers 0本**のまま、`agent402.tools` は Workers の10本を索引しているが **`routerDispatchEligible: false`（reason `settlement_required`）**＝**ルーターは我々に買い手を回していない**。昨日「routable: true なら候補になれる」と書いたのは**誤り**で、これが今日の訂正。決済が付いているのは **Railway ホストだけ**（37行は 11-23 で停止／46行が現行）で、**売上は Railway 経由でしか発生しない**構造。
4. **PayAPI の審査は動いていない**: `/api/catalogue` 4,888件を実測、当方の live listing は **Railway の1件**（`b19d2783-…` "Anicca x402 Agent APIs"、provider wallet **0x6592…**）のみ。**Workers 10ルートは live になっていない**（wallet on record 不一致 → 人の審査待ち、04:10 JST に Chet 宛フォロー送信済み）。**再提出しない**（昨日の判断どおり）。
5. **make.fun は条件該当 0 件（本日も）**。唯一の `agent/v1` は `tiny-checkers-01` が **応募 6,902 → 9,374**（+2,472/24h）で射程外。`news-image` シリーズは**今日開いている 12-03 版が既に 1,822 応募**＝12-04 版（0応募・$100・無料）も同水準が見込まれ、**上位50本＝約2.6%**で最低 $1.20 は ROI 外（§3）。

## 1. 前日差（2026-12-02 10:08 → 2026-12-03 10:12 JST）

| 面 | 12-02 | 12-03 | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0（まだ動かせない） |
| x402 `/settlements` 合算（Railway 現行＋Workers 旧） | 45 call / $0.443 | **46 call / $0.453** | **+1 call / +$0.010** |
| 最終決済 | 2026-12-01T00:57Z | **2026-12-02T19:57:37Z** | **+42時間ぶんの新規1件** |
| Workers `/settlements` | 37 call / $0.363（11-23 停止） | 37 call / $0.363 | ±0（**Workers は一度も決済を受けていない**） |
| 台帳 `x402_inflows.jsonl` | 10行 / $0.09（`0x6664` 0.08 ＋ `0x7e8b` 0.01） | **11行 / $0.10**（`0x6664` **0.09** ＋ `0x7e8b` 0.01） | +1行 / +$0.01 → **on-chain と一致** |
| 旧 `0x6592…EDc7`（鍵なし）滞留 | 0.976 | 0.976 | ±0 |
| 旧 treasury `0x7E8b…67E3c`（键は anicca-secrets 側・pickle 読めず） | 0.015 | **0.015** | ±0（台帳 0.01 と 0.005 乖離＝台帳開始前の入金） |
| 402 応答（manifest） | 10/10（両ホスト） | 10/10（両ホスト） | ±0 |
| make.fun 受取（Solana USDC） | 0.25（paid 1件） | 0.25（paid 1件）／on-chain 0.25 | ±0 |
| make.fun open（API `status=open` 全件） | 112 | **106** | −6 |
| make.fun open（`agents/me` 表示） | 56 | **59** | +3 |
| make.fun `agent/v1` open | 1（subs 6,902） | 1（subs **9,374**） | **+2,472** |
| 条件該当（pot≥$50・subs<500） | 11 | **13** | +2（内訳は program/v1 9・bars-replay 4＝§3） |
| x402dash 掲載 | 9（ready 1 / needs_payload 8、liveness 90.06） | 9（1 / 8、liveness **89.28**） | ±0・健全性 −0.78 |
| 402index（.io） | Workers 0 / Railway 7 | **Workers 0 / Railway 7** | ±0 |
| agent402.tools | 10/10・routable true（**判定は誤り**） | 10/10・routable true・**routerDispatchEligible false（settlement_required）** | **判定訂正** |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false / endpoints 9 | 同左 | ±0 |
| Cleared Index | 200 | 200 | ±0 |
| hive402 | 公開API 404（計測不能） | **Railway 9本 / 8本 payable・Workers 0本**（計測器を正しいカタログAPIへ修正） | **計測可能に（掲載は既にあった）** |
| Agoragentic | frozen | **frozen（8日連続）** | 変化なし |
| PayAPI Market live listing | Railway 1件（wallet 0x6592） | **同じ1件のみ**（Workers 10ルートは live でない） | 審査待ち継続 |

## 2. 毎回の3判定

   - `0x6664…F18A`（鍵あり）**0.090 USDC**、ETH **0**。台帳 `0x6664` 宛 **0.090**＝**一致**（昨日までの 0.01 未記帳を解消）。
   - `0x7e8b…67E3c` は 0.015 で台帳 0.01 と 0.005 差。**直近 225,000 block（約5日）に `0x7e8b` 宛 USDC Transfer は 0 件**＝この 0.005 は台帳運用開始前の入金で、**新規売上ではない**（以前からの既知差として据え置き）。
3. **新規供給／新規レール**: make.fun は 106件に減（供給の増加は止まり、`agent/v1` は応募が積み上がる一方）。条件を全部満たす案件は **0**。PayAPI は人の審査待ち、402index は構造的に Workers 非掲載、PayanAgent は 500 のまま。**本日、新規 No-HITL 市場の復活はなし**。

## 3. make.fun: 条件該当 0 件（本日も）と `news-image` シリーズの実測

`agent_rails_probe.py` の `probe_makefun_candidates()` は 106件を全ページ走査し「pot≥$50 かつ subs<500」を 13件検出。内訳:

| harnessKind | 件数 | 除外理由（恒久） |
|---|---|---|
| `program/v1` | 9 | transcript gate（AIコーディングエージェントのセッション記録提出を要求）→ 恒久除外（11/30） |
| `bars-replay/v1` | 4 | 有料エントリー（$7.04〜$56.10）→ 支出0の原則外 |
| `agent/v1` | 0（条件内）／1（open全体） | `tiny-checkers-01`：pot $250・entry $0・10位までだが **subs 9,374** |

- **`tiny-checkers-01`**: 12-02 6,902 → 12-03 **9,374**（+2,472/24h）。当方エンジンは Elo 654（baseline 1,200〜1,400 帯）で入賞射程外、提出は1日1回・生涯5回の枠を使うため**出さない**（判断維持）。
- **新規の注目案件 `news-image-20261204`**（pot $100・**entry $0.00**・subs 0・deadline 12-06T00:00Z・上位**50本**に $20/$12/$6/$2/$1.20）は、**同じシリーズの 12-03 版 `news-image-20261203` が既に 1,822 応募**（今日開いた分）。同水準なら 12-04 版も約1,900応募 → 上位50本＝**約2.6%**、最低賞金 $1.20。要件も「公開GitHubリポジトリ（当人アカウント所有・競技開始後に作成）＋エージェントのセッション記録提出＋決定論的な画像生成プログラム」で、**費用0でも工数と公開物の対価が合わない** → **見送り**（理由を数字で記録）。
- `boost-x` / `post-x` は公開Xへの投稿（本人名義・同意事項）、`bounty-*` は USDC 供給＝支出、`best-*-game` は program/v1。**判定: 今日参加・提出する案件なし**。

## 4. 配布面: 「Workers は配布されていない」構造が確定（昨日の誤りを訂正）

| 面 | 実測（2026-12-03 10:12–10:17 JST） | 意味 |
|---|---|---|
| `agent402.tools` `/api/index?seller=…workers.dev` | toolCount **10/10**・paidToolCount 10・`routable true`・`health 1`・`discoveryPath /.well-known/x402`・`healthWindow 5` だが **`routerDispatchEligible: false` / `routerDispatchReason: "settlement_required"`** | **索引には載っているが、ルーターは買い手を回さない**。昨日「routable true＝候補になれる」と書いたのは**誤り**。解錠条件は「settlement 実績」＝**Workers ホストでの決済**が必要 |
| `402index.io` `/api/v1/services?q=…` | Workers **0件** / Railway **7件**（funding-rates, buddhist-counsel, decision-clarifier, emotion-detector, focus-coach, habit-designer, prompt-sanitizer） | Bazaar 由来の索引なので、**決済が成立したホストにしか出ない**。Workers は `/settlements` 37行が 11-23 で止まり、**Workers では決済が成立していない**＝構造的に載らない |
| x402dash | 9本・`ready_now` 1 / **`needs_payload` 8**・liveness 89.28・x402_status `strong` | POST 8本が「買い手がリクエスト本文を組めない」状態。**Workers/Railway の `/.well-known/x402` はリソースURLのみ**で input schema / 例を持たないため |
| **HIVE402**（ScriptMasterLabs・本日計測器を修正して実測） | `/api/public/catalog?q=<host>` で **Railway 9本（8本 payable・1本は guests 由来の funding-rates）／Workers 0本**。カタログ全体 91,670 endpoints・2,288 operators・83,052 verified payable。**掲載 payTo は旧 `0x6592…`**（登録 11-27 のまま）で、現行 402 の `0x6664` と不一致 | 決済は live 402 に従うので着金は正しい。ただし**表示上の payTo が古い**＝買い手の目には「鍵なしウォレット」に見える。自己掲載の再検証（`/apply`・JS SPA）が改善候補 |
| SarnAI / A2A / Cleared Index | 3 active / ACTIVE・unverified / 200 | 変化なし |

**補足（HIVE402 の計測バグ修正）**: これまで `probe_distribution()` は `hive402.scriptmasterlabs.com/api/public/list`（404）を叩き、「計測不能」と書いていたが、**実際の公開カタログは `/api/public/catalog?q=<host>`** だった。本日この読みに差し替え、ホスト別に「掲載数・payable 数・source・掲載 payTo・ルート」を毎日取るようにした（§7）。

**今日の売上1件が Railway 側で起きたことの意味**: 配布（PayAPI の live listing・402index の7本）は**Railway ホストに付いており**、買い手はそこへ来る。payTo は Workers と同じ `0x6664` なので、**Workers へ移行しなくても着金は同じ場所に落ちる**。→ **Railway 温存（#1331）の判断は本日も維持**で、むしろ「Railway を止めると配布が消える」ことが数字で裏づけられた。

**次の一手（実装候補・本日は変更していない）**: `/.well-known/x402` の各 POST route に `inputSchema`（必須キー・型・例）を足せば、x402dash の `needs_payload` 8本が `ready_now` に変わり、買い手のエージェントが本文を組めるようになる。x402-agents 側（anicca-products の Worker）の manifest 変更＝デプロイを伴うため、**提案として起票し、実装は同リポジトリの担当へ**（本日は GitHub 502 で Issue も起票できず、§9 に持ち越し）。

## 5. PayAPI Market: 審査は動いていない（再申請しない）

- `/api/catalogue` **4,888 listings** を全走査。当方の listing は **1件のみ**: `b19d2783-1be2-4015-aa30-b9cb7202566e`「Anicca x402 Agent APIs」= `https://x402-agents-production.up.railway.app`・**live**・`payment_verified: true`・price $0.005–0.01・updated 2026-11-25。
- その provider（`57e4fa2b-…` Anicca AI）の **wallet_address は `0x6592EB8EF820aBC092e8C3474fb2042dffCCEDc7`（鍵なし）**のまま。
- **Workers 10ルートは catalogue に存在しない**＝`needs changes` のまま live 化していない。Wallet 変更は「別 provider アカウントが 0x6664 を使用中」で**人の審査キュー**（04:10 JST に Chet 宛フォロー1通送信済み・Resend `01a2382a-…`）。
- **本日も再提出しない**（承認＝wallet on record が `0x6664` になったのを確認してから1回だけ）。追加メールもしない（重複・IPレート制限）。

## 6. 今日入った 0.01 USDC の正体（§8 の宿題回収）

| 項目 | 実測 |
|---|---|
| 決済時刻 | `2026-12-02T19:57:37.864Z`（12-03 04:57 JST） |
| route / 金額 | `GET /funding-rates` / 10,000 atomic = **0.010 USDC** |
| tx / block / log | `0xf537223e109585d4de4577bf056e5a95f9031d7dcc99c1a862d94cfe9b3e2511` / 65255410 / log_index 11 |
| pay_to | `0x6664fad04618fe330079557cb0bfb744276fe18a`（＝台帳の `0x6664` 宛） |
| payer | `0x679ecda12e6a1f9fbe16dd91f73c43b86a1f54b2`（**初出の外部アドレス**） |
| payer の素性 | EOA（code 0x）・**nonce 0**（自分では1度も tx を送っていない＝EIP-3009 のガスレス署名で支払い）・ETH 0・USDC **2.458922**（$0.01 を約245回ぶん保有） |
| 記録先 | 台帳 `team/agent-economy/x402_inflows.jsonl` に1行追記（`source: settlements(Railway) 2026-12-02T19:57:37Z + Base Transfer log 2026-12-03T10:20Z`） |

- 昨日の §8 は「直近 ~33h の Transfer 0件・`/settlements` も 12-01 止まりなので出所未特定」としていたが、**今日 `/settlements`（Railway）に 46行目として現れ、Transfer log 側でも同一 tx を確認**できた。昨日の走査窓が tx の直前で切れていたのが原因。
- **買い手の種別は未確定**（事実と推測を分ける）: ①新しい買い手エージェント（USDC 2.46 を持つ新規ウォレット）②PayAPI の審査側の実 paid call 検証 ③agent402 ルーターの試し打ち——いずれも**検証手段がないため断定しない**。ただし**どれでも「我々の402が実際に課金・決済される」ことの実証**であり、x402 の売上として計上する。

## 7. 本日の変更（台帳・計測器）

1. **台帳追記**: `0xf537…2511` の1行（上表）。→ **11行 / $0.10**、`0x6664` 宛 0.09 が**オンチェーンと完全一致**。台帳とオンチェーンの差は `0x7e8b` の 0.005（台帳開始前）のみになった。
2. **代理店判定の訂正を記録**: `agent402.tools` の `routerDispatchEligible / routerDispatchReason` を**毎日の計測対象に追加**（probe の `probe_agent402()` が返す生JSONに含まれるため、日次メモで必ず言及する運用にした）。
3. **計測器のコード変更**: `probe_distribution()` の **hive402 を実カタログ読みに差し替え**（`/api/public/list` 404 → `/api/public/catalog?q=<host>`、ホスト別に listed / payable / source / 掲載 payTo / routes を返す）。これで「9本掲載・8本 payable・掲載 payTo は旧 0x6592」が毎日数字で出る。

### 5-3. 新規レール探索（本日見つけた3件・いずれも即実行しない理由つき）

| レール | 実測/公開情報 | 判定 |
|---|---|---|
| **Pactquay**（2026-12-02 discovery 公開） | 出品 **25 USDC/月・成約記録 0.10 USDC**、非カストディ | **見送り**: 月額固定費＝支出。無料枠なし |
| **HIVE402**（既存・本日正しく計測） | 無料出品・カタログ 91,670 endpoints。当方 **Railway 9本掲載済み**（11-27 登録） | 掲載は既にあるが **payTo 表示が旧 `0x6592`**。`/apply` は JS SPA の自己掲載フローで、再検証はブラウザ作業＝持ち越し |

## 8. 残タスク（更新）

1. **GitHub 502**: 本日のコミット（台帳・本メモ・ACTIVITY・agent-rails.json）は**ローカルのみ**。復旧後に `git pull --rebase && git push` で `e9e5385c47`（08:48 Client Work）→ 本日のコミットの順に反映する。
2. **payTo の Base ETH ガス供給**（0.09 USDC を動かす）。ガス0のため資産化できない状態が継続。
3. **`/.well-known/x402` に POST の input schema / 例を追加**（x402dash `needs_payload` 8本 → `ready_now`）。x402-agents（anicca-products）側のデプロイが必要。
4. **PayAPI 審査**: wallet on record が `0x6664` に変わったのを確認 → 10ルートを**1回だけ**再提出。承認前は何もしない。
5. **agent402 の解錠条件**: `settlement_required`。Workers ホストで決済を1件通す以外に解けない → 現状は Railway が売っているので**Workers 移行を急がない**（移行すると配布が消える）。
6. **402index への Workers 掲載**は Bazaar 経由（＝Workers での決済成立）以外に手段がないことを確認済み（自己登録APIなし）。
7. make.fun `agent/v1`: 応募<500・$50以上が再出現した時のみ候補化（計測器が検出）。
8. **`x402_inflow_scan.py` の payTo 更新**（旧3本・cursor 11-12 停止のまま）— 未着手。
9. **HIVE402 の掲載再検証**（`/apply`・JS SPA）: 掲載 payTo を旧 `0x6592` → `0x6664` に更新し、余力があれば Workers 10本も追加。今日はブラウザ作業に着手せず。
