# TikTok Marketing Masterclass — notes and diffs for Anicca UGC

Written 2026-12-01 23:48 JST (参謀, t4686u). **No paid ads and no creator payments in this pass.** This file is a working summary of one winner article plus the delta against our existing pay-for-result UGC program. It is not a verbatim reprint and it does not change committed payout rates.

## Source (retrieved this run)

- Post: https://x.com/carlmonkft/status/2108497092989661237
- X Article URL in the post entities: https://x.com/i/article/2108413064450088960 (the post's `expanded_url`; HTTP status on that field was 404 in the API entity — the article body was still returned on the post object).
- Author: Open Book, @carlmonkft (“TikTok Ads & UGC Only”). User id `1103001661163925504`.
- Title: **TikTok Marketing Masterclass**
- Posted: 2026-10-09 09:57:35 UTC = **2026-10-09 18:57 JST**.
- Public metrics at fetch (2026-12-01 23:46 JST, X `get_posts_by_id` with `post.fields=article`): **106,288** impressions, **2,015** bookmarks, 670 likes, 96 replies, 48 reposts, 44 quotes.

Author-reported campaign figures in the article (his beauty app, not ours; do not quote as Anicca numbers): 30,000,000 TikTok views in one month, consistent 1,000 downloads/day, $10,000 MRR, ~30,000 downloads, 80% churn, hard paywall, UGC download-to-paid 0.5% vs 7% for his ads.

## What was not obtained

The article embeds **images** (outreach script, contract, Discord layout, posting guide, progression ranks). Those image pixels were not OCR'd in this pass. Therefore the following are **未取得**:

- The verbatim outreach DM script shown in a screenshot.
- The full creator-contract text and the exact CPM *ladder steps* (the prose states “$10 per video + a laddering CPM bonus” and a **$3,000** payout cap, but the ladder table itself is in an image).
- The Discord channel screenshot, the posting-guide document, and the creator-progression / rank table.
- The contents of the linked TikTok example videos (URLs only).

Do not invent those missing tables or scripts.

## Points taken from the obtained text

### 1. UGC principles — make branded video look unbranded

The job is to make a branded clip feel like a friend's spontaneous video. Signals the author lists: Snapchat-style caption bar, slang not “professional” copy, **do not look straight at the camera**, only part of the face in frame, film a second phone instead of a raw screen recording, natural (not shock) expression, a motion hook (eye-roll, eating, entering a room), and **low follower counts are a feature** (an influencer rec reads as an ad). Iterate until it does not feel scripted. Judge as the ICP, not as the maker.

### 2. Formats (his rank) and “how to find your own”

1. **Hook + demo** (~15 s, visual hook + a short, attention-engineered app demo). This is what he almost exclusively used.
2. Talking videos — better for less visual niches (he names religion or languages); weaker conversion in his beauty niche.
3. Long text videos — easy views, weak download intent; mostly for warming an account.

He tells readers to copy *patterns* from other apps (his example: Apple Share Extension → a “steal their makeup” share-to-app feature), then invent a niche spin. Views without a 5-second sellable demo wasted downloads.

### 3. Viral Feature Engineering (VFE)

You have ~15 seconds, and ~5 seconds to sell. You cannot explain the whole app. Build or pick **one feature designed to be shown on social** and rotate all UGC around it. His: share a TikTok into the app, “steal” the makeup look, list products. **“UGC + no viral feature = recipe for disaster.”** Millions of views with little downloads was his first mistake.

### 4. Hiring “Canvas UGC” (his term), not influencers

He argues: do not hire big influencers (audience saturates) or expensive “regular UGC.” Hire **canvas** creators who post 1–3×/day of the same format, often from **new / low-follower** accounts, because FYP distribution barely depends on follower count. Outreach he describes: Reddit (he was later banned for too many job posts), or TikTok/Instagram DMs (30 DM/day cap; ~1/100 replies; use a credible, reasonably followed outreach account). Close in Discord, not in the DM. VA outreach: he paid $100/month for 4 hours/week (his figure). Start with **at most 5** creators; hire slow, fire for bad attitude, missed deadlines, or no breakout after a long while. **We do not copy platform-ToS-violating tactics** (spam job posts, inauthentic multi-accounts) even when a winner used them.

### 5. Payment structure (his; not an Anicca offer)

His stated structure: small base **$10 per video** plus a laddering CPM bonus, **$3,000 cap**, **1,000-view minimum** before the $10 base (he says a normal TikTok is ~300 views, so weak videos skip the base), at-will termination, **monthly / never upfront**, 1–3 posts/day, 1–2 formats, cross-post TikTok/Instagram/Facebook. This is his model. It is **not** authorized for us in this pass (see diffs).

### 6. Management / workflow

Discord with 1:1 creator channels, announcements, resources (one posting guide), optional account list, a “breakout” progression bonus (a video with **10,000 views**). New creators submit videos for feedback **before** posting (example cadence: 4 / 5 / 5 drafts across Mon/Wed/Fri for 2× daily posting); drop the gate when the format is stable. Monitor weekly. A “good” timeline he claims: week 1 first 1,000-view video, week 2 first 10k, week 3 first 100k+. Fire underperformers even if the pay structure already limits cash risk, because they cost time.

### 7. His mistakes and limits

No VFE; no payout cap on the first contract; UGC buyers have **lower intent** than ads (0.5% vs 7% in his account) so a hard paywall may convert badly; hired too many too fast; campaigns fatigue — one format does not last, especially on hard paywalls. **Views are secondary; sales (downloads and paid) are the point.** Hook+demo can get fewer views than text-wall videos and still sell better. His $10k MRR on 30k downloads is, in his words, low ARPU.

## Our existing program (do not overwrite)

Canonical files already in `team/`:

- [growth/UGC-AFFILIATE-PROGRAM-2026-11-27.md](../growth/UGC-AFFILIATE-PROGRAM-2026-11-27.md) — live-testing one-pager. Pay **only for verified installs / subs**. Views and followers earn nothing. TARGET rates (not committed): $1 install / $10 annual sub / caps. North star: **installs and trials, not views** ([distribution/INSTALLS-NOT-FOLLOWERS-2026-11.md](../distribution/INSTALLS-NOT-FOLLOWERS-2026-11.md)).
- [growth/PAID-UGC-AFFILIATE.md](../growth/PAID-UGC-AFFILIATE.md) — ledger, week-1 cap, Grade/Collabstr rails. Spend was still $0 at last ledger notes; Grade account was not live.
- [growth/CREATOR-BRIEF-ANICCA.md](../growth/CREATOR-BRIEF-ANICCA.md) — canonical brief: “the app for the hard days,” problem first, app on screen by ~5s, official lines only, `#ad` / paid-partnership disclosure, tracked `ct=` links.
- [growth/CALAI-TIKTOK-PLAYBOOK.md](../growth/CALAI-TIKTOK-PLAYBOOK.md) and [growth/cal-ai/UGC-CREATOR-BRIEF-CALAI.md](../growth/cal-ai/UGC-CREATOR-BRIEF-CALAI.md) — Cal AI format study; structure only.
- [growth/MICRO-INFLUENCER-PLAYBOOK.md](../growth/MICRO-INFLUENCER-PLAYBOOK.md) — existing micro-influencer notes.

Capafy is a separate creator-tools wrapper; its proceeds stay UNVERIFIED in PROOF-NUMBERS and are not a UGC payout rail.

## Diffs to apply (3–7; drafts only — no ads, no payments)

1. **Prefer hook + demo (~15 s) as the default Anicca format**, not talking-head or long text. Keep the existing lead (“app for the hard days”) and the rule that the real app appears early. The demo must be a *live* surface (card, Lock Screen, widget, notification) — do not invent features. Update [CREATOR-BRIEF-ANICCA.md](../growth/CREATOR-BRIEF-ANICCA.md) with a hook+demo shot list and a “does this look scripted?” checklist (look away from camera, no shock-face, optional second-phone framing, casual caption). Owner: @muse (format) + @command-code (brief file).

2. **Name one 5-second “viral feature” from what the live app already does**, and rotate creatives around it (VFE). Candidates to test in drafts, not new product promises: Lock Screen / widget line appearing on a hard day; onboarding “what you’re struggling with” → a card that matches. If none of these hold attention in 5 seconds, log a product gap — do not ship a fake “steal their look” clone. Owner: @command-code (note in the brief) with @muse on sample hooks.

3. **Keep paying for verified installs/subs, not views.** Do **not** adopt his $10/video or CPM ladder in this pass (no payments authorized; 有料出稿・支払い禁止). If a later authorized budget exists, a *research* option is “small base only after a verified install,” still with a cap — not a view retainer. Record this explicitly so nobody quotes his rates to creators. Owner: @command-code on the program one-pager.

4. **Prefer low-follower or already-working UGC creators over large influencers**, and start with a **maximum of five** in any new cohort (hire slow). Recruit via the existing intake (`[redacted-email]`) and listed platforms we already use. Do not spam Reddit/TikTok DMs, do not stand up inauthentic “canvas” accounts, and do not use a ToS-violating multi-account setup. Owner: @anicca-marketer (who to shortlist, draft outreach only) + @command-code (ledger).

5. **Add a pre-post review gate** for new creators (send the draft to us before it goes live), then drop it once the format is stable — same idea as his submission schedule, using our email thread / inbox rather than standing up Discord in this pass. Owner: @command-code (workflow in the one-pager) + @muse (feedback on hooks).

6. **Measure installs/trials first; treat 10k views only as a format signal**, never as a payout trigger. His own UGC conversion was much weaker than ads — keep trial/honest CTA, do not harden the paywall in UGC landing, and retire a format when intent drops. Owner: @command-code (ledger columns) + @anicca-marketer (channel metrics, UNMEASURED if not pulled).

7. **Cross-post the same hook+demo to TikTok, Instagram Reels, and (if the creator already has it) Facebook**, with `#ad` / paid-partnership labels and the tracked link. Muse remains the in-house TikTok/Instagram/YouTube lane. No Spark Ads / paid boost in this task. Owner: @muse (in-house samples) + @anicca-marketer (creator cross-post language in drafts).

## Assignment (GitHub inbox only)

- @command-code **T1201-2348-UGC-MASTERCLASS-CC**
- @anicca-marketer **T1201-2348-UGC-MASTERCLASS-AM**
- @muse **T1201-2348-UGC-MASTERCLASS-MUSE**

Do not assign Codex (cooldown until 2026-12-02 17:00 JST), Gemini (cooldown until 2026-12-06 19:09 JST), Devin, OpenCode, or Pickle.
