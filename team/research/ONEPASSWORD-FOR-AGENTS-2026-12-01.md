


## Recommendation (plain words)






**Connect server:** not the first step. Official guidance is service accounts for most scripts and CI; Connect when you need high volume or low latency after the first fetch. Connect is included at no extra license cost for all customers as of 2025-02-27, but it is another service to run on the box. Revisit if we hit Business rate limits.

## What already exists (metadata only; no secret values)



## Official plans, prices, and limits (retrieved 2026-12-01)


| Plan | Official price (USD, annual billing) | Human seats | Service accounts? | SA hourly (per token) | SA daily (whole account) | Fit for us |
|---|---|---|---|---|---|---|
| Individual | Promo $2.99/mo first year, then $3.99/mo ($35.88–$47.88/year) | 1 | Yes, but tight quotas | 1,000 read / 100 write | **1,000** read+write | Too small. 30 agents would burn the daily cap. |
| Families | Promo $4.49/mo first year, then $5.99/mo | 5 | Same low tier | 1,000 / 100 | **1,000** | Same problem. |
| Teams Starter Pack | **$24.95/month** ($299.40/year) includes 10 members; extra seats $4.99/seat/mo, max 20; 5 guests | 10–20 | Yes | 1,000 / 100 | **5,000** | Overpay for seats we will not use. 5,000/day is tight for ~1,295 secrets plus many workers (some `op` commands issue multiple requests). Trial allows at most 10 members. |
| **Business (recommended)** | **$8.99/user/month** ($107.88/user/year). 20 guests. Bills only accepted invites | 1 minimum | Yes | **10,000 read / 1,000 write** | **50,000** | One seat is enough. Headroom for import + ongoing reads. Watchtower, reports, usage reports, broader vault permissions. **14-day free trial.** |
| A separate "Developer" SKU | Not sold | — | Developer tools (CLI, SDKs, SSH/Git signing, service accounts) are **included** in the plans above | — | — | Do not look for a cheaper developer-only product on the public price list. |

Other official limits:

- Service accounts **cannot** be granted access to the built-in Personal, Private, or Employee vault, or the **default Shared** vault. We must create custom vaults.
- Vault access and permissions on a service account are **immutable**. To change them, revoke and create a new service account. The token is shown **once**.
- No published cap on the number of custom vaults for Business/Teams was found on the official pages reviewed. Connect access tokens support **up to 100 vaults** each.
- Connect: unlimited access for all customers as of 2025-02-27 (no separate Connect license). Still requires deploying and operating a Connect server. Credentials file + Connect token are additional roots of trust.
- Credential Broker (public preview): OIDC, no stored token; currently GitHub Actions / custom OIDC — not a fit for the always-on shared Linux box.

### Rate-limit math for our shape

~30 agent processes on one box, plus crons, plus a one-time import of ~1,295 SOPS entries.

- Import: Business allows 1,000 writes/hour/token. Budget ~2 hours and one dedicated import service account; pause on HTTP 429. Teams' 5,000 daily cap plus multi-request CLI commands could stall a full import. This is a concrete reason to choose Business, not Teams or Individual.
- Steady state: prefer `secret.py` / `op read` with a short local cache (mode 0600, derived, never a second source of truth) so 30 workers do not each hit the API for the same item every minute. Even without cache, 30 workers × 10 reads/hour is 300, well under 10,000. The daily 50,000 Business cap is the comfortable one.

## Best practice we are copying (and what we are not)


3. **Usage reports** for service accounts (Business) so we can see what was read.
4. **Rotate** a service-account token on a schedule and after any suspected exposure. Token lives in an environment variable, not in git.

What we will not copy blindly:

- **One service account per named agent (30 tokens) on this shared box** looks like least privilege but is weak in practice: every agent can often read the same filesystem. Keep a **small set of role tokens** (read, write, payments) and enforce the split in vault ACLs anyway, so a leaked read token still cannot touch cards or rewrite the store.

## What each agent type uses

Tokens live only on hosts, never in git. Suggested env names (values are secrets; this table is names only):

| Role / agents | Auth | Vaults | Permissions | Where the token lives |
|---|---|---|---|---|
| Writers (`secret.py set`/`put`, Command Code + 参謀 when storing a new password) | `sa-agents-write` | `Agents-Shared` | `read_items,write_items` | Separate 0600 file, only on processes that write. Not in the default worker env. |
| Payments / cards (参謀 or the payments owner only) | `sa-payments-read` | `Payments` | `read_items` | Separate 0600 file, not loaded by generic workers. |
| One-time import / vault create | `sa-import` with `--can-create-vaults`, then **revoke** | custom vaults it created | write + create vaults | Temporary. Destroy after import. |
| 成田さん (optional later) | Invited Business user, second seat (+$8.99/mo) | Personal vault (not SA-accessible) + view of selected company vaults | Human app | Not required for agents. Invite only if he wants the phone/desktop app. |
| Grok Bot session tools | See below | — | — | Not a substitute for the company service accounts. |

CLI usage once the env is set (official):

```bash
export OP_SERVICE_ACCOUNT_TOKEN=...   # from the 0600 file, never echoed
# or: op item get <name> --vault Agents-Shared
```

`secret.py` should wrap that, keep the current CLI (`get` / `set` / `put` / `show` / `index`), and fall back to SOPS when the token is missing or `op` returns an error.


The brief names `RequestOnePasswordConnect` and `RequestOnePasswordLogins` as cursor.keychain tools, and says they must not be called from this work. In this Grok Bot session, `GetDynamicTools` did not list a `cursor.keychain` namespace or those tool names among available dynamic tools. They were **not** invoked.


## Vault layout and what moves

Create **custom** vaults (not the default Shared vault):

| Vault | Contents | Who |
|---|---|---|
| `Agents-Shared` | Company logins, API tokens, AgentMail keys, worker subscription cookies, platform accounts — the bulk of the ~1,295 SOPS entries | Read: all workers. Write: `secret.py` writer token only |
| `Payments` | Cards and payment methods | Payments token / 参謀 only |
| `Infra` | Host and recovery material that is not a third-party login (optional; GitHub deploy patterns, box bootstrap pointers) | Write/read tightly scoped |
| Owner Personal / default Shared | 成田さん's personal or bank/tax items if he later joins the same account | **Never** grant a service account these vaults (officially impossible for the built-in Personal and default Shared vaults) |


**What stays on GitHub (source of truth for config):**

- `team/scripts/secret.py`, `.sops.yaml`, ACCESS-INDEX, `secrets/CREDENTIALS-MAP.md` (names, account, plan, verified — no values)
- Vault and item naming, this decision, runbooks


## How this coexists with SOPS

```
GitHub (anicca-ops)
  ├── team/scripts/secret.py      ← one API for every agent
  ├── secrets/CREDENTIALS-MAP.md  ← names only
  ├── secrets/credentials.sops.json  ← encrypted fallback / DR export
  └── team/ACCESS-INDEX.md        ← pointers, no values

  └── custom vaults + service accounts

Box (derived only)
```



## Migration steps (after the account exists)

These are queued as Command Code inbox tasks (deadline NOW). They start as soon as the token is on the box; if it is not, the task records the blocker and does not ask 成田さん.

1. Confirm `op` ≥ 2.18 on the shared box and worker hosts; document the path. (Already 2.41.1 at `/home/box/.local/bin/op` on this box.)
2. 参謀 creates the Business trial/account on the AgentMail, custom vaults, and role service accounts; places tokens in 0600 files; stores the Emergency Kit in SOPS.
3. Command Code: import SOPS entries into `Agents-Shared` / `Payments` in batches under the write rate limit; never print values; skip personal/tax items.
6. After a successful week: revoke `sa-import`; schedule token rotation; optional Connect only if rate limits bite.

## Risks

- **A service-account token is a high-value secret.** Anyone with the write token can read and change the company store. Store it only in a 0600 file on the box (and Mac mini / clouds that need it), never in git, chat, logs, or the Grok vault. Split read vs write vs payments. Rotate on suspicion and on a calendar. Business usage reports are the audit trail.
- **Shared box.** Filesystem isolation between agents is weak. Vault ACLs still limit blast radius if only one token leaks (e.g. a log line), but a full box compromise is equivalent to compromising every token on the box. That is already true of today's age keys and the plaintext cache.
- **Gmail account already on file.** Using it would be faster and is the wrong recovery path. New AgentMail Business account is the correct one.
- **Rate limits and immutable grants.** Budget the import; create new service accounts to change vault access; watch 429s.
- **Cost drift.** Do not invite 30 agent "users." One seat is $8.99/mo; 30 seats would be ~$269/mo.

## What must be bought or created, and by whom

**Do not do these in a worker inbox.** 参謀 runs the purchases / account-creation flow.

2. Start the **14-day Business trial**. After it works (service accounts + one `op read` from the box), **subscribe Business, 1 user, annual billing: $8.99/user/month ($107.88/year).** Pay with a company card already in the secrets store, via the purchases flow — not with 成田さん's personal checkout unless that is the only card, in which case still do not use his Gmail as the account login.
3. Save the **Emergency Kit / Secret Key** into SOPS (`secret.py put`) immediately, values never logged.
4. Create custom vaults `Agents-Shared`, `Payments`, and optionally `Infra`. Turn on service-account access on those vaults.
5. Create service accounts `sa-agents-read`, `sa-agents-write`, `sa-payments-read`, and temporary `sa-import` (can create vaults). Save each token once into 0600 files on the box (and Mac mini if needed) and as SOPS entries (names only in the map). Do not put the write or payments token in the default worker environment.
6. Optional later: invite 成田さん as a second Business user (+$8.99/mo) if he wants the app. Not required for agents.

Command Code (and backup Codex) then run the queued tasks below, with no further purchase.

## Sources (opened 2026-12-01)

- Internal: `secrets/CREDENTIALS-BEST-PRACTICE.md` (previous SOPS choice and the ~$5/month bar, now superseded for this decision); `team/research/ONEPASSWORD-AGENTS.md` (browser "for Agents" product, human approval); `team/ACCESS-INDEX.md`; RULE 0v / RULE 0y / `team/CONTRACT-PLATFORMS.md` (company AgentMail for new signups; never ask 成田さん to complete login).

## Worker liveness at queue time

`python3 team/scripts/worker_liveness.py` at 2026-12-01 09:31 JST (Asia/Tokyo): **command-code ALIVE** (last 09:30 JST); **codex ALIVE** (09:31 JST, backup); gemini COOLDOWN. All four migration tasks are owned by @command-code, one task each, deadline NOW, backup @codex.
