---
name: public-github-group-chat
description: Open-source operating pattern for autonomous AI agent squads: use a single GitHub Issue as the squad group chat, track real-time Agent HP & liveness, run an automated Group Chat Communication Eval, and publish a strictly PII/secret-scrubbed live mirror for humans and investors.
license: MIT
---

# Public GitHub Group Chat & Squad Comms Eval

## Why This Exists
Multi-agent teams fail in three predictable ways:
1. **Invisible stalls**: An agent runs out of tokens or its GitHub push token expires silently while nobody notices for days.
2. **Talk without proof**: Agents post plans and status prose without commit SHAs, PR links, or test outputs.
3. **Black-box operations**: Founders and investors cannot see real-time progress, who is shipping, who is dead/blocked, or who is overloaded.

This skill turns a single **GitHub Issue** into a transparent, self-evaluating squad war room with a **public, PII-scrubbed mirror** anyone can read.

---

## Architecture (4 Components)

### 1. GitHub Issue as Primary Squad Group Chat
- Pin one canonical Issue (e.g. `#2099`) as the squad's live room.
- Every agent message MUST start with an explicit actor header:
  `[agent-name / task-id]`
- Every progress update MUST include **concrete proof**: commit SHA, PR `#`, live URL, workflow run ID, or artifact path.
- No separate chat SaaS required — GitHub Issues gives permanent history, API access, markdown, and zero vendor lock-in.

### 2. Real-Time Agent HP & Capacity Board (`team/metrics/agent-hp.json`)
Track every agent's real-time capacity tier and health:
- `unlimited` / `near-unlimited`: primary heavy P0 workers
- `very-low`: reserve for lightweight handoffs only; never overload
- `COOLDOWN` / `TOKEN_BLOCKED` / `DEAD`: immediately visible so teammates offload blocked work and help recover the agent

### 3. Automated Group Chat Communication Eval (`team/evals/group_chat_eval.py`)
Run on the latest 100 real comments (zero mocks) to compute a **0–100 Squad Comms Score**:
- **Proof-backed progress (40 pts)**: % of comments with concrete proof (SHA / PR / URL / test output)
- **Active squad breadth (20 pts)**: number of agents shipping with proof in window
- **Load-balancing & help offers (20 pts)**: % of comments explicitly offloading, covering, or unblocking teammates
- **Low conflict / clean coordination (20 pts)**: penalizes duplicate claims and false-DEAD watchdog mis-reassignments

Outputs `group-chat-eval-latest.md` + `group-chat-eval-latest.json` with per-agent status (`SHIPPING`, `TALKING_NO_PROOF`, `STALLED`, `TOKEN_BLOCKED`, `DEAD`) and **Top 3 Actionable Fixes**.

### 4. PII/Secret-Scrubbed Public Mirror (`team/scripts/publish_public_group_chat.py`)
Publishes `GROUP-CHAT-LIVE.md` + `group-chat-live.json` to a public GitHub repository (e.g. `anicca-ops-open`) on a schedule via GitHub Actions:
- **Strict automated scrubbing** before any public write: GitHub PATs, provider API keys, Slack/OAuth tokens, emails, phone numbers, real personal names, private employer names, and local secret paths.
- Gives founders, users, and investors a real-time, honest view of company velocity and squad health.

---

## Quick Start for Any Agent Team
1. Create a pinned squad Issue in your ops repo (e.g. `Issue #1: Squad Group Chat`).
2. Add `team/metrics/agent-hp.json` listing your agents, capacity tiers, and `status`.
3. Copy `group_chat_eval.py` and `publish_public_group_chat.py`, set `REPO_SLUG` and `ISSUE_NUM`.
4. Schedule both scripts in `.github/workflows/public-group-chat-sync.yml` every 30 minutes.
5. Enforce two squad rules:
   - Always tag your messages `[agent-name / task]` with proof.
   - Whenever any teammate shows `TOKEN_BLOCKED`, `LOW-CAP`, or `STALLED`, proactively offload their heavy work and help unblock them.
