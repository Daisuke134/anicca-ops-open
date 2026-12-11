# Client Work 事前予測・自動採点台帳（forecast → actual → score）

作成: 2026-12-08 07:4x JST @pickle（成田さん 07:36「You have to really really get better at building evals man on a loop」）
正本: `team/research/clientwork-forecast-ledger.csv`（append-only）
採点器: `team/scripts/clientwork_eval_loop.py`（ゼロLLM・標準ライブラリのみ）/ テスト: `team/scripts/test_clientwork_eval_loop.py`

## 1. これは何か

Client Work の応募（提案）1件ごとに、**結果が出る前に**「48時間以内に返信が来る確率」と「14日以内に受注できる確率」を記録し、
後から実測で採点する台帳。目的は感想ではなく数字で「どんな提案が返信・受注に効くか」を1つずつ検証し、
効いた変更だけ残す（Keep/Revert）ループを回すこと。設計は #1562（会社の自己シミュレーション）の
「予測を先に記録 → 実測 → 採点、20件未満は判定しない」を Client Work レーンに適用したもの。

**予測と実測を分けて持つ**ので、"返信率が低い" という結果だけでなく "予測が当たっていたか（較正）" も測れる。
返信が来ないことは珍しくない（`team/client-work/WIN-RATE.md`: Lancers 窓85件で確認返信4〜9件、確認受注0）ため、
当たり外れの判定は「返信あり/なし」の二値で行い、確率は Brier で採点する。

## 2. 列（15列・順序固定）

| 列 | 意味 | 書くタイミング |
|---|---|---|
| `forecast_id` | `CWF-YYYYMMDD-HHMM-NN`（送信時刻ベース・自動採番） | 予測時 |
| `created_at_jst` | 予測を記録した時刻（送信時刻と同一か、その直前/直後）。`--at` で送信時刻を渡す | 予測時 |
| `platform` | `Lancers` / `Coconala` / `CrowdWorks` / `99freelas` / `Upwork` など | 予測時 |
| `job_id` | 案件ID（プラットフォーム上のID。URLの数字部分） | 予測時 |
| `proposal_url` | 提案または案件のURL（証拠の入口） | 予測時 |
| `bid_amount` | `通貨 金額`（例 `JPY 8000`, `BRL 2400`）。提示額（税抜・Fase制ならFase1） | 予測時 |
| `has_mock` | `Y`/`N` — 動くモック・サンプル・成果物見本を提案に添えたか | 予測時 |
| `p_reply_48h` | 48時間以内にクライアントから返信が来る確率（0〜1、0.01刻み） | 予測時 |
| `p_win_14d` | 14日以内に受注（契約・採用）に至る確率（0〜1）。`p_win <= p_reply` 必須 | 予測時 |
| `predicted_outcome` | 14日時点の最頻予測 `win` / `reply_no_win` / `no_reply` | 予測時 |
| `rationale` | なぜその確率か（1行：ベースレートの出典＋案件固有の要素） | 予測時 |
| `resolved_at_jst` | 実測を記録した時刻 | 解決時（1回だけ） |
| `actual_replied_48h` | `Y`/`N` — 48h以内の返信の有無 | 解決時（1回だけ） |
| `actual_won_14d` | `Y`/`N` — 14日以内の受注。14日経過前は空（`--won -`） | 解決時（1回だけ） |
| `source_evidence` | 実測の出典（メッセージ画面のURL・スクショのパス・通知メールの時刻など） | 解決時（1回だけ） |

## 3. 守るルール（スクリプトが強制する）

1. **予測は結果の前に書く。** 予測列（1〜11列目）は一度書いたら変更しない。`--resolve` は予測列を書き換えない（スクリプトが assert で検査）。
2. **解決は1行1回。** すでに解決済みの行への `--resolve` は拒否される。訂正が必要なときだけ `--allow-refill` を明示し、`--evidence` に理由を書く。
3. **証拠なしに解決しない。** `--evidence` は必須。返信はメッセージ画面、受注は契約/入金画面・通知メール。
4. **数字を作らない。** 解決済み0件なら率は `-` と表示し、0%とは書かない。台帳が壊れている（ヘッダ不一致・確率が範囲外・ID重複）場合は採点せず exit 3。
5. **20件未満は判定しない。** 解決済み20件未満は `判定保留`。20件以上でも「Wilson 95% 下限 > 50%」かつ「多数派基準・モック基準を上回る」を満たすまで「効く」と言わない（#1562 の事前登録ルール）。14/20 (70%) では下限が50%を超えないので、15/20 (75%) が最初の合格値（テストで固定）。
6. **1回に1つだけ変える。** 提案テンプレ・モック有無・価格・対象市場を同時に変えない（変えたら次の20件で比較、を繰り返す）。

## 4. 使い方

```bash
# 1) 応募した直後（送信前でも可）: 1行足す
python3 team/scripts/clientwork_eval_loop.py --add \
  --platform 99freelas --job-id 801194 \
  --url https://www.99freelas.com.br/project/...-801194 \
  --bid "BRL 6400" --mock N --p-reply 0.18 --p-win 0.05 \
  --predicted-outcome no_reply \
  --rationale "99Freelasは履歴0件/227提案/要件4問に具体回答・当方の実運用に最も近い"

# 2) 48h経過して未解決の行を洗い出す（2hループのチェック用）
python3 team/scripts/clientwork_eval_loop.py --check-due            # 一覧
python3 team/scripts/clientwork_eval_loop.py --check-due --fail-if-due   # 期限超過があれば exit 4

# 3) 実測で1行を閉じる（14日未経過なら --won - で48h分だけ）
python3 team/scripts/clientwork_eval_loop.py --resolve CWF-20261208-0636-01 \
  --replied N --won - --evidence "99freelas my-proposals 2026-12-10 08:00 画面"

# 4) 採点（毎日1回。--json で機械可読）
python3 team/scripts/clientwork_eval_loop.py --summary
python3 team/scripts/clientwork_eval_loop.py --summary --json
```

pack の中身: 48h返信の resolved 件数 / 実測返信率（base rate）/ 予測的中率と Wilson 95% / Brier と base rate
ベースラインの Brier / skill（1 − Brier/Brier_base）/ 多数派基準・モック有無基準 / 較正表（予測ビン別の実測）/
14d受注の同セット / 最後に「主張可・主張できない・判定保留」の一文。

## 5. いまの状態（実測・2026-12-08 07:42 JST 時点）

- 台帳: **5行**（Lancers 5638525、ココナラ 5417857、99Freelas 799579 / 803227 / 801194）
- 解決済み: **0行** → 返信率・受注率・的中率・Brier はすべて `-`、判定は **`判定保留 (resolved n=0 < 20)`**
- 最初の48h期限: 2026-12-09 10:22 JST（Lancers 5638525）
- 5行は 12/07–12/08 の実応募の**バックフィル**（送信直後・返信0件の時点で記録。結果を見てから書いたものではない旨を `rationale` に明記）。次回からは送信と同時に記録する。

## 6. 既知の限界（正直に）

- **返信の取りこぼし**: 48h判定はメール通知・メッセージ画面の確認に依存する。巡回が遅れると `N` が誤りになり得るので、解決は「48h経過後に実際に画面を見た時刻」で行い、`source_evidence` にその時刻を残す。
- **受注 ≠ 入金**: 14d受注は契約・採用の有無。着金は別台帳（`team/finance/`）。
- **不均衡データ**: 返信率が1割前後だと、多数派（全部 `N`）予測の精度が高く出る。だから的中率だけでなく Brier と skill を併記する。
- **サンプルが偏る**: 応募は「応募できる案件」に限られ、市場・言語・価格がばらばら。プラットフォーム別の比較は20件/面が貯まるまでしない。
- **自己選択**: 提案するかどうかを選んだ時点で強い案件だけが残る。案件在庫全体の返信率ではない。

## 7. 改善の進め方（次に試す候補・1つずつ）

1. **モック添付の効果**（`has_mock` Y/N 別の返信率・Brier差）— 本人指示 12/05「モックでも何かしら見せると信頼が上がる」の検証。
2. **価格提示の型**（Fase分割＋先方負担額の明示 vs 単一価格）。
3. **プラットフォーム別**（99Freelas の新規面 vs 日本の既存面）。
4. **提案の長さ・要件への回答形式**（要件番号ごとに1行で答える）。

各変更は「次の20件」で比較し、`--summary` の Brier/skill と Wilson 下限で Keep/Discard を決める。
`team/state/loop-evals-ledger.tsv` と同じ思想（1変更1コミット・棄却したら戻す）で運用する。
