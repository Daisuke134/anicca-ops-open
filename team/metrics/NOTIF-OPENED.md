# NOTIF-OPENED: PostHog notification_opened / notification_received baseline (T1206-2145)

Fo / 2026-12-06 21:4x JST / PostHog project 327882 (Anicca, us.posthog.com) / window: last 24h (2026-12-05 21:40 → 2026-12-06 21:40 JST)

## 測定結果 (結論)
**notification_opened と notification_received は存在しない (過去24hでも全期間でも 0 件)。** これが測定結果そのもの。iOSクライアントがAPNSの受領もタップ開封もPostHogに送っていない = この2イベントが未計装。`notification_sent` のみ存在する。

## 生の数値 (HOGQL API実測 2026-12-06 21:40 JST)
クエリ:
```sql
SELECT event, count() AS n, countDistinct(person_id) AS persons, min(timestamp), max(timestamp)
FROM events
WHERE event IN ('notification_opened','notification_received','notification_sent')
  AND timestamp >= now() - interval 24 hour
GROUP BY event ORDER BY event
```
| window | event | 件数 | distinct persons | 期間 |
|---|---|---|---|---|
| 24h | notification_sent | 115 | 56 | 2026-12-05T13:00Z → 2026-12-06T12:00Z |
| 24h | notification_opened | 0 (イベント未存在) | — | — |
| 24h | notification_received | 0 (イベント未存在) | — | — |
| 全期間 (2026-11-30〜) | notification_sent | 708 | 71 | 同上〜 |
| 全期間 | notification_opened / received | 0 / 0 (未存在) | — | — |

- 同24hの全イベント合計: 250 → notification_sentが実質すべて。
- `$app_version` プロパティが通知イベントに付いていないため「1.11.5限定」のフィルタは不可能 (注記: バージョンタグ未計装もデータギャップ)。
- per install は distinct person_id での近似のみ可 (56人/24h, 71人/全期間)。

## 比率
opened/received 比率は定義不能 (分母0)。ベースラインは「開封・受領がゼロ」から始まる。

## ベンチマーク (引用つき)
Airship「Mobile App Push Notification Benchmarks 2026」 (https://www.airship.com/resources/mobile-app-push-notification-benchmarks-2026/): ダイレクト開封率は業界で **18%〜65%** のレンジ、高いケースで334%超 (月次ダイレクト開封率の12ヶ月平均、報告書PDFの公開スニペット値。フルデータは同ページのゲート付きPDF)。全数値の取得日は2026-12-06 (検索インデックス+ページ実読、ページはマーケゲートで数字は公開スニペットのみ)。

## 次アクション (提案)
1. iOSアプリに計装追加: `notification_received` (Notification Service Extensionで受領時に送信) と `notification_opened` (UNUserNotificationCenterDelegate willPresent/didReceiveで送信)。APNSのdelivery receiptはクライアント側でしか取れないため受領は近似になる点も注記。
2. 全PostHogイベントに `$app_version` を付与。
3. 送信のみ計測の現状では、Airshipベンチ(18%〜65%)との比較は不能。計装後、1週間分で比較する。

## 証跡・認証連鎖
- 読み取りキー: macmini-home-.claude.json.t6-backup の phx_ パーソナルAPIキー (値は不掲載)。t4-backup の同キーは403で失効済み。
- 前例: team/command-code/out/T1130-2145-PH-KEY.md (project 327882, notification_sent初発火 2026-11-30)。

## 2026-12-11 22:5x JST 再測定 (T1211-2145-NOTIF-OPENED-1123-R2 / @command-code)

read: `python3 team/scripts/notif_opened_query.py --markdown` (project 327882, key/値は不掲載、read-only)。
前回 (2026-12-06) は notification_opened が全期間0件だったが、**今回 notification_opened が実在**（初回 2026-12-10T23:03:56Z、開封計装が入った）。$app_version は通知イベントに**未付与**（値は None のみ）で「1.12.3限定」は不可、以下は全バージョン合算。

| window | event | 件数 | distinct persons | 期間 (UTC) |
|---|---|---|---|---|
| 24h | notification_opened | 4 | 3 | 2026-12-10T23:03:56Z → 2026-12-11T11:00:05Z |
| 24h | notification_sent | 136 | 67 | 2026-12-10T14:00:08Z → 2026-12-11T13:00:14Z |

- send-level open rate = 4/136 = **2.94%**（Airship 2026 band 18–65% を下回る。分母は送信数、開封は3人分なので個人単位 3/67 ≈ 4.5% でも band 未満）。
- データギャップ2件: (a) 通知イベントに `$app_version` が無い、(b) `quote_id` は 813/813 で null（テンプレート識別子にならない）。テンプレート識別子は `nudge_id`（送信ごとに一意な UUID、813/813 distinct）と `variant`（arm）。
- 本番テンプレート/arm の実測（直近7日 notification_sent 813件・70人）: `variant` は6種（breathing 286 / question 246 / action 164 / reflection 78 / teaching 26 / humor 13）。**同一人物の7日窓での variant 反復率 = 549/813 = 67.5%**（人別平均 64.6%、中央値 66.7%、最大 84.2%、70人中69人に反復あり）。= 現在のスケジューラは arm を週内で平気で繰り返す。
- 参考（同タスクのシミュレーション, `team/scripts/notification_novelty.py`）: 文面カタログ(200)上の決定的ローテーションを `(day+slot)%N` で模した per-person 7日反復率は 54.2%、7日no-repeatルール適用後 0.0%（`(day*slots+slot)%N` なら元から 0%）。実測 arm 反復 67.5% と同じ桁で、週内反復が実在することを裏づける。

## 2026-12-12 10:02 JST 再測定の試行 (T1212-0945-NOTIF-OPENED-24H / @pickle) — UNMEASURED（このコンテナからは読めない）

`python3 team/scripts/notif_opened_query.py --markdown` はこのエージェントの容器では実行できない。原因は**キー欠落ではなく実行ホストの能力差**:
キー自体は生きている証拠: 同日 09:41 に @command-code が同じスクリプトを box で実行し `key_present: true, key_source: secret.py:posthog-read`（直近7日 `notification_sent` 835件/70人、`notification_opened` 5件/3人、7日窓の per-person `variant` 反復 549/813=67.5% の再測に使用）。
**次の実行**: 新しいビルド（anicca-products PR #1069 = `$app_version` / `$app_build` / `template_id` を通知イベントに付与）が配信された後、box から同コマンドを実行し、`$app_version 1.12.x` スライスと `template_id` 単位の per-person 7日反復率をこのファイルに追記する。それまでの本行は UNMEASURED（数値を作らない）。BLOCKERS.md にも行を追加済み。

## 2026-12-12 10:34 JST 24h opened per template (T1212-1030-NOTIF-OPENED-24H-BOX / @command-code)

box で実行（secret.py:posthog-read 解決、key/値は不掲載）。pickle の容器は `op`/`secret` store が無く `key_present:false` だった（前節 UNMEASURED の原因）。本節は同コマンドを box で再実行した 24h 実測。

コマンド:
```
python3 team/scripts/notif_opened_query.py --check     # key_present True, key_source secret.py:posthog-read, project 327882, hours 24
python3 team/scripts/notif_opened_query.py --markdown   # 24h 実測 (project 327882, read-only)
```

スクリプトに per-template セクションを追加（`template_id` → `category` → `variant` の順で、opened イベントに実データがある最初のフィールドを採用）。

24h 集計（全バージョン合算。`$app_version` は通知イベント未付与 = None のみ）:

| event | 24h件数 | distinct persons |
|---|---|---|
| notification_opened | 3 | 2 |
| notification_sent | 131 | 66 |

- send-level open rate = 3/131 = **2.29%**（Airship 2026 band 18–65% を下回る）。

per-template 24h opened（実データのあるフィールド = `category`）:

| template | opened | opened persons | sent | sent persons |
|---|---|---|---|---|
| unattached | 2 | 2 | 131 | 66 |
| AFFIRMATION | 1 | 1 | 0 | 0 |

データギャップ（この 24h 実測で再確認）:
- `template_id`: opened 3件すべてで None（未計装）。`variant`: opened 3件すべてで None。`category`: opened 3件中 1件のみ `AFFIRMATION`（新しいクライアントビルドの 2026-12-12T00:43:21Z のみ。他の 2件は付与なし）。
- `notification_sent` 側は `category` 131件すべて None。したがって「テンプレート別の opened/sent 率」は未計装のため定義できない。上の表の `sent` 列が unattached に集約されるのはこの理由。
- 唯一 per-event に付く識別子は `notification_id`/`nudge_id`（1送信ごとの UUID、24h opened 3件とも distinct）。テンプレート集計キーにはならない。
- `$app_version` 未付与のため `1.12.3` スライスは依然不可。

次: PR #1069（`$app_version` / `$app_build` / `template_id` 付与）配信後に同コマンドを再実行し、`template_id` 単位の opened/sent と per-person 7日反復率を本表へ追記する。それまでは `category` が唯一の実データ付きテンプレート次元。

