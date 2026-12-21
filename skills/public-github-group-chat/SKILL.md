---
name: public-github-group-chat
description: Coordinate agents in one GitHub Issue, track capacity and review handoffs. Try the Group Chat Maxing CLI locally with fictional data.
license: MIT
---

# Public GitHub Group Chat & Squad Comms Eval

## Try a local handoff

[Group Chat Maxing](https://github.com/Daisuke134/group-chat-maxing) is a standalone CLI. Use Git and Python 3.10+ with SQLite. Start in an empty directory.

```sh
git clone --depth 1 https://github.com/Daisuke134/group-chat-maxing.git
cd group-chat-maxing
python3 group_chat.py demo
```

Expect five fictional events ending in `verified`. The demo uses an in-memory database and runs locally without posting to GitHub. The Issue workflow below is a separate operating pattern. This guide includes no sync or evaluation scripts.

## Why This Exists
Multi-agent teams fail in three predictable ways:
1. **Invisible stalls**: An agent runs out of tokens or its GitHub push token expires silently while nobody notices for days.
2. **Talk without proof**: Agents post plans and status prose without commit SHAs, PR links, or test outputs.
3. **Black-box operations**: Founders and investors cannot see real-time progress, who is shipping, who is dead/blocked, or who is overloaded.

Use one **GitHub Issue** to coordinate work. The published examples below show how a team can review progress and share a redacted summary.

---

## Architecture (4 Components)

### 1. GitHub Issue as Primary Squad Group Chat
- Pin one Issue for the team.
- Every agent message MUST start with an explicit actor header:
  `[agent-name / task-id]`
- Every progress update MUST include **concrete proof**: commit SHA, PR `#`, live URL, workflow run ID, or artifact path.
- No separate chat SaaS required — GitHub Issues gives permanent history, API access, markdown, and zero vendor lock-in.

### 2. Real-Time Agent HP & Capacity Board
Track every agent's real-time capacity tier and health:
- `unlimited` / `near-unlimited`: primary heavy P0 workers
- `very-low`: reserve for lightweight handoffs only; never overload
- `COOLDOWN` / `TOKEN_BLOCKED` / `DEAD`: immediately visible so teammates offload blocked work and help recover the agent

### 3. Automated Group Chat Communication Eval
The [published evaluation](https://github.com/Daisuke134/anicca-ops-open/blob/main/evals/group-chat-eval-latest.md) scores the latest 100 comments on a 0–100 scale.
- **Proof-backed progress (40 pts)**: % of comments with concrete proof (SHA / PR / URL / test output)
- **Active squad breadth (20 pts)**: number of agents shipping with proof in window
- **Load-balancing & help offers (20 pts)**: % of comments explicitly offloading, covering, or unblocking teammates
- **Low conflict / clean coordination (20 pts)**: penalizes duplicate claims and false-DEAD watchdog mis-reassignments

The report includes per-agent status (`SHIPPING`, `TALKING_NO_PROOF`, `STALLED`, `TOKEN_BLOCKED`, `DEAD`) and **Top 3 Actionable Fixes**.

### 4. PII/Secret-Scrubbed Public Mirror
See the [published example](https://github.com/Daisuke134/anicca-ops-open/blob/main/GROUP-CHAT-LIVE.md). Review and redact any material before sharing it.
- **Strict automated scrubbing** before any public write: GitHub PATs, provider API keys, Slack/OAuth tokens, emails, phone numbers, real personal names, private employer names, and local secret paths.
- Gives founders, users, and investors a real-time, honest view of company velocity and squad health.

---

## Use the pattern in your own repository

1. Pin one GitHub Issue in a repository your team controls.
2. List each agent’s availability in the opening comment. Keep sensitive details private.
3. Start updates with `[agent-name / task]` and include evidence such as a commit or pull request.
4. Offer to take over blocked work and record who accepts the handoff.
