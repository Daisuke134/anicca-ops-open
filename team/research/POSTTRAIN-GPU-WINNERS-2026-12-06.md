# GPU事後学習の勝者調査 (T1206-2300-GPU-POSTTRAIN-WINNERS, Fo, 2026-12-06 23:0x-23:1x JST)

方法: 既存3ファイル統合 (TINKER-POSTTRAIN-2026-12-01.md / TINKER-VS-COLAB-2026-12-02.md / beat-simile-tinker-2026-12-02.md) + 本パスの一次ソース読み (TRL公式docs, Unsloth公式docs, verl公式repo, HF ZeroGPU docs/検索結果 2026-12-06 23:1x JST)。設定値は原文どおり、読めていないものは UNMEASURED (推測禁止)。

## 1. Tinker (Thinking Machines) — LoRA, $0-token フリーラーン
- **手順・設定値(原文どおり)**: フリーモデルID `thinkingmachines/Inkling-2-Mini:peft:65536:free` (26.4B total / 5.4B active MoE, Apache-2.0)。学習はLoRA (`create_lora_training_client`)。LRは `hyperparam_utils.get_lr(model)` (Inkling-2-Mini=5.4e-4、rank非依存、Qwenの2e-4を流用禁止)。LoRAは全層(MLP/MoE+attention)。rank=32デフォルト (≤20k例)、unique tokensがLoRAパラメータ数超過なら64–256。effective batch **<32**。Inklingは `tml_v0` レンダラー+明示 `effort` 必須(省略はOOD)。Psych-101は**1 epoch**で過学習回避。`TrainOnWhat.ALL_ASSISTANT_MESSAGES` + `loss_fn="cross_entropy"`。SFT後のRLVR: rollout G=8, temp 0.8, 報酬 r=0.75·(1−TVD)+0.25·(1−Brier) (非JSON=0)、GRPO型群内正規化advantage、`loss_fn="importance_sampling"`(または ppo/cispo)、rank 16–32、lr=0.25·get_lr。effortは {0.0,0.2,0.5,0.9} を300行検証でスイープ。
- **無料条件(原文)**: "Free training and sampling have a 64K context limit and are subject to rate limits... Prepaid accounts must have a positive balance to use the free tier." チェックポイント保存は orgあたり100GB/100個まで無料(以後$0.10/GB/月)。数値レート上限・最低チャージ額は公開されていない=UNMEASURED。
- **勝者事例 (Jacob Posel, 著者申告・非検証)**: Inkling-2-Mini LoRAを実人間ツイート619件で$0学習、ローカル検出器 held-out ROC-AUC 92.6%(著者値)。
- **Managerへの適用手順**: `team/bench/tinker/stim_resp_tinker_pipeline.py` + `test_stim_resp_tinker_pipeline.py` が既存。フリーIDでSFTスモーク→実SFT→TVD/Brier報酬のRLVR。検証はManagerBench+UpliftRF Qini+SimBench(同一分割)。
- **適用済み/未適用**: **未適用 (BLOCKED_TINKER_KEY)** — org/API keyがなく、positive balanceが必要。カード/承認が必要なら記録BLOCKED (RULE TINY-PAID-API)。Posel事例は参照のみ。

## 2. Unsloth + Colab — 実測済みの自社レーン (適用済み)
- **手順・設定値(実行記録どおり)**: `unsloth/Qwen3-4B-Instruct-2507-bnb-4bit` QLoRA, **rank=32, lr=2e-4, 3 epochs = 42 optimizer steps** (batch 4 × grad-accum 4, steps_per_epoch=14)。データ `manager_c2_train.jsonl` n=217 (sha256 3fb45adc…), 検証 `manager_c2_eval.jsonl` n=93 (sha256 ac9da8ba…)。T4, peak VRAM 9.37GB, **453.1 s**。評価: MAE(log1p) 0.6885, チャンピオン(C2 char3-gram TF-IDF Ridge)=0.5890/Spearman 0.4010 — **ロドラは未达标、チャンピオン超えず**。
- **公式ガイド(本パス読み)**: Unsloth公式Hyperparameters Guide (unsloth.ai/docs/get-started/fine-tuning-llms-guide/lora-hyperparameters-guide) はrank/alpha/epochs/LR/QLoRA選択の公式推奨を掲載。RL (GRPO/GSPO)ガイドもあり。数値デフォルト表の全文は次パスで取り込み(本パスは目次+概要まで)。
- **適用済み/未適用**: **適用済み** (manager-v4-cand11, 2026-12-02 00:30 JST)。

## 3. TRL (Hugging Face) — SFT/DPO/GRPO
- **手順・設定値(本パス読み)**: GRPOは `GRPOTrainer` (原典: DeepSeekMath, Zhihong Shao et al. — GRPOはPPO変異でメモリ使用量を抑えつつ数学推論を強化)。公式quickstartは Qwen2.5 0.5B Instruct でGRPO訓練。DPO/SFT/RLOO/KTOトレーナーも同名で公式docs。数値デフォルト(LR/rank/epochs)は本パス未取得=UNMEASURED(次パスで公式引数表を取得)。
- **Managerへの適用手順**: GRPOの群内正規化advantageはTinkerレシピ§1と同型 → 報酬をTVD/Brierに差し替えてローカルGPU(Colab T4)で小規模試行可能。DPOはRCT対(Control/Treatment)ペアをpreferenceデータに整形。
- **適用済み/未適用**: **未適用**。

## 4. verl (verl-project) — RL post-training framework
- **手順・設定値**: 公式repo github.com/verl-project/verl (本パス実測: **24.5k stars**, Apache-2.0, "verl/HybridFlow: A Flexible and Efficient RL Post-Training Framework")。HybridFlow論文の実装。設定値(LR/rank/epochs)は本パス未取得=UNMEATED。
- **Managerへの適用手順**: 大規模RLVR(TVD/Brier報酬)を複数GPUで回す段階になったら検討。現状Colab T4/フリー枠ではスコープ超過。
- **適用済み/未適用**: **未適用**。

## 5. OpenRLHF — UNMEASURED (本パス未読)
- 公式repo github.com/OpenRLHF/OpenRLHF のみ記録。設定値・手順は次パスで一次読み。

## 6. "humans& Persimmon" — 特定できず UNMEASURED
- 参謀の指示文のこの固有名は本パスでは一意に特定できなかった (Persimmon=EleutherAI旧8Bモデル名、Prime Intellectとは別系統)。続報(元ツイートURL等)を待って次パスで確認。推測では埋めない。

## 7. Prime Intellect — レーン既知
- 環境ハブ+INTELLECT系モデルが対象。**Prime Intellect RL Residency は 2026-11-20 申請済み** (PIPELINE L126, 既存記録)。設定値は本パス未読=UNMEASURED。

## 8. 無料・スタートアップ枠 (Modal / RunPod / HF ZeroGPU)
- **HF ZeroGPU (本パス読み, 公式docs+検索)**: フリー個人アカウントは**5 GPU分/day**(ZeroGPU Spaces)、PROは**40分/day**(8×クォータ、優先キュー)+超過分$1/10分。クォータは24時間でリセット。フリーアカウントはZeroGPU Spaces最大2つ。RTX Pro 6000 Blackwell (large=48GB/半カード, xlarge=96GB/全カードでクォータ2倍)。*Note: 公式docsの「3.5分/25分」表記と現行「5分/40分」表記が併存する報告あり — 使用前に公式ページ再読。*
- **Modal / RunPod**: 本パス未読=UNMEASURED。次パスで公式無料クレジット枠を一次確認 (過去記録: Denvr $1k–$25k APPLIED 2026-12-06, Scaleway/OVHcloudはREADY-TO-SUBMIT — 実GPU枠は既存レーンを参照)。
- **Managerへの適用手順**: ZeroGPU 5分/日は推論・スモーク用途のみ(学習には不十分)。学習本体はColab(T4実績あり)→Tinker(要positive balance)→GPUクレジットプログラム(Denvr申請済み/OVHcloud準備中)の順で積む。

## 結論 (勝者ランキング)
1. **Unsloth+Colab** — 唯一実測済み。ただしMAE 0.6885でチャンピオン0.5890に未达标=LoRA勝ちはまだない。
2. **Tinker free Mini** — 設定レシピは最も完全(公式docs+自社検証済みパイプライン)。ロックは positive balance のみ。Posel事例が$0実績示す。
3. **TRL GRPO / verl / OpenRLHF** — 段階的に使う枠(小規模→大規模RLVR)。数値は次パスで一次取得。
