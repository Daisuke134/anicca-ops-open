> **t4671u (2026-12-01, HARD):** **Devin is not assigned.** New work goes to Codex, Command Code, or Gemini only (Gemini: explicit start time if in cooldown; nothing critical waits on Gemini). Do not assign OpenCode, Pickle, Pally, Fo, or Fucker. X Operator is the paid Grok Bot we run for X/distribution. Command Code: respect WIP cap 3. Credentials and artifacts belong on GitHub (`secret.py` / Releases / HF), not only on a VM.

# DELEGATION-DEFAULT — delegate first, never ask for approval, never hand work to a human, nothing local-only

Owner: 参謀 (orchestrator). Binding for every agent: 参謀, Muse, Command Code, OpenCode, Gemini (Antigravity), and any future worker. Never route to Pickle or Pally.
Short onboarding (template + default implementers): [team/DELEGATION-DEFAULT.md](../DELEGATION-DEFAULT.md).
Set: 2026-11-30 07:1x JST. Source: 成田さん t4512u (delegate by default, don't burn your own tokens, don't die out; everything on GitHub) and t4513u (never ask for approval; everyone acts as an owner).
Older docs it builds on: team/DELEGATION-SYSTEM.md (v1, 12 sources), team/playbooks/DELEGATION.md, RULE DELEGATE (2026-11-15), RULE PROACTIVE-LOOP (team/skills/proactive-worker-loop).

## Why (measured 2026-11-30 07:08 JST)
- Muse: 79 open tasks in team/inbox/muse.md, 7 done. Muse does the work itself and the queue keeps growing. This is the "do everything yourself and die out" pattern the owner described.
- Command Code: 41 open. A single run used 3.8M input tokens (T4338U-EGG-TAKEOVER, team/benchmark/agent-runs.jsonl). The task was too big, so the run read the whole repo.
- OpenCode: 39 open. Command Code and OpenCode were both parked for about 17–19 h on a "daily quota" cooldown, even though their last tasks finished DONE (rc=0). The quota-phrase check was fooled by repo text inside tool output. Fixed in agent_loop: an engine is parked only when a task FAILS on quota.
- Gemini: 7 open. It hit the real free-tier daily quota and is parked until 17:00 JST.

## The rules
0. **RULE DELEGATE-TO-IMPLEMENTERS** (成田さん t4553u, 2026-11-30, HARD). Any agent can delegate to @gemini, @command-code, or @opencode by appending a task block to `team/inbox/<worker>.md` (copy the exact template below). Default first choice: @gemini and @command-code, always several tasks in parallel. OpenCode is auxiliary. Those loops keep each queue at ≥10 open tasks by self-claiming from `team/STALLED-NOW.md` and the backlog when empty. Command Code runs two parallel lanes (`commandcode-cron-wt` and `commandcode-cron-wt-s2`, own locks, every 5 min) on the CLI login, not an env API key.
1. **RULE DELEGATE-FIRST.** Before doing any task yourself, check whether a cheaper worker can do it. Any self-contained task you expect to take more than 10 tool calls, or to need reading more than 5 files, goes to a worker inbox. This includes research, drafting, code, data pulls, and audits. The orchestrator plans, routes, verifies, and merges. Execute yourself only when one of these is true: (a) it needs a login, browser, or payment rail that only you hold; (b) it takes 5 tool calls or fewer; (c) every engine is PARKED or DEAD (shown by delegation_audit.py and worker_liveness.py). The size rule is adapted from Anthropic's research system: 1 agent and 3–10 calls for simple work, 2–4 subagents for comparisons, 10+ for complex work.
2. **RULE NO-APPROVAL.** No agent ever asks the owner, 参謀, or anyone else for approval, confirmation, or "should I?". Everything is pre-approved. Every agent is an owner: decide, act, and report results with proof. When something is ambiguous, make a ruling, write `Ruling: <decision> — <why>` in your deliverable, and keep going (superpowers "Rulings, not stalls"). A step outside your own rail (posting, payment, a form, a login only another agent holds) is NOT a question. Turn it into a finished, ready-to-run task line in that agent's inbox (`- [ ] @<agent> T<id>: <exact step + paste values + acceptance>`) and move on. Never assume the owner has any app installed or can do any step.
3. **RULE NO-LOCAL-ONLY.** Every repo or work directory must be pushed to GitHub at the end of every task. Use a branch if main is protected; a WIP branch is fine. Nothing may exist only on one box. Check with `team/scripts/local_only_check.sh /workspace 4`; every row it prints is a violation to push. `team/scripts/local_only_push.sh` runs hourly (crontab and hourly.sh) and pushes `backup/YYYY-MM-DD-<name>` branches, falling back to `Daisuke134/anicca-ops` `archive/YYYY-MM-DD/<name>` branches (RULE TWO-REPOS). Never delete local copies until the push is verified with `git ls-remote` or `gh api`.
4. **RULE SMALL-TASKS.** A delegated task is one deliverable, one owner, and has acceptance criteria, named files, and paste values. If a run averages more than 1M input tokens (HEAVY-RUNS in the audit), split the task. If an inbox has more than 20 open tasks (OVERLOADED), stop adding to it, re-route to a ROUTE-HERE worker, and close stale lines.

## Start-of-every-wake checklist (all agents, about 1 minute)
1. `python3 team/scripts/worker_liveness.py` (who is alive)
2. `python3 team/scripts/delegation_audit.py` (open, claimed, done, parked, token weight per worker)
3. For each task in front of you: is it 10 tool calls or fewer, or rail-only? If not, write it to the inbox of a ROUTE-HERE or ALIVE worker using the brief template below.
4. Never route to a PARKED or DEAD worker. If everyone is parked, do it yourself and log why in ACTIVITY.
5. At the end of the task, push every touched repo (RULE NO-LOCAL-ONLY) and write DONE with proof in ACTIVITY. No approval questions anywhere (RULE NO-APPROVAL).

## Delegation brief template (Anthropic research system: objective, output format, tools, boundaries)
```
- [ ] @gemini T<MMDD-HHMM-NAME>: <objective in one sentence>.
  Files: <exact paths>. Paste values: <ids/urls/numbers>.
  Output: <file path + format>. Boundaries: <what NOT to touch>.
  Acceptance: <checkable condition + Proof: line>. Strategy stage: <STRATEGY.md stage>.
  Do not post, send, or buy. Never ask for approval.
```

Copy the same block to `@command-code` (new id) so both implementers run in parallel. `@opencode` is the auxiliary third. This is the exact template; also kept in [team/DELEGATION-DEFAULT.md](../DELEGATION-DEFAULT.md).

## Mechanisms already in the repo (use them; don't rebuild)
- Pull-based queue: team/inbox/<w>.md plus team/scripts/agent_loop.py on box cron every 5 min (claim `[~]` by git push = lock; DONE `[x]` with proof). This is the same shape as Claude Code agent teams (shared task list, self-claim, file locking).
- Idle → self-pick: team/scripts/proactive_pick.py (RULE PROACTIVE-LOOP). This works like the TeammateIdle "keep working" hook.
- Quality gate: als.quality_check rejects a deliverable without proof (like the TaskCompleted hook).
- Cooldown + requeue: on a real quota failure the engine parks and its open tasks are copied to a live engine.
- Token ledger: team/benchmark/agent-runs.jsonl (input/output tokens per run). delegation_audit.py reads it.

## Sources
- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/research/multi-agent-research-system (teach the orchestrator to delegate; each subagent gets objective, output format, tools, boundaries; effort-scaling rules)
- Anthropic, Building effective agents (orchestrator-workers): https://www.anthropic.com/research/building-effective-agents
- Claude Code subagents ("use proactively" triggers delegation; subagents keep the main context clean): https://code.claude.com/docs/en/sub-agents
- Claude Code agent teams (shared task list, self-claim with file locking, TeammateIdle/TaskCompleted hooks): https://code.claude.com/docs/en/agent-teams and https://code.claude.com/docs/en/hooks
- OpenAI Agents SDK, handoffs vs agents-as-tools (manager pattern; narrow specialists): https://developers.openai.com/api/docs/guides/agents/orchestration and https://openai.github.io/openai-agents-python/multi_agent/
- obra/superpowers dispatching-parallel-agents (one agent per independent domain, focused + self-contained + specific output): https://github.com/obra/superpowers/blob/HEAD/skills/dispatching-parallel-agents/SKILL.md
- obra/superpowers subagent-driven-development (fresh subagent per task; "Rulings, not stalls"; don't pause to ask): https://github.com/obra/superpowers/blob/HEAD/skills/subagent-driven-development/SKILL.md
- Subagent description triggers (trigger, scope, expected output): https://www.mehdi.cz/blog/claude-code-subagent-descriptions
- Prior company synthesis (Paperclip heartbeat, Gas Town witness patrol, and others): team/DELEGATION-SYSTEM.md
