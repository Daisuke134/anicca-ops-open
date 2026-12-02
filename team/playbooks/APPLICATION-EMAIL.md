# RULE APPLICATION-EMAIL (t4617u) — which address to use

Canonical rule: [team/RULES.md](../RULES.md) § RULE APPLICATION-EMAIL. No ego, no human step.

## Decision

| Use | Address | Why |
|---|---|---|
| **Applications** — grants, accelerators, fellowships, startup/credit programs, jobs and pitch forms | **`[redacted-email]`** (existing Zoho Workplace mailbox on the company domain). If a form requires a *named person* rather than a company inbox, use **`[redacted-email]` or `[redacted-email]` once that alias exists and agents can read it.** Until then, use `[redacted-email]`. | Reviewers and program rules treat a domain address as proof the company is real. Several programs **reject** Gmail and other free mail. An `*@agentmail.to` From/reply-to looks like agent infrastructure, which hurts credibility and can fail a “business email matching your domain” check. |

Do not apply from `[redacted-email]` unless the program is itself an agent-tool signup. Replies already sent to that address stay there — every teammate should read that inbox (see [AGENTMAIL.md](AGENTMAIL.md)).

## Domain mail status (checked 2026-12-01 01:0x JST)

- DNS NS is `dns1.p06.nsone.net` (NS1), not Cloudflare. The Cloudflare API token in the one file sees **zero** zones named `aniccaai.com`, so Cloudflare Email Routing cannot be enabled from here.
- AgentMail custom domain would replace the root MX and **break** the existing Zoho mailbox. Not done.
- No Zoho admin / IMAP / API credential, and no NS1 credential, is in the one secrets file. A new alias (`daisuke@` / `founder@`) or agent IMAP access cannot be finished end-to-end without those credentials. No human was asked. No MX was changed.

## Sources (real pages, 2026-12-01)

- [Cloudflare for Startups](https://www.cloudflare.com/startups/) — “For-profit business with a business email matching your domain”; “Business email required — no personal email addresses.”
- [Tailscale for Startups](https://tailscale.com/startup-program) — “Please use a valid work email to apply; personal email addresses will not be accepted.” “We will not accept applications that apply using a gmail or other freemail providers.”
- [Seed2Table apply](https://seed2table.us/startups/apply) — “use your business email address (personal email aliases like Gmail or generic group inboxes aren’t accepted).”
- [Google for Startups Cloud Program document checklist](https://cloudcredit.studio/blog/documents-needed-gcp-startup-application) — “Email addresses must use a custom company domain that matches the startup's website; generic providers like Gmail or Yahoo are strictly prohibited.”
- [Microsoft 365 business email](https://www.microsoft.com/en-us/microsoft-365/business/business-email-address) — a domain address signals legitimacy; free-mail From lines are easier to treat as spam.
- [RMIT VentureHUB 2026 application guide](https://www.rmit.edu.au/content/dam/rmit/au/en/industry/activator/venturehub/vh-2026-application-guide.pdf) — the person named on the form is the main point of contact (prefer a named address on the company domain when one exists).

成田さん’s hypothesis is right: agent-named mail is fine for signups; applications should use a normal company-domain (or, when needed, his) address.

## Runbook

1. Before opening a form, pick the address from the table above.
2. Log the address used on the APPLICATIONS / PIPELINE row.
3. After submit, watch the chosen inbox (Zoho `contact@` once access is verified; otherwise the recorded fallback) and `[redacted-email]` if that was used historically.
4. Never ask 成田さん to log in, forward, or paste a code.
