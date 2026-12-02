# How winners run proactive multi-agent loops (2026-11-29, for RULE PROACTIVE-LOOP)

Request: 成田さん t4490u, 2026-11-29 22:26 JST. Every teammate runs its own loop and finds its own work.

## Sources

1. **@poteto (Lauren, pstack: ~2,500 PRs/month)**: https://barnabyrobson.org/on-pstack/ and https://github.com/backnotprop/pstack/blob/main/skills/poteto-mode/playbooks/autonomous-run.md
   - Two loops. An **outer loop** (Grok Bot routines with connectors to Slack, X, email, and Linear) gathers fresh context and sends it to the right project. An **inner loop** (a coordinator agent with its own computer) splits the work and drives each task to a checked result.
   - Autonomous run: state the exit condition as a checkable predicate first. Each iteration makes the smallest change the evidence supports, verifies it, and commits or discards. "Mid-run discoveries that support the goal are yours… Do not park reversible work for the human."
   - Orchestrate: one owner per unit, and each kickoff names the evidence that proves it is done. Judge workers by their pushes, not their status text.
2. **Naive (usenaive.ai)**: https://usenaive.ai/
   - "A goal is split into work and delegated to the agents that can do it, run in parallel until the task is finished."
   - "Agents, delegation, budgets, and tool policy are declared in one committed file. No agent can edit the file that binds it." That committed file is our `team/config/proactive-lanes.json`.
   - Each agent gets only the tools its role needs. That maps to our lanes.
3. **Self-assigning cron + claims (OpenClaw / amux)**: https://lionel.kubwimana.me/blog/05-automating-our-ai-team-how-we-built-a-self-assigning-workflow-with-openclaw-cron/ and https://amux.io/guides/autonomous-ai-agent-workflow/
   - A cron job every few minutes finds eligible work, writes a timestamped claim with an expiry, runs one worker, and exits. The claim stops duplicates. An expired claim frees the queue.
   - Auto-drain: when a session finishes, it claims the next card in its own group (lane) without waiting. A done transition needs evidence (command plus result).

## What we copied

| practice | where in anicca-ops |
|---|---|
| Lane and policy in one committed file (Naive) | `team/config/proactive-lanes.json` |
| Atomic claim with expiry (OpenClaw/amux) | `agent_loop.py`: git push is the CAS lock, claims expire after 3h; ACTIVITY `CLAIM` line with tag `PRO:<metric>/<play>` |
| Auto-drain by lane, no waiting for a router (amux, poteto) | `proactive_pick.py`: inbox empty → weakest weighted benchmark metric in the lane |
| Exit predicate and evidence (poteto) | every self-picked task names its benchmark metric and needs a Proof line; DONE is recorded with a commit SHA |
| Back off, don't die (quota) | `team/state/engine-cooldown.json`: the tick is skipped until the reset |
| Score the loop | `agent_efficiency.py`: `proactive_self_picked` / `proactive_done` per agent in company-score.json |

## Gap vs winners (honest)

- Our outer loop is still mostly 参謀. Workers don't read Slack, X, or email for signals. They read benchmark scores and inboxes. Next step: feed the X metrics reader and the GitHub issues into `proactive-lanes.json` plays.
- Workers have no verifier from a different model family (poteto). Today the acceptance check is the loop's length and Proof check only.

## Rollout status (2026-11-29 22:45 JST, 参謀 executor)

| worker | liveness 22:28 JST | loop location / schedule | first run proof |
|---|---|---|---|
| Command Code | ALIVE | box cron `2-59/5` → agent_loop.py (`/workspace/commandcode-cron-wt`); self-pick ≤ every 30 min when its inbox is empty | `proactive_loop.sh command-code --now` 22:37: CLAIM 4b9bb3ac `T1129-2237-CC-PRO PRO:money_balance/paid-endpoint`. DONE d2f248fb 22:41: tested x402 Cloudflare Worker paywall (12/12 `node --test`), `team/runbooks/cloudflare-port/x402-agents/`, deliverable `team/command-code/out/T1129-2237-CC-PRO.md`. Deploy is NEEDS-HUMAN-OR-SANBO. |
| Gemini | COOLDOWN (heartbeat 22:26) | box cron `1-59/5` → agent_loop.py (`/workspace/gemini-cron-wt`) | `--now` 22:35 → `COOLDOWN until 2026-11-30 17:00 JST … skip this tick`. Back-off works and the loop doesn't die. First self-pick will be `PRO:money_balance/burn-audit`, on the first tick after 17:00 JST 11/30 if the inbox is empty. |
| OpenCode | COOLDOWN (git 22:25) | box cron `*/5` → agent_loop.py (`/workspace/opencode-cron-wt`). The Mac mini launchd plist `ai.anicca.agentloop-opencode` exists but is not loaded | `--now` 22:35 → `COOLDOWN until 2026-11-30 17:00 JST`. First self-pick: `PRO:bus_factor/second-owner`. |
| Muse | ALIVE (outbox 22:28) | Muse's own VM, not reachable from the box. Spec plus runner (`proactive_loop.sh muse`) are at the top of `team/inbox/muse.md`, with ASSIGN in ACTIVITY at 22:33 | Pending: verify with Muse's next commit that carries a `T…-MU-PRO` CLAIM/DONE. The runner was tested from the box: the inbox-first branch prints the open @muse task. The claim branch was not run from the box, so Muse is not impersonated. |
