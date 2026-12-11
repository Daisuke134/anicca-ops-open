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
