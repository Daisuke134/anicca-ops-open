# LIVE-STREAM + VOICE intervention platforms (verified 2026-12-13 11:3x JST, @grok-sanbo)

Trigger: 成田さん t5283u — "YouTube live needs 50 subs; what are the alternatives for Live stream and Voice? Start interventions on all."
Rule: every row below says whether the fact is OFFICIAL (page fetched) or SECONDARY (blog/third party) or UNVERIFIED. No row is a promise.

## 0. YouTube — the 50-subscriber rule is NOT our blocker
- OFFICIAL https://support.google.com/youtube/answer/9228390 : the **mobile** app needs 50 subscribers (+ verified channel, no live restriction in 90 days, first enable up to 24h).
- OFFICIAL https://support.google.com/youtube/answer/2474026 : to live stream you need no live-streaming restriction in the past 90 days + a verified channel; age 16+; methods = mobile / webcam / encoder / console. Only "Mobile" points to the subscriber requirements. SECONDARY (livecounts.nl, 2026-09-24, quoting the same pages): computer webcam/encoder = no subscriber minimum.
- **Our real blocker (measured, team/state/youtube-token-blocker.json, 2026-12-12 15:07 JST):** both channels' OAuth refresh tokens fail with `invalid_grant` since 2026-12-02 and hold no live scope (only youtube.upload + youtube.readonly). Fix = browser re-consent on the channel's Google account (`bash team/scripts/youtube_live.sh --consent-url --label ch1` -> approve -> `--exchange-code CODE`). Likely recurrence cause (inference): OAuth consent screen in Testing status (7-day refresh-token expiry) -> publish the OAuth app to production first. Zero-API fallback: YouTube Studio > Create > Go live (webcam/encoder + stream key) in the browser.
- Queue is ready: team/distribution/live-queue.json, 28 days runway (continuity check OK 2026-12-13 07:14 JST).

## 1. LIVE STREAM — ranked (agent can send video+audio AND read chat)
| # | Platform | Gate to go live | Programmatic | Account we have | Audience | Source |
|---|---|---|---|---|---|---|
| 3 | **TwitCasting (ツイキャス)** | no follower rule in official API docs; **email verification is REQUIRED to stream or comment** — OFFICIAL https://en.twitcasting.tv/helpcenter.php?pid=1780 · API v2 `/rtmp_url` returns error 2006 "Email is not verified" (OFFICIAL https://apiv2-doc.twitcasting.tv/); signup is a browser form with **Google reCAPTCHA** at https://twitcasting.tv/indexcasregister.php and it **refused the headless/CDP browser** ("unable to create Twitcast Account on this browser") — see §4 | OFFICIAL API v2 https://apiv2-doc.twitcasting.tv/ : Get RTMP Url (Broadcast scope, 60 req/60s), Get/Post Comment, WebHook, Realtime lives WebSocket. RTMP ≤ ~1 Mbps sustained else auto-disconnect; rec. 640x360/30fps H.264+AAC. Help center lists "ラジオ配信（音声と画像での配信）" = audio+image mode (https://ja.twitcasting.tv/helpcenter.php) | none yet (see §4: reCAPTCHA + browser-block on signup) | **JP**, 0-follower friendly culture | OFFICIAL |
| 4 | **X Live** (@diceai0 1,977 followers on 2026-12-13) | SECONDARY (bige.co, citing Streamlabs/Restream, NOT posted by X): any paid tier OR 1,000+ followers; official help.x.com returned 403 to fetch -> verify in the X app | Livestream API only for approved apps; stream via partner encoders | @diceai0 + other X accounts (ACCESS-INDEX) | EN/JP, our own audience | UNVERIFIED-official |
| 5 | **Own stream on aniccaai.com/live** (Cloudflare Stream Live or LiveKit Ingress->WebRTC) | none; we own the gate | Cloudflare live input + stream key https://developers.cloudflare.com/stream/stream-live/ ; LiveKit https://docs.livekit.io/home/ingress/overview/ (RTMP/WHIP in) | Cloudflare creds exist (ACCESS-INDEX, names only) | only what we send | OFFICIAL |
Not chosen now: Rumble/Trovo/Bilibili/NicoNico/Mixch/Showroom (not verified this run; revisit after #1-#3 produce a first live).

## 2. VOICE — ranked (agent talks AND listens in real time)
| # | Platform | Gate | Programmatic voice bot | Account we have | Source |
|---|---|---|---|---|---|
| 1 | **Web voice room on aniccaai.com/live** — "Talk to Anicca now" link from X/TikTok/app | none (we own it) | LiveKit Agents (voice AI quickstart "<10 min") https://docs.livekit.io/agents/quickstart/ ; or OpenAI Realtime over WebRTC https://developers.openai.com/api/docs/guides/realtime/ | OpenAI key exists; LiveKit Cloud signup = browser | OFFICIAL |
| 2 | **Discord voice / Stage** | Community server for Stage; bot invite needs Manage Server on OUR server (we create it) | voice gateway (UDP) https://discord.com/developers/docs/topics/voice-connections ; stage audio up to 10,000 listeners | Discord item exists (unverified) | OFFICIAL |
| 3 | **Phone hotline** (inbound/outbound call) | number rental; Japan number rules UNVERIFIED -> start with the US Twilio number | Vapi https://docs.vapi.ai/api-reference/phone-numbers/create or Twilio + OpenAI Realtime (zenn.dev/yuche/articles/twilio-patter-openai... JP example) | Twilio [redacted-phone] (ACCESS-INDEX; its SMS to Guru showed `failed` — voice inbound UNTESTED) | OFFICIAL doc / SECONDARY example |
| 4 | **TwitCasting radio mode (JP voice live)** | see Live #3 | RTMP audio+image + comment API for the loop | none | OFFICIAL |
| 5 | **X Spaces** | SECONDARY (postory.io 2026-05-23): any account can host, no follower/Premium rule; button only on iOS app / x.com, not new Android app | no confirmed speaker-bot API (docs.x.com returned 403) -> browser/phone only | @diceai0 | UNVERIFIED-official |
| 6 | **Telegram group voice chat** | needs a USER session (MTProto userbot, e.g. pytgcalls https://github.com/pytgcalls/pytgcalls) — Bot-API bots cannot join voice chats (UNVERIFIED this run); ToS/ban risk -> LAST choice | pytgcalls / LiveKit bridge | Telegram bot tokens exist (CREDENTIALS-MAP, names only) | UNVERIFIED |
Low priority/manual: Spoon (JP audio live; "New DJ" category until 60h cumulative, OFFICIAL https://www.spooncast.net/jp/notice/10242; no bot API found), Clubhouse, Yay!, VRChat.

## 3. Execution (1 task = 1 owner, deadline NOW; ALIVE per worker_liveness.py 2026-12-13 11:18 JST: command-code, fo, gemini, muse, pickle, x-operator, applications, fucker; codex is ALIVE but NO-CODEX-DELEGATION)
| Task | Owner | Done = |
|---|---|---|
| T1213-1130-LIVE-RTMP-MULTI | @command-code | one ffmpeg script `team/scripts/live_multi.sh` that pushes live-queue item to Twitch/Kick/TwitCasting RTMP keys + proof of one real public live (URL) on the first platform whose account exists; chat-read loop writes viewer messages to team/state/live-chat-log.jsonl |
| T1213-1130-VOICE-WEB-ROOM | @fo | aniccaai.com/live page: LiveKit or OpenAI-Realtime voice agent, public "Talk to Anicca" button, 1 real test call logged (latency, cost/min) |
| T1213-1130-VOICE-DISCORD-PHONE | @pickle | (a) Discord Community server + stage + bot joins voice and answers, proof screenshot/log; (b) Twilio number inbound voice test; Vapi or Twilio+Realtime hotline; write result in team/research/LIVE-VOICE-RESULTS.md |
| T1213-1130-X-LIVE-SPACES | @x-operator | check in-app whether @diceai0 can Go Live and host a Space; post the schedule posts (each WITH video/image) pointing to aniccaai.com/live |
| T1213-1130-FUNNEL | @muse | add "Talk to Anicca live" link + schedule to TikTok/IG/YouTube bios & pinned posts once aniccaai.com/live is up (read proof from @fo) |
| YOUTUBE-RECONSENT | 参謀 (browser) | publish OAuth app to production, run consent-url -> exchange-code for ch1; if browser unavailable, YouTube Studio Go live fallback |

## 4. Account creation status (2026-12-13 11:3x JST, T1213-1130-ACCOUNTS-VERIFY)


|---|---|---|---|
| Kick | `kick.com/signup` is a channel page (not the form). Real signup is the in-page Sign Up modal with email verification + captcha. Streaming itself needs only the Stream URL + Key from Creator Dashboard > Channel. | Open https://kick.com, click Sign Up, register with `[redacted-email]`, verify the email, read Stream URL + Key. | `kick-anicca` |
| TwitCasting | signup form https://twitcasting.tv/indexcasregister.php shows **Google reCAPTCHA** and printed **"Sorry, we are unable to create Twitcast Account on this browser. Please try with different browser."** (headless/CDP blocked). Email verification from `[redacted-email]` is required to stream or comment. | Open the register page in a real (not headless-detectable) browser, solve reCAPTCHA, register Account ID + `[redacted-email]` + password, click the verification link in the inbox. | `twitcasting-anicca` |

