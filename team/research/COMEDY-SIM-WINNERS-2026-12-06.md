# お笑いシミュレーター: 勝者調査 (T1206-2120-COMEDY-SIM-WINNERS)

Fo / 2026-12-06 21:2x JST / 参謀タスク (成田さん t4972u)
方法: EN+JA web検索 + GitHub APIでスター実測(2026-12-06)。X投稿は直接アクセス不可のためweb経由のみ。数字は出典つき、なければ UNMEASURED。

## Top 5 (そのままコピーできる形)

### 1. Crowd Score — LLM審査員投票法 (Goes et al. 2022, arXiv 2212.11214)
- 入力: セットアップ+オチ / 出力: 性格プロフィールごとの「面白い/面白くない」投票+理由、多数決スコア
- 方法: 人気性格タイプをゼロショットプロンプトでN人のAI審査員化→投票集計。学習不要、APIだけで再現可
- コード: github.com/creapar/crowdscore — 2026-12-06時点で404(移動/削除済み)。方法は論文本文で再現可
- 実測数字: スター UNMEASURED(リポジトリ消滅) / 被引用は論文レベル
- 採る点: 「複数ペルソナ審査員→集計」の評価骨格。M-1型採点(5審査員×点数)への拡張がそのまま書ける

### 2. funniest-joke-with-LLMs (kabir2505) — 21人AI審査員パネル
- GitHub 4★ / forks 0 / 最終push 2025-06-25 (GitHub API実測 2026-12-06)
- 入力: 観察・文脈 → 出力: 多段plan-searchでネタ生成、3 LLM系統 × 7性格 = 21審査員の採点+新規性指標

### 3. From Punchlines to Predictions (arXiv 2504.09049 / ACL CMCL 2025) — 笑い声の実測を正解にする評価
- 51本のスタンダップ文字起こし、笑い声検出(最小0.2秒・確率0.5以上, Gillick 2017)を正解として「どの行で笑ったか」をLLMに予測させ、fuzzy string matchで採点
- コード: github.com/swaggirl9000/humor — 1★, push 2025-01-17 (API実測)
- 採る点: 「審査員の点数」だけでなく実観客の笑いで検証する流れ。自社アプリのデータ(笑い声/スクショ反応)で将来検証する枠組み
- 注意: 文字起こし依存。音声収集まではスコープ外(Zero Humanポリシー)

### 4. AI漫才メーカー (JA, App Store id6756001056, Naoyuki Hara) — 既存JA製品の最接近形
- 入力: テーマ+漫才技法選択(ボケ/ツッコミ種別) / 出力: 導入→展開→オチのフル台本、自動音声読み上げ、棒人間が披露、保存+SNSシェア
- 実測: App Store評価 3.0 (2件) — 2026-12-06 検索インデックス値 / 売上・DL数 UNMEASURED
- 採る点: UIフロー(テーマ→技法→台本→上演)とSNSシェア導線。JP市場での競合がほぼいない証拠にもなる(レビュー2件)

### 5. Stand-Up Simulator (r/StandUpComemy 2025-10-15投稿) — 「本番前に客出し」UXの設計図
- 入力: ネタをタイピング/音声で仮想観客に披露 / 出力: リアルタイム絵文字リアクション、ネタごと分析、ペルソナ別講評、総合スコア
- 採る点: 製品のフレーミング「本番前に観客に試す」。JP向けに「本番前にAI観客で一回」は空きポジション

## その他の証拠( honorable )
- humor-evals (kristopolous, 6★, push 2026-02-01): Reddit投票195,000件超から「どちらが面白いか」二択ベンチ。A/B位置バイアス対策。LLMの「面白さ判定力」を安価に客観測定
- paraschopra/jokes-verifiable (0★, push 2026-10): 人間評価つきLLMユーモア研究コード
- Crowdwork Copilot (Kaggle humor-genome-nyc writeup, 2026-09): Gemma 2B、3つの人口統計ペルソナがリアクション。「surprise index」+ターゲット分析。Kaggle writeupのみ(製品なし)
- JA検証記事: Zenn syoshida07「生成AIはお笑いの面白さを理解できるのか、お笑い評価モデルの実装と数値化できるかを検証」— JA実装ウォークスルー

## 実装推奨 (command-code webアプリへ)
1. 評価コア: Crowd Score流 Nペルソナ投票 + funniest-joke流 審査員パネル(M-1準拠: 5審査員×10点満点、合計50点)
2. UI: Stand-Up Simulator流の「本番前に一回」+ AI漫才メーカー流の台本→上演
3. 将来検証: 笑い声実測ベースの校正(Punchlines to Predictions流)
4. JA先行(競合レビュー2件のみ)→EN展開

制約記録: 全数字は2026-12-06 21:2x JST実測/インデックス値。creapar/crowdscoreは404。X直接調査は未実施(環境制約)。
