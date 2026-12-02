# Tinker post-training for Manager v4 — 2026-12-01

Writer: 参謀 (executor). Scope: research + assignment only. **No training job was started in this pass. No Tinker account was created. No credential values are in this file.**

Search-first (RULE SEARCH FIRST): official Tinker docs and X posts were read before any company-file edit. Prior internal notes were also checked: `files/tinker-posttraining-eval-2026-11-18.md`, `files/inkling-2-mini-trial-2026-11-21.md`, `team/runbooks/COLAB-GPU-TRAIN-LOOP.md`.

**Update 2026-12-01 23:48 JST (t4687u):** Tinker is used *alongside* Google Colab, not instead of it. See the role-split section below.

## Sources (retrieved 2026-12-01, Asia/Tokyo)

| # | Source | What it establishes |
|---|---|---|
| 1 | https://tinker-docs.thinkingmachines.ai/changelog/ (23 Nov 2026) | Inkling 2 Mini is free to train and sample on Tinker with model id `thinkingmachines/Inkling-2-Mini:peft:65536:free`, subject to a rate limit and a Tinker balance requirement. If usage exceeds the rate limit, use the paid tier. Model: 26B total, 3.4B active parameters, 5.4B weight activations; looped transformer; open weights; DeepSWE v1.1 48.2%, Vals Index v2.2 46.5% (vendor figures). |
| 2 | https://tinker-docs.thinkingmachines.ai/tinker/models/models_and_pricing/ | Free-tier Tinker ID, $0.00 prefill/sample/train; 64K context. Footnote: free training/sampling have a 64K context limit and rate limits; requests may be throttled; **prepaid accounts must have a positive balance to use the free tier.** Paid Mini: `thinkingmachines/Inkling-2-Mini` (64K train / 1M sample; train $0.75 / 1M tokens) and `:peft:262144` (256K train; train $1.50). Checkpoint storage pricing is separate. |
| 3 | https://thinkingmachines.ai/tinker/pricing/ | Same free-tier conditions. To exceed free-tier rate limits, use a paid Mini model ID. |
| 4 | https://tinker-docs.thinkingmachines.ai/tinker/quickstart/ | Install: `uv add tinker tinker-cookbook`. Auth: `uv run tinker auth login`, or create an API key in the Tinker Console and set `TINKER_API_KEY`. Billing: set up payment info in Billing. Clients: `ServiceClient`, `SamplingClient`, `TrainingClient`, `RestClient`. Training is LoRA (`create_lora_training_client`). Save with `save_state` / `save_weights_for_sampler`. |
| 5 | https://tinker-docs.thinkingmachines.ai/tinker/data-model/ | First sign-in creates a personal org (you are Admin). Training and sampling requests are **rejected until the organization has a balance or an enterprise agreement**. |
| 6 | https://tinker-docs.thinkingmachines.ai/administration/checkpoint-storage-pricing/ | Free storage: up to 100 GB **or** 100 checkpoints per org, whichever comes first. Beyond that, $0.10 / GB / month on the paid storage plan. New orgs start on the free storage plan. |
| 7 | https://tinker-docs.thinkingmachines.ai/tinker/cli/auth/ and https://tinker-docs.thinkingmachines.ai/tinker/cli/billing/ | `tinker auth login/logout/status/whoami`. `tinker billing checkpoint-storage` and `tinker billing usage`. |
| 8 | https://thinkingmachines.ai/tinker/ (FAQ) | Access: “Join here.” Universities/orgs wanting wide-scale access: `[redacted-email]`. **Checkpoints can be downloaded** (“Yes, we have an API endpoint that lets you download any checkpoint you’ve saved.”). News: follow Tinker on X; support also `[redacted-email]`. |
| 9 | https://github.com/thinking-machines-lab/tinker-cookbook and `skills/inkling/SKILL.md` | Inkling models on Tinker are post-trained (instruction-tuned, effort-conditioned), not raw base models. Render with `tml-renderers` (`tml_v0`), always pass an explicit thinking-effort value, get tokenizer from the model name, use `hyperparam_utils.get_lr(model_name)` rather than reusing another model's LR. |
| 10 | @tinkerapi, 25 Nov 2026 00:09 UTC (https://x.com/tinkerapi and mirror of status/2125381230388715931) | “To celebrate the Inkling 2 Mini release, all Tinker users with a positive balance can now train and sample on Inkling 2 Mini for free (subject to rate limits).” Follow-up: use `thinkingmachines/Inkling-2-Mini:peft:65536:free`. For more concurrent, larger-scale, or long-context jobs, use the paid Mini IDs. Replies asking for numeric rate limits and duration were not answered in the thread as of this read. |
| 11 | Jacob Posel @jacob_posel (30 Nov 2026 18:30 UTC) and https://huggingface.co/poseljacob/Inkling-2-Mini-tweet-v5 plus METHODOLOGY.md | Author-reported: 3.4B Inkling-2-Mini LoRA trained on Tinker for $0 on 619 real human tweets from 64 accounts. Companion local detector 92.6% held-out ROC-AUC (author figure). Blind Arena v5: author reports 10/10 more human than Claude Opus 5.5. These figures are **the publisher's own benchmarks, not independently verified by us.** Useful as a procedure example, not as a company claim. |
| 12 | Auth/console URLs | Sign-up: https://auth.thinkingmachines.ai/sign-up . Product: https://thinkingmachines.ai/tinker/ . Console (commonly cited after login): https://tinker-console.thinkingmachines.ai — confirm in-product after signup. |

## Confirmed facts (use these)

- Inkling 2 Mini **train + sample can be $0** on Tinker if you use Tinker ID `thinkingmachines/Inkling-2-Mini:peft:65536:free`.
- This is **not unlimited**. Official limits: 64K context, rate limits (may throttle), and a **positive prepaid Tinker balance** (and, per the data-model page, training/sampling are rejected until the org has a balance or an enterprise agreement).
- Paid Mini IDs exist for higher concurrency, larger jobs, or 256K train / 1M sample.
- Account path: sign up → personal org created → set billing / add prepaid credit so the balance is positive → `tinker auth login` or Console API key in `TINKER_API_KEY` → `ServiceClient` + `create_lora_training_client(base_model="thinkingmachines/Inkling-2-Mini:peft:65536:free", rank=...)` → SFT and/or RL via the cookbook → `save_state` / `save_weights_for_sampler` → optional download of saved checkpoints.
- Storage: 100 GB or 100 checkpoints free per org.
- Weights of saved checkpoints are downloadable (official FAQ).
- Company email to use if an account is created: `[redacted-email]`. Store the API key **only** via `python3 team/scripts/secret.py` into `secrets/credentials.sops.json` (suggested name: `tinker-api` or similar; do not invent a second store). Never print the value, never commit plaintext.
- As of this pass, `python3 team/scripts/secret.py list tinker` and `list thinking` returned no matching names (exit 0). Treat as **no Tinker secret on file**, then re-check before creating a second account.

## Not confirmed (do not assert)

- The **numeric** rate limit (requests / tokens / concurrency). Official text says only “rate limits” / “throttled.” @tinkerapi did not publish a number in the celebration thread.
- How long the free-tier promotion lasts. Users asked; no official end date found in the docs or that thread.
- The **minimum prepaid amount** required for a “positive balance.” Not stated in the pricing footnote.
- Exact Console URL after signup (sign-up itself is on `auth.thinkingmachines.ai`).
- Whether our existing payment methods can be attached without a human card / Link approval. A positive balance likely requires a funded payment method; **do not put a card on file or spend above standing caps without an authorized path.** Record BLOCKED rather than asking 成田さん to pay.
- Parameter-count wording differs slightly across sources (changelog: 3.4B active / 5.4B weight activations; pricing table “Active” column: 5.4B). Quote both; do not collapse them.
- Posel's 10/10 vs Opus 5.5 and detector AUC are author-reported only.
- “Unlimited Inkling” (owner wording) is **not** what the official docs say.

## Procedure for Manager v4 (recommended, not started)

Goal: a first **$0-token** LoRA post-train of Inkling 2 Mini as a Manager v4 *candidate*, not a production swap.

This is a **new base**, not a drop-in for today's serving path. Production still uses an unfine-tuned DeepSeek base (see company receipts / COMPANY-ONE-LINER honest gap). A Tinker Mini LoRA does not automatically replace manager-v2/v3 Colab weights or the production DeepSeek path. Promotion still requires ManagerBench / existing eval gates and [runbooks/MANAGER-PRODUCTION-SWITCH.md](../runbooks/MANAGER-PRODUCTION-SWITCH.md).

Steps for the assignee (@command-code, T1201-2340-TINKER-V4):

1. Re-run `python3 team/scripts/secret.py list tinker` (names only). If a key already exists, use it; do not open a second org.
2. If none: create one Tinker account with **`[redacted-email]`**. Name the org clearly (e.g. Anicca). Do not use 成田さん's Gmail.
3. Complete Billing only if a company-authorized prepaid path already exists and the amount is within standing spend caps. If a card or human approval is required and no authorized method is available, **stop, write BLOCKED**, and do not start paid Mini IDs.
4. Put `TINKER_API_KEY` into SOPS with `team/scripts/secret.py` only. Confirm with `tinker auth status` / `whoami` (no secret in logs).
5. Install: `uv add tinker tinker-cookbook` (and `tml-renderers` as pulled in by the cookbook). Follow the official quickstart and the Inkling skill: explicit effort, model-specific LR via `hyperparam_utils.get_lr`.
6. Start the first job on **`thinkingmachines/Inkling-2-Mini:peft:65536:free` only**. Small SFT smoke (short session name, e.g. `manager-v4-smoke`), then a real SFT (and RL only if the smoke passes). Data must already be in the repo or a cited lawful set — do not scrape new personal data in this task.
7. Save sampler + training checkpoints. Record `tinker://` paths, token counts, wall time, $0 vs any unexpected charge, and storage use in `team/command-code/out/T1201-2340-TINKER-V4.md`. Push the receipt to GitHub (RULE GITHUB-SHARE-DEFAULT).
8. Run the Colab lane in parallel on the **same data** (coordinate with T1201-2335-MGR-EPOCHS3-RERUN; do not duplicate a job already in progress — attach to its receipt if it is running). Score both on ManagerBench, UpliftRF Qini, and SimBench. Write the comparison table under `team/research/` and commit it. Do **not** promote to production until the switch runbook gates pass. Record UNMEASURED for any bar not actually run.

## Tinker and Colab, used together (成田さん t4687u, 2026-12-01 23:48 JST — binding)

**Run both in parallel. Do not pick one and park the other.** Post-training for Manager v4 onward uses Tinker *alongside* Google Colab (Colab CLI / existing GPU loop). Each run's metrics and the winner decision are committed to GitHub the same day (RULE GITHUB-SHARE-DEFAULT).

| Lane | Role | Typical job |
|---|---|---|
| **Tinker** (free Mini) | Light iteration and ablations. LoRA SFT (then RL only if SFT smoke passes) on `thinkingmachines/Inkling-2-Mini:peft:65536:free`. | Fast, $0-token recipes, hyperparameter / effort / data-subset sweeps, Posel-style cheap LoRA trials. |
| **Colab GPU** (Colab CLI, [COLAB-GPU-TRAIN-LOOP.md](../runbooks/COLAB-GPU-TRAIN-LOOP.md)) | Our own Manager weights and longer training. Current Colab re-run is **T1201-2335-MGR-EPOCHS3-RERUN** (Unsloth LoRA, manager-v2 config, 3 epochs, frozen eval `ac9da8ba6c36`). Later: Manager v4+ weights that do not fit the free Mini path. | Longer epochs, champion stack, custom local recipes, HF models not on the free Tinker ID, reload/publish already wired here. |

**Same data, same eval, then pick the winner.** Both lanes train on the **same cited lawful dataset** already in the repo (the T1201-2335-MGR-EPOCHS3-RERUN train set unless a later receipt names a replacement). Both are scored on the **same bars**: ManagerBench, UpliftRF Qini, and SimBench (plus any frozen eval already attached to that run, e.g. `ac9da8ba6c36` n=93). Do not compare a Tinker number on one split to a Colab number on another. The better score on those bars is adopted as the candidate; the other is kept as a receipt, not deleted. Promotion to production still requires [runbooks/MANAGER-PRODUCTION-SWITCH.md](../runbooks/MANAGER-PRODUCTION-SWITCH.md).

**Comparison table (required, every paired run):** write `team/research/TINKER-VS-COLAB-<YYYY-MM-DD>.md` (and a one-line pointer in the T1201-2340-TINKER-V4 receipt) with: dataset id / sha, eval names, Tinker metrics, Colab metrics, wall time, token or GPU cost (or $0 / BLOCKED), winner, and the GitHub commit of the receipts. If one lane is BLOCKED, still publish the table with that lane marked BLOCKED — do not stall the other lane.

| | Tinker free Mini | Company Colab loop |
|---|---|---|
| What it is | Remote LoRA train/sample on Thinking Machines' API | Existing Colab GPU / Colab CLI loop for Manager champion weights (e.g. L4) |
| Cost | $0 tokens if free ID + positive balance + within rate limits; storage free until 100 GB / 100 ckpts | Colab compute (existing route); not Tinker's free Mini |
| Best for | Light Inkling-2-Mini LoRA SFT/RL, ablations, fast iteration | Longer training, our Manager v2/v3/v4+ weights, custom recipes, reload/publish |
| Use paid Tinker when | Need higher concurrency, 256K train, or a non-free base (incl. DeepSeek-V4.1-Flash on Tinker, which is paid) | n/a |

Do not abandon the Colab champion loop. Tinker is an additional lane, not a replacement.


- Self-serve: Tinker sign-up + prepaid positive balance (and their Terms).
- Wide-scale / university / org access, or support: `[redacted-email]` (official FAQ). No contract was opened in this pass.

## Assignment

P0 to @command-code: **T1201-2340-TINKER-V4** in `team/inbox/command-code.md`, amended t4687u to require the Colab-parallel comparison. Do not assign Devin, OpenCode, Pickle, Codex (cooldown until 2026-12-02 17:00 JST), or Gemini (cooldown until 2026-12-06 19:09 JST).
