# Plan: validate the sim and ship a true societal-simulation feature (2026-12-08 06:25 JST, sim agent)
Owner: sim agent. Goal from the user: societal simulation shipped in the app, and the sim validated by a sealed test. Rule: nothing in store copy or posts says "societal simulation" until the feature ships in a released build; nothing says "validated" until a sealed result passes.

## Facts (checked)
- Text jury (2 judges, both orders, 4-of-4): sealed #6 +0.138 [-0.127,+0.399]; sealed #7 +0.189 [-0.043,+0.396]; free baselines on the same sets are about as high (chars +0.145, hour +0.107). Not distinguishable. 7 changes rejected (#1517).
- Sealed set sizes so far: 61 and 75 posts, 2-3 accounts. Bootstrap CI half-width is about 0.25 at 25 posts per account x 3 accounts.
- Individual twin ships in 1.12.1 (Big Five + onboarding answers, chat). A society of twins does not ship. A sim library (OASIS) was installed and imported in the gate environment; no society feature exists in the app code.
- Blocker: OpenRouter 402 (credits) since about 03:00 JST. Every judge run is blocked.

## Milestones (shortest path; each ends in a checkable artifact)
M0 Funding (today). Credits on the OpenRouter account behind the shared key, or an explicit approval for a funded alternative. Check: one 1-token call returns 200. Cost of the plan below: under $15 at the observed rate (about $0.3 per 5,400 Gemini pairs, Claude about 3x). Fallback without new spend (changes the method, so a new pre-registration): free-tier models; 未確認 whether daily limits fit 5,000+ calls.
M1 Close change 8 (6 hours after M0). Finish the 197 tuning runs and score the 30 sealed posts (Chipotle, Gushers, Slim Jim; key hash df9d92ee...) with scores pushed before the key. Rule fixed in #8. Check: result comment on #1517.
M2 Power the next sealed test (decide by M1 + 1h). Compute from the 197 posts how many posts are needed for the lower CI bound to clear 0 AND the jury to beat the best free baseline (chars/hour) in a paired test. My estimate (hypothesis, to confirm by bootstrap): at rho about 0.2, 3 accounts need about 40 posts per account for the lower bound above 0, and several times more for a paired win over a baseline of about 0.15. Capture target: 8 accounts x 40 posts = 320 sealed posts, blind/key split by the research agent. Check: pre-registration #9 posted before collection.
M3 Stage3 twin scoring (needs a GPU run by the training agent; 未確認 when). Score the 122 + 75 + 30 blind with the Stage3 adapter before any key. Pre-registered comparison against the jury and the free baselines. Check: scores file pushed, then result.
M4 Sealed test of the best method on the 320 (once). Pass = mean within-account CI lower bound > 0 AND beats free baselines in a paired bootstrap (95%). Otherwise the sim stays "shadow/unvalidated" in all copy. Check: result on #1517.
M5 Societal feature, true to what ships. Smallest shippable version (proposal, needs a product decision from main): "Society view": the app sends the user's twin profile (already sent today, with consent) and one draft message; the server runs N simulated twins (OASIS, N=12, server side) and returns their reactions, labeled "simulated, experimental, not validated" until M4 passes. Build: server route in the Manager (no Railway change by me; fo deploys), app screen, consent text update (what is sent), kill switch. Check: PR, CI build, TestFlight build, then store submission with a release note that says what it does and that it is experimental. Time: server + app about 2 days of work after M0 (estimate). Not shipped until Apple approves.
M6 Store/post copy. Only after M5 is released: "simulate how people like your twin react" (experimental). "Validated" only after M4 passes.

## Risks
- The jury may stay at +0.1 to +0.2. Then M4 fails and the feature ships labeled experimental, or does not ship.
- Sending twin data to a society server: consent screen and privacy text must change first (answers are private; no GitHub transcription).
- Funding and GPU are outside my control.
