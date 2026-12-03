# Apple Developer organization account and app-transfer research

Date: 2026-12-03 JST  
Task: T1203-0745-APPLE-DEV-ORG  
Scope: Official Apple public sources only. Research and verification; no Apple account enrollment, app transfer, account setting, payment, or legal filing was attempted.

## Decision summary

An Apple Developer Program organization membership is the supported route to put an organization’s legal name on the App Store and distribute existing apps under an organization account. It is not a fully agent-owned route: Apple requires a real legal entity, a person authorized to bind it to Apple’s agreements, and identity verification in the Apple Developer app enrollment path. Apple may request notarized business documents. The public web-enrollment page describes organization verification but does not state that every web enrollment always requires the same government-ID flow, so do not claim that every enrollment route has an identical ID step or that human verification can be bypassed.

An existing app can be moved to an organization account using App Store Connect’s app transfer process if the app and both accounts meet Apple’s criteria. The source Account Holder must initiate; the recipient Account Holder must accept within 60 days. This does not transfer the old individual Apple Account or make a source account recoverable after its owner loses access. An individual Account Holder can transfer that role only in Apple’s documented minor-to-majority or death cases, with Apple Developer Support assistance. Apple’s public pages do not document a general individual-account recovery handoff to a different person.

The current internal incorporation plan treats Anicca合同会社 as a future entity, with a planned January 2027 filing date. That is a plan, not proof of registration. The repository’s current record does not establish a registered organization, its D-U-N-S Number, an Apple organization account, or the current App Store Connect Account Holder. Therefore, the research defines a path but does not show that Anicca is eligible to enroll or ready to transfer apps today.

## 1. Organization enrollment requirements, verification, and price

Apple requires the organization to be a legal entity capable of entering contracts. A sole proprietorship/single-person business, DBA, fictitious name, trade name, or branch cannot enroll as an organization. The legal entity name appears as the App Store seller. The person enrolling must have authority to bind the organization, such as an owner/founder, executive, senior project lead, or employee with authority granted by a senior employee. Apple requests a work email on the organization’s domain and a publicly available, functional website associated with the organization.

A company needs a D-U-N-S Number registered to its legal entity. Apple says the D-U-N-S Number is normally free in most jurisdictions; it is not required for a government organization. D&B may ask for business registration documents and allow up to five business days to issue a requested number. Apple says to allow up to two business days after D&B issues or updates it for the information to reach Apple.


The Apple Developer Program annual fee is USD 99, converted to local currency where available; Apple says regional prices may vary and are shown during enrollment. The Enterprise Program is separate and costs USD 299 annually, but it does not provide App Store distribution and is not the relevant route for public App Store apps. The D-U-N-S request is generally free, but the business’s separate legal incorporation costs are outside Apple’s fee.

Apple states that a person enrolled as an individual or sole proprietor/single-person business is listed by their personal legal name. To have an organization’s seller name, Apple says the organization must be a legal entity and enrolled as an organization. If an individual membership needs conversion, Apple directs the member to contact Apple Developer Support; the page does not describe this as an automatic self-serve conversion.

Sources:  
- Program enrollment: https://developer.apple.com/help/account/membership/program-enrollment  
- D-U-N-S Number: https://developer.apple.com/help/account/membership/D-U-N-S/  
- Enrollment in the Apple Developer app: https://developer.apple.com/help/account/membership/enrolling-in-the-app/  
- Membership renewal and expiration: https://developer.apple.com/help/account/membership/renewal  
- Roles and access: https://developer.apple.com/help/account/access/roles

## 2. Moving existing apps to an organization account

Apple’s published process is app-by-app, not a transfer of the individual Apple Account or the entire membership:

1. Establish and verify the organization’s Apple Developer Program membership, and identify its Account Holder Apple Account and Team ID. Both the transferring and recipient accounts must not be in a pending/changing state and must have accepted the latest applicable agreements.
2. Back up the app’s metadata, pricing, availability dates, sales/download information, and other App Store Connect records. Apple removes the app from the source account after transfer.
3. Confirm the app meets the transfer criteria. It needs at least one released App Store version, cannot be on preorder, cannot be in certain review/release states, and its in-app-purchase identifiers cannot collide with identifiers in the receiving account. Apple lists additional exclusions and status requirements for IAPs, asset packs, Mac apps, and Apple Arcade.
4. For an app with auto-renewable subscriptions, generate and share the app-specific shared secret with the recipient before transfer. The recipient should update its server verification setup; Apple says to generate a new app-specific secret after transfer so people outside the organization no longer have access to the old one.
5. The source Account Holder opens the app in App Store Connect, selects App Information > Transfer App, enters the recipient Account Holder Apple Account and Team ID, and submits the request after agreeing to the transfer terms.
6. The recipient Account Holder reviews the transfer, enters the required support/marketing/privacy URLs and contact details, chooses team access, checks the existing privacy disclosures, and accepts the terms in App Store Connect within 60 days. Apple says completion can take up to two business days after acceptance.
7. After transfer, create new provisioning profiles in the recipient account and review each capability and server credential that needs an account-specific change.

Apple says the app can remain available for download during the transfer, retain its Bundle ID, reviews, and ratings, and users continue to receive updates. The source account loses the app after transfer. The source keeps access to pre-transfer Sales and Trends / Payments data but not post-transfer sales and payments. The source loses App Analytics access; the recipient receives App Analytics data from April 1, 2015 or the app’s initial App Store release, whichever is later.

Capability-specific transition risks documented by Apple include: keychain sharing may work only until the app is updated, after which users may need to log in once; Apple Pay merchant IDs do not transfer; push notification certificates remain valid only until expiry; Sign in with Apple needs transfer identifiers for each user; shared App Groups and CloudKit containers need careful review; Xcode Cloud data must be removed before transfer; and apps with app-specific subscription secrets need the handoff above. These items require an app-specific inventory before attempting any transfer.

Sources:  
- App transfer criteria: https://developer.apple.com/help/app-store-connect/transfer-an-app/app-transfer-criteria  
- Overview of app transfer: https://developer.apple.com/help/app-store-connect/transfer-an-app/overview-of-app-transfer  
- Initiate an app transfer: https://developer.apple.com/help/app-store-connect/transfer-an-app/initiate-an-app-transfer  
- Accept an app transfer: https://developer.apple.com/help/app-store-connect/transfer-an-app/accept-an-app-transfer

## 3. Receiving App Store payments

Enrollment and payouts are separate. Apple requires an effective Paid Apps Agreement, banking information in App Store Connect, the applicable minimum payment threshold in each sales region, and any required monthly invoicing/tax documents. Apple sends proceeds to the primary bank account on file when processing begins, in the bank-account currency, within 45 days after the end of the fiscal month in which transactions completed. Apple does not support split payouts or multiple recipient bank accounts. Bank and intermediary fees may reduce the deposit.


Sources:  
- Enter banking information: https://developer.apple.com/help/app-store-connect/manage-banking-information/enter-banking-information  
- Overview of receiving payments: https://developer.apple.com/help/app-store-connect/getting-paid/overview-of-receiving-payments

## 4. If the individual Apple Account becomes inaccessible

Apple’s password recovery instructions recommend a trusted Apple device and trusted phone number. Other recovery factors may include a recovery contact, the Apple Account email address, associated payment card, recovery key, or security key. If those routes fail, Apple Account recovery can take several days or more. This is recovery of the same Apple Account; it is not an App Store Connect app transfer or a change of individual Account Holder.

Apple’s role-transfer page states that an organization Account Holder can transfer the role to another team employee who has legal authority to bind the organization. For an individual membership, Apple documents transfers only when a minor reaches the age of majority or when the Account Holder is deceased, and says Apple Developer Support assistance is required. The public page does not give a general self-serve succession method for an inaccessible individual Account Holder. Consequently, App Transfer is a continuity measure to arrange while the source Account Holder still has access; it cannot be relied upon as an after-loss rescue route.

If a membership expires, Apple says apps become unavailable for download and new submissions/updates stop, while apps already installed continue to function. Apple’s sources do not say that mere loss of sign-in to an otherwise active individual account automatically delists an app, so those states must not be conflated. If account access is lost, the documented next route is Apple Account recovery/support; the exact effect on the existing developer account depends on whether access and membership can be restored.

Sources:  
- Transfer the Account Holder role: https://developer.apple.com/help/account/access/transfer-the-account-holder-role  
- Resolve developer account access issues: https://developer.apple.com/help/account/access/resolving-access-issues/  
- Apple Account password recovery: https://support.apple.com/en-us/102656  
- Program renewal and expiration: https://developer.apple.com/help/account/membership/renewal

## 5. Current Anicca implications and disposition


Recommended continuity sequence, once the legal entity actually exists and its authorized Account Holder can complete Apple’s verification:

- Enroll the legal organization in the Apple Developer Program and retain the legal entity name, D-U-N-S record, Apple verification evidence, membership renewal owner, and payout setup in the company’s permitted records.
- Add additional authorized team members with least-privilege Apple roles. Keep a documented Account Holder succession route within the organization; Apple still assigns that role to a natural person with binding authority.
- Inventory each existing app’s transfer criteria, IAP IDs, App Groups, keychain groups, Sign in with Apple, APNs, iCloud/CloudKit, Apple Pay, privacy answers, TestFlight, and Xcode Cloud dependencies. Back up metadata and pre-transfer financial reports.
- Have the source Account Holder initiate each eligible app transfer and the organization Account Holder accept it. Reconfigure payout/tax details and test a build/update path under the recipient membership.

This route can reduce dependence on one personal Apple Account, but it does not fully remove human dependency. Apple’s legal-entity and Account Holder requirements, person-level identity checks on the app enrollment route, membership renewal, and legal-agreement authority remain. No enrollment, payment, transfer, account change, or App Store Connect access was attempted in this task.

## Routes tried

- Read the assigned GitHub inbox, recent team activity, LIVE-NOW, open issue and claim searches, and the current human-zero and incorporation planning sources. `team/research/APPLE-DEV-ORG.md` was not present on main before this report, so this file creates the assigned artifact rather than replacing a prior one.
- Read Apple’s official enrollment, D-U-N-S, developer-app enrollment, transfer, role, renewal, access recovery, banking, and receiving-payment pages live.
- No browser sign-in, Apple Account access, D-U-N-S lookup, legal-entity registry check, account enrollment, app transfer, payment, or personal-ID verification was attempted. Those are outside the assigned research-only scope.
