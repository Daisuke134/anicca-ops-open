# Call-recording and voice-analysis consent: Japan and United States

Task: Issue #1905, Data Gap 05. Date 2026-12-12 JST. Status: engineering guidance drafted for
counsel review. This is not legal advice, and it is not a substitute for a lawyer in each market.

Scope: a spoken call or voice note where Anicca records, processes, or analyses the audio to extract
prosody features (pitch, energy, timing, spectral, arousal/distress proxies). The goal is to choose a
better next stimulus, not to surveil.

The prototype never keeps raw audio by default for a call. It computes features on device and deletes
the recording (`team/scripts/prosody_analyzer.py`, proven in
`team/scripts/test_prosody_analyzer.py`). Consent rules govern whether we may record and analyse at all.

## 1. Shared principles (both markets)

1. Explicit, informed, revocable consent from every party before recording or analysis. Disclose that
   a machine (an AI agent) is analysing voice for prosody, and why.
2. On device and ephemeral. Process locally, delete raw audio after feature extraction, keep only
   derived features tied to a pseudonymous id.
3. Minimal. Do not build a voiceprint or speaker identity unless the person consented to that specific
   use, because a voiceprint is a biometric identifier in the US and a 個人識別符号 in Japan.
4. No covert capture. No analysis of anyone who did not consent, including a third party audible in
   the background.
5. Safety, not surveillance. A distress proxy is used to slow down, soften, and offer help. It is never
   used to score, price, deny service, or profile.
6. Vulnerable persons. Minors and people in crisis need a higher bar and an immediate route to human
   help.
7. Revocation acts forward and deletes stored features where technically possible, with the limit
   stated honestly.

Consent record to capture per call: timestamp, jurisdiction, the disclosure text shown, each party's
affirmative action, the analysis purpose, retention setting (purge after extraction), and a revocation
contact. Store this record, not the audio.

## 2. United States

- Federal wiretap law, 18 U.S.C. §2511(2)(d): one-party consent is enough under federal law when a
  party to the communication records it. This is a floor, not the whole rule.
- State all-party (two-party) consent. Many states require every party to consent. Commonly cited
  all-party states include California, Delaware, Florida, Illinois, Maryland, Massachusetts, Montana,
  Nevada, New Hampshire, Oregon, Pennsylvania, and Washington, plus Connecticut in civil matters.
  The list changes; verify the current statute for each state before a call, and default to
  all-party consent whenever any party may be in such a state.
- California Invasion of Privacy Act, Cal. Penal Code §632: recording a confidential communication
  without all-party consent is a crime and a civil cause of action. Treat California as all-party.
- Biometric and voiceprint statutes. Illinois BIPA (740 ILCS 14) treats a voiceprint as a biometric
  identifier, requires written release and a retention policy, and carries a private right of action.
  Texas CUBI (Tex. Bus. & Com. Code §503.001) and Washington's biometric law are similar in spirit.
  The prosody features here are not a voiceprint, but do not compute a speaker-identifying voiceprint
  without a separate written release and a retention schedule.
- FTC Act §5: a deceptive or unfair claim about how voice is used is actionable. Disclose the AI
  analysis plainly; do not bury it.
- Practical rule for the US: treat every call as all-party consent, show the disclosure, get an
  affirmative yes from each party, purge raw audio after extraction.

## 3. Japan

- 個人情報保護法 (Act on the Protection of Personal Information, APPI). A voice recording is personal
  information when it can identify a person. A voiceprint (声紋) that identifies a person is a
  個人識別符号 and therefore personal information even without a name. State the 利用目的 (purpose of
  use) specifically and limit use to it (第15条, 第17条). When a third party processes the data,
  supervise the 委託先 (第25条).
- 電気通信事業法 (Telecommunications Business Act). 第4条 protects 通信の秘密 (secrecy of
  communications). If Anicca operates as a telecommunications carrier or handles communications
  content, intercepting or analysing content without a lawful basis breaches 通信の秘密. The 2022
  amendment (effective 2023-06-16) also added 外部送信規律 for sending user data to third parties, so
  any off-device processing needs disclosure and consent. Keep processing on device to stay clear of
  both.
- Recording a conversation you take part in is generally lawful in Japan. Publishing or using it
  beyond the agreed purpose can violate 肖像権, プライバシー, and the APPI purpose limitation. Taking
  part is not the same as being free to analyse and store.
- 要配慮個人情報 (special care personal information) needs explicit consent. A distress analysis that
  reveals health or mental state edges toward this; require explicit consent and a clear purpose.
- Practical rule for Japan: on-device only, specific 利用目的 shown before recording, explicit consent,
  no voiceprint, purge raw audio after extraction, name a 委託先 if any, and a revocation path.

## 4. What this rules out

- Covert recording or analysis of a party who did not consent.
- Building or storing a voiceprint without a separate written release.
- Sending raw audio to a cloud service without a documented lawful basis and disclosure.
- Using a distress proxy to deny, price, or profile a person.
- Retaining call recordings after feature extraction when the stated purpose is met.

## 5. Open gaps

- Counsel sign-off per market before any production recording.
- A per-state consent table generated and dated, because the all-party list changes.
- The consent-capture UI and stored consent record are not built yet; the analysis prototype assumes a
  consent record already exists.
- 委託先 (processor) agreements if any processing ever leaves the device.

## Sources

- 18 U.S.C. §2511 (federal wiretap, one-party).
- Cal. Penal Code §632 (CIPA).
- 740 ILCS 14 (Illinois BIPA); Tex. Bus. & Com. Code §503.001 (Texas CUBI).
- FTC Act §5 (unfair or deceptive practices).
- 個人情報保護法 (APPI), 第15条 利用目的の特定, 第17条 適正取得, 第25条 委託先の監督.
- 電気通信事業法 第4条 通信の秘密; 2022年改正 外部送信規律 (effective 2023-06-16).
- Ministry of Internal Affairs and Communications, guidance on 通信の秘密 and the 2022 amendment.
