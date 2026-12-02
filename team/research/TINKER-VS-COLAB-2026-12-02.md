# Tinker vs Colab — Manager v4 post-training comparison (2026-12-02 JST)

Paired-run comparison required by [TINKER-POSTTRAIN-2026-12-01.md](TINKER-POSTTRAIN-2026-12-01.md) §"Tinker and Colab, used together". Receipt: [T1201-2340-TINKER-V4](../command-code/out/T1201-2340-TINKER-V4.md).

**Headline: the Tinker lane is not a result yet — it is BLOCKED on an account/billing step that only the 参謀 rail can perform. The Colab lane already ran the exact 3-epoch spec on the same data, so this table is a real Colab row against a blocked Tinker row, not a fabricated tie.**

## 1. Dataset and eval (identical by construction)

| Item | Value | How enforced |
|---|---|---|
| Train | `team/bench/autoresearch/data/manager_c2_train.jsonl` n=217, sha256 `3fb45adc145dd171bbce36326f0150628b2803ecb031e42a75d4ec5eea28160b` | Tinker lane asserts the full sha256 and writes an `EXCEPTION` receipt on mismatch |
| Eval (frozen) | `manager_c2_eval.jsonl` n=93, sha256 `ac9da8ba6c360841c339da2e49686e7ba92040ec418fb8d8ba4db312b7bec67c` | same |
| Prompt / parser | Colab: `tok.apply_chat_template(messages[:2])`, greedy, `max_new_tokens=64`, regex `"pred_log1p_impr"` | Tinker lane uses `tml_v0` renderer, `temperature=0.0`, `max_tokens=64`, **byte-identical regexes** pinned by `test_parser_matches_the_colab_parser` |
| Metric | MAE on `log1p(impressions)` (↓), Spearman (↑), unparseable count, trailing-median null MAE | same functions, same rows |
| Champion to beat | C2 char3-gram TF-IDF Ridge: MAE 0.5890 / Spearman 0.4010 | same constant in both lanes |

No cross-split comparison: this table never mixes the n=93 dev split with another.

## 2. Winner table (the required artifact)

| | Tinker free Mini | Colab GPU |
|---|---|---|
| Status | **BLOCKED_TINKER_KEY** (no Tinker org / no API key in the one credential file) | **RAN** — `manager-v4-cand11`, run dir `team/bench/colab/runs/mgr-20261202-0003` |
| Base | `thinkingmachines/Inkling-2-Mini:peft:65536:free` (26B MoE / 5.4B active, looped transformer) | `unsloth/Qwen3-4B-Instruct-2507-bnb-4bit` |
| Adapter | LoRA r=32, lr `get_lr(model)=5.4e-4` (model-specific, **not** Qwen's 2e-4), explicit effort 0.9, 3 epochs | QLoRA r=32, lr 2e-4, 3 epochs = 42 optimizer steps (batch 4 × grad-accum 4, `steps_per_epoch=14`) |
| Timestamp | — | 2026-12-02 00:30 JST (`RECEIPT 00:47`, ledger `00:30`) |
| GPU | Thinking Machines remote (no local GPU needed) | Tesla T4 (`nvidia-smi.txt` attached), peak VRAM 9.37 GB |
| Wall | — | **453.1 s** |
| Token / GPU cost | $0 within the free ID **plus a required positive prepaid balance** — the balance, not the tokens, is the blocker | Colab compute units on the existing subscription (no ¥ spent) |
| **ManagerBench MAE (log1p)** | **UNMEASURED** | **0.6885** |
| **ManagerBench Spearman** | **UNMEASURED** | **0.4548** |
| Unparseable / 93 | — | 1 (≤5 → accepted) |
| Base zero-shot MAE (same split) | — | 0.672 |
| Null trailing-median MAE | — | 0.7542 |
| Beats champion 0.5890? | — | **No** (0.6885 > 0.5890) — the adapter is worse than the Ridge baseline and **worse than its own base model** (0.672) |
| **UpliftRF Qini** | **UNMEASURED** | **UNMEASURED** |
| **SimBench S** | **UNMEASURED** | **UNMEASURED** |
| Ledger verdict | n/a | `DISCARDED` |
| **Winner** | — | **Colab, by default** — the only lane with a measurement. This is *not* evidence that Colab's recipe is better; it is the absence of a Tinker number. |

Adapter artifact exists for Colab (`adapter.tgz`, 246,082,555 B, integrity reconciled `adapter_retrieved: true`).

## 3. Why the Tinker row is BLOCKED and not merely "not started"

Official facts (retrieved 2026-12-01, see the research file's source table):

1. Training and sampling are **rejected until the organization has a balance or an enterprise agreement** (data-model page).
2. *"Prepaid accounts must have a positive balance to use the free tier"* (models & pricing, free-tier footnote — re-verified by `curl` in this pass).
3. Access is "Join here" → `auth.thinkingmachines.ai/sign-up` (WorkOS AuthKit). That is **a vendor signup and a payment-method entry** — an outward action (change accounts / buy), which by the standing rail rule is 参謀's, not this worker's.
4. No Tinker secret exists: `python3 team/scripts/secret.py list tinker` and `list thinking` return no names (rc=0, empty).

Ruling (`Ruling: hand the signup+billing step to 参謀 instead of BLOCKED-with-no-work — the task text names the email and the storage path, so the step is fully specified and does not need 成田さん`): the remaining blockers are both outward actions, so this lane stops at a ready-to-run handoff rather than at a question. Every part that does **not** need the account was built and tested this pass (§4).

## 4. What was built and verified while blocked (no account needed)

| File | Purpose | Proof |
|---|---|---|
| `team/bench/tinker/manager_tinker_job.py` | One Tinker cycle: sha-gated data → `tml_v0` render at explicit effort → LoRA SFT → sample the frozen 93 → `receipt.json` in the **same key shape** as the Colab receipt | `python manager_tinker_job.py` with no key → `{"status":"EXCEPTION","reason":"TINKER_API_KEY not set"}` |
| `team/bench/tinker/run_tinker_job.sh` | Smoke (8 steps) then real 3-epoch SFT; reads the key from `secret.py` without printing it | exits **4** with a ready `HANDOFF @sanbou:` block |
| `team/bench/tinker/test_manager_tinker_job.py` | 7 offline contract tests: dataset sha = Colab's, renderer is `tml_v0`, effort changes the render, prompt tokens masked, LR model-specific, regex parity with Colab, fail-closed, budget in epochs | `python -m pytest test_manager_tinker_job.py -q` → **7 passed** |

Effort is the Inkling-specific trap and is handled explicitly in both directions: `build_supervised_example(..., effort=0.9)` for training and `build_generation_prompt(..., effort=0.9)` for scoring, with the value written into the receipt (`effort: 0.9`) because *"an eval number without its effort value is not reproducible"*. Verified render: `<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|>...`.

## 5. The other two bars — why UNMEASURED, not a number

| Bar | State | Reason |
|---|---|---|
| **UpliftRF Qini** (MG-06 Hillstrom, n=12,808 test) | UNMEASURED for every Manager arm | Scorer exists (`files/eval/mg06/mg06_hillstrom_baseline.py`, T-learner logreg Qini 0.0712 CI [0.0437, 0.0997]) but it scores *counterfactual prediction rows*, and no Manager candidate has produced per-user p0/p1 rows on that split. Applying a text model's post-reach prediction to an email-visit intervention would be a category error, so no number is reported. `manager-v0`'s earlier Qini 0.0041 (Leaderboard row 3) is a FAIL on a different arm. |
| **SimBench S** | UNMEASURED for v2/v3/v4 | Runner `team/bench/public/simbench_cpu.py` is in-repo and official-port faithful, but it loads a local `AutoModelForCausalLM`; our artifact is a PEFT adapter on a 4-bit Qwen3-4B, and the full SimBenchPop split is n=7,167. That is a long CPU job in its own lane, not a by-product of a 453 s GPU cycle. Only `manager-v0` (SmolLM2-135M, S = −47.3) has a receipt. |

Per RULE REAL-E2E-EVIDENCE these stay `UNMEASURED`. No synthetic or proxy number is written here.

## 6. Unrelated but visible this pass (recorded, not fixed here)

The hourly cron in `/workspace/colab-loop-wt` is **currently training `manager-v4-cand11` at 240 steps, lr 1e-4, r 64** (`pgrep`: `MGR_STEPS=240 ... MGR_SEED=20261203`), i.e. a different config from the 3-epoch row published at 00:30. Two runs can both claim the cand11 name. Receipts disambiguate by `cfg`, but a reader joining on the name alone would mix them.

## 7. Handoff (the only step left for the Tinker row)

```
HANDOFF @sanbou:
1. Open https://auth.thinkingmachines.ai/sign-up and create ONE org with
   [redacted-email] (never 成田さん's Gmail). Name it "Anicca".
2. Billing: add the minimum prepaid balance that makes the balance positive.
   RULE TINY-PAID-API permits a one-off prepaid ≤ ¥1,000 (hard cap) without
   approval; the prepaid amount is itself within the ¥10,000 no-approval rule.
   Do NOT start a paid Mini ID and do NOT enable an auto-renewing plan.
3. Create an API key in the console, then store it (never in a chat or a commit):
   cd /workspace/commandcode-cron-wt-s2 && python3 team/scripts/secret.py set tinker api_key -
   # paste the key on stdin
4. Run the lane (smoke, then the real 3-epoch SFT on the frozen 217-row set):
   bash team/bench/tinker/run_tinker_job.sh
5. Replace the Tinker column in §2 with the new `receipt.json` numbers and
   re-commit this file. If the org cannot get a positive balance, mark the
   Tinker column BLOCKED and leave §5 as-is.
```

Until then the winner column stays "Colab, by default", and Manager v4 keeps whatever it had — **no promotion**, per the task and [MANAGER-PRODUCTION-SWITCH.md](../runbooks/MANAGER-PRODUCTION-SWITCH.md).
