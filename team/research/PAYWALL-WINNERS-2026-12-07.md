# Paywall winners — 2026-12-07

適用: pending T1207-0905-PAYWALL（1.12.0 再提出は T1207-0845-ASO-KEEP-AFFIRMATION と同時）。
読み取り専用調査。App Store Connect / RevenueCat / アプリ本体はこの文書では変更していない。
成田さんの思いつき（買い切りなし、入口は2か所、週額+月額など）は決定事項として扱わない。下の推奨は勝者の一次ソースだけを根拠にする。

計測時刻: 2026-12-07 09:04–09:13 JST（ライブ RC/ASC）。Finch の公式ヘルプ・ストア・キャプチャの再読は同日 09:15–09:25 JST（Asia/Tokyo）。

---

## 0. ルート原因（先にこれ）

**いま見えているペイウォールはプランが1つも出ていない。** 英語版は `Couldn't load plans. Check your connection and try again.` と `Reload plans`。日本語版はスピナーのまま止まっている（Reload ボタンは画面に出ていない）。価格・トライアル・プラン選択は UNMEASURED（表示されていない）。閉じるボタンは右上の `X`。フッターは Restore Purchases / 購入を復元、Terms / 利用規約、Privacy / プライバシー。見出しは古いアファメーションコピーのまま（EN: "Gentle words when you need them most" / Free: read, save and share affirmations / Premium: all 8 themes and 4 daily reminders。JA: 「あなたが一番つらいとき、そっと届く言葉」/ 無料：言葉の閲覧・保存・共有 / Premium：全8背景と1日4回のリマインダー）。ツインの価値は書かれていない。

出所: `/workspace/appstore-1.12.0-preview/onboarding-en-17-paywall.png` と `onboarding-ja-17-paywall.png`。MANIFEST.md によるとこれらは **App Store 提出スクショではなく**、Xcode Cloud のシミュレータ Maestro キャプチャ（run 47640474524 EN / 47640481754 JA、2026-12-07 08:51–08:55 JST に ASC から取り出したプレビューセット）。1.12.0（build 866）は WAITING_FOR_REVIEW。

### 分かっている原因

1. **このキャプチャ環境では StoreKit の商品が取れないのが第一候補。** シミュレータ Maestro で StoreKit Configuration もサンドボックス Apple ID も無いと、プランは空のままになる。1.11.3 時点の `SubscriptionManager.configure()` は起動引数に `UITESTING` / `-UITESTING` があると RevenueCat 初期化自体をスキップする（`/tmp/anicca-audit` の Daisuke134/anicca、当時 MARKETING_VERSION 1.11.3 / build 857。1.12.0 ソースの同一箇所は、この箱のチェックアウトが古いため UNMEASURED。コマンドコードが origin/main の 1.12.0 で確認すること）。
2. **本番の RevenueCat にも別の欠陥がある。** プロジェクト `projbb7b9d1b`（name: anicca）の `is_current` は `honne_default`（Honne の週/月/年、bundle `app.rork.hon-ne-honyaku-ai`）。Anicca 用 offering はどれも current ではない。1.11.3 のアプリは `PaywallOfferingSelection` で current が `ai.anicca.app.ios.*` 以外ならフォールバック `anicca_variant_b` を使う。フォールバックが 1.12.0 でも残っていて、実機で StoreKit が動けばプランは載るはず。TestFlight / サンドボックス実機での失敗は、この調査ではまだ証明できていない（オーナーは「いつも読み込み中」と言っているので、実機確認が受け入れ条件）。
3. **「RevenueCat が繋がっていない」は、鍵と通知については当たっていない。** 下記 §2。数字の食い違いは「接続切れ」より、指標の取り方（プロジェクト合算 vs アプリ別、MRR vs 28日売上）で説明できる。

### 先に直すこと（再提出の前）

TestFlight またはサンドボックス実機で、価格が表示されたペイウォールのスクリーンショットを取る。読み込み中・エラー画面は失敗。それが取れないうちは 1.12.0 を再提出しない。そのビルドでコピーとデザインも勝者どおりに直す。デベロッパーリジェクトと再提出は T1207-0845 と同時。

---

## 1. いまの設定（ライブ読み取り）

### 1.1 画面に出ているもの（上記キャプチャ）

| 要素 | EN | JA |
|---|---|---|
| プランカード / 価格 / トライアル / プラン切替 | なし（ロード失敗） | なし（スピナー） |
| CTA | Reload plans | なし（EN だけタイムアウト後に Reload） |
| 閉じる | 右上 X（ソフト） | 右上 X |
| フッター | Restore Purchases, Terms, Privacy | 購入を復元, 利用規約, プライバシー |
| コピー | 古いアファメーション | 古いアファメーション |

想定どおりロードできた場合のプラン構成は、1.11.3 ソースの `PaywallPlanDisplay` では annual（先頭・トライアル）+ weekly + lifetime。monthly は出さない、と書いてある。1.12.0 の同一ロジックは UNMEASURED。設定シート `SettingsSheet.swift` には `PaywallFlowContainer` 入口がある（1.11.3）。

### 1.2 RevenueCat（コネクタ、プロジェクト `projbb7b9d1b`）

アプリ: `app511ef26659` name anicca、bundle `ai.anicca.app.ios`。ASC API キー設定あり、subscription key 設定あり。`validate-app-credentials`: `app_store_connect_key` = valid、`app_store_subscriptions_key` = valid（in-app key テストも valid）。Vendor number は null。

公開 SDK キー: production の public API key がこのアプリに 1 本ある（id `apikeyd669994d9c`、作成 2025-11-15）。値はここに書かない。iOS は `Info.plist` の `REVENUECAT_API_KEY`（`INFOPLIST_KEY_REVENUECAT_API_KEY`）から読む。build 866 に焼き込まれたキーがこの production key と一致するかは UNMEASURED（コマンドコードが値を出さずに照合）。

`is_current` offering: **`honne_default`**（Honne SKU のみ）。Anicca 側の主な offering（いずれも is_current=false）:

| offering lookup_key | パッケージ（store id） | メモ |
|---|---|---|
| anicca_variant_b（アプリのフォールバック） | yearly.b, weekly.b, monthly.b, lifetime | 年額に 3 日トライアル（RC） |
| default_v2 | weekly.c, yearly.c（表示名 Annual 7-day trial） | yearly.c は ASC 上 7 日トライアル |
| anicca_iam_copy_20261101 | yearly.b（3日）, monthly.b, lifetime | |
| anicca_live_20261030 | yearly.b（3日）, monthly.b | |
| honne_default（current） | Honne weekly/monthly/yearly | Anicca アプリでは isUsableAnicca=false |

Anicca 商品は prefix `ai.anicca.app.ios.`。`isUsableAnicca` は「全部この prefix、かつ年か月がある」こと。

同一アカウントの他プロジェクトのアイコン URL に `ai.anicca.app.ios` が出るのはこのプロジェクトだけ。全 22 プロジェクトで `list-apps` を回したわけではないので、重複の完全否定は UNMEASURED（コマンドコードが残りを掃ける）。Honne / SleepRitual / DeskStretch / Micro Mood などは **同じ** `projbb7b9d1b` に入っている。

Webhook（active）: Railway Production → `https://anicca-proxy-production.up.railway.app/api/billing/webhook/revenuecat`（production、ほぼ全イベント）。

### 1.3 App Store Connect（`asc` CLI、アプリ 6755129214、読み取りのみ）

Bundle `ai.anicca.app.ios`。Server Notifications: **production と sandbox の両方とも RevenueCat の incoming webhook、Version = V2**。URL のトークンは書かない。streamlined purchasing = true。

サブスクリプショングループ（ASC + RC `list-app-subscription-groups`）:

| group | id | 商品と状態 |
|---|---|---|
| Anicca Premium | 21833082 | annual / monthly（旧）: DEVELOPER_REMOVED_FROM_SALE |
| Anicca Premium B | 22027036 | yearly.b, yearly.c, monthly.b, weekly.b, weekly.c, yearly.retention: すべて APPROVED |
| Pro Plan | 21914668 | product `Anicca`: MISSING_METADATA |

1.12.0 バージョンへの「添付」: 自動更新サブスクはアプリ単位のグループに属し、バージョンにファイル添付する型ではない。グループはアプリに存在する。特定グループバージョンが 1.12.0 審査に紐づくかは UNMEASURED。

有料アプリ契約・税務ステータス: UNMEASURED（`asc web agreements status` は Apple web セッションが無く失敗）。ただし Premium B の商品は APPROVED。

### 1.4 ライブ価格・トライアル（RC `get-product-store-state`、store_fetched_at 2026-12-07 09:04–09:05 JST / 00:04–00:05 UTC）

| store id | US | JP | トライアル（US+JP、2026-10-30〜） |
|---|---|---|---|
| ai.anicca.app.ios.yearly.b | $59.99 | ¥6,000 | 3 日無料 |
| ai.anicca.app.ios.yearly.c | $59.99 | ¥6,000 | 7 日無料（ASC レビューメモは「1.9.6 では出していない」） |
| ai.anicca.app.ios.monthly.b | $14.99 | ¥1,500 | なし |
| ai.anicca.app.ios.weekly.b | $7.99 | ¥1,300 | なし（RC 商品メタの P3D は ASC ライブと不一致。ASC を正とする） |
| ai.anicca.app.ios.weekly.c | $6.99 | ¥1,300 | なし |
| ai.anicca.app.ios.lifetime | $149.99 | ¥15,000 | なし（買い切り） |
| ai.anicca.app.ios.yearly.retention | $59.99（2026-11-01 以降、2026-11-30 読取） | ¥3,000（2026-12-01、同読取） | 今回の store_state は未再読取 |

`get-offering-prices` の JPY は monthly.b を ¥500 と返した（古い初期価格）。ライブ ASC は ¥1,500。価格の正本は store_state / ASC。

### 1.5 RevenueCat の数字 vs チームの数字

`get-overview-metrics`（projbb7b9d1b、USD、2026-12-07 09:11 JST）:

- MRR **$12.341**
- 有効サブスク **4**
- 有効トライアル **0**
- 直近 28 日の Revenue **$0**
- 直近 28 日の新規顧客 263、アクティブユーザー 317

これがチームが「Anicca $12.34」と書いていた数字のライブ値。2026-11-29 の社内メモは「MRR $16.47 = Anicca $12.34 / 4 subs + Honne $4.13 / 2 subs」。今日のプロジェクト Overview は $12.34 / 4 本で、Honne 分が載っていないか既に落ちている。

オーナーの RevenueCat アプリと合わない理由として、接続切れより次が先に立つ:

- **MRR（$12.34）と 28 日売上（$0）は別指標。** ダッシュボードで Revenue を見ると $0 に見える。
- このプロジェクトには Anicca 以外のアプリが入っている。プロジェクト合算とアプリフィルタで数字が変わる。
- 別プロジェクトのダッシュボードを見ている可能性。
- vendor number が RC 側で未設定。


---

## 2. 勝者比較（一次ソース、2025–2026）

ベンチ（カテゴリ全体）:

- RevenueCat State of Subscription Apps 2026: https://www.revenuecat.com/state-of-subscription-apps および 10 分要約 https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026
- Health & Fitness のトライアル戦略: mixed 59.1% / no trial 18.3% / pure trial 22.6%。トライアル長は 5–9 日が 54%、≤4 日が 29%。
- H&F 価格中央値: weekly $4.99、monthly $9.99、yearly $39.94（p75 yearly $59.99、p75 monthly $14.99、p75 weekly $6.99）。出典の技能まとめ: https://www.skillsdirectory.com/skills/theoutlines-state-of-subscription-apps-2026
- 全アプリの最頻価格: weekly $5、monthly $10、yearly $30。yearly 中央値は $31.60 → $34.80。
- トライアル長と更新: https://www.revenuecat.com/blog/growth/free-trial-length （週額は 5–9 日トライアル後の初回更新 65.9% vs トライアルなし 35.9%。年額はパターンが異なる）。
- Social & Lifestyle の価格中央値: この調査では表を取りきれず UNMEASURED。no-trial 比率は Lifestyle が高め（43.6%）。
- Adapty State of Paywalls 2026: https://adapty.io/state-of-paywalls/ および https://adapty.io/blog/high-performing-paywall-2026/ とベンチ https://adapty.io/state-of-in-app-subscriptions-report/
  - **後出しペイウォールでもサブスク売上の 38% が入るので、オンボーディングだけにしない。**
  - オンボーディング+トライアルの install-to-paid が最も高い（レポートにより 1.35–1.78%）。
  - US のペイウォール視聴→30 日支払の中央値 2.75%。H&F のトライアル→有料は US で 33.3%。
- Superwall「Design your trial」+ 終了リマインドページ: https://superwall.com/blog/two-paywall-trends-driving-arpu-gains/ （2025-10-09）

アプリ別（ストアの IAP リストは「ペイウォールに出しているプラン」と一致しないことがある。ライブの壁のスクショが無い項目はそう注記する）。

| | Anicca いま（設定 / 画面） | I am – Daily Affirmations | Motivation – Daily quotes | ThinkUp | Finch Plus | Rosebud | Replika US |
|---|---|---|---|---|---|---|---|
| 近い領域 | アファメーション + ツイン | アファメーション（同カテゴリの首位） | 名言 / 同一パブリッシャー Monkey Taps | アファメーション | セルフケアペット。ペイウォール UX の参照勝者（v13 オンボーディングの出典） | AI ジャーナル | AI コンパニオン |
| プラン構成（ストアに載っているもの） | 設定上は年+週+買い切り（1.11.3）。画面は未表示 | **月 + 年 + 買い切り。週額はリストに無い** | **週 + 月 + 年**（説明文に lifetime とあるが週が主） | **月 + 年 + 買い切り**。週額なし | 公式は **月 + 年 + Family（年）**。買い切りなし。週額なし。壁の本体は月か年を選ぶ | **月 + 年** | **月 + 年**（+ Platinum）。週額は US リストに無い（JP に Ultra Weekly） |
| US 価格 | 月 $14.99 / 年 $59.99 / 週 $6.99–$7.99 / 買い切り $149.99 | 月 $9.99 と $14.99、年 $47.99 / $59.99 / $69.99、買い切り **$19.99**（App Store リスト）。Adapty ライブラリは買い切り $89.99 とも。ライブ壁は UNMEASURED | 週 $3.99、月 $4.99 / $9.99 / $14.99、年 $11.99–$47.99。3 日トライアル後 $19.99/年あり | 公式説明: 月 $7.99、年 $39.99、買い切り $99.99。リストに $79.99 買い切り、$12.99、3 か月 $14.99 | **公式ヘルプ（2026-11-23）: 年 $69.99、月 $9.99、Family $119.99/年。** ストア IAP は Finch Plus $5.99–$69.99 の複数SKU + Guardian $7.99（期間はリストに無し）。買い切り商品名は無し | Bloom $12.99/月 または $107.99/年（2026 記事） | 月 $7.99 と $14.99、年 $49.99 と $69.99、Platinum $89.99 |
| JP 価格 | 月 ¥1,500 / 年 ¥6,000 / 週 ¥1,300 / 買い切り ¥15,000 | リストに月 ¥1,500、年 ¥2,100 / ¥6,000 など（2026-11-30 スクレイプ） | 年 ¥3,990 ほか | 月 ¥850、年 ¥4,300、買い切り ¥15,000 / ¥13,000 | 2026-11-30 ストアリスト: ¥1,500 / ¥4,400 / ¥5,000 / ¥6,000 / ¥7,000 / ¥9,000 / ¥11,000 / ¥250。公式 JP 価格のヘルプ記載は UNMEASURED（ヘルプは USD のみ） | UNMEASURED | 月 ¥850 / ¥1,650、年 ¥4,300–¥9,990、Ultra Weekly ¥1,350 |
| トライアル | yearly.b は 3 日、yearly.c は 7 日、月・週はなし。画面には出ていない | 一部の年額に **3 日** | 一部の年額に **3 日** | ストア説明: **1 週間** | **オンボーディング壁は 7 日無料**（キャプチャと Marvlous 2026-11）。年額 SKU に 7 日、月額 SKU に 3 日という店頭読みもある（apppricer 2026-12-05）。これとは別に、利用 3 日後の「Plus Preview」は自動付与・終了時に課金なし・解約不要（ヘルプ 2025-07-23） | **7 日**（記事） | **なし**（The Eliza Report、2026-09-27） |
| 置き場所 | オンボーディング最終 + Settings（1.11.3）。今回の画面はオンボーディング | 無料ベースあり → ソフト。置場の一次スクショは UNMEASURED | 同上 UNMEASURED | 無料で 3 本まで録音、Premium へ。置場 UNMEASURED | **2か所が公式・キャプチャで確認済み。** (1) オンボーディングのスタータープランの直後に 4 画面の壁。(2) ホーム左上メニュー → 青い Finch Plus バナー → 月/年を選ぶ（公式 How to Subscribe、2025-09-22）。途中の機能アップセルは「Subscribe to PLUS / Maybe later」（Marvlous 2026-11） | トライアルあり。置場 UNMEASURED | 無料チャット + 有料。ソフト |
| コピー / 見た目 | 古いアファメーション文。クリーム地+セリフは v13 に近いが中身が古い | Adapty ライブラリに壁あり（特徴とプラン） | Adapty ライブラリあり | 説明文に月/年/買い切りを明記 | **アプリの他画面と同じ鳥・緑の CTA・白/クリーム地。** 4 画面（無料宣言 → 終了2日前のリマインド → 期間限定割引 → 今日/5日目/7日目のタイムラインと年額）。詳細は下の Finch 節 | UNMEASURED | アプリ内のみに価格 |


### Finch の現行ペイウォール（プラン・価格・トライアル・デザイン）

一次ソースと、2026-12-06 の実機/公開画面キャプチャ（`/workspace/v13-audit/finch/paywall-plus-intro.png`、スタータープランは `onboarding-starter-plan.png`）。Anicca の v13 オンボーディングはこの流れを既に参照している。

**公式に出しているプランと価格**（Finch Plus Pricing、更新 2026-11-23 16:03）https://help.finchcare.com/hc/en-us/articles/38755205001869-Finch-Plus-Pricing

- Yearly: **$69.99 USD**
- Monthly: **$9.99 USD**
- Family Plan: **$119.99 USD/year**
- コア機能は無料のまま、とヘルプに明記。公式ページに買い切り（lifetime）は無い。週額も無い。


JP ストアリスト（2026-11-30 自社スクレイプ）: ¥1,500 / ¥4,400 / ¥5,000 / ¥6,000 / ¥7,000 / ¥9,000 / ¥11,000 / ¥250。どれが月でどれが年かはヘルプに JP 表記が無く UNMEASURED。¥1,500 と ¥6,000 は Anicca の現行月/年と一致する行がある。

**トライアルは2種類で、言葉が違う**（混ぜない）:

1. **オンボーディングの有料トライアル（7日）** — 壁のコピーが "try Finch Plus for 7 days free"。終了後に年額へ課金される、通常のイントロオファー。解約しないと続く。Play の表記も "7-day trial, then $69.99/year"（illuminationdevelopment.com が 2026-10-29 に再読）。
2. **Plus Preview** — 利用開始から 3 日後に自動で Plus を期間限定プレゼント。終了時に課金されない。解約操作も不要。https://help.finchcare.com/hc/en-us/articles/38087066022285-Finch-Plus-Preview-Explained （更新 2025-07-23）。プレビューの日数は「limited time」としか書かれておらず UNMEASURED。

**置き場所（公式 + キャプチャ）:**

- オンボーディング: スタータープラン（鳥 + クリームの目標カード + 緑の "Let's do it!"）の直後に、4 画面の Plus 壁（Revyl/社内対応 s34–37、Marvlous は 2026-11 に iPhone で再キャプチャ）。
- いつでも: ホーム左上のメニュー → 青い Finch Plus バナー → **monthly or yearly** を選んでストア決済。https://help.finchcare.com/hc/en-us/articles/37780175015693-How-to-Subscribe-to-Finch-Plus （更新 2025-09-22）。
- 機能の途中: カスタム目標やアプリアイコンなどで Plus シート（"Try for $0.00" / "Subscribe to PLUS" / "Maybe later"）。Marvlous、2026-11。

**デザイン（画面1は当方キャプチャで確認。2–4は Marvlous 2026-11 と gosu.team の分解）:**

1. 「Finch is free to use」。見出し "But we'd love for you to try Finch Plus for **7 days free** too!"（"7 days free" はオレンジ）。中央に赤いハートを抱く同じ鳥。下に全幅の緑ボタン "See my FREE offer"。この画面に価格もプラン切替も、閉じる X も無い（当方 `paywall-plus-intro.png`）。
2. "We'll send a reminder 2 days before your trial ends" / "Free to cancel anytime" / "Loved by 45M+ users"。CTA は再び "See my FREE offer"。
3. 期間限定の割引（キャプチャにより 40–55% off）。"One-time offer"。Editors' Choice のバッジ。季節衣装の鳥。CTA "See FREE offer details"。
4. 課金タイムライン: Today（すぐ使える）/ Day 5（リマインド）/ Day 7（課金日を日付で表示）。年額の定価を取り消し線、割引後の年額。CTA "Start my free trial now"。テキストリンク "Skip this one-time offer"。退出でオファー終了の注意。年額はここで初めて出る。

見た目の原則: オンボーディングと同じ鳥、同じ緑の丸角ボタン、白またはクリーム地。別デザインの課金ページを差し込まない。価格は最終画面。最初の画面は「無料のまま使える」と「7日無料」だけ。

出典（Finch）: 上記ヘルプ 3 本、US ストア https://apps.apple.com/us/app/finch-self-care-pet/id1528595748 、https://apppricer.com/app/1528595748 （2026-12-05）、https://www.marvlous.com/ios/finch （2026-11）、https://gosu.team/ux-inspiration/finch-paywall/ 、https://adapty.io/paywall-library/finch/ （最終確認 2026-11-08）、https://illuminationdevelopment.com/costs/is-finch-free （2026-10-29）。

出典:

- I am US ストア（id 874656917）: https://apps.apple.com/us/app/i-am-daily-affirmations/id874656917 （IAP: 1 year $59.99、1 month $14.99、他年額、$19.99 Lifetime）
- I am 価格の再読: https://apppricer.com/app/874656917 （2026-11-29）、https://appslupa.com/app/i-am-daily-affirmations/id874656917 （2026-12-04、3 日トライアル後 $47.99/年）
- I am は週額なし: https://www.manaiapp.com/compare/calm-vs-i-am-vs-manai-vs-reveri/weekly-subscription （2026-10-09）
- I am / Motivation の壁は Adapty: https://adapty.io/paywall-library/i-am-daily-affirmations/ https://adapty.io/paywall-library/motivation/
- Motivation US ストア（id 876080126）: https://apps.apple.com/us/app/motivation-daily-quotes/id876080126
- Motivation プラン: https://appslupa.com/app/motivation-daily-quotes/id876080126 （2026-12-06、週 $3.99、3 日トライアル後 $19.99/年）
- Finch 公式: https://help.finchcare.com/hc/en-us/articles/38755205001869-Finch-Plus-Pricing
- Rosebud: https://apppricer.com/app/6451135127 および記事（Bloom $12.99 / $107.99、7 日）
- Replika US ストア: https://apps.apple.com/us/app/replika-ai-companion-chat/id1158555867 ；価格の読み方: https://elizareport.com/apps/replika/ （2026-09-27、トライアルなし）
- 自社 2026-11-30 ストアスクレイプ: `team/research/data/anicca-pricing-2026-11-30/competitor-iap-2026-11-30.json`

---

## 3. 推奨（勝者だけ。適用: pending T1207-0905-PAYWALL）

寄せ方を役割で分ける（混ざる決め方をしない）:

- **壁の流れ・見た目・置き場所・トライアルの出し方は Finch**（ペイウォール UX の参照勝者。v13 オンボーディングが既にこの順。公式ヘルプと 2026-11/12 の画面がある）。
- **アファメーション市場の価格帯は I am**（同カテゴリの首位。いまの ASC 月 $14.99 / 年 $59.99 が I am の "1 month" / "1 year" と一致）。Finch 公式の $9.99 / $69.99 への値下げは、壁が載ってからテストする（初回出荷で価格表を動かさない）。
- 置き場所の「オンボーディングだけにしない」は Adapty 2026 と、Finch 公式のメニュー入口の両方。

### プラン構成

**月額 + 年額。年額を先頭・デフォルト。最初の壁に週額も買い切りも出さない。**

理由（Finch の現行）: 公式ヘルプは Yearly / Monthly / Family だけ。買い切りも週額も公式価格に無い。購読の手順は「monthly or yearly を選ぶ」。オンボーディング 4 画面目に出るのは年額。apppricer の第三者内訳も買い切り 0%。I am と ThinkUp は買い切り SKU をストアに置いているが、I am の $19.99 がライブの壁に出ているかは UNMEASURED。Finch をプランの出典にする（「買い切りなし」は成田さんの希望ではなく、Finch 公式の構成）。Family（$119.99/年）は Finch の 3 本目だが、オンボーディング壁には出ていない。Anicca は初回壁を月+年にし、Family 相当は後続。lifetime / weekly SKU は ASC から消さず、壁に出さない。

使う SKU（すでに APPROVED）:

- 年額: `ai.anicca.app.ios.yearly.b` または、7 日トライアルを Finch に合わせるなら `yearly.c`（ASC 上 7 日がライブ）。**初回は Finch に合わせて年額 7 日を出す。** yearly.c のレビューメモは旧版向けなので、今回の壁で使う旨を審査メモに書く。yearly.b の 3 日だけに落とすのは I am 寄せで、Finch の現行壁（7日）とは違う。
- 月額: `ai.anicca.app.ios.monthly.b`

current offering を Anicca 用にする。初回のパッケージは `yearly.c`（7 日）+ `monthly.b`（Honne SKU も lifetime/weekly も混ぜない）。`anicca_variant_b` は週額と買い切りが残っているので、そのままだと 1.11.3 の年+週+買い切り表示に戻る。`honne_default` をプロジェクト current のままにしない（Honne は自分の current を持つ別プロジェクトにするか、Anicca アプリは明示的に Anicca offering だけを取る）。

### 価格

- US: 月 **$14.99**、年 **$59.99**（I am の "1 month" / "1 year"、かついまの ASC）。年額は H&F p75 と同じ。
- JP: 月 **¥1,500**、年 **¥6,000**（いまの ASC。I am JP リストにもこの水準がある）。
- 買い切り SKU（`lifetime` $149.99 / ¥15,000）は ASC に残し、**最初の壁には出さない**（Finch 公式に買い切りが無い）。I am / ThinkUp のライブ壁に買い切りが出ていて価格が確認できたときだけ、後続テストで検討する。いまは価格も変えない。

### トライアル

年額に **7 日無料**（Finch オンボーディング壁の現行コピー "7 days free"、ThinkUp / Rosebud も 1 週間、H&F では 5–9 日が最多の 54%）。月額には付けない（Finch の公式壁は年額トライアルが主。月の 3 日は店頭分類のみで、公式ヘルプの本体価格には書いていない）。CTA は適格時だけ Finch にならい "Start your 7-day free trial" / 「7日間無料で始める」。不適格なら通常の購入 CTA。

Finch の「3 日後 Plus Preview（課金なし・解約不要）」は、有料トライアルとは別物。初回出荷ではコピーしない（期間が公式に不明、実装も別系統）。年額の StoreKit イントロを 7 日にする。

### 置き場所と頻度

Finch が実際にやっていること（公式 + キャプチャ）に合わせる:

- **オンボーディングの最後（スターター/要約の次）に 4 画面の壁を出す。** 1: 無料のままでも使える + 7 日無料。2: 終了 2 日前にリマインドする、いつでも解約できる。3: 期間限定のオファー。4: 今日 / 5 日目 / 7 日目のタイムラインと年額、無料トライアル開始。Adapty 2026 でもオンボーディングが最もコンバートする。
- **ホームのメニュー（設定）から、未課金ユーザーが Plus / 購読に戻れる。** Finch 公式: 左上メニュー → Plus バナー → 月または年。Adapty: 後出しでも売上の 38%。1.11.3 の Settings の `PaywallFlowContainer` を 1.12.0 で残し、実機で開けることを証明する。
- 閉じ方は Finch にならい、最終画面に分かりやすいスキップ（"Skip this offer" / 「今回はスキップ」）。最初の画面だけで X が無く進めないと、gosu が指摘した「出口が無い」状態になるので、スキップは残す。I am / Finch は無料ベースがあるので、ソフトが先。ハード vs ソフトの A/B は壁が載ってから（Adapty / Superwall）。
- 見た目は v13 の他画面と同じマスコット、同じクリーム/白地、同じ緑の丸角 CTA。課金だけ別デザインにしない（Finch がスタータープランと壁で同じ鳥・同じ緑ボタンにしている）。古い「8 themes / 4 reminders」は使わない。価格は最終画面で、ストアのライブ価格をそのまま出す。

### コピー（初稿。トーンは v13、中身はツイン）

Finch の型で、中身だけツインにする（文面をそのまま翻訳コピーしない）:

1. EN: "Anicca is free to use" / "Try your twin for 7 days free"。JA: 「アニッチャは無料で使えます」 / 「ツインを7日間無料で試す」。
2. 終了 2 日前に知らせる、いつでも解約できる。
3. 期間限定のオファー（出す割引が StoreKit の実際のオファーと一致する場合だけ。無いのに 50% OFF と書かない）。
4. タイムライン（今日 / 5 日目の知らせ / 7 日目に課金）と年額、CTA "Start your 7-day free trial"。月額は「他のプラン」または設定のプラン選択で出す（Finch もオンボーディング最終画面は年額が主、メニューで月/年を選ぶ）。

特典の説明は「8 背景・リマインダー」ではなく、オンボーディングと同じ約束（ツインが睡眠・朝・対処を覚え、いつでも話せる）。確定文面はコマンドコードが v13 の他画面と並べて揃える。フッターは Restore / Terms / Privacy を残す。

### ツール（勝者が使っているもの）

- I am と Motivation の壁は **Adapty** ライブラリに載っている。
- 実験とマルチページの型は **Superwall**（上記ブログ。SDK を RevenueCat の横に足すのは後続でよい。最初はプランが載ること）。
- すでに入っているのは **RevenueCat SDK + 自前 PaywallVariantBView**。RevenueCat Paywalls V2 テンプレートもあるが、見た目を v13 に揃えるなら自前を直すか、V2 を v13 トークンで組む。
- オープンなエージェント向け: Superwall / RevenueCat のスキルと `rc` CLI、Rork の `asc` CLI（この箱にどちらもある。`rc` の対話ログインは未設定、コネクタと `asc` プロファイル `main` で読んだ）。

最初の出荷で Adapty や Superwall に乗り換える必要はない。鍵も通知も RC で通っている。直すのは current offering、プランのロード、コピーとデザイン、実機証明。

### 監視（購入と売上がずれないように）

勝者と RC / Apple の標準:

1. **App Store Server Notifications V2 を RevenueCat に向ける** — 本番・サンドボックスとも既に V2 で RC を指している。再提出後も `asc apps view` でホストと Version=V2 だけ確認（URL トークンはコミットしない）。
2. **subscription / in-app key を RC に入れる** — いま valid。定期的に `validate-app-credentials`。
3. **RC Charts / Overview をアプリ `anicca` でフィルタ**して見る。プロジェクト合算を Anicca の MRR と呼ばない。
4. **RC webhook** は既に Railway へ active。配信失敗をダッシュボードで見る。
5. **日次で RC MRR / 28 日売上と ASC 売上を突き合わせる。** いま 28 日売上 $0 で MRR $12.34 なのは説明が要る（更新が無かった、年間の按分だけ、など）。vendor number が RC で null なので、必要な場合は設定する。
6. 公開 SDK キーは production の Anicca アプリ用だけをビルドに焼く。値はリポジトリに書かない。

---

## 4. 受け入れ（T1207-0905-PAYWALL）

失敗になるもの: 読み込み中、`Couldn't load plans`、価格の無い画面、シミュレータで StoreKit 無しのキャプチャ。

成功:

1. サンドボックスまたは TestFlight 実機のスクショで、**価格が見える最終画面**があること（年 $59.99 または JP ¥6,000。月 $14.99 / ¥1,500 は同じ壁かメニューのプラン選択で見える）。7 日トライアルの文言がある。読み込み中・エラーは失敗。
2. 同じビルドで、オンボーディング末（Finch 型 4 画面の最後に価格）と、設定/メニューの Plus 入口の両方から壁が開く。
3. コピーがツイン価値で、v13 の他画面（マスコット、緑 CTA、クリーム/白地）と見た目が揃っている。古いアファメーション特典文が残っていない。
4. RevenueCat offering JSON（current が Anicca 用、パッケージが yearly.c + monthly.b、Honne / weekly / lifetime SKU が混ざらない）。
5. ASC 価格の読み戻し（US/JP、yearly.c の 7 日トライアルがライブであること）。
6. そのビルドを T1207-0845（名前・キーワード・スクショ4の氏名除去）と一緒に再提出。

ローカル 1.11.3 チェックアウトを 1.12.0 と取り違えないこと。作業は Daisuke134/anicca の 1.12.0 ソースで。
