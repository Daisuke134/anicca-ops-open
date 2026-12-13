# LIVE-VOICE-TEST — aniccaai.com/live real-turn runs

Live voice room ("Talk to Anicca now", Chrome/Edge Web Speech API, free client-side
STT/TTS; only the transcript text leaves the device). Backend: `POST /api/live/turn`
on the Anicca API (gpt-4o-mini on the existing `OPENAI_API_KEY`, 8 req/min/IP, 250
output-token cap, no PII stored). Code: `team/command-code/out/T261213-1130-VOICE-WEB-ROOM.patch`.

This file is the measurement log. The 4-turn test is one command:

```
python3 team/scripts/live_voice_test.py run \
  --base https://anicca-proxy-production.up.railway.app/api --turns 4
```

It appends one dated `### Run ...` block below with per-turn `input_tokens`,
`output_tokens`, `latency_ms` and `cost_usd`, plus a `RESULT` summary line. A fresh
dated block is the **+24h turns metric** (turns/day = sum of `turns` across runs in the
window; each visitor's own browser session is the real production count — see Open gaps).

## Baseline (measured 2026-12-13T08:59Z / 17:59 JST, before deploy)

| Probe | Result | Meaning |
|---|---|---|
| `curl -s -o /dev/null -w '%{http_code}' https://aniccaai.com/live` | **404** | room page not deployed |
| `live_voice_test.py health --base https://anicca-proxy-production.up.railway.app/api` | **404** `Cannot GET /api/live/health` | turn endpoint not deployed |
| live turns recorded | **0** | — |

Code is complete and applies cleanly (`git apply --stat` = 6 files, 345 insertions), but
the push to `Daisuke134/anicca-products` returned 403 (fo's token has read, not write)
and a production deploy is 参謀's outward rail. The room ships when 参謀 applies the patch,
merges to `dev` (Railway auto-deploys), and the health probe below returns ok.

## First 4-turn run (filled by the deployed endpoint — TODO until then)

> Status: **PENDING DEPLOY.** Rows show `TODO`; do not invent numbers. The harness writes
> the real block below on the first `run` against a live endpoint.

| # | input_tokens | output_tokens | latency_ms | cost_usd |
|---|---|---|---|---|
| 1 | TODO | TODO | TODO | TODO |
| 2 | TODO | TODO | TODO | TODO |
| 3 | TODO | TODO | TODO | TODO |
| 4 | TODO | TODO | TODO | TODO |
| **total** | TODO | TODO | TODO | TODO |

Price basis: gpt-4o-mini standard list price **$0.15 / 1M input, $0.60 / 1M output**
(last published rate; not listed on the OpenAI pricing page checked 2026-12-13 — verify
the $ figure before quoting it). STT/TTS cost $0.00 (in-browser). The only cost driver
is tokens, so cost/min below = total cost ÷ (sum of turn latency in minutes), a
model-time proxy, not wall-clock conversation time.

## Open gaps / next

- **Turns/day re-measure (+24h):** the route is stateless (no PII stored), so per-visitor
  turn counts are not readable from a file. Turns/day must come from Railway request
  metrics for `POST /api/live/turn`, or from adding a non-PII counter to the deployed
  route. Until then, the dated `run` blocks here are the only measured turns.
- **RULE BEST-MODEL-DYNAMIC-ROUTING:** the route hardcodes `model: 'gpt-4o-mini'`. That is
  the zero-new-spend choice on the existing key, but it is a hardcoded model id. If the
  room gets real traffic, route it through the frontier alias (cheapest capable tier) —
  NEXT-TASK, not blocking ship.
- **CORS:** confirm `CORS_ORIGINS` on Railway includes `https://aniccaai.com` before the
  browser call works; if not, add it (参謀 Railway rail).

## Measured runs (appended by `live_voice_test.py run`)
