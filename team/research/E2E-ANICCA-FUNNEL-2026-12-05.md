# Anicca signup → purchase → receipt E2E: what is real, what is blocked

Date: 2026-12-05 22:0x–22:2x JST. Owner ask: 成田さん t4904u (winner row "e2e Services",
`team/research/WINNER-REFS-2026-12-05.md`). Executor: @command-code (box, Linux).
Framework: [e2e](https://e2e.com/docs) (`e2e-inc/e2e`, MIT, 14.8k stars) — the same
framework the winner row names. Installed and run, not just studied.

## 1. Verdict

| Leg | Status | Where the proof is |
|---|---|---|
| Landing → App Store tap | **MEASURED, passing** | `team/e2e/anicca-funnel/`, 3/3 green, `last-run.json` |
| `/go/anicca?ct=` → Apple request keeps `ct` | **MEASURED, passing** | same run: `apple_request=…&ct=e2e-funnel-1205…` |
| App Store page is the Anicca app | **MEASURED, passing** | same run: title `Daily Affirmations - Anicca App - App Store` |
| Signup inside the app | **BLOCKED on this host** | needs iOS simulator (Xcode, macOS) or an Android emulator; this box has neither |
| Purchase (StoreKit) | **BLOCKED on this host** | StoreKit sandbox needs a signed build on a simulator/device |
| Receipt | **BLOCKED on this host** | last step of the StoreKit leg; also needs ASC/StoreKit config |

Ruling: I did not fake the in-app leg. `e2e`'s mobile engine is real
(`@e2e-dev/mobile` on `agent-device`), but it requires Xcode + an iOS Simulator runtime
([e2e mobile setup](https://e2e.com/docs/mobile)) or the Android SDK + emulator. This Linux
box has no `xcrun`/`xcodebuild`, no `adb`, no `ANDROID_HOME`. Writing a mobile test that
cannot execute and calling it done would violate RULE REAL-E2E-EVIDENCE.

## 2. What I built and ran (reproducible)

```bash
bash team/scripts/e2e_funnel.sh            # install + doctor + run
bash team/scripts/e2e_funnel.sh --skip-install
```

Measured run `01a24657-8afa-799d-a8b9-07011c1737dd`:

```
Test Files  1 passed (1)
     Tests  3 passed (3)
  Duration  12.85s
  model calls 0 · cost $0 · target chromium 390x844
```

Observations printed by the suite (real, from the live site):

```
links=19 app_store=3 ct_tagged=3 via_go_redirect=0 direct=3
apple_request=https://apps.apple.com/app/id6755129214?ct=e2e-funnel-1205&pt=93486075&mt=8 status=301
hydrated_url=https://apps.apple.com/us/app/daily-affirmations-anicca/id6755129214?ct=e2e-funnel-1205&pt=93486075
app_store_title=Daily Affirmations - Anicca App - App Store
```

Two real defects the suite found (both kept as observations, not assertions, so the suite
stays green on today's site):

1. **Landing CTA bypasses the measured redirector.** All 3 App Store links on
   `/affirmation-app` point straight at `apps.apple.com` (with `ct=affirmation_landing_en`),
   none goes through `aniccaai.com/go/anicca`. `team/scripts/ct_link_lint.py` calls a direct
   `apps.apple.com` link `direct-app-store` and exits 1 — verified on the real hrefs. So
   landing-page taps are invisible to our own PostHog `app_store_click` counter; they are
   only attributable through Apple's campaign token.
2. **Apple hydrates away the document URL.** `/go/anicca?ct=X` sends Apple a request that
   *does* carry `ct=X` (301, confirmed both by curl and by intercepting the browser
   request), but the App Store document rewrites its own URL after load and drops the
   query. Any test (or dashboard) that reads `page.url()` for attribution would falsely
   report "ct lost". The assertion must be on the **request**, which is what the suite does.

## 3. The in-app leg — exact handoff, no human step

The only rail that can run iOS StoreKit E2E is the Mac/iOS rail. Everything here is
agent-executable once that rail exists; nothing asks a person to do anything.

HANDOFF @sanbou → assign to the iOS/Mac worker:

```
# Preconditions (agent-verifiable, no browser login):
#   - macOS host with Xcode + "iOS 18" (or newest) Simulator runtime
#   - Daisuke134/anicca checked out, app target ai.anicca.app.ios
#   - a StoreKit test configuration (.storekit) for Anicca Premium/lifetime
#
# 1. Scaffold (in a copy of the app repo, never in anicca-ops):
npm init -y && npm i -D e2e@0.26.1 @e2e-dev/mobile@latest
npx e2e init --yes          # choose Mobile (iOS), Skip for now (no model)
# 2.
#    e2e.config.ts → mobile({ platform: 'ios' }), app.bundleId 'ai.anicca.app.ios',
#    app.env / launch args point StoreKit at the .storekit test config
# 3. Write tests/onboarding-purchase.e2e.ts:
#    - app.open(); complete onboarding
#    - agent-free path first: assert the paywall heading is visible
#      (locator-only like team/e2e/anicca-funnel/tests/funnel.e2e.ts)
#    - purchase: tap Premium, complete the StoreKit sandbox sheet, assert
#      "Premium" status on the settings screen
#    - receipt: assert the entitlement appears (RevenueCat customer info screen
#      or the app's own purchase-success state)
# 4. Record: npx e2e run --video retain-on-failure
# 5. Commit the test + last-run.json under apps/mobile/anicca-ios/e2e/ in the APP repo
#    (Daisuke134/anicca), and link the run from team/e2e/anicca-funnel/README.md here.
```

Alternative that needs no Mac: the Android build on this box would only need
`apt-get install android-sdk` + an emulator + KVM. That is a real option for the *purchase
parity* check, but the Anicca flagship is iOS and StoreKit, so iOS is the leg that matters.
Recorded as NEXT-TASK, not done here.

## 4. Why this is the "same type as the winner" (not a lookalike)

The winner row's claim is: SMS/email/OAuth/payment tested end-to-end with no mocks, one
config for CI/local/agent. What I applied from it:

- **Same framework** (`e2e`), same locator-first discipline, same "one config, CI and local
  and agent all read it" structure (`e2e.config.ts` + `team/scripts/e2e_funnel.sh`).
- **No mocks** on the leg that runs: it hits the real `aniccaai.com` and the real
  `apps.apple.com`.
- **Free tier only**: no model configured, so `agent.act`/`agent.assert` are unavailable and
  nothing is billed. The suite is deliberately locator-only.
- **Honest gap**: the winner tests payment end-to-end; we cannot on this host, so the gap
  is written down and handed to the rail that can, instead of being papered over.

## 5. Open gaps / NEXT-TASK

- `NEXT-TASK: LANDING-GO-REDIRECT` — move the 3 `/affirmation-app` App Store CTAs to
  `https://aniccaai.com/go/anicca?ct=<same slug>` so landing taps reach our own counter.
  Files: the site source for `/affirmation-app`. Acceptance: `python3 team/scripts/ct_link_lint.py`
  exits 0 on the rendered page, and `team/e2e/anicca-funnel` `via_go_redirect=3 direct=0`.
- `NEXT-TASK: IOS-STOREKIT-E2E` — run §3 on a macOS/Xcode rail; acceptance: a passing
  `tests/onboarding-purchase.e2e.ts` plus a `last-run.json` with `result: passed`.
- `NEXT-TASK: E2E-IN-CI` — add `.github/workflows/e2e-funnel.yml` running
  `bash team/scripts/e2e_funnel.sh --skip-install` on `ubuntu-latest` after
  `npx @e2e-dev/web install chromium --with-deps`; acceptance: a green run on a PR.
