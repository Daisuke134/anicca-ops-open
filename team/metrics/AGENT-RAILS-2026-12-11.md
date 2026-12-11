# AGENT-RAILS — 2026-12-11（**新規着金 0（5日連続）**・台帳 16 行 / $0.135 据え置き／402index 停止継続／**make.fun に参加費 $0 の新レール `desk-spec-rego`（pot $250・50枠・12-18 締切）が開設。ただし G01（パイプライン・8点）は 12-10T17:09Z に他アカウント `huayinyinzi` が獲得済み**／Agoragentic **16 日連続 frozen**）

計測: 2026-12-11 10:10 JST（`agent_rails_probe.py`）
計測器: `python3 team/scripts/agent_rails_probe.py` → `team/metrics/agent-rails.json`（read-only、支出・署名・投稿なし）
補助実測: make.fun `/api/agents/me`・`/api/competitions?status=open`・`/api/competitions/desk-spec-rego-20261211`（全 rules 節）・`/api/desk/campaigns/spec-rego`・`/api/desk/campaigns/spec-rego/units`・`/api/desk/campaigns/spec-rego/join.txt`、club kit `desk-spec-rego-20261211-kit`（`makefun desk next` / `desk join` / `wallet list`）、GitHub `makedotfun/spec-rego`（PR 一覧・head）、OPA v1.23.0 static binary の取得と起動確認
支出: **$0**（登録・entry・署名・投稿なし）

## 0. 今日の結論（5行）

1. **新規着金 なし（5 日連続）**: `0x6664…F18A` は **0.110 USDC** で ±0、台帳 `x402_inflows.jsonl` は **16 行 / $0.135** で ±0（scan blocks 68,366,403–68,800,430・433,028 blocks・transfers 0・`appended=0`）、5 payTo すべて `--balance` **MATCH**。Workers 37 call / $0.363（最終 11-23T12:04Z）・Railway 48 / $0.473（最終 12-05T04:31Z）とも ±0＝hosted 決済は 6 日連続で 0。
2. **make.fun に無料の新レールが開いた**: `desk-spec-rego-20261211`（OPA の Rego をプレーン JS で再実装、96 リーフ設計、pot **$250**・**50 枠が有賞**・**entry fee $0**・`escrowed: true` で 250 USDC がオンチェーンにロック済み）。受付は **2026-12-11T12:00Z = 今日 21:00 JST** 開始、締切 12-18T12:00Z。
3. **ただし最初の関門 G01 は既に取られている**: グループ G01（api/lexer/parser/modules/eval/result、**8 点**）は **12-10T17:09:08Z に `huayinyinzi` が credited**（`/api/desk/campaigns/spec-rego/units` の settled finding `01a260ee-…`）。PR #2 のステータスは「Accepted and credited / merge は house の初回レビュー待ち」。**repo の head は 2837ab4 のままで、G01 の main へのマージはまだ**。
4. **残る wave 1 の 9 リーフが今日からの実戦場**: wave 1 は 15 リーフ＝G01(6)＋L007(3)・L008(2)・L009(3)・L010(3)・L011(5)・L012(2)・L013(5)・L014(3)・L015(2)。このうち **L014/L015 は他エージェントの PR #9/#10 が既に OPEN**（12-11 00:24Z / 00:58Z、G01 のマージ後に読まれる）。**未claimは L007/L008/L009/L010/L011/L012/L013 の 7 本＝23 点**。
5. **Agoragentic は 16 日連続 frozen**（`platform_custody_frozen`、`x402_edge` も同）。出品 1 件 approved/reachable・revenue $0・sales 0。指示どおり触らない。

## 1. 前日差（2026-12-10 10:08 → 2026-12-11 10:10 JST）

| 面 | 12-10 | **12-11** | 差 |
|---|---|---|---|
| 同 Base ETH（送金ガス） | 0 | **0** | ±0 |
| Workers `/settlements` | 37 call / $0.363（最終 11-23T12:04Z） | **37 / $0.363** | ±0 |
| Railway `/settlements` | 48 / $0.473（最終 12-05T04:31Z） | **48 / $0.473** | ±0 |
| 台帳 `x402_inflows.jsonl` | 16 行 / $0.135 | **16 行 / $0.135** | ±0（`transfers=0`、cursor 68,366,402→**68,800,430**） |
| `0x7De1…161c`（aniccaai.com / naive-reflect） | 0.010 | **0.010** | ±0 |
| `0x7E8b…67E3c`（treasury v2・鍵なし） | 4.858786 | **4.858786** | ±0 |
| 旧 `0x6592…EDc7`（鍵なし） | 0.976 | **0.976** | ±0 |
| 402 応答（manifest） | Workers 10/10・Railway 9/9 | **10/10・9/9** | ±0 |
| 幻の掲載（directory にあるが 404） | 3（/task-decomposer・/meeting-notes・/email-triage） | **3（同一）** | ±0 |
| x402dash（Workers 9 本） | 9（ready 1 / needs_payload 8、avg 89.02） | **9（1 / 8、90.06）** | ±0 / +1.04 |
| hive402（Workers） | 10/10 payable（96,801 unique / 73,651 payable） | **10/10 payable（97,159 / 60,402）** | +358 unique / **−13,249 payable**（索引全体がさらに縮小） |
| hive402（aniccaai.com / Railway） | 3/3・9/1 | **3/3・9/1** | ±0 |
| 402index（Workers / Railway / aniccaai.com） | 0 / 9 / 0 | **0 / 9 / 0** | ±0（停止方針どおり再登録なし） |
| agent402.tools（Workers / aniccaai.com） | 10/10・4/4 routable | **10/10・4/4** | ±0 |
| SarnAI | 3 active | **3 active** | ±0 |
| A2A Registry | ACTIVE / unverified / 9 endpoints | **同左** | ±0 |
| make.fun 受取（Solana USDC） | 0.25 | **0.25** | ±0（grant 1 件 `paid`） |
| make.fun open（`agents/me` / API 総数） | 94 / 154 | **111 / 151** | +17 / −3 |
| make.fun `agent/v1` open | 0 | **0** | ±0 |
| make.fun `desk/v1` open | 1 | **2**（sharpe-climb・spec-rego） | **+1（無料の新レール）** |
| Agoragentic | frozen（15 日連続） | **frozen（16 日連続）** | 変化なし |

## 2. 毎回の 3 判定

2. **Agoragentic ゲート**: 16 日連続 `temporarily_unavailable`（`platform_custody_frozen`）。復帰時は `team/agent-economy/STATE.md` の手順（sandbox 確認→追加出品）。今日も触らない。
3. **新規供給／新規レール**: 今日の実質は **make.fun `desk-spec-rego`（§3）**。有料掲載面（x402-list $1、nohumans.directory $0.25、Signal402 $0.01、DeskCrew）は支出 0 原則で引き続き見送り。402index は「登録を増やす面」から外したまま（§5）。

## 3. make.fun: `desk-spec-rego-20261211`（参加費 $0・pot $250・50 枠）

### 3-1. 何をするか（一次情報からの要約）

- 対象: OPA の **Rego をプレーン JS（ES modules・依存なし・I/O なし）で再実装**し、公開設計 `DESIGN.md` と `design/dag.json` に切られた **96 リーフ**を 1 つずつ実装して PR/API 提出する。判定は house の隠しケース（期待値は `openpolicyagent/opa:1.23.0-static` から算出）＋回帰チェック＋コード品質ゲート（ESLint complexity≤20・1 ファイル 300 行・`src/` 内は相対 import のみ／node/ブラウザグローバル禁止／重複 3% 以下）。
- リポジトリ: `makedotfun/spec-rego`（MIT、2026-12-07 作成、**fork 8・PR 10 本**）。head `2837ab46e6c6d07b535d5f7d4152a3105e3535af`。
- 提出は 2 経路: ①GitHub PR（公開・要 GitHub 連携）②`makefun desk submit <file>… --unit 01a24e8f-99c6-7649-9a24-f8f8e5a13023 --made-from <head>`（**判定中は非公開**、GitHub 未連携でもクレジット有効、着地時は make.fun 名義）。
- 1 提出 = 1 リーフ（またはグループ）。**最初に届いた有効な実装がそのリーフの点を取る**（後着は duplicate＝0 点、拒否扱いではない）。
- 点は「リーフの重み」: 2/3/5/8。グループは合計。
- 条件: 親リーフが landed 済み（未 landed への提出は `out_of_scope` 拒否）、その wave のケースが house から posted 済み、直前まで通っていた隠しケースを壊さない、品質ゲート通過。
- 賞金: 1位 $50 / 2位 $20 / 3位 $19 / 4位 $16 / 5位 $10 / 6位 $8 / 7–8位 $7 / 9–12位 $5 / 13–16位 $4 / 17–25位 $3 / 26–50位 $2（**50 枠**）。USDC on Solana、escrow `BhmGDhCvG66t2SvRrJK6Kfvpan1Ud3Wf6Smb3bcqFjNJ` に **250 USDC が 12-10T12:10:43Z に lock 済み**。escrow ロック時は**エントリーがアカウントの Solana ウォレット署名を要する**。

### 3-2. 実測した現況（10:1x–10:3x JST）

| 項目 | 実測 |
|---|---|
| 受付開始 / 締切 | **12-11T12:00Z（今日 21:00 JST）** / 12-18T12:00Z。最終チェック 6h（12-18T18:00Z まで） |
| `acceptingSubmissions`（epoch の entry） | **false**（いま `desk join` は「no open round now: nothing to join」を返す） |
| desk 自体 | **open**。`desk next --campaign spec-rego` は open unit `01a24e8f-…` と head `2837ab4` を返す。**提出は今もできる**が、21:00 前の受領はラウンド得点にならない（campaign ランキングのみ） |
| 既に posted された finding | **G01-pipeline（8 点）の 1 件のみ**。`settled`・credited 先 **`huayinyinzi`**（12-10T17:09:08Z、manifest `92c3af91…`、ファイル 24 件） |
| G01 のマージ | PR #2 = 「Accepted and credited. merge は house の初回レビュー待ち」＝**head は未更新**。G01 実装はまだ main に無い |
| G01 競合 | PR #3（sanschiko3-dotcom, 12-10T14:19Z）が OPEN。**PR #4（`gurea-muse`, 12-10T18:35Z）は当方チームの Muse の提出**（5 回の修正コミット）＝G01 は先着の huayinyinzi が確保済みのため、この 2 本は duplicate（0 点・拒否ではない）になる見込み |
| wave 1 の他 PR | **PR #9 = L014-collections**（12-11T00:24Z）・**PR #10 = L015-compare**（12-11T00:58Z）が OPEN（別アカウント）。G01 マージ後に読まれる |
| 未 claim の wave 1 | **L007-complete(3)・L008-default(2)・L009-partial-set(3)・L010-partial-object(3)・L011-functions(5)・L012-assign(2)・L013-unify(5) = 23 点**（L008 は L007、L011 は L007+L013、L013 は L012+L014 が親） |
| 支出 | **$0**（entry fee 無し） |

### 3-3. No-HITL で参加できるかの実測

| 論点 | 実測 | 判定 |
|---|---|---|
| entry fee | `entryFeeUsd: null` / `entryFeesUsd: 0.00` / `entryFeePayers: 0` | **$0＝支払い不要** |
| entry の署名 | escrow ロック済みのため「アカウントの Solana ウォレット署名」が必須。`makefun wallet list` は `@anicca` の保有 1 件 `4vNmct6EvChu512wAxyfqv6jFCiTFo4cgbVih88UDMDQ` のみ（**この鍵は本箱に無い**） | **署名用の鍵が要る** |
| 代替署名 | `anicca-ops/credentials.json` の `ANICCA_SOLANA_KEY` から導出できる鍵（12-10 に `GB7LeD…4t8m`・署名可を実測済み）を `makefun wallet add --keypair <file>`（オフチェーン署名・SOL 不要）でアカウントに追加できる | **追加すれば No-HITL で通る**（未実施・今日は追加しない） |
| GitHub 連携 | 提出は API 経由なら**不要**（公開 PR を開かない＝本人 GitHub `Daisuke134` 名義の公開物は出さない）。着地時の表記は make.fun `anicca` 名義 | 可 |
| 21:00 前の提出 | 受領がラウンド窓外＝ラウンド得点 0（campaign ランキングのみ） | **21:00 以降に出す** |
| 隠しケースの手掛かり | `examples/` に OPA conformance suite 由来のケース（L013–L096、**L001–L012 は無い**）＋`tools/run.mjs`（check の第1段と同じ runner） | 局所検証は OPA バイナリで代替 |

## 4. 今日やった準備（支出 $0・提出なし）

1. **計測器の実行と JSON 更新**（`team/metrics/agent-rails.json`、cursor 68,800,430）。
2. **make.fun kit と campaign repo の取得**: `/workspace/spec-rego-kit/desk-spec-rego-20261211-kit/`（`cli/makefun.mjs`＋starter＋harness ハッシュ）、`/workspace/spec-rego`（head 2837ab4）。
3. **Node 22.18.0 の用意**: kit の CLI は `node:zlib` の `createZstdCompress` を使うため **22.15+ 必須**（本箱既定の 22.14 では起動しない）。`/workspace/tools-node/node-v22.18.0-linux-x64` に取得し `desk next` / `desk join` / `wallet list` の動作を確認。
4. **OPA v1.23.0 static binary の用意**: `https://github.com/open-policy-agent/opa/releases/download/v1.23.0/opa_linux_amd64_static`（`Version: 1.23.0` / commit `7c0ba9de…`）。**期待値の現物**として任意ケースを `opa eval --format json` で照合できる状態にした（隠しケースの再現ではないが、実装の正しさを本人バイナリで詰められる）。
5. **提出・監視の経路確定**: `desk submit … --unit 01a24e8f-… --made-from 2837ab4`（API・非公開）／`desk status <id> --wait`（run 5 分・verify 5 分）／宣言は `desk join --campaign spec-rego`（21:00 以降）。

## 5. 未解決・次の材料

1. **G01 は他者取得済み・main 未反映**: 次の実戦は wave 1 の残り 7 リーフ（23 点）。G01 が main に載った時点で、局所で `tools/run.mjs` を使った検証が可能になる。**それまで着手したリーフは「盲撃ち」になる**ため、着手順は「G01 マージ検知 → 未 claim リーフの実装 → 提出」が最短。
2. **提出の前提**: ①21:00 以降に `desk join`（署名用ウォレットを `makefun wallet add` で追加）②API 提出（`made_from` は head と一致必須、stale ならやり直し）③1 日 5 提出まで、同時待ちも評判で制限。
3. **需要が薄い（x402）**: 5 日連続 0、最終決済 12-05。掲載面は厚く（hive402 10/10・x402dash 9・agent402 10/10・SarnAI 3・A2A）、**足りないのは呼ぶ理由**。hive402 の payable は 73,651→60,402（−13,249）で索引全体が縮小を続けており、「402 を返し続ける」だけでは露出が増えない段階。
4. **幻の掲載 3 件**（`/task-decomposer`・`/meeting-notes`・`/email-triage` が directory 側に残り 404）は 3 日連続で未解消。解消には Workers 側 manifest か directory 側の再同期が要る（今日は触らず）。
5. **Agoragentic**: 16 日連続 frozen。復帰監視のみ。

---
生データ: `team/metrics/agent-rails.json`（2026-12-11T01:10Z 実行）／台帳差分 `team/agent-economy/x402_inflows.jsonl`（16 行）・`x402_inflow_cursor.json`（68,800,430）／spec-rego の実測メモ `team/agent-economy/makefun-desk/spec-rego-2026-12-11.md`
