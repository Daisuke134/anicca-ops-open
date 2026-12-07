# Anicca next version: Google Calendar + Gmail connections (mockup first)

Request: owner 12/8 0:40 via main. Status: PLAN only. No code, no OAuth app, no submission. Not shipped.

## Product (as directed)
Connect Google Calendar and Gmail first (maps later). The digital twin manages and automates both, driven by Manager simulation. Pain sold: people forget schedules and do not want to watch their calendar all day. US-first, mascot アニッチャ/Anicca.

## Step 0: mockup first (owner sees it before any build)
- Screens: connect Calendar, connect Gmail (what Anicca reads, what it never does), "Anicca handled it" feed, per-action confirm/undo, pause/disconnect.
- Mock rules: MOCK badge on every frame, names ダイス/Daisuke only, no real data, delivered to the owner first (same rule as the onboarding mock). Follows the winner pattern from the 100% copy rule: pick the winning reference (candidate: Duolingo-style reminders, Finch-style mascot care) and list element-by-element correspondence before drawing.
- Owner: sim agent (mock), ASC owner later.

## Autonomy ladder (Manager decides, human can undo)
1. Read-only: Anicca shows what it would do ("shadow"), nothing is sent or changed.
2. Suggest: one-tap approve per action.
3. Auto for low-risk (reminders to the user only), still logged and undoable.
4. Anything that writes to other people (replying to emails, accepting/declining invites) stays opt-in per action type. Not proposed for the first version.
Reason: Gmail/Calendar writes are consequential and hard to undo.

## Predicted vs actual metric (per the closed loop in PRESIM-ALL-REPOS-PLAN)
- Each candidate action (reminder text and timing, suggested reschedule) is scored by the Manager before it is shown; logged with presim_shadow.py (surface=calendar_action / gmail_action, cand_set, chosen).
- Gap: median |ln((actual+1)/(pred+1))| per surface vs null baseline, plus rank correlation. Shadow-only until the gate in the plan opens. Manager is not validated on this task; first numbers are a baseline, not a claim.

## Constraints to resolve before building (each marked)
- 確認 (Google docs): Gmail/Calendar scopes can be sensitive or restricted; restricted scopes need app verification and possibly a third-party security assessment, and the Workspace API user-data policy applies. https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification and https://developers.google.com/workspace/workspace-api-user-data-developer-policy . Lead time and cost: unknown, 未確認.
- 仮説/未確認: a narrow Gmail scope (metadata or per-message) and Calendar-only first may avoid the heaviest review. Needs check against the scope table at https://developers.google.com/workspace/gmail/api/auth/scopes
- Data handling: email/calendar content is private; Manager inputs must not be logged to GitHub or PostHog beyond hashes and numbers. Where inference runs (on device vs our Manager service) is open and decides the privacy label and App Review answers. 未決.
- App Store: privacy nutrition label and account/data-use disclosures change. 未確認.
- Do not touch App ID or release settings; version number to be chosen by the ship lead.

## Order
1. Mock (owner review). 2. Decide scope + inference location. 3. Calendar read-only shadow in an internal build. 4. Gmail read-only shadow. 5. Suggest mode. 6. Auto-low-risk after the gap metric beats null.
