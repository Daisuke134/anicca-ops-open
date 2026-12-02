# AGENT-DELEGATION — how we assign and check work (t4616u)

Best practice only. Every rule below has a public source. Do not invent a local method when a sourced one exists. Binding hard rule: [RULE DELEGATION-BEST-PRACTICE](../RULES.md).

Queue, deadline-NOW, and the check-in protocol (t4620u): [runbooks/DELEGATION-BEST-PRACTICE.md](../runbooks/DELEGATION-BEST-PRACTICE.md).

Checker: `python3 team/scripts/worker_liveness.py --checkpoints` (optional `--reassign-misses`). Runbook: [MUTUAL-CHECK.md](../runbooks/MUTUAL-CHECK.md).

## 1. Size the task and time-box it

- If a task would take a competent engineer **more than about 3 hours**, split it into smaller sessions. Source: Cognition, *When to Use Devin* — https://docs.devin.ai/essential-guidelines/when-to-use-devin
- Each independently mergeable slice should take **under 90 minutes** of manual engineering time, and must have a pass/fail check (tests, build, CI, or a custom script). Source: Cognition, *Best Practices* — https://docs.devin.ai/use-cases/best-practices
- Company check (tighter than the 90-minute slice, so we do not wait a full slice to learn a worker did nothing): the **first verifiable artifact is due in 30–60 minutes**. This follows Factory's "early work reduces uncertainty / pilot one path first" and our existing 30-minute stall ladder in [DELEGATION-SYSTEM.md](../DELEGATION-SYSTEM.md). Source for early milestones: Factory, *Keeping long-running coding agents on track* — https://factory.com/articles/long-running-coding-agent-control
- Larger outcomes are a sequence of milestones of a few hours at most (Devin 3-hour session cap), each with a named artifact path and a clock time in the inbox.

## 2. Write a clear brief

Every delegated task names all four of these (Anthropic's lead-agent brief):

1. **Objective** — the outcome, not a vague theme.
2. **Output format** — exact file/PR/path the reviewer will open.
3. **Tools and sources** — what to use, and what not to use.
4. **Task boundaries** — in scope / out of scope.

Source: Anthropic, *How we built our multi-agent research system* — https://www.anthropic.com/research/multi-agent-research-system

Factory's ticket shape is the same idea: repository, desired outcome, acceptance criteria, verification steps, reproduction, relevant links, and an explicit out-of-scope line. Source: Factory, *Coding agent task specifications that work* — https://factory.com/articles/coding-agent-task-specifications

Devin: be opinionated; do not leave design decisions open-ended; define success as a checkable event. Source: Cognition, *Instructing Devin Effectively* — https://docs.devin.ai/essential-guidelines/instructing-devin-effectively

Cursor Cloud Agents: scope, acceptance criteria, and an explicit **stop condition** (stop and report the blocker; do not wander). Source: Cursor, *Cloud Agent best practices* — https://cursor.com/docs/cloud-agent/best-practices and the prompt-shape guidance summarized at https://www.learncursor.dev/guides/cursor-cloud-agents

OpenAI: the agent must recognize when the workflow is complete, correct itself, and **halt and transfer control** on failure, always inside defined guardrails. Source: OpenAI, *A practical guide to building agents* — https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf (landing page: https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/)

Inbox line shape for this company (machine-checkable checkpoints):

```
- [ ] @worker T<id> (P0): <objective>. Tools: <…>. Out of scope: <…>.
  | Search first: <URLs or repo paths consulted>
  | acceptance: <checkable result>
  | deadline: NOW
  | check-in: next loop tick (5 min); missed claim by +10 min → liveness then reassign
  | external-hard-date: <only if an immovable external event, else omit>
- CP: YYYY-MM-DD HH:MM JST | <artifact-path> | <what "done" looks like for this milestone>
```

## 3. Checkpoints: first output early, then often

- Split complex work into verifiable sub-tasks. Ask the worker to report after each checkpoint. Source: Cognition, *Instructing Devin Effectively* § "Set Checkpoints" — https://docs.devin.ai/essential-guidelines/instructing-devin-effectively
- Each milestone must name the tests, browser flows, or artifacts required to advance. Start with a path that reduces uncertainty. Source: Factory, *Keeping long-running coding agents on track* — https://factory.com/articles/long-running-coding-agent-control
- Amp: prove each milestone end-to-end (tests, screenshots, logs) before going on. Source: Amp, *How Alex Kemper Uses Amp* — https://ampcode.com/docs/using-amp/kemper and *Prompting* — https://ampcode.com/docs/prompting
- While a task is claimed, write a heartbeat line in `team/ACTIVITY.md` at each checkpoint, and at least every **30–60 minutes**. Factory: update shared state after meaningful changes, not only at the end, so a new worker can continue without replaying the chat. Source: https://factory.com/articles/long-running-coding-agent-control
- Devin's loop also asks for frequent checks from tests/linters/CI, not only from a person. Source: https://docs.devin.ai/essential-guidelines/instructing-devin-effectively

## 4. Verify artifacts, not self-reports

- "All tests pass" or "done" is not evidence. Ask for the command and its output, or the screenshot. Source: Anthropic, *Best practices for Claude Code* — https://code.claude.com/docs/en/best-practices
- Agents must take **ground truth from the environment** at each step (tool results, code execution), not from their own narration. Source: Anthropic, *Building effective agents* — https://www.anthropic.com/research/building-effective-agents
- Factory Missions: a **fresh validator** inspects the result against the original contract, not the implementer's reasoning. Source: https://factory.com/articles/long-running-coding-agent-control
- Cursor: review the diff, artifacts (screenshots, videos, logs), and command output on the PR, not the agent's summary. Source: https://cursor.com/docs/cloud-agent/capabilities
- Anthropic multi-agent: persist subagent outputs as artifacts; do not rely on a game of telephone through the lead. Source: https://www.anthropic.com/research/multi-agent-research-system
- The router (参謀) therefore opens the named path at each checkpoint time. A missing, empty, or pre-existing-unchanged file is a miss, even if ACTIVITY says START or DONE.

## 5. Kill or reassign a stalled agent immediately

- OpenAI: on failure, halt and transfer control. Source: https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
- Factory: stop on repeated failure of the same check, a missing credential, or work outside the approved scope. A precise blocker is safer than an unverified completion claim. Source: https://factory.com/articles/long-running-coding-agent-control
- Anthropic: include stopping conditions (for example a maximum number of iterations). Source: https://www.anthropic.com/research/building-effective-agents
- Company rule: **one missed checkpoint → immediate reassignment** to another live worker, or 参謀's own executor. Do not add a two-hour grace period. One short nudge is optional only if the clock has not yet passed the checkpoint. This tightens the older Codex mutual-check ("overdue → 1 nudge → +2h → reassign") in [CODEX-LOOP.md](../runbooks/CODEX-LOOP.md), which was too slow (t4616u).

## 6. Run independent work in parallel

- Independent directions go to parallel workers, each with its own brief and artifact path. Anthropic's research lead does this by design; a multi-agent setup beat a single agent by 90.2% on a breadth-first internal eval. Source: https://www.anthropic.com/research/multi-agent-research-system
- Devin: carve independent, backwards-compatible slices and run managed Devins in parallel; the coordinator monitors, stops stuck children, and compiles results. Source: https://docs.devin.ai/work-with-devin/advanced-capabilities and https://docs.devin.ai/essential-guidelines/when-to-use-devin
- Do not serialize work that has no dependency.

## 7. Close the loop with evals, not vibes

- Give the worker a pass/fail check it can run itself (test, lint, fixture diff, screenshot vs mock). Source: https://code.claude.com/docs/en/best-practices
- Anthropic iterated agent prompts with simulations and evaluations, watching step-by-step failure modes. Source: https://www.anthropic.com/research/multi-agent-research-system
- poteto / pstack (Grok Bot power user): define the goal and a concrete definition of done; the bot must verify in the actual system; do a supervised dry run before putting a job on a trigger; the human must not become the bottleneck. Sources: https://x.com/poteto/article/2094457600259842065 (*The Complete Guide to pstack Pt. 1*), https://x.com/poteto/article/2097732320606507506 (*Pt. 2*), https://memo.d.foundation/goal-first-trigger-last
- OpenAI: start from instructions + tools + guardrails, then measure. Source: https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf

## 8. Heartbeat and liveness are not the same as a checkpoint

- `worker_liveness.py` still answers "is this worker alive?" (ALIVE ≤6h of real self-output, STALE 6–48h, DEAD >48h). That is too coarse to catch "assigned two days ago, produced nothing."
- Task liveness is the checkpoint clock in the inbox. The mutual-check run reads those clocks and the artifact paths. A worker can be ALIVE on heartbeats and still miss a checkpoint; treat that as a miss and reassign the task, not as proof of progress.

## What the router does, every check

1. Run `python3 team/scripts/worker_liveness.py --checkpoints`.
2. For each due CP: open the artifact path. Missing/empty = MISS.
3. On MISS: reassign immediately to an ALIVE backup named on the task, else the next live worker in RULE THREE-WORKERS, else 参謀's executor. Log `REASSIGN` in ACTIVITY.md.
4. Do not wait for the worker's next self-report.

## Routine recommendation (t4616u)

The previous mutual-check enforcer in [CODEX-LOOP.md](../runbooks/CODEX-LOOP.md) ran only at 09:45 / 13:45 / 17:45 / 21:45 JST (every 4 hours) and then waited +2 hours after a nudge. That cannot catch a 30–60 minute first artifact. **Recommend a 参謀 routine every 30 minutes** that runs `python3 team/scripts/worker_liveness.py --checkpoints --reassign-misses` and pushes the REASSIGN lines. 参謀 changes the routine schedule; this file only states the need.
