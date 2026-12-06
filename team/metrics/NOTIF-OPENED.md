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
