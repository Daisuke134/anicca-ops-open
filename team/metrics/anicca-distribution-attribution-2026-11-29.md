# Anicca 配信のお金判定（クリック→インストール→課金）

- 作成: 2026-11-29 20:11 JST（Anicca Marketer、読み取り専用）
- 対象期間: 2026-11-01 00:00 JST 〜 2026-11-29 20:11 JST（PostHog は UTC `2026-10-31 15:00:00` 以降）
- きっかけ: 成田さん「指標を測って改善しているか。お金になっていなければ意味がない」
- ルール: 推定しない。分からないものは unknown。インストールは App Store Connect の初回ダウンロード（type 1/1F/1T/F1）だけを指し、RevenueCat の New Customers はインストールと呼ばない（`team/METRICS-TRUTH.md`）。

## 判定（結論）

Tumblr dailyanicca（2026-11-12 以降ほぼ毎日1本、実投稿は 11/01 からも含む）は、**人の App Store クリック 0、投稿ノートほぼ 0、チャネル帰属のインストール unknown、帰属の新規有料 0、帰属売上 $0**。配信としてお金になっていない。

クリック計測自体は既にある。これまで Marketer 側で日次の改善ループに使っていなかった。

## 1. クリック（`/go/anicca?ct=`）

計測は存在する。

- 実装: `Daisuke134/anicca-products` の `apps/landing/netlify/functions/_lib/marketing-go.js`（commit 8d2b790ed）。2026-11-01 16:25 JST 以降、人間は PostHog イベント `app_store_click`（`traffic_class=human`）、それ以外は `app_store_click_nonhuman`。リダイレクトは 302 → `apps.apple.com/app/id6755129214?ct=…`。出典: `team/metrics/attribution/go-human-clicks.md`。
- 本ランの集計: PostHog MCP `execute-sql`、org `anicca`、project 327882、イベント `app_store_click%` かつ `properties.source='web_redirect'`、時刻 `timestamp >= '2026-10-31 15:00:00'`。読み取り 2026-11-29 20:1x JST。

2026-11-01 16:25 JST より前の行は IP/UA がなく、`traffic_class` が空（`prefix_unclassified`）。人間クリックには数えない。

### `tumblr_*` と `*_bio`（人間クリック）

| ct | human | bot | own/test | unclassified（修正前） | 備考 |
|---|---:|---:|---:|---:|---|
| tumblr_dailyanicca_bio | 0 | 0 | 0 | 3 | 3件は UTC 2026-10-31（分類導入前）。導入後は 0 |
| tumblr_dailyanicca_YYYYMMDD（日次投稿の ct） | 0 | 0 | 0 | 0 | 期間中イベント自体が 0。リンクあり投稿も含む |
| tumblr_test | 0 | 1 | 0 | 0 | テスト。2026-11-06 |
| instagram_monk.mujo_bio | 10 | 14 | 2 | 0 | bio では最多の人間クリック |
| instagram_anicca.en_bio | 4 | 11 | 0 | 10 | |
| instagram_anicca.app_bio | 4 | 4 | 0 | 0 | |
| instagram_anicca.jp.videos_bio | 2 | 8 | 0 | 8 | |
| instagram_ani.cca1234_bio | 1 | 1 | 0 | 14 | |
| instagram_anicca.ios.jp_bio | 0 | 1 | 0 | 9 | |
| bluesky_anicca-affirm_bio | 3 | 0 | 0 | 3 | |
| bluesky_aniccaapp_bio | 1 | 0 | 0 | 3 | |
| youtube_aniccaffirmations_bio | 3 | 2 | 0 | 0 | |
| youtube_anicca-ai_bio | 0 | 1 | 0 | 5 | |
| mastodon_aniccaapp_bio | 1 | 1 | 0 | 41 | |
| mastodon_anicca_affirm_bio | 0 | 192 | 0 | 24 | bot が多い。人間 0 |
| tiktok_anicca.jp_bio | 0 | 0 | 0 | 1 | |
| tiktok_aniccaen2_bio | 0 | 0 | 0 | 1 | |

日次投稿の `ct=tumblr_dailyanicca_YYYYMMDD` は、リンクを付けた日（少なくとも 11/12, 11/13, 11/14, 11/16, 11/20, 11/22, 11/25, 11/27, 11/28, 11/29。出典: `marketing/POST-LOG.csv`）でも PostHog に 1 件も無い。リンクなし実験（11/15, 11/21, 11/23, 11/24）だけの問題ではない。

### チャネル合計（同じクエリ、`ct` の接頭辞で集計）

| チャネル | human | bot | own/test | unclassified | raw |
|---|---:|---:|---:|---:|---:|
| X（主に @diceai0 の ct） | 263 | 538 | 2 | 0 | 803 |
| Instagram | 21 | 39 | 2 | 41 | 103 |
| YouTube | 6 | 6 | 0 | 5 | 17 |
| UGC | 4 | 7 | 0 | 0 | 11 |
| Bluesky | 4 | 0 | 0 | 6 | 10 |
| Mastodon | 1 | 193 | 0 | 65 | 259 |
| TikTok | 1 | 2 | 0 | 2 | 5 |
| LinkedIn | 1 | 1 | 0 | 0 | 2 |
| Tumblr | 0 | 1 | 0 | 3 | 4 |
| テスト/内部 | 2 | 8 | 9 | 5 | 24 |
| その他 | 1 | 2 | 1 | 0 | 4 |

人間クリックが最も多い単一 ct は `x-diceai0-connect-ja-1128`（human 37 / bot 10）。投稿: https://x.com/diceai0/status/2126454311328600193 （`marketing/POST-LOG.csv`、2026-11-28。Follows https://x.com/diceai0/status/2116311371772289130）。

`team/metrics/anicca-ct-taps.csv` には tumblr / bio の ct が入っておらず、この判定の一次ソースには使わない。

追加のクリック計測は不要。欠けているのはインストールへの ct 引き継ぎ（後述）。

## 2. Tumblr エンゲージメント（dailyanicca）

- 出典: 公開 Tumblr API `https://dailyanicca.tumblr.com/api/read/json?num=50`、本ラン 2026-11-29 20:1x JST。ブログ名 `dailyanicca`。bio 文面に `https://aniccaai.com/go/anicca?ct=tumblr_dailyanicca_bio` あり。
- 公開投稿 21 本（`posts-total` 21）。ノート合計 1。ノートが 1 なのは最初の投稿だけ（id 832006741120172032、2026-10-31 16:17 GMT、https://www.tumblr.com/dailyanicca/832006741120172032）。残り 20 本はノート 0。リブログ元のある投稿は 0。
- 閲覧数: unknown（公開面に view 指標なし。`accounts-snapshot-2026-11-29.json` も「tumblr RSS (no view metric public)」）。

## 3. 売上・購読（RevenueCat、Anicca `projbb7b9d1b`）

本ランで RevenueCat MCP を直接読んだ（2026-11-29 20:0x–20:1x JST）。

| 指標 | 値 | 出典 |
|---|---|---|
| 有料購読（ストック） | 4 | `get-overview-metrics` |
| 体験中（ストック） | 0 | 同上 |
| MRR（ストック） | $12.34 | 同上（28日表示だが有料残の正規化値） |
| 売上 2026-11-01–11-29 | $0 | `get-revenue-metric`（gross `revenue`）。overview の直近28日売上も $0 |
| 新規体験 2026-11-01–11-29 | 毎日 0、合計 0 | `get-chart-data` `trials_new` resolution=day |
| 新規有料購読 2026-11-01–11-29 | 毎日 0、合計 0（Direct / Trial conversion / Intro / Resub / Product change いずれも 0） | `get-chart-data` `actives_new` resolution=day |
| 新規顧客（RC、インストールではない） | 合計 268（11/29 は incomplete）。直近28日 overview は 290 | `get-chart-data` `customers_new` / overview |
| 有料の attribution_source / campaign | 新規有料が 0 のため帰属先なし。セグメント次元は Apple Search Ads と Organic のみで、`ct=` は乗らない | `get-chart-options-schema` + `actives_new` segment=`attribution_source` |

MRR チャート（`get-chart-data` `mrr`、day、2026-10-01–11-29）: 2026-10-01 から 2026-11-27 まで $20.34、2026-11-28 に $12.34 へ減少（有料が1件減）。11月の新規有料は 0 なので、残っている 4 件は11月より前から続いている購読。11月の売上 $0 は、この期間に課金トランザクションが無かった、という意味（MRR はストックであり入金ではない）。

RC New Customers の日次（UTC、チャート値。インストールではない。11/06–11/08 は RC 注記どおり App Review / シミュレータ QA / サーバ UUID の可能性があり、ASC 初回DLは 0）:

`11/01 2, 11/02 3, 11/03–11/05 0, 11/06 20, 11/07 26, 11/08 2, 11/09 1, 11/10 2, 11/11 3, 11/12 11, 11/13 2, 11/14 18, 11/15 22, 11/16 7, 11/17 4, 11/18 0, 11/19 10, 11/20 0, 11/21 2, 11/22 20, 11/23 11, 11/24 3, 11/25 29, 11/26 35, 11/27 18, 11/28 10, 11/29 7 (incomplete)` 合計 268。

PostHog のアプリイベント（同じ期間）: `Application Installed` 2人、`Application Opened` 12件 / 5人。`paywall_viewed` / `paywall_purchased` は 0。`METRICS-TRUTH.md`（2026-11-13 17:20 JST）どおり、現行バージョンは PostHog を送っておらず、インストール計測には使えない。インストールイベントに ct は付いていない。

## 4. インストール（ASC 初回DL）

定義: App Store Connect Sales SUMMARY の product type 1/1F/1T/F1。出典スクリプト: `team/scripts/tracking/ios_daily.py`。データ: `team/metrics/ios-daily.csv`（Anicca 行の最終 read_at は 2026-11-29 15:3x JST）。

`ASC: Daily Affirmations - Anicca` の `asc_downloads`（11月、ファイルに行がある日だけ）:

| 日付（Apple 日次） | 初回DL | 行の有無 |
|---|---:|---|
| 11/03, 11/04, 11/05, 11/07, 11/08, 11/10, 11/12, 11/13, 11/14, 11/18–11/21, 11/27 | 0 | あり |
| 11/09 | 1 | あり |
| 11/11 | 1 | あり |
| 11/22 | 2 | あり |
| 11/24 | 3 | あり |
| 11/25 | 2 | あり |
| 11/26 | 1 | あり |
| 11/01, 11/02, 11/06, 11/15, 11/16, 11/17, 11/23, 11/28, 11/29 | unknown | **このファイルに行がない**（未公開または未バックフィル） |

行がある日の合計は **10**。これを期間全体の合計とは呼ばない（欠けた日がある）。

別ファイル `team/metrics/attribution/e2e-2026-11-29.csv` には、ios-daily に行がない日の `new_downloads` も入っている（11/15=1, 11/16=2, 11/23=2）。定義を本ランで Sales API に再照会して突き合わせていないので、こちらを足し込んだ「15」は採用しない。チャネル別の内訳はどのファイルにも無い。

財務レター 2026-11-29 の「11/27 Anicca 7件（無料DL含む）」は type が初回DLに限定されていない。ios-daily の 11/27 初回DLは 0、e2e は再DL 1。初回DLとして 7 は使わない。

**チャネル別インストールはすべて unknown**（初回DLに ct / キャンペーンが付いていない）。

## 5. チャネル別: クリック → インストール → 有料

期間: 2026-11-01 〜 本ラン。有料・売上は Anicca 全体でも新規 0 / $0。

| チャネル | 人間クリック | インストール（帰属） | 新規有料（帰属） | 売上（帰属） |
|---|---:|---|---|---|
| Tumblr dailyanicca（投稿 + bio） | 0 | unknown | 0（全体が 0） | $0（全体が $0） |
| Bluesky bio | 4 | unknown | 0 | $0 |
| Mastodon bio | 1 | unknown | 0 | $0 |
| X @diceai0 | 263 | unknown | 0 | $0 |
| Instagram bio | 21 | unknown | 0 | $0 |
| YouTube | 6 | unknown | 0 | $0 |
| その他（UGC / TikTok / LinkedIn 等） | 11 前後（テスト除外） | unknown | 0 | $0 |

既存の有料 4件 / MRR $12.34 は、11月の配信（Tumblr 含む）に帰属できない。

## 6. 次に変えること（本ランでは投稿もルーチン変更もしない）

1. **Tumblr の毎日投稿は最小まで落とす。** 人のクリック 0、ノートほぼ 0、お金 0。bio の `ct=tumblr_dailyanicca_bio` は残してよいが、02:00/14:00 の毎日ループをここに使い続ける理由はない。
2. **その時間は、既に勝っている X @diceai0 の JA connect 型に寄せる。** 一次勝者: https://x.com/diceai0/status/2126454311328600193 （`ct=x-diceai0-connect-ja-1128`、本ラン人間クリック 37、期間中最多）。型の元: https://x.com/diceai0/status/2116311371772289130 （POST-LOG の Follows）。投稿の owner は X Operator。Marketer が @diceai0 に二重投稿してはいけない。Marketer 側は毎日枠を止め、必要なら X 側の計測（タップ→初回DL）を渡す。
3. 注意: この勝者でもインストール帰属は unknown、11月の新規有料は 0。次の金のボトルネックは「もっと Tumblr を書くこと」ではなく、**タップ→初回DL→体験/有料**。最小の計測追加は (a) 現行アプリで初回起動に `ct` を残す（または RevenueCat の subscriber attribute / Apple campaign）、(b) 現行バージョンで止まっている PostHog アプリイベントを直す、のどちらを製品側が先にやるか。クリックログの新設は不要。

X の人間クリック 263 も、今のところ課金 $0 には繋がっていない。それでも ROI の比較では Tumblr（0）より X connect-ja が唯一、再現されたタップ勝者である。
