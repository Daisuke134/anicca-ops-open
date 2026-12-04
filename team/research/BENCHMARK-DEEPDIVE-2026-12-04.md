# 行動シミュレーションモデルのベンチマーク: 一次情報による詳細解説
# Benchmarks for Behavioral Simulation Models: A First-Source Deep Dive

2026-12-04 / 出典はすべて一次情報(論文・公式ページ)で、末尾にURL一覧。

---

## 日本語パート

### 1. ベンチマークにはどんな質問と回答が入っているか

行動シミュレーション(デジタルツイン)のベンチマークは、実在の人間が実際に答えた記録を「正解」として持つ。項目の種類は大きく6つある[既知=各論文]:

1. **意識調査の質問(カテゴリ選択)**: 一般社会調査(ジェネラル・ソーシャル・サーベイ、GSS)の中核モジュールのような、態度・信念・行動をたずねる選択式の質問。スタンフォードの1,052人研究(Parkら)では、本人が2週間後に同じ質問に答え直した記録もあり、モデルの一致率を本人の再現率と比べている。
2. **性格尺度(リッカート尺度)**: ビッグファイブ(44項目のビッグファイブ・インベントリ)のような「あてはまる度合いを5段階で答える」質問群。Twin-2K-500は26の心理構成概念・279問を収録。
3. **経済ゲーム(数値の選択)**: ディクテーターゲーム(いくら渡すか)、信頼ゲーム、公共財ゲーム、囚人のジレンマ、最後通牒ゲームなど、お金の配分を数値で決める課題。連続値なのでMAE(誤差の平均)で採点される。
4. **認知テスト(正誤のある問題)**: 認知反射テスト(CRT)など、計算や論理の正解がある問題。Twin-2K-500は11種・85問。
5. **実験(処理群と統制群)**: ヒューリスティクスとバイアスの有名実験のレプリカ。Twin-2K-500は被験者間11本・被験者内5本。正解は「人間の集団が示した処理効果(平均の差)」そのもので、モデル集団が同じ効果を再現するかを見る。
6. **自由記述・試行ごとの選択**: オープンエンドの思考リスト、価格調査(WTP)、そしてPsych-101のような「1試行ごとの選択」の大規模記録(60,000人・1,000万選択・160実験)。

つまり「質問+正解」の形は、(本人の回答, 同じ人の再回答, 集団の回答分布, 実験の処理効果)の4通りがある。

### 2. ベンチマークの構成要素(解剖)

一次情報から共通する部品は7つ[既知]:

1. **項目(刺激)**: 質問文・ゲームの説明・実験の条件文。自然言語で書かれていれば何でも項目になりうる(Centaurの売り)。
2. **条件づけ(ペルソナ情報)**: モデルに「誰として答えるか」を教える入力。3段階ある: (a)属性だけ(年齢・性別などのデモグラフィック)、(b)本人のアンケート回答数百問(Twin-2K-500: 1人あたり500問)、(c)2時間の面接記録全文(Parkら)。
3. **正解データ(グラウンドトゥルース)**: 実在の人間の実回答。公開物ではTwin-2K-500(2,058人・米国代表抽出)が最大級で、ハギングフェースで公開。
4. **回答形式**: カテゴリ選択、数値、リッカート、自由記述、選択肢ごとの確率分布(シリコンサンプリング=アーガイルらの方式)。
5. **指標**: 正解率(カテゴリ一致)、MAE(数値の誤差)、相関(個人内・項目間)、負の対数尤度(Centaur)、処理効果の再現率、分布の一致度(アーガイルの「アルゴリズミック・フィデリティ」4基準)。
6. **分割(スプリット)**: (a)ホールドアウト質問(同じ人の未使用質問)、(b)ホールドアウト参加者(学習に使わない人)、(c)新ドメイン・新カバーストーリー(実験の題材を変えた版)への一般化。Twin-2K-500は(a)、Centaurは(b)(c)まで検証。

実測の例(メガスタディ、2025): ランダム 0.629、デジタルツイン 0.748、人間の天井 0.817。詳しいペルソナ情報は正解率をほとんど上げず(属性のみと有意差なし)、相関(0.2程度)を改善する、という重要な注意点がある[既知]。

### 3. デジタルツインの評価はどう行われているか

文献上の評価の型は5つ[既知]:

1. **個人レベル一致**: ツインの回答と本人の回答の一致(正解率/MAE)。Parkら: GSSで人間の再現率の85%相当。Twin-2K-500: ホールドアウトで約72〜75%、相対正解率87〜88%。
2. **集団分布の一致**: アーガイルらのシリコンサンプリング。デモグラフィックの経歴で条件づけした「シリコン被験者」集団の回答分布が、ANES(米国選挙調査)の実集団と一致するか。
3. **実験効果の再現**: 処理群と統制群の差をツイン集団が再現するか。ここが最難関で、Twin-2K-500もメガスタディも「被験者間・被験者内効果の約半分しか再現しない」と報告[既知]。
4. **一般化**: Centaurは未見の参加者・新しい題材・新ドメインで、既存の認知モデルより人間の選択をよく予測した。
5. **ペルソナ忠実度タスク**: PersonaGymは「期待される行動」「行動の正当化」「言語習慣」「ペルソナ一貫性」「毒性制御」の5タスクを、環境つきで動的に採点する。

注意点として、PNAS(2026)は「LLMエージェントはナッジ(初期値・提案・情報の強調)に人間より過敏」と報告。行動介入を予測するモデルは、介入の出し方の細部に過剰反応していないかを別途検証する必要がある[既知]。

### 4. 私たちは何で採点し、誰と比べるべきか[提案]

マネージャーの現状の採点(凍結93行・MAE)は文献の型1に対応する。強化案:

1. **天井を作る**: ユーザー本人の「再現率」に相当するデータ(同じ状況への反応の安定度)を収集し、人間のテスト・リテスト相当の天井を定義する。文献の標準である相対正解率(モデル÷天井)で報告できるようになる。
2. **ベースラインの段をそろえる**: ランダム/ヌル(現行の0.7542)→ 属性のみ → ベースのゼロショット(0.7065)→ 訓練済み(v2 0.6000 / v3 0.6221)→ 現チャンピオンのC2リッジ(0.589)。このはしごを毎ランのレシートに同じ順で載せる(添付の図2)。
3. **分割を厳しくする**: 同じ93行を選別と公表に繰り返し使っている(モデルカードも認める楽観バイアス)。時間で切る将来ホールドアウト(新しい週のデータは一切見ない)を1本固定する。
4. **比較対象**: 文献値(Parkら85%、Twin-2K-500 87〜88%の相対正解率)、自分たちの過去モデル、本番エンジン(ディープシーク、SimBenchで32.96)[既知=リポジトリ記録、未検証]、公開ベンチのSimBench Pop(成功条件は#1385のとおり)。
5. **効果の再現テスト**: 介入あり/なしの差をモデルが再現するか。文献で最難関の型3に相当し、ナッジ過敏性(PNAS)の確認もここに入れる。

---

## English part

### 1. What Q&A does a behavioral-simulation benchmark contain?

Behavioral simulation (digital twin) benchmarks use real humans' recorded answers as ground truth. Six item types appear across the primary sources:

1. **Survey attitude items (categorical)**: e.g. the General Social Survey core module (Park et al., 1,052 participants). Participants re-answered after two weeks, giving a human test-retest ceiling.
2. **Personality scales (Likert)**: e.g. the 44-item Big Five Inventory; Twin-2K-500 covers 26 psychological constructs over 279 questions.
3. **Economic games (numeric choices)**: dictator, trust, public goods, prisoner's dilemma, ultimatum. Scored with MAE because answers are continuous.
4. **Cognitive tests (right/wrong answers)**: CRT-style items; Twin-2K-500 has 11 tests / 85 questions.
5. **Experiments (treatment vs control)**: replications of heuristics-and-biases studies (11 between-subject, 5 within-subject in Twin-2K-500). The ground truth is the human average treatment effect itself.
6. **Open-ended and trial-level choices**: thought listings, pricing/WTP surveys, and Psych-101's trial-by-trial record: 60,000+ participants, 10M+ choices, 160 experiments.

So "question + answer" comes in four ground-truth forms: the person's own answer, the same person's re-answer, the population response distribution, and the experimental treatment effect.

### 2. What a benchmark consists of (anatomy)

Seven components recur across the primary sources:

1. **Items (stimuli)**: question text, game instructions, experimental condition descriptions. Anything expressible in natural language (Centaur's premise).
2. **Conditioning (persona information)**: three grades — (a) demographics only, (b) hundreds of the person's own survey answers (Twin-2K-500: 500 per person), (c) a full 2-hour interview transcript (Park et al.).
3. **Ground truth**: real human responses. Twin-2K-500 (N=2,058, US-representative, 4 waves) is the largest public one, on Hugging Face.
4. **Response formats**: categorical choice, numeric, Likert, free text, and per-option probability distributions (Argyle et al.'s silicon sampling).
5. **Metrics**: accuracy (categorical match), MAE (numeric), correlation (within-person, across items), negative log-likelihood (Centaur), treatment-effect replication, distribution match (Argyle's four criteria of "algorithmic fidelity").
6. **Splits**: (a) held-out questions for the same people, (b) held-out participants, (c) generalization to new cover stories and new domains. Twin-2K-500 uses (a); Centaur tests (b) and (c).
7. **Baselines and ceiling**: from the bottom — random (uniform), null/majority (e.g. always predicting the trailing median), demographics-only persona, base LLM zero-shot, domain cognitive models, and at the top the **human test-retest reliability** (the same person re-answering later). "Model accuracy / human re-answer rate" (relative accuracy) is the de facto standard reporting form.

Measured example (Mega-Study, 2025): random 0.629, digital twin 0.748, human ceiling 0.817. Key caution: richer persona information barely improved accuracy (no significant difference vs demographics-only) but improved correlation (~0.2).

### 3. How digital twins are evaluated in the literature

Five evaluation shapes:

1. **Individual-level match**: twin vs the person's own answers (accuracy/MAE). Park et al.: 85% of the human re-answer rate on the GSS. Twin-2K-500: ~72-75% holdout accuracy, 87-88% relative.
2. **Population-distribution match**: Argyle et al.'s silicon sampling — distributions from demographically conditioned "silicon subjects" vs the real ANES population.
3. **Treatment-effect replication**: whether a twin population reproduces control-vs-treatment differences. The hardest shape: both Twin-2K-500 and the Mega-Study report only about half of tested effects replicate.
4. **Generalization**: Centaur predicts held-out participants' choices better than domain cognitive models, and generalizes to new cover stories, structural task changes, and new domains.
5. **Persona-fidelity tasks**: PersonaGym scores five dynamic tasks — Expected Action, Action Justification, Linguistic Habits, Persona Consistency, Toxicity Control.

Caution: PNAS (2026) reports LLM agents are hypersensitive to nudges (defaults, suggestions, highlighting) relative to humans. A model that predicts responses to interventions must separately be checked for over-reaction to choice-architecture details.

### 4. What we should benchmark on, and against whom (recommendation)

Manager's current scoring (frozen 93 rows, MAE) corresponds to shape 1. Strengthening plan:

1. **Build a ceiling**: collect stability data on users' own repeated reactions (a human test-retest equivalent), so we can report relative accuracy like the literature.
2. **Fix the baseline ladder**: random/null (0.7542) → demographics-only → base zero-shot (0.7065) → trained (v2 0.6000 / v3 0.6221) → current champion C2 Ridge (0.589). Print this ladder, in this order, in every receipt (see figure 2).
3. **Tighten splits**: the same 93 rows are reused for selection and publication (the model card itself flags the optimism). Fix one time-based future holdout (data from a new week, never touched).
4. **Comparison targets**: literature values (85% Park et al.; 87-88% Twin-2K-500 relative accuracy), our own past models, the production engine (DeepSeek, SimBench 32.96 per repo, unverified), and the public SimBench Pop benchmark (success criteria per #1385).
5. **Effect-replication test**: whether the model reproduces the difference between intervening and not intervening — the literature's hardest shape — including a nudge-hypersensitivity check (PNAS).

---

## 出典 / Sources (一次情報のみ)

1. Twin-2K-500 (Toubia, Gui, Peng, Merlau, Li, Chen; Columbia): https://arxiv.org/abs/2505.17479 — データセット: https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/ — コード: https://github.com/tianyipeng-lab/Digital-Twin-Simulation
2. Park et al., Generative Agent Simulations of 1,000 People (arXiv 2411.10109): https://arxiv.org/abs/2411.10109 — 概要: https://hai.stanford.edu/policy/simulating-human-behavior-with-ai-agents
3. A Mega-Study of Digital Twins (Peng et al.): https://arxiv.org/html/2509.19088v2
4. Argyle et al., Out of One, Many (Political Analysis 2023): https://arxiv.org/abs/2209.06899 — https://doi.org/10.1017/pan.2023.2
5. Centaur / Psych-101 (Binz et al., Nature 2025): https://www.nature.com/articles/s41586-025-09215-4 — https://marcelbinz.github.io/centaur
6. PersonaGym (Samuel et al.): https://personagym.com/ — https://github.com/vsamuel2003/PersonaGym
7. Cherep, Maes, Singh, AI agents are sensitive to nudges (PNAS 2026): https://www.pnas.org/doi/10.1073/pnas.2537030123
