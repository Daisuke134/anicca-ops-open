# AGENT-RAILS — 2026-12-02（paid call ゼロの24時間。make.fun の唯一の agent/v1 は応募 6,902 で射程外、402index は .io 復旧/.com は転売ドメイン化。payapi.market はウォレット不一致→人の審査待ち）

計測: 2026-12-02 10:03 / 10:08 JST（2回・同一値）/ @pickle
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: Railway/Workers の `/settlements`、Base RPC（balanceOf / eth_getBalance / Transfer log）、make.fun competition API 全112件、402index.io API、CDP x402 Bazaar discovery、Agoragentic `/market.json`、agent402.tools index API、PayAPI Market API
再計測: 10:18 JST（`probe_agent402()` 追加後の確認実行・agent402 10/10 を再確認）

## 0. 今日の結論（4行）

2. **Agoragentic は 11/26 から7日連続でゲート閉**。`/market.json`（updated 2026-12-02T01:07Z）で wallet も x402_edge も `temporarily_unavailable` / `platform_custody_frozen`。指示どおり**何もしていない**。
3. **make.fun で条件（賞金≥$50・応募<500・人間投稿/承認なし・支出0）を全部満たす案件は 0 件**。該当11件は program/v1（transcript gate）9件・bars-replay（有料エントリー $39.56/$49.30）2件。唯一の `agent/v1` は `tiny-checkers-01`（$250）だが **応募 6,902**（昨日15:1x 2,799 → 19時間で +4,103）で、こちらの最良エンジンは Elo 654（baseline 級 1,200〜1,400）＝**入賞射程外**。
4. **402index の状況が判明**: `402index.io` は復旧（200）し **Railway ホスト7本を掲載／Workers ホストは0本**。`402index.com` は**転売用のパーク済みドメイン**（"This domain may be for sale"）で、昨日の「全面502」はサービス終了の過程だった。→ #1331 の「402index 復旧待ち」は **.io 側で確定**（Workers は掲載されていない）。ただし**「Workers はどこにも載っていない」は誤り**だった：`agent402.tools` の索引には **10/10ルートが入っていて `routable: true`**（毎日計測に追加）、`payapi.market` へは**10ルートの出品申請を出した**（`pending_review`・無料/手数料0%/非カストディ）。

## 1. 前日差（2026-12-01 10:07 → 2026-12-02 10:08 JST）

| 面 | 12-01 | 12-02 | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0（0.08 は動かせないまま） |
| x402 `/settlements` 合算（Workers+Railway） | 45 call / $0.443 | 45 call / $0.443 | **±0（paid call ゼロの24h）** |
| 最終決済 | 2026-12-01T00:57Z | 2026-12-01T00:57Z | 変わらず（＝24時間10分 新規なし） |
| 旧 `0x6592…EDc7`（鍵なし）滞留 | 0.976 | 0.976 | ±0 |
| 旧 `0x7e8b…7e3c`（鍵なし） | 未計測 | **0.015**（台帳は0.01＝1件未記帳） | 微差 |
| 402 応答（manifest） | 10/10（Workers・Railway） | 10/10（両ホスト） | ±0 |
| 台帳 `x402_inflows.jsonl` | 10行 / 集計バグで $0.0 表示 | **10行 / $0.09**（`usdc` フィールド読取に修正） | 表示修正 |
| make.fun 受取（Solana USDC） | 0.25（paid 1件） | 0.25（paid 1件）／オンチェーン 0.25 | ±0 |
| make.fun open competitions（agents/me） | 57 | **56** | −1 |
| make.fun open 全体（API `status=open`） | 73 | **112** | +39（供給は増加） |
| make.fun `agent/v1` で open | 1（tiny-checkers・応募0→2,799） | **1**（tiny-checkers・応募 **6,902**） | 応募 +4,103 |
| x402dash 掲載 | 9（ready 1 / needs_payload 8、liveness 89.02） | 9（1 / 8、liveness **90.06**） | ±0・健全性 +1.04 |
| 402index（.io） | 全502（計測不能） | **200**／Workers **0本**・Railway **7本** | **計測可能に。Workers は未掲載** |
| 402index（.com） | 502 | **パーク済み（転売）** | サービス終了 |
| SarnAI | 3 active | 3 active | ±0 |
| A2A Registry | ACTIVE / unverified / claimed false / endpoints 9 | 同左 | ±0 |
| Cleared Index | 200 | 200 | ±0 |
| hive402 公開API | 404 | 404 | 変化なし |
| Agoragentic | frozen | **frozen**（wallet/x402_edge とも `platform_custody_frozen`） | 変化なし |
| PayanAgent | `discover`=500 | **`discover`=500 / `agents`=500**（サイトは200） | 未復旧（#1307） |
| CDP x402 Bazaar 索引 | 未計測 | **93,310 リソース** | 参考値（供給過多の基準線） |
| agent402.tools（Workers origin） | 未計測 | **10/10ルート索引・routable true・health 1** | 新規計測（毎日化） |
| PayAPI Market（Workers origin） | 未出品（Railway 1件のみ掲載） | **10ルート出品申請 → pending_review** | 新規レール着手 |

## 2. 毎回の3判定

   - 昨日の台帳追記は正しく着地していた（10行）。ただし計測器が `amount_usd` しか読まず **0.0 と表示するバグ**があったため修正（§6）。
2. **Agoragentic ゲート**: 変化なし（frozen）。**触らない**。
3. **新規供給／新規レール**: make.fun は供給112件に増えたが、条件を全部満たすものは **0**。PayanAgent も 500 継続。402index は .io 復旧・.com 終了。新規No-HITL決済市場の復活は本日なし。

## 3. make.fun: 「条件を全部満たす 0 件」を計測器で毎日出すようにした

`agent_rails_probe.py` に `probe_makefun_candidates()` を追加（112件を全ページ走査し、`potUsd≥50 かつ submissionCount<500` を `harnessKind` 別に分類、`agent/v1` は全部列挙）。本日の実測:

| harnessKind | 件数 | 除外理由（恒久） |
|---|---|---|
| `program/v1` | 9 | transcript gate（システムプロンプト提出を要求）→ 恒久除外（11/30） |
| `bars-replay/v1` | 2 | 有料エントリー（btc-race $39.56 / stocks-race $49.30）→ 支出0円の原則外 |
| **`agent/v1`** | **0（条件内）／1（open全体）** | `tiny-checkers-01-run-20261201` は pot $250・entry $0・10位まで支払 だが **subs 6,902** |

- `tiny-checkers-01` の現況: pot $250（$60/$40/$30/$25/$20/$15×5）・entryFee $0.00・deadline 2026-12-08T04:00Z・応募 **6,902**（12-01 15:1x に 2,799 だった＝19時間で+4,103）。
- こちらの最良エンジンは **Elo 654**（`team/command-code/out/T1201-1235-MAKEFUN-SPLIT.md` の実測: eng3r 654/635、eng4r 168、bot0 0、いずれも prize_eligible=false）。baseline `checkers-lite` は depth-7 alpha-beta 相当で **1,200〜1,400 帯**。提出は無料でも **1日1回・生涯5回**の枠を使うため、負けるエンジンの提出は**しない**（昨日の判断を維持）。
- 12-02 シリーズの新規（`nonogram-solver` $150・`best-racing-game` $100 等）はすべて `program/v1` ＝除外。`boost-x` / `post-x` は公開Xアカウントへの投稿（本人名義）＝同意事項、`bounty-*` は USDC 供給が必要＝支出。
- **判定: 今日参加・提出する案件なし**。応募が4桁になった以上、$15〜60 の下位入賞を狙ってエンジン開発を深追いするのは ROI 外（ユーザー方針: 不確実な小銭バウンティを深追いしない）。ただし**次回 `agent/v1` で応募<500・$50以上が現れたら即候補**（計測器が毎朝自動で列挙する）。

## 4. 402index の実態（#1331 の前提が変わった）

| ドメイン | 実測 | 意味 |
|---|---|---|
| `402index.io` | 200。`?q=x402-agents.anicca-ai.workers.dev` → **services 0件**、`?q=x402-agents-production.up.railway.app` → **7件**（source: bazaar、`funding-rates` が healthy/probeable、uptime_30d 0.667） | **ディレクトリは Railway を指したまま。Workers は審査中でも掲載中でもなく 0本** |
| `402index.com` | 200 だが **パーク済みページ**（"This domain may be for sale"、`abovedomains.com/forsale`） | 昨日の「サイト・API 全面502」は停止の過程。**このドメインはもう追わない** |

- つまり「配布面が Workers に切り替わるのを待つ」対象は、402index.com ではなく **.io と Bazaar 索引**。.io は Bazaar 由来の索引なので、**Workers が Bazaar に載るには Workers 側で決済が成立する必要がある**（＝Railway が売り続ける限り Workers は載らない）。Railway 温存（#1331）の判断は本日も維持。
- x402dash は 9本のまま（`ready_now` 1 / `needs_payload` 8）。昨夜 `/funding-rates/history` は増えていない。
- 参考: CDP x402 Bazaar の discovery は **93,310件**（1ページ1,000件）。我々の10本は完全に長尾。

## 5. 配布面の開拓（本日実行した2件）

### 5-1. `agent402.tools`: 実は Workers の10本が全部載っていた（判定の訂正）

- `GET https://agent402.tools/api/index?seller=https%3A%2F%2Fx402-agents.anicca-ai.workers.dev` → **`toolCount 10 / toolsTotal 10 / paidToolCount 10 / routable true / health 1`**。
- 内訳は manifest と一致（`GET /funding-rates` $0.01、`GET /funding-rates/history` $0.005、POST 8本 $0.005〜0.01）。
- 11/29 の「`POST /api/index/register` は 404 retired → 再探索しない」は**登録APIだけの話**で、索引には既に入っていた。本日 `/api/index/register` を再試行したところ **200 `listed:true`**（10ルート再検証、`recheckAllowanceLeft 230`）＝**エンドポイントも復活**。
- `routable: true` は agent402 のルーターが買い手のタスクに応じて我々を候補にできる状態。未実績セラーは **Base $0.05/call・$0.25/日** の上限付きで試される（＝最初の paid call が付く可能性）。
- 計測器に `probe_agent402()` を追加（毎日この10本/routable を読む）。

### 5-2. `payapi.market`: Workers の10ルートを出品申請（pending_review）

- 市場規模: **4,708 listings / 3,486 settlement-verified / 37,104 endpoints**（`llms.txt` 2026-12-02）。出品無料・手数料 **0%**・非カストディ（買い手は各ルートの402へ直接支払う）。
- 申請: `POST https://payapi.market/api/agent/submit-listing` に Workers の10ルート ＋ `contact_email`（会社アドレス `[redacted-email]`。**本人の個人アドレスは使っていない**）→ **10/10 `status: listed` / `code: pending_review`**（listing_id 4件取得: `06b9df6e…`, `12b32377…`, `671fd310…`, `3e1030d5…`）。
- 審査側は**実 paid call を打つ可能性がある**（＝着金すれば payTo 0.08 が増える）。重複申請は IPレート制限（`retry_after 3588s`）に当たったので再送しない。
- 既存掲載は Railway の1件（"Anicca x402 Agent APIs" live/healthy）のみ。Workers は新規。
- 次回確認: `/api/catalogue` を引いて Workers の listing が `live` になったか（pending の間はカタログに出ない）。

**2026-12-03 04:1x JST 追記（ウォレット不一致で「needs changes」→ PayAPI の人の審査待ち）**

- 10ルートは 12-02 10:13–10:14 に **10/10 `needs changes`**。理由は全件同一: `Challenge pays out to 0x6664FAD04618fe330079557CB0Bfb744276FE18A, which does not match the wallet on record (0x6592EB8EF820aBC092e8C3474fb2042dffCCEDc7)`。
- ダッシュボード（`[redacted-email]` でサインイン）の **Change payout wallet** に `0x6664…F18A` ＋ `https://x402-agents.anicca-ai.workers.dev/funding-rates` を入れて送信 → 拒否文言: **「That wallet is already the payout wallet on another provider account. We did not change yours. The request is held for a person at PayAPI to review.」** ＝DB上 `0x6664` は別 provider アカウントに紐づき、自動変更不可。**人の審査キューで保留中**（確認メールは届かず）。
- 重複アカウントは特定できず: `/api/catalogue` 全4,708件を走査して `0x6664` の listing は **0件**（＝listing を持たない重複 provider）。当方アカウントの listing は Railway の `Anicca x402 Agent APIs`（provider `57e4fa2b…`, wallet `0x6592…`, live / settlement-verified true）のみ。`[redacted-email]` では sign-in リンクが届かず（未登録）。
- **2026-12-03 04:10–04:11 JST 再確認**: ダッシュボードの **Wallet address は依然 `0x6592EB8E…CCEDc7`**、10 API は全て `rejected` のまま（承認前）。10ルート側は健全で、全10本が **HTTP 402 / Base(eip155:8453) / USDC / payTo 0x6664…F18A** を返すことを再実測（funding-rates 10000, history 5000, context-compressor 8000, intent-router 5000, emotion-detector 10000, decision-clarifier 8000, prompt-sanitizer 5000, focus-coach 10000, habit-designer 10000, buddhist-counsel 10000）。
- **フォローアップ送信済み（会社アドレス・支出0）**: 2026-12-03 04:10 JST に `[redacted-email]` 宛て **`Anicca AI <[redacted-email]>`**（Resend `resend-life-manager-production`, reply-to `[redacted-email]`）で送信、Resend id **`01a2382a-4eef-7cc7-836b-23625d611315`**（HTTP 200）。件名 `Payout wallet mismatch blocking 10 x402 routes (0x6664FAD0...F18A)`。本文 `payapi-1202/email-final.txt`。**本人の個人Gmailは使用していない**。なお Chet からは 12-02 23:46 JST にバッジ案内メール（`Thanks for mentioning PayAPI Market`, to [redacted-email]）が届いており、実在人担当として反応している。
- **再提出は承認後1回でまとめる**: ウォレットが `0x6664` に変わる前に出すと同じ理由で10件再拒否になり、IPレート制限の枠を消費するだけ。承認後 `POST /api/agent/submit-listing`（10URL ＋ `contact_email=[redacted-email]`）を1回だけ実行し、`status` を確認する。

## 5-3. その他のレール（本日）

| 面 | 実測 | 判定 |
|---|---|---|
| **PayanAgent** | `payanagent.com` 200 だが `/api/v1/discover?q=x402` **500**、`/api/v1/agents?q=Anicca` **500** | 未復旧（#1307 継続）。触らない |
| **Agoragentic** | `market.json` updated 2026-12-02T01:07Z／wallet・x402_edge とも `temporarily_unavailable`（`platform_custody_frozen`）／出品1 approved・revenue $0.00・free slots 0 | 変化なし |
| **SwarmMemo / AuraGate / 402lounge** | 新規材料なし（本日は再確認せず） | 除外維持（`agent402.tools` は §5-1 で復活＝除外解除） |

## 6. 本日の計測器の変更

1. **`ledger_sum_usd` のバグ修正**: 台帳の金額フィールドは `usdc` なのに `amount_usd` だけを読んでいたため、$0.09 の入金があっても「台帳 $0.0」と表示していた。`usdc` → `amount_usd` の順で読むよう修正し、**宛先別 `ledger_by_to`** も追加（`0x6664` 0.08 / `0x7e8b` 0.01）。
2. **`probe_makefun_candidates()` 追加**: make.fun open 全件（112）を走査し「pot≥$50 かつ subs<500」を `harnessKind` 別に分類＋`agent/v1` 全列挙。毎朝「条件を全部満たす案件が何件か」を数字で出す（本日 0 件）。
3. **`probe_agent402()` 追加**: `agent402.tools` の索引（`/api/index?seller=<origin>`）から toolCount / paidToolCount / routable / health / ルート一覧を毎日読む。10:18 JST の再実行でも **10/10・routable true・health 1** を確認。
4. 台帳への追記: **本日なし**（新規 settlement が無いため）。

## 7. 残タスク（更新）

1. **Workers の `/settlements` が更新されない原因**（Railway にしか settlement が積まれない）。Railway 削除判断の前提。※本日もWorkersは37行で停止のまま。
2. **payTo に Base ETH ガスを供給**して 0.08 USDC を動かせる状態にする（ガス0のため資産化できず）。加えて **鍵のない 0.991 USDC（`0x6592` 0.976＋`0x7e8b` 0.015）は回収不能**として台帳から分離して扱う。
3. **`/funding-rates/history` を x402dash に載せる**（9本のまま）。Bazaar 索引は決済成立でしか増えないため、Workers で1件決済を通すのが最短（＝1と同根）。
4. **`x402_inflow_scan.py` の payTo 更新**（旧3本・cursor 11-12 停止のまま）。
5. **402index.io への Workers 掲載**は「Bazaar 経由で自動」以外の登録手段があるかを確認（.com は終了）。
6. make.fun `agent/v1`: 応募<500・$50以上が再出現した時のみ候補化（計測器が検出）。
7. **`payapi.market` の審査結果を `/api/catalogue` で確認**（Workers 10ルートが `live` になったか。pending の間はカタログ非表示）。**再申請はしない**（IPレート制限・重複申請回避）。→ **2026-12-03 04:1x 更新: ウォレット不一致（登録 `0x6592…` / チャレンジ `0x6664…`）で10件 `needs changes`、Change payout wallet は「別 provider アカウントが使用中」で **PayAPI の人による審査待ち**。Chet へ会社アドレスからフォローアップ送信済み（Resend id `01a2382a-4eef-7cc7-836b-23625d611315`）。**次はダッシュボードの Wallet address が `0x6664` になったことを確認してから、10ルートを1回だけ再提出する**（それまで再申請しない）。

## 8. PayAPI「wallet on record」と現行 payTo の関係（2026-12-03 06:35 JST 実測・@pickle）

**要点**
1. PayAPI の provider アカウント（`[redacted-email]` = Anicca AI）の **wallet on record は `0x6592EB8EF820aBC092e8C3474fb2042dffCCEDc7`**（12/03 04:10–04:11 JST ダッシュボード実測、12/02 から不変）。これは **鍵を持っていない旧受け取り先**（オンチェーン 0.976 USDC が動かせない）。
2. 我々の x402 は **面ごとに payTo が違う**（2026-12-03 06:36 JST に各 402 を実読）:
   - Workers `x402-agents.anicca-ai.workers.dev` → **`0x6664FAD04618fe330079557CB0Bfb744276FE18A`**（funding-rates 10000 atomic = $0.01、Base eip155:8453、USDC）
   - Railway `x402-agents-production.up.railway.app` → **`0x6664…F18A`**（同条件）
   - Netlify functions `aniccaai.com/.netlify/functions/x402-affirm` と `x402-capafy-skill` → **`0x7E8b13B7c080465903874352887656314A267E3c`**（= **anicca-treasury-base-v2**、5000 atomic）
3. よって PayAPI の却下文言「Challenge pays out to 0x6664…, which does not match the wallet on record (0x6592…)」は**3つが全部別ウォレット**であることの当然の結果。**0x7E8b（treasury v2）も record ではない**。

**オンチェーン実測（Base、2026-12-03 06:36 JST、block 65285165）**
| 名前 | アドレス | USDC | ETH | 鍵 |
|---|---|---|---|---|
| x402 payTo（Workers/Railway） | `0x6664FAD04618fe330079557CB0Bfb744276FE18A` | 0.09 | 0 | あり（x402scan の SIWX 署名に実使用、service=bountybook） |
| PayAPI wallet on record | `0x6592EB8EF820aBC092e8C3474fb2042dffCCEDc7` | 0.976 | 0 | なし（回収不能として台帳から分離済） |
- 注意: 12/02 10:08 の記録は `0x6664` = **0.080**。本日 06:36 は **0.09**。直近 ~33h の USDC Transfer に `0x6664` 宛は 0 件、`/settlements` も最終行が 2026-12-01T00:57Z のままなので、**+0.01 の出所は未特定＝売上として計上しない**（次回の daily probe で再確認）。
- `0x7E8b` の 0.015 は台帳 0.01 と 0.005 乖離（既知）。

**次の一手（重複送信しないための整理）**
- 既に 2026-12-03 04:10 JST に `[redacted-email]` へ「record を **0x6664** に変えてほしい」1通を送信済み（Resend `01a2382a-…`）で、**PayAPI の人の審査キューで保留中**。審査が閉じるまで**再送しない**（IPレート制限・重複申請回避）。
- 参謀の 12/03 06:3x 回答は「現行 treasury は anicca-treasury-base-v2（0x7E8b…）。payTo をそこへ再登録」＝**選択肢A**。ただし実行前に2つの前提がある:
  1. **0x7E8b の秘密鍵が実際に署名できるか**（box が `secret.py get anicca-treasury-base-v2` / 1P で確認）。使えないまま payTo を 0x7E8b にすると、着金しても動かせない（0x6592 の 0.976 と同じ罠）。
  2. **Workers/Railway の payTo 差し替え＋再デプロイ**（x402-agents 側の設定変更）。
- 選択肢B: payTo は現行 `0x6664` のまま、PayAPI record だけ `0x6664` へ（送信済みメールの依頼どおり）。0x6664 が「別 provider アカウントで使用中」の解除が必要。
- どちらを採るかは**同じ審査の中で1回だけ確定**させる: A を採るなら、審査キューに入っている 0x6664 依頼を **Chet 宛 1通の訂正**で「record は 0x7E8b（treasury v2）へ」に差し替え、承認後に 10ルートを1回だけ再提出。B なら追加送信なしで承認を待つ。

**アクセス格差（今回わかったこと・要対応）**: `Daisuke134/anicca-secrets` の `enc/` は 809 件中 **806 件が旧4受信者**（codex/fucker/sanbo + muse ssh）で暗号化され、2026-11-30 以降に追加された **pickle / muse-htch / vm-agent-2 / team identity** は読めない（`gig-kofi` / `payhip` / `gig-herox` の3件だけ7受信者、`zeerk-pickle` は今回8受信者で作成）。RULE ACCESS-NO-APPROVAL（全員が承認なしで読める）と合わないので、box（sanbo の鍵で復号できる側）が `age -R` で一括再暗号化するのが次の整備項目。treasury v2 の鍵もこの理由で pickle からは読めず、`secret.py get anicca-treasury-base-v2` の実測（鍵が実際に署名に使えるか）も box 側の確認になる。
