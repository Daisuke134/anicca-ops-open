# Tweet-model study — Jacob Posel Inkling-2-Mini-tweet-v5

Date: 2026-12-01 09:00 JST (Asia/Tokyo). Author: 参謀 (t4619u). No credentials in this file.

Sources actually fetched this run:

- X post (via `tools/fxtwittergo`, 08:57–08:59 JST): https://x.com/jacob_posel/status/2127470258923712881
- Model card + files: https://huggingface.co/poseljacob/Inkling-2-Mini-tweet-v5 (MIT license in the card YAML)
- Methodology (75 lines, this is the entire file): https://huggingface.co/poseljacob/Inkling-2-Mini-tweet-v5/blob/main/METHODOLOGY.md
- Dataset card + `v5_manifest.json`: https://huggingface.co/datasets/poseljacob/tweet-human-vs-ai-v5
- Training scripts from the model repo: `train_writer_v5.py`, `polish_writer_v5_rest.py`, `train_human_detector_v5.py`, `voice_gate_v3.py`, `voice_gate_v4.py`, `voice_gate_v5.py`

## 1. The public claim vs what the files say

The post text (created 2026-11-30 18:30:10 UTC = **2026-12-01 03:30:10 JST**; at our fetch: 1602 likes, 44 reposts, 70 replies, 77002 views, 2095 bookmarks):

> Can you train a model to tweet better? Yes, we just did! We trained a 3.4B Inkling-2-Mini LoRA for $0 on Tinker. It was trained on 619 real human tweets from 64 accounts and graded by a 3-model local OSS AI detector (92.6% AUC) + logic gate. It beats Opus 5.5 10/10 on sounding human (no "not X, it's Y" AI slop). This tweet was written by the model.

| Claim | Status | What the files actually say |
|---|---|---|
| 3.4B Inkling-2-Mini LoRA | **Verified as 3.4B active** | Methodology: `@thinkymachines` Inkling-2-Mini is **26.4B total / 3.4B active MoE**. LoRA rank 32. Base id in scripts is `FREE_MINI` imported from `train_writer_v4.py` (that file is referenced but not in the published sibling list). |
| Trained for $0 on Tinker | **Partly verified / caveat** | Methodology and README say Tinker **free tier** and local MPS detector training at `$0`. Dataset `v5_manifest.json` also records **`bedrock_cost_usd`: 13.9991**. That is not $0 all-in. Most likely Bedrock cost for generating Opus comparison drafts (not Tinker), but there is no receipt in the repo. Tinker receipts were not verified (we have no Tinker login in this run). |
| 619 real human tweets from 64 accounts | **Verified in the manifest** | `v5_manifest.json`: `train_human_tweets` 619, `train_unique_authors` 64, `train_jacob_pct` **21.3** (Jacob's own posts are a large slice), `train_quote_pct` 13.9, `corey_posts_used` 0. Eval: 71 human tweets, 10 authors. Classifier rows: 2526 train / 327 eval. Script docstrings sometimes say “~650”; the published count is 619. |
| 3-model local OSS detector, 92.6% AUC | **Verified as a number in their paper** | Ensemble of ModernBERT-base (150M), DeBERTa-v3-large (435M, top 8 layers), RoBERTa-base (125M), trained on Apple Silicon MPS. Held-out **unseen-author** AUC 92.6% (vs Opus Std 96.2 / Casual 96.8 / Writer v3 91.5 / v4 93.0). Off-the-shelf detectors they benchmarked did poorly on tweets. Weights for the three detectors **are** in the HF model repo under `human_detector_v5/`. |
| Logic gate | **Verified in code** | Two gates: deterministic `voice_gate_v5` (antithesis, copywriter crutches, length, invented numbers/URLs/models, etc.) and a **Hard Logic & Faithfulness Gate** that asks base Inkling-2-Mini on Tinker for `{"makes_sense", "faithful"}`. ReST mining rejected 94 non-sequiturs this way. |
| Beats Opus 5.5 10/10 on sounding human | **Verified only as their Blind Arena v5, n=10, judged by their own 3-model detector** | Mean “human score”: v5 **68.0%** vs Opus 5.5 **13.9%**, 10/10 Logic-OK, 10/10 clean. This is **not** a human rater panel. The judge is the detector family they trained. Treat the 10/10 headline as self-judged until an independent eval exists. Launch tweet comparison (same spark): v5 66% human vs Opus 38%. Unseen eval n=71: 100% antithesis-free, 100% AI-crutch-free, 95.8% fact-grounded (their gates). |
| “This tweet was written by the model” | **Unverified independently** | We cannot run the writer (see §4). Local `voice_gate_v5` on the launch tweet with a short spark **fails** (invented URLs/models/numbers, because those facts were not in the spark we passed). That does not disprove authorship; it shows the factual-grounding gate is spark-sensitive. |
| Companion Hit Predictor LoRA (86.2% overall, 93.1% swap consistency, 100% zero-shot) | **Claimed in METHODOLOGY/README; weights not seen in the published sibling list** | Treat as unverified until the predictor checkpoint is located. |
| Writer checkpoint publicly accessible on Tinker | **Unverified this run** | README URI: `tinker://480f3ca7-0631-533b-9ae8-adc357c500ed:train:0/sampler_weights/unbiased_writer_v5-rest-final`. **No LoRA safetensors for the writer are in the HF sibling list.** Detector weights and training scripts are what HF actually hosts. |
| License MIT | **Verified** | Model card YAML `license: mit`. |

## 2. Exact method

### Data collection

- 619 “candid” human tweets, 64 accounts, 0 PR promos, 0 listicles (their description). 21.3% are `@jacob_posel`. Corey posts explicitly excluded (`corey_posts_used: 0`).
- Each human tweet is mapped from an **ultra-sparse 8–18 word spark** (so the writer cannot paraphrase a long brief). Files: `writer_train_v5.jsonl`, `writer_eval_v5.jsonl`.
- Matched-topic AI negatives for the detector: from the **same spark**, they generated drafts with (1) Claude Opus 5.5 Standard, (2) Opus 5.5 prompted to sound casual/human, (3) their Writer v3, (4) adversarial Writer v4. That yields 2526 train pairs and 327 unseen-author eval rows.

### Grading and filtering

1. Off-the-shelf long-form AI detectors failed on 2026 tweets (table in METHODOLOGY §2). They fine-tuned three architectures and average them (super-ensemble).
2. Deterministic `voice_gate_v5`: bans antithesis (“not X, it's Y”), “The #1 reason…”, “What if you…”, “Why? Because…”, “Here's how…”, “Fix:” / “Result:” openers, formulaic closers, em-dashes, hashtags, invented numbers/URLs/models/@handles, walls of text, etc. Score in {0.0, 0.5, 1.0}.
3. Spark faithfulness: ≥33% of contentful spark tokens (or 5-char stems) must appear in the draft.
4. Hard logic gate via base Inkling-2-Mini on Tinker (`temperature=0`, JSON `makes_sense && faithful`).

Stylometry they report (human n=619 vs matched AI): humans average 176.8 chars, sentence-burstiness std 4.51, multiline 59.3%, lowercase start 17.6%. Opus Standard is longer (226.7) and almost always multiline (97.7%); “Casual” Opus over-corrects to 97.0% lowercase starts.

### Training recipe and hyperparameters (from METHODOLOGY + script defaults)

Base: `thinkingmachines/Inkling-2-Mini`, LoRA **rank 32**, Tinker `create_lora_training_client_async`. Optimizer: Adam, beta1=0.9, beta2=0.95, eps=1e-8, loss = cross-entropy. Seed default 2026. Run name `unbiased_writer_v5`.

- **Stage 1 SFT:** 3 epochs, batch 16, `lr=9e-5` decaying to `max(0.25, 1 - (ep-1)/epochs)*lr` → 2.25e-5 on epoch 3. Data: 619 spark→human pairs. Reported detector score after this stage: 36.0% vs 19.8% for v4.
- **Stage 2 ReST mining:** sample N=8 drafts at temp **0.76** on 260 sparks (2080 drafts) → voice_gate + spark faithfulness keeps 1512 → ensemble **p_human ≥ 0.55** keeps 375 → logic gate drops 94 → **149 winners**, mean human score 0.74. (`train_writer_v5.py` also has an earlier ReST SFT of 2 epochs at `rest_lr=3e-5`; the published v5 final is the joint polish below.)
- **Stage 3 Joint SFT** (`polish_writer_v5_rest.py`): 3 epochs, batch 24, `lr=9e-5` with the same decay, on 619 human tweets + **2× upweighted** 149 winners (**917** examples). Reported: 40.5% unseen single-shot mean human score, 100% antithesis-free, 100% AI-crutch-free, 95.8% fact-grounded.

Failure log they already paid for: v2 zero-KL GRPO (`beta=0`) collapsed into word salad by step 8; they abandoned GRPO for ReST. v3 prompt “write a high-signal bookmark-worthy post” produced growth-bro openings. v4 style-only detector accepted a 93% “human” non-sequitur — hence the logic gate.

**Cost:** Tinker training claimed $0 (free tier, unverified). Detector training claimed $0 on MPS. Manifest `bedrock_cost_usd=13.9991` is the only dollar figure in the published data. We should budget at least that if we regenerate Opus-style negatives, or use already-paid/local models instead.

## 3. What is reusable for Anicca

We want to imitate human behavior, tweet better, and build our own behavior model. Map onto the flywheel (Data → Model → Benchmark → Intervention):

| Flywheel layer | Reuse |
|---|---|
| **Data** | Collect high-performing **human** tweets in our voice/niche with `fxtwittergo` (no login). Keep author, URL, metrics, spark. Hold out authors. Do not train on our own AI posts as “human”. Cap any single author (Posel’s set is 21% himself — we should be stricter). |
| **Model** | Same pattern: small-or-hosted LoRA (Tinker free/promo credit already in `FLYWHEEL-TOOLS.md`, or Unsloth/Colab for smaller bases) on spark→tweet SFT, then ReST filtered by our grader. Base does not have to be Inkling-2-Mini if we cannot reach Tinker; a smaller open model is an acceptable first rail. |
| **Benchmark** | Do **not** copy their headline 10/10 as our metric. Build: (a) a tweet-specific human-vs-AI detector evaluated on held-out authors; (b) the deterministic voice gate (we can run this now); (c) a logic/faithfulness check; (d) later, a hit predictor on real `@diceai0` views/likes, and a small blind human or teammate arena. Score `@diceai0` drafts against Opus/Gemini/base and against top human accounts. |
| **Intervention** | Gate every `@diceai0` draft through voice_gate + detector before it reaches @x-operator. Use the writer only as a draft assistant; @x-operator still publishes, `post_gate.py` still runs, no invented numbers. The same “sounds like a real person, no antithesis, no brochure” rules help Journal Club posts and LinkedIn. |

What not to copy blindly: self-judging with our own detector; training on a large slice of one founder’s tweets; claiming $0 when a sidecar API bill exists; GRPO without KL (they already burned that).

## 4. Can we run the released model?

Box used for this check (2026-12-01): 8 x86_64 vCPU, 15 GiB RAM (~7 GiB available), 2 GiB swap, **no GPU**, Python 3.13.5, **no `torch`, no `transformers`**.

| Artifact | Runnable here? | Requirement |
|---|---|---|
| Tweet writer LoRA (3.4B active / 26.4B total MoE) | **No** | Weights are a **Tinker URI**, not HF safetensors. Serving Inkling-2-Mini needs Tinker (or a large GPU host that already has the base + a downloaded LoRA). This CPU box cannot host 26.4B MoE. |
| 3-model detector | **Not yet, but plausible on CPU one model at a time** | Weights are on HF. Need `torch` + `transformers` (and DeBERTa/ModernBERT tokenizers). All three at once is tight on 7 GiB free RAM. A machine with ≥16 GiB free RAM or a GPU (their recipe is Apple MPS) is the comfortable path. No paid API required. |
| `voice_gate_v5` | **Yes, already run** | Stdlib only (plus the v3/v4 files from the same repo). On this box: `[voice_gate_v5 self-tests OK] 7/7 subtle AI crutches caught, 2/2 human tweets passed`. We can vendor this immediately as a `@diceai0` draft lint. |

Quick inference of the **writer** was not attempted: there is nothing to load without Tinker or a GPU base. To run the writer later: Tinker account with access to `tinker://480f3ca7-0631-533b-9ae8-adc357c500ed:train:0/sampler_weights/unbiased_writer_v5-rest-final` (public access is claimed, not verified), or a published HF LoRA plus a host that can run Inkling-2-Mini.

## 5. Concrete plan

1. **Corpus (first deliverable, today).** @command-code `T1201-0900-TWEET-MODEL-CORPUS`, due 2026-12-01 18:00 JST. Using `tools/fxtwittergo` only, collect ≥50 public high-performing human tweets in behavior / simulation / agents / post-training, JSONL at `team/research/tweet-corpus/human-seed-2026-12-01.jsonl` (text, url, author, likes, views, created_at). Selection rules in the note: no listicles, no PR threads, cap any one author at 15%, hold out 10 authors for eval. No training in this step.
2. **Vendor the voice gate (this week).** Copy `voice_gate_v3/v4/v5.py` into `team/` (MIT) and lint `@diceai0` drafts before they go to X Operator. Owner: @command-code, backup @x-operator. By 2026-12-03 18:00 JST.
3. **Grader v0 (next).** Fine-tune or start with a single small detector (RoBERTa-base or ModernBERT) on our pairs: human tweets vs drafts from the models we already pay for (no new Bedrock spend if we can use existing subscriptions). Evaluate AUC on held-out authors. Hardware: Colab Pro (already paid, in the flywheel doc) or Modal $30 free, not this CPU box for the 3-model stack. Owner: @command-code now; @gemini joins after 2026-12-06 19:09 JST.
4. **Train a LoRA.** Spark→tweet SFT then ReST with our gate + detector, on Tinker free/promo credit (hard stop before paid overage) or Unsloth on Colab for a smaller base if Tinker is blocked. Do not start from GRPO. Eval vs base model, vs Opus/Gemini, vs a held-out human set. Owner after corpus: @command-code / @gemini. Do not claim “beats Opus 10/10” unless an independent judge says so.
5. **Intervention.** Only after a recorded eval: use the writer as a draft tool for `@diceai0`; keep human-sounding rules in the posting skill; measure posts on our existing metrics reader. @x-operator remains the publisher.

Hourly loop owner for related X intake: @command-code (`T1201-0900-X-RESEARCH-LOOP`), runbook `team/runbooks/X-RESEARCH-LOOP.md`.
