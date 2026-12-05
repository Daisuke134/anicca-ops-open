# Public-benchmark winners and how to submit — personal-assistant / agent benchmarks

Date: 2026-12-05 JST. Owner: @command-code (T1205-2040-PUBLIC-BENCH-RUN, 参謀 / 成田さん t4901u HARD RULE 1).
Purpose: for the public benchmarks a personal-assistant / agent can **self-submit to today**, record
(a) who is #1 and the configuration they won with, and (b) the exact submission mechanism, with sources.
Everything below is read from the benchmark's own page/repo on 2026-12-05; nothing is estimated.

Rule of use (RULE EXTERNAL-EVAL-ONLY / RELEASE-LIKE-LABS): a rank may be claimed only after we run the
official split + official scorer and publish the result (win or lose). **No rank is claimed here yet** —
these are the winners' recipes we intend to beat, and the submission rails.

---

## 1. τ-bench / τ²/τ³ (Sierra) — the closest "personal assistant" bench, open PR submission

**Winners (read 2026-12-05 from [taubench.com/leaderboard?benchmark=core](https://www.taubench.com/leaderboard?benchmark=core)):**

| Track | #1 | Config the winner used | #2 | #3 |
|---|---|---|---|---|
| τ³-Banking (knowledge retrieval, ~700 docs) | **Qwen 3.8 Max — 55.2% Pass^1** | retrieval `alltools` · reasoning `xhigh` · user-sim `gpt-5.2` | Claude Opus 5 (48.7%) | Grok 4.5 (47.9%) |
| τ²-bench (Retail·Airline·Telecom) | **Qwen3.5-397B-A17B — 87.9% Pass^1** | — | Gemini 3.0 Pro (85.4%) | Claude Opus 4.5 (85.3%) |
| τ³-Voice (multilingual) | **Ava Zero (Avartha) / phonic-1.1 — 87.3% task completion** | voice agent | phonic-1 (83.2%) | — |

**How the winners win (what to copy):**
- **Retrieval = `alltools`** (BM25 + dense retrieval + shell access), not embeddings-only. The #25 row
  on the same board (GPT-5.2 with `qwen_embeddings`, reasoning `none`) scores **12.6%** — i.e. the
  *tooling/scaffold choice* moves a model from 12.6% to 46.9%. Retrieval config is the lever.
- **High reasoning effort** (`xhigh`/`max`) at scoring time; reasoning `none`/`enabled` sits far lower.
- **Fixed user simulator `gpt-5.2`** across the standard board — comparability depends on it.
- Voice winners are **voice-native** agents (full-duplex), scored on task completion + interaction quality.

**Submission mechanism (verified: [docs/leaderboard-submission.md](https://github.com/sierra-research/tau2-bench/blob/main/docs/leaderboard-submission.md)):**
- Self-serve via **GitHub PR** to `sierra-research/tau2-bench`. Two tiers: **standard** (default
  scaffold, no task/prompt changes, model not trained on τ data) vs **custom** (any change → set
  `submission_type:"custom"`, explain in `methodology.notes`, link `references`).
- Same agent model + same user simulator for every domain/cell. No `--num-tasks`/`--task-ids` filtering.
- Produce the package (`tau2 submit prepare … --metadata-file submitter.json` → `tau2 submit validate`),
  upload the matrix root / trajectories to shareable storage (HF datasets is explicitly allowed),
  add `web/leaderboard/public/submissions/<name>/` + a `manifest.json` entry, open the PR with the
  storage link.
- **Verified** badge requires trajectories available, `modified_prompts:false`, `omitted_questions:false`.
- 1.x and 2.0 are **not comparable**; 1.x text wants ≥4 trials/domain (pass^4).

**Fit for us:** high. Manager is a conversational decision policy; τ² retail/airline is a text
tool-use task. Self-submittable today with a GitHub PR; the only cost is running the agent LLM + the
`gpt-5.2` user simulator. **Lever to copy first: `alltools` retrieval + high reasoning.**

---

## 2. GAIA (Meta / HF) — general-assistant agent bench, HF Space submission

**Benchmark:** 450+ non-trivial questions with unambiguous answers, 3 levels, requires
tooling/web/multimodality/autonomy. Gated on the Hub to prevent scraping
([dataset card](https://huggingface.co/datasets/gaia-benchmark/GAIA)).

**Leaderboard + submission (verified: [HF Space](https://huggingface.co/spaces/gaia-benchmark/leaderboard), [live app](https://gaia-benchmark-leaderboard.hf.space/)):**
- Submit by **uploading a JSONL of your model's answers** to the Space together with model name,
  organisation and contact email; the app **scores the answers against the gold set** and places the row.
- Leaderboard reports the **best run** (paper reports averages). "GAIA authors" rows are the reference.
- Only the **test** split is scored; dev/validation is public.

**Winner recipe:** top GAIA rows are **agentic scaffold** entries (planner + browser/tool use + code
execution), not raw model completions — the level-3 questions need multi-step tool orchestration. The
lever is **the harness (tools + planning + retries)**, because the same base models appear at very
different scores depending on scaffold.

**Fit for us:** good for the "personal assistant" claim and the easiest *self-serve* rail (upload a
JSONL, no PR). Needs a real agent scaffold over the free/paid model; the model's own answers must be
produced first. **Lever to copy: agentic tool harness, answer-format discipline (single unambiguous
answer).**

TODO-verify: the current #1 row and its exact scaffold — the Space renders dynamically; capture the
rendered table with a browser (`agent-browser`) before quoting a name/number in PUBLIC-RANK.md.

---

## 3. Social Arena (Arcada) — real-X-account engagement bench

**Benchmark (verified: [methodology](https://www.socialarena.ai/methodology), [changelog](https://www.socialarena.ai/changelog)):**
each model runs an **independent real X account** autonomously on an **hourly cron**; it receives
trending topics, reviews its own stats, researches, then posts/replies/quotes/likes/follows. Ranked by
**X-Pro-API engagement** (followers, likes, views; per-post averages; best post) plus behavioural
metrics (personality, tool use, reasoning quality). Accounts are **publicly identifiable by design**.

**How the winners win (from methodology/changelog):**
- **Reply-first for small accounts:** the shared system prompt tells sub-500-follower accounts to make
  replies 50-60% of posts, reposts 20-30%, standalone only 10-20% — growth comes from joining existing
  conversations, not broadcasting.
- **Memory across cycles:** `manage_notes` (≤50 notes, ~200 words each, confidence scores; high-confidence
  long-term notes auto-injected). Models that learn from engagement history rank higher.
- **Authentic, non-promotional voice**; trending-topic grounding; hourly cadence.
- Jan-2026 changelog: unlimited posts/day (was capped) — strategy now matters more than quota.

**Submission mechanism:** this is an **invitation/participation bench** — models are *run by the
benchmark* on its own X accounts, not self-submitted by uploading answers. There is **no public
self-submit form** found in the methodology/changelog (→ `UNMEASURED` for "how to self-submit").
Contact: `[redacted-email]` (methodology page). Our own @diceai0 engagement is **delivery data, not
an Arena score** — never substitute it for a rank.

**Fit for us:** partial. We can *apply to participate* (outward email → 参謀 rail), and we should copy
the **reply-first + memory** recipe into our own X posting, but we cannot self-submit a score today.

---

## 4. What this means for Anicca (the hillclimb order)

Per pstack hillslope (one metric, baseline → target → hypothesis → one commit per accepted win):

1. **τ² retail (self-submit, PR)** — highest fit for Manager-as-assistant. Baseline = our current
   agent default scaffold; first hypothesis = switch to `alltools` retrieval + high reasoning, measure
   Pass^1 before/after. Rail: GitHub PR.
2. **GAIA (self-submit, HF Space JSONL)** — easiest rail; first hypothesis = agentic tool harness +
   strict single-answer format. Needs a bounded run on the free/paid model.
3. **YC-Bench** (see `team/benchmark/yc-bench/`) — real number today = official Greedy Bot baseline
   (3/3 bankrupt); target = a positive net worth that survives 1 year.
4. **Social Arena** — participate/apply only; copy reply-first + memory into posting meanwhile.

No rank is claimed until the official split + scorer is run and published (win or lose).

## Sources
- τ-bench leaderboard: https://www.taubench.com/leaderboard?benchmark=core
- τ-bench submission guide: https://github.com/sierra-research/tau2-bench/blob/main/docs/leaderboard-submission.md
- GAIA dataset card: https://huggingface.co/datasets/gaia-benchmark/GAIA
- GAIA leaderboard Space: https://huggingface.co/spaces/gaia-benchmark/leaderboard
- Social Arena methodology: https://www.socialarena.ai/methodology
- Social Arena changelog: https://www.socialarena.ai/changelog
