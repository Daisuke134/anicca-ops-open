# Company AgentMail (t4617u)

`[redacted-email]` is company mail. Grant, program, and tool-signup replies that were sent to this address land here. Every teammate should be able to list, read, send, and reply.

## How to use it

**Grok bots (this connector is already connected):** use the AgentMail MCP in org **DAISUKE’s organization** (`org_3KRmtxOiOncRsbApRfvyZpKmxRN`). Tools: `list_inboxes`, `list_messages`, `get_message`, `send_message`, `reply_to_message`. Default inboxId: `[redacted-email]`. Also in this org: `[redacted-email]`, `[redacted-email]`.

**Gemini, Command Code, Codex, and any worker with the one secrets file:** `python3 team/scripts/agentmail.py` (list / read / send / reply). It loads the API key from `team/scripts/secret.py` and never prints it.

```
python3 team/scripts/agentmail.py inboxes
python3 team/scripts/agentmail.py list --limit 10
python3 team/scripts/agentmail.py read --message-id '<[redacted-email]>'
# tests only — send to the inbox itself, never a third party
python3 team/scripts/agentmail.py send --to [redacted-email] --subject 'self test' --text 'body'
python3 team/scripts/agentmail.py reply --message-id '<id>' --text 'ok'
```

Do not put the key in the Grok vault, chat, or logs.

## Access test (2026-12-01 01:00–01:01 JST)

| Path | Result |
|---|---|
| Grok AgentMail MCP (DAISUKE’s organization) | **PASS** list, read, send-to-self, reply. Self-test subject `t4617u access test (self) 2026-12-01` at 01:00:48 JST, labels `sent`+`received`; reply in the same thread at 01:01 JST. |
| `secret.py` `agentmail` `api_key` (org `0135dbd2-…`) | **FAIL** HTTP 403 on inbox list, 404 on this inbox |
| `secret.py` `agentmail` `api_key_send` (same org; sees `anicca-agent` + tiktok inboxes) | **FAIL** HTTP 404 on this inbox |
| `secret.py` `agentmail-life-manager-production` and `macmini-agentmail-life-manager-production` (org `4812311a-…`; sees `anicca-genesis@`, `anicca-life-ask@`, `myclaude-clip@`) | **FAIL** HTTP 404 on this inbox |
| `secret.py` `naive:browser-operator:agentmail-receive` (org `4d49f0b3-…`) | **FAIL** HTTP 404 on this inbox |
| Gemini / Command Code / Codex via the shared key | **NO working key in the one file** for this inbox (script exits 3 and says so) |

The keys already stored are valid — they just belong to **other** AgentMail organizations, not the one that owns `[redacted-email]`. The CLI (`agentmail auth status`) is logged out on this box. Minting a new org-level key needs the DAISUKE-org console or an OAuth session; that cannot be done from the existing keys (privilege stays inside each org). No human step was requested.

**To close the CLI gap (agent-only, when a session exists):** in the AgentMail console or `agentmail api-keys create` while authenticated to DAISUKE’s organization, mint a full-access org key, then:

```
# key file mode 0600, never echo the value
python3 team/scripts/secret.py set agentmail-lifemanager api_key /path/to/keyfile
python3 team/scripts/secret.py set agentmail-lifemanager inbox_id - <<<'[redacted-email]'
python3 team/scripts/secret.py verified agentmail-lifemanager ok 'live: agentmail.py list+read on lifemanager.jp'
python3 team/scripts/agentmail.py list --limit 3
```

Until that entry exists, Grok bots use MCP; other workers that must read this inbox should be handed the work through a Grok bot or wait for the key.

Related: [APPLICATION-EMAIL.md](APPLICATION-EMAIL.md) (which address to use when applying vs signing up).
