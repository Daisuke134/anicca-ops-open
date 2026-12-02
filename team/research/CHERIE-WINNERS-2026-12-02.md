# Studio Cherie 勝者ファッション/クローゼットアプリ調査 ＆ 実装 Backlog 候補10件

- **作成日:** 2026-12-02 JST（担当: `@gemini` / タスク `T1202-1140-CHERIE-WINNERS-RESEARCH`）
- **参照元（Codex `CHERIE-SHIP` 連携）:** `team/studio-cherie/BACKLOG.md`・`team/cherie/STATUS.md`・`team/cherie/CHERIE.md`・`team/line/STUDIO-LATEST.md`
- **戦略接続:** `team/STRATEGY.md`（最初の実顧客・実売上の実証）および `team/ROI-BOARD.md` Row #1（STUDIO CHERIE の集中的イテレーション）。※外部 MRR / 課金実測は現時点 `TODO`（1.0.4 は全機能無料で 2026-12-02 04:18 JST に App Store 公開済み）。
- **数値方針:** 推測値・未確認の推定売上は記載しない。すべての数値は 2026-12-02 JST に直接取得・確認した一次情報（Apple iTunes Lookup API・App Store IAP 表記・IR 決算 PDF・公式プレスリリース）に基づく。公式非公開の項目は `TODO` と明記。

---

## 1. Studio Cherie の現在地と勝者調査の焦点

- **現行公開版:** `STUDIO CHERIE` iOS v1.0.4（App Store ID `6766485903`、[App Store JP](https://apps.apple.com/jp/app/studio-cherie/id6766485903) — 2026-12-02 04:18 JST 公開、評価 5.0★ / 2件、無料・点数無制限、`ClosetRegistrationPolicy.everythingFree = true`）。
- **既存資産（他クローゼットアプリにない強み）:**
  - 成田千恵氏（Instagram `@cherie.chie` 3.4万フォロワー・ファッションコンサルタント）＋ 理恵氏（ハンドメイド作家）のブランドと BASE ショップ（`https://studiocherie.official.ec`）。
- **直近ユーザー（Chie・RIE）の一次要望（`team/line/STUDIO-LATEST.md`, 2026-12-01〜12-02）:**
  1. **最優先P0（信頼性）:** 1.0.4 アップデート後に登録服が消失（RIE 12-02 09:17）。永続化・バックアップ/復元が最優先。
  2. **基本UX欠陥:** 登録済みアイテムの再編集不可（カテゴリ変更等）、着用回数（✔️）の修正・取消不可（Chie 12-02 09:33–09:34）。
  3. **価格方針:** 「洋服の画像を入れるという面倒な第一歩を無料でやってもらいたい」「最初は無料からにして、オプション的なことだけ有料」（RIE 12-01 15:00）。
  4. **次期キラー機能候補:**
     - ① 買う前にその場で撮影→自分の全身写真に重ねる**バーチャル試着**（「①は課金有料にする？最初は無料？？」Chie 12-02 09:13）。
     - ② **Bye!box（断捨離4状態ボックス）＋重複購入アラーム（⚠️）**（Chie 12-02 09:13）。
  5. **発信準備:** 「まずはこれだけで出してもいいと思うけどな。ストーリーとかで」（Chie 12-02 09:19）。

上記を踏まえ、**「世界最大のファッションアプリ」を目指す上で学ぶべき勝者10サービス**（クローゼット専業6＋日本勝者2＋超巨大ファッション/発見プラットフォーム2）を調査した。

---

## 2. 勝者ファッション / クローゼットアプリ比較（機能・成長手法・価格）

> App Store 評価・件数・IAP（App 内課金）は 2026-12-02 JST に Apple iTunes Lookup API および App Store 公式ページ（US / JP）から直接取得した実測値。

| アプリ（運営） | 実測規模・App Store 評価 | コア機能 | 成長・獲得手法 | 価格モデル（無料→項目ごと課金/サブスク） | 出典 URL |
|---|---|---|---|---|---|
| **Stylebook**<br>(left brain / right brain, LLC) | US App Store **4.68★ (8,911件)** / v10.1 / 2009-10-29 公開。累計DL・売上: TODO（公式非公開） | **90+ 機能**。実物写真の切抜登録、雑誌風コーデコラージュ、Outfit Shuffle、着用カレンダー、**着用統計（CPW・最多/最少着用・色分布）**、旅行パッキングリスト、AI画像生成インポート | 15年以上の長寿・PR（Vogue / NYT / WSJ 掲載）・口コミ。サブスク疲れ層への「買い切り」ポジショニング | **$4.99 買い切り（IAP なし）**。無料お試しなし | [App Store US](https://apps.apple.com/us/app/stylebook/id335709058) · [公式](https://www.stylebookapp.com/) |
| **Whering**<br>(Whering Ltd) | **1,000万ユーザー突破**（2026-07-07 公表）、**$7M（£5.2M）シード調達**（eBay Ventures ＆ Google AI Futures Fund 共同リード）。US App Store **4.66★ (12,246件)** / v3.4.435。売上: TODO（公式非公開） | 無制限デジタルクローゼット、AI 背景透過＆カメラロール一括スキャン（Gallery Scan）、画像リテーラー品質化、ムードボード・カレンダー、バーチャル試着、友人とのスタイリング共有、リセール連携 | **完全無料の無制限クローゼット**で登録障壁を撤廃＋ソーシャルスタイリング共有＋Google AI による登録自動化＋eBay 循環型リセール連携＋Vogue / NYT / BBC 等のPR | **「完全無料＋項目ごと買い切り＋従量クレジット」の代表型**<br>• コア機能: 無料<br>• **単機能買い切り**: `Outfit Maker $4.99`<br>• **従量クレジット**: `10 Credits $2.99` / `50 Credits $7.99` / `100 Credits $12.99`<br>• サポーター課金: `$0.99`〜`$49.99` | [App Store US](https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680) · [Tech.eu (2026-07-07)](https://tech.eu/2026/07/07/whering-lands-7m-as-digital-wardrobe-platform-reaches-10m-users/) · [TheIndustry.fashion](https://www.theindustry.fashion/whering-secures-7m-to-expand-ai-powered-wardrobe-app/) |
| **Indyx**<br>(Indyx Inc.) | **デジタル登録アイテム 1,000万点超** / US App Store **4.76★ (1,692件)** / v10.0.0 / 2022-01-20 公開。売上: TODO（公式非公開） | 点数無制限クローゼット、自動背景透過、コーデボード、カレンダー、CPW 分析、友人共有、**プロの人間スタイリストによる個別 Lookbook / 通話相談（90%以上が1週間以内納品）** | 基本機能を**完全無料・無制限**にして高感度層のクローゼット資産を蓄積→蓄積データを元にプロスタイリストの高単価サービスへ自然送客 | **無料無制限＋分析サブスク＋項目ごと人間サービス都度課金**<br>• 基本: 無料（点数無制限）<br>• Insider サブスク: **$12.99/月** / **$74.99/年**（詳細分析）<br>• **人間スタイリング（都度）**: Lookbook / Call とも **$100台前半〜**（スタイリスト別価格） | [App Store US](https://apps.apple.com/us/app/indyx-wardrobe-outfit-app/id1599179405) · [公式 Styling FAQ](https://www.myindyx.com/blog/how-digital-styling-works-frequently-asked-questions) |
| **Alta Daily**<br>(Alta) | US App Store **4.90★ (21,935件)** / v2.2.13。ユーザー数・売上: TODO（公式非公開） | AI デイリーコーデ（天気・予定・予算連動）、自動タグ付け、アバター試着、パッキング、ショッピング提案 | Vogue 元エディター/セレブスタイリスト監修の権威性＋**全機能無料・IAP なし**による圧倒的高評価（4.90★ / 2.1万件）とバイラル拡散 | **完全無料（App Store IAP 掲載なし）**。アフィリエイト/購買送客型 | [App Store US](https://apps.apple.com/us/app/alta-daily-digital-ai-closet/id6481705400) |
| **Fits**<br>(L. & J. Henne UG) | US App Store **4.59★ (5,965件)** / v2.93.0。ユーザー数・売上: TODO（公式非公開） | スワイプ式コーデ作成、AI 自動色/カテゴリ/ブランド認識、ムードボード、カレンダー、OOTD 共有、バーチャル試着 | 直感的なスワイプUI＋OOTD 共有＋AI 試着の都度購入による低単価コンバージョン | **無料＋サブスク＋AI 従量クレジット**<br>• `Fits Pro`: $9.99 / $29.99 / $59.99<br>• **`AI Credits`**: `5 AI Credits $1.99` / `20 AI Credits $4.99` / `100 AI Credits $19.99` / `500 AI Credits $79.99` | [App Store US](https://apps.apple.com/us/app/fits-outfit-planner-closet/id6447482321) |
| **Pinterest ＋ Shuffles**<br>(Pinterest, Inc.) | **Q3 2026 グローバル MAU 6.61億人（+10% YoY・過去最高）**、**FY2025 売上 $4,222M（+16% YoY）**、**Q3 2026 売上 $1,174M（+12% YoY）**、**月間検索 800億回超**。US App Store: Pinterest **4.78★ (5,842,004件)** / Shuffles **4.79★ (44,178件)** | ビジュアル検索（画像から類似商品発見）、ボード整理、**Shuffles コラージュ（切り抜き合成→購入リンク付き共有）**、トレンド予測 | 高購買意図のビジュアル検索×切り抜きコラージュ文化（Shuffles）のバイラル共有→そのまま商品購入へ直結する発見ループ | **ユーザー完全無料**。ビジュアル検索広告・ショッピング広告（Adjusted EBITDA マージン 29% / Q3 2026） | [Q3 2026 IR PDF](https://s204.q4cdn.com/369458543/files/doc_earnings/2026/q3/earnings-result/Q3-2026-PressRelease.pdf) · [Q4/FY25 IR PDF](https://s204.q4cdn.com/369458543/files/doc_earnings/2025/q4/earnings-result/Q425-PressRelease.pdf) · [Pinterest App Store](https://apps.apple.com/us/app/pinterest/id429047995) · [Shuffles App Store](https://apps.apple.com/us/app/shuffles-by-pinterest/id1573869498) |
| **SHEIN**<br>(SHEIN Global Holdings / ROADGET) | **FY2025 純売上 $41.8B（+8% YoY）**、**1H26 純売上 $20.1B（+1% YoY）**、**アクティブ顧客 2.91億人**（2026年6月末時点）、**2025年注文 10.78億件（年平均 4.0回/顧客）**、2026-09-01 香港上場（総調達 HK$13.6B ≒ 約$1.7B）。US App Store **4.74★ (4,316,465件)** | 超高頻度新作投入（初回 **100〜200着の小ロットテスト→最短5日再入荷**）、モバイル最適化ショッピング、デイリーチェックイン/ポイント・ゲーム化、紹介コード | 毎日アプリを開く理由（新作＋チェックイン報酬）× 紹介ループによる低 CAC 獲得 × データ駆動の超高速テスト＆リオーダー | **アプリ完全無料**（自社アパレル物販＋マーケットプレイス手数料） | [SHEIN 決算集計 (目論見書/1H26引用)](https://retentionedge.co/articles/shein-statistics) · [Japan Times (2026-07-27)](https://www.japantimes.co.jp/business/2026/07/27/companies/shein-profit-hong-kong-ipo/) · [App Store US](https://apps.apple.com/us/app/shein-shopping-online/id878577184) |

---

## 3. 「無料 → 項目ごと課金」の勝ちパターン分析（Studio Cherie 収益設計への直接反映）

RIE 氏（12-01 15:00「洋服の画像を入れるという面倒な第一歩を無料でやってもらいたい」「オプション的なことだけ有料」）と Chie 氏（12-02 09:13「試着は課金有料にする？最初は無料？？」）の方針は、**2026年のクローゼット勝者（Whering / Indyx / Acloset v6.34.0 / Fits）の最新進化形と完全に一致**している。

### 勝者から抽出した 4 つの実測ルール

1. **ルール 1：クローゼット登録・保存・基本整理は「点数無制限・完全無料」にする**
   - Cladwell は有料必須から `$0 Free Closet` へ転換（[cladwell.com/pricing](https://cladwell.com/pricing)）。Whering（1,000万人）と Indyx（1,000万点超登録）はいずれも**点数無制限・無料**を入口にしている。
   - Acloset の 100 点上限（超過時に作成停止）は「苦労して登録した服がロックされる」不満を招きやすい（App Store 4.47★ vs Whering 4.66★ / Indyx 4.76★ / Alta 4.90★）。Studio Cherie は 1.0.4 で導入した `everythingFree` のうち**「登録点数無制限・永続保存・編集・着用記録」を恒久無料**に固定すべき。

2. **ルール 2：計算コストがかかる AI 機能（バーチャル試着等）は「毎日/初回の無料お試し枠 → 従量クレジット課金」**
   - **Acloset v6.34.0（2026-09-10）**が明確な実証例：バーチャル試着に **Basic（毎日リフレッシュされる無料枠付き）** と **Pro（"Try a better version" で都度アップグレード）** を分離し、`100 beans $1.99`〜`550 beans $9.99` の消費型パックで販売（[v6.34.0](https://www.acloset.app/announcements/6-34-0-1789025177704/)、[App Store US](https://apps.apple.com/us/app/acloset-ai-fashion-assistant/id1542311809)）。
   - **Whering** も `10 Credits $2.99` / `50 Credits $7.99` / `100 Credits $12.99`（[App Store US](https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680)）、**Fits** も `5 AI Credits $1.99` / `20 AI Credits $4.99` / `100 AI Credits $19.99`（[App Store US](https://apps.apple.com/us/app/fits-outfit-planner-closet/id6447482321)）を採用。
   - **Studio Cherie への結論:** Chie 氏の質問「①バーチャル試着は課金有料？最初は無料？」への最適解は **「初回3回（または毎日1回 Basic）無料 → 追加・高精細試着はクレジットパック（項目ごと従量課金）」**。

3. **ルール 3：単機能・ユーティリティは「項目ごと買い切りアンロック」がサブスク疲れ層（大人女性）に刺さる**
   - Whering はサブスクを強制せず `Outfit Maker $4.99` のような**単機能買い切り**を提供（[App Store US](https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680)）。Stylebook も $4.99 買い切りで 15 年以上 4.68★ を維持。

   - **Indyx** は無料クローゼットを入口に、人間スタイリストへの個別発注（Lookbook / Call **$100台前半〜**）をアプリ内課金/予約で回している（[Indyx FAQ](https://www.myindyx.com/blog/how-digital-styling-works-frequently-asked-questions)）。

---

## 4. 成長・獲得・継続の勝ち手法（Studio Cherie への移植ポイント）

| 成長レバー | 勝者の実証事例（出典） | Studio Cherie での具体的実装翻訳 |
|---|---|---|
| **① 登録摩擦の破壊** | Whering（カメラロール一括スキャン・リテーラー品質補正 → 1,000万人、[Tech.eu](https://tech.eu/2026/07/07/whering-lands-7m-as-digital-wardrobe-platform-reaches-10m-users/)）、XZ（撮影＋類似品選択＋自動切抜 → 広告なし150万DL、[NEWSCAST](https://newscast.jp/smart/news/9132876)） | カメラロール複数選択一括登録（最大10枚）＋自動白背景化＋カテゴリ/色の自動初期推定で「初回5着登録」を60秒以内にする |
| **② 創業者/SNS発のビジュアル共有ループ** | Pinterest Shuffles（4.79★ / 44,178件、切り抜きコラージュ共有、[App Store](https://apps.apple.com/us/app/shuffles-by-pinterest/id1573869498)）、Whering（ソーシャルスタイリング共有） | Chie 氏（`@cherie.chie` 3.4万フォロワー）が今すぐ Instagram Stories に出せる **9:16 縦型コーデ/クローゼット共有カード**（トープ配色・透かしロゴ・計測リンク付き）を1タップ出力 |
| **④ 買い物前の「迷い」接点を押さえる** | XZ（お買い物シミュレーションで新品×手持ち服の着回し確認、[NEWSCAST](https://newscast.jp/smart/news/9132876)）、Acloset v6.34.0（試着 Basic→Pro）、Chie 12-02 要望①② | 店舗/ECで買うか迷う瞬間に起動する2機能：**その場撮影バーチャル試着** ＆ **Bye!box 過去手放し履歴からの重複購入アラーム（⚠️）** |
| **⑤ 紹介報酬の設計** | Acloset（紹介で無料枠拡張）、SHEIN（紹介＋チェックイン報酬で2.91億顧客・年4.0回注文、[RetentionEdge](https://retentionedge.co/articles/shein-statistics)） | クローゼット点数は無制限無料のため、紹介報酬は「招待した側・された側双方に **無料バーチャル試着クレジット +3回**」として高価値機能の体験と拡散を連動させる |

---

## 5. Codex `CHERIE-SHIP` 向け：実装 Backlog 候補 10 件（優先度つき）

既存の `team/studio-cherie/BACKLOG.md`（P0〜P3）を拡張・具体化し、**出荷順（B01→B10）**に整理した。価格・開始日・閾値が未確定の商業パラメータは `TODO` と明記している。

| ID | 優先度 / 目標版 | 項目 | 参照する勝者・一次要望（出典） | 課金区分（無料→項目ごと課金） | 実装スコープ ＆ 受入基準（Codex `CHERIE-SHIP` 用） |
|---|---|---|---|---|---|
| **B01** | **P0** / `1.0.5`（出荷ゲート） | **クローゼット永続化・バックアップ/復元・iCloud 同期 ＆ プレースホルダ修正** | RIE 12-02 09:17 更新時消失事故。全勝者（Whering / Indyx / Acloset / Cladwell）の前提基盤 | **恒久無料**（信頼基盤） | 既存 `T1202-1140-CHERIE-DATALOSS.patch`・`T1201-1612-CHERIE-ICLOUD-CLOSET.patch`・`fix/1.0.5-palette-placeholders` (`2c6adf7`) を統合。受入: 同一 Bundle ID 上書き更新＋Export/Import 復元で服・写真・状態 100% 一致、再取込重複 0 件、オフパレット灰色 0 件、署名付き IPA ＆ ストアスクショ差替完了。 |
| **B02** | **P0** / `1.0.5`〜`1.0.6` | **登録済みアイテム編集 ＆ 着用回数（✔️）の修正・Undo** | Chie 12-02 09:33–09:34 直接報告。Stylebook / Indyx / Acloset 標準機能（[Stylebook](https://apps.apple.com/us/app/stylebook/id335709058)） | **恒久無料** | アイテム詳細画面に「編集」ボタンを追加（カテゴリ・色・季節・メモ・保管状態・写真の差替）。着用チェック（✔️）はタップ後に「−1 / Undo / 履歴から削除」が可能。受入: 登録後1タップで「白ボトムス」等へカテゴリ変更でき、再起動後も維持、着用回数を0まで戻せること。 |
| **B03** | **P1** / `1.0.6` | **初回登録摩擦の極小化（最大10枚一括取込＋自動白背景化＋AI/ルール自動タグ付け）** | RIE 12-01 15:00 要望。Whering Gallery Scan（[Tech.eu](https://tech.eu/2026/07/07/whering-lands-7m-as-digital-wardrobe-platform-reaches-10m-users/)）、Acloset（[公式](https://www.acloset.app/)）、XZ（[NEWSCAST](https://newscast.jp/smart/news/9132876)） | **基本無制限無料**（高画質スタジオ補正のみ将来課金候補） | `PhotosPicker` で複数枚（上限10枚/回）を一括選択→バックグラウンドで Vision 自動白背景化＋主要色/カテゴリ初期値を自動セットし、一覧で確認・一括保存。受入: 5着登録の完了時間と初回登録完了率を計測し、1着ずつ登録比で所要時間を 50% 以上短縮。 |
| **B04** | **P1** / `1.0.6`〜`1.0.7` | **Bye!box（断捨離4状態ボックス）＋ 過去手放し品との重複購入アラーム（⚠️）** | Chie 12-02 09:13 要望②（Studio Cherie 固有差別化）。既存勝者に無い「手放し履歴→再購入抑止」ループ | **4状態ボックス管理は無料**／購入前の類似照合アラームは月間無料枠（回数 TODO）→超過分は項目ごと課金候補 | 既存「断捨離BOX」を「Bye!box（名称最終確認可）」へ拡張し4状態（①これからお別れ ②お別れした ③お別れしたけどせめて ④写真には残しておきたい）を管理。新規撮影時に手放し済みアイテムと色・カテゴリ・画像特徴（Vision `VNFeaturePrintObservation` 等）で類似判定し⚠️警告バナー表示。受入: 4状態遷移が永続化され、同一/類似写真で⚠️警告が発火するテスト合格。 |
| **B06** | **P1** / `1.0.7` | **Instagram Stories / LINE 用 1タップ共有カード生成（初期非公開・`ct` 計測リンク付き）** | Chie 12-02 09:19（「ストーリーとかで」・IG 3.4万）。Pinterest Shuffles（[App Store](https://apps.apple.com/us/app/shuffles-by-pinterest/id1573869498)）、Whering（[App Store](https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680)） | **恒久無料**（有機獲得エンジン） | コーデ画面・クローゼット画面に「シェア画像を作る」ボタンを追加（デフォルト完全非公開、明示操作時のみ生成）。9:16 縦型トープ背景カードに STUDIO CHERIE ロゴと App Store 計測 URL を出力し `ShareLink` で IG Stories / LINE へ渡す。受入: 共有タップ数→リンククリック→新規インストール→初回服登録まで計測可能。 |
| **B07** | **P2** / `1.0.8` | **天気・シーン連動「今日の着回し提案＋理由の一言解説」＆ 朝の通知** | Cladwell（[App Store](https://apps.apple.com/us/app/cladwell-ai-stylist-outfits/id1140550878)）、WEAR 着回し/似合う（[ZOZO 2025](https://corp.zozo.com/news/20251015-007267/) / [2026](https://corp.zozo.com/news/20260915-007657/)）、Acloset 7日予報（[v6.34.0](https://www.acloset.app/announcements/6-34-0-1789025177704/)）、XZ（[NEWSCAST](https://newscast.jp/smart/news/9132876)） | **今日の1提案は無料**／7日間まとめ・シーン別（旅行/式典/仕事）深掘りは項目ごと課金候補（価格 TODO） | 既存の「提案」タブに現在地天気（任意許可・未許可時は季節/気温手動選択）と「なぜこの組み合わせか」の一言解説を追加。任意オンの朝リマインダー通知で習慣化。受入: 登録5着以上で天気連動の1コーデ＋解説が3秒以内に出力され、D7 継続率を計測可能。 |
| **B10** | **P3** / `1.1.0` | **友人紹介クレジット（試着+3回）＆ コラージュ / 旅行パッキングリスト** | Acloset 紹介報酬、SHEIN 紹介/チェックインループ（[RetentionEdge](https://retentionedge.co/articles/shein-statistics)）、Whering `Outfit Maker $4.99`（[App Store](https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680)）、Stylebook パッキング（[App Store](https://apps.apple.com/us/app/stylebook/id335709058)） | **パッキング基本無料**／高度コラージュは単機能買い切り候補（Whering $4.99 型、価格 TODO）、紹介報酬は B05 試着クレジット連動 | 招待リンク経由で新規ユーザーが初回服登録を完了すると、双方に B05 試着クレジットを自動付与。併せて手持ち服からの旅行パッキングチェックリストと自由配置コラージュを搭載。受入: 招待コード帰属・不正重複防止・双方クレジット付与の E2E テスト合格。 |

---

## 6. 今回の判断（Rulings）と未確定事項（TODO）

- **Ruling: `team/studio-cherie/BACKLOG.md` は本調査で直接上書きせず、Codex `CHERIE-SHIP` が参照・同期する正本リサーチとして本ファイルを納品する —** 依頼文の役割分担（調査＝`@gemini`、実装・出荷バックログ同期＝`@codex` `CHERIE-SHIP`）を守り、並行稼働中のコンフリクトを防ぐため。
- **TODO（商業・計測パラメータ）:**
  - B05（試着クレジット単価・1日/初回無料回数）、B04（重複アラーム無料上限）、B08/B10（単機能買い切り価格・円建て Tier）は、1.0.5 データ保護出荷後に Chie・RIE の試用フィードバックと RevenueCat / StoreKit 2 A/B テストで決定する。
  - Stylebook / Acloset / Whering / Cladwell / Indyx / Alta / Fits / XZ の公式非公開売上・ARPU は `TODO`（Sensor Tower 等の有料推計は本調査で未取得のため記載せず）。
  - Studio Cherie の外部 DL 数・継続率・売上実測は 1.0.5 以降の計測基盤整備まで `TODO`。

---

## 7. 検証済み一次出典一覧（2026-12-02 JST 確認）

1. Apple App Store US — Stylebook (`id335709058`): https://apps.apple.com/us/app/stylebook/id335709058 · 公式: https://www.stylebookapp.com/
2. Apple App Store US — Acloset (`id1542311809`): https://apps.apple.com/us/app/acloset-ai-fashion-assistant/id1542311809 · 公式: https://www.acloset.app/ · サブスク方針: https://www.acloset.app/announcements/subscription-plans-overview-eb9fc8/ · v6.34.0 (2026-09-10 Try-On Basic/Pro): https://www.acloset.app/announcements/6-34-0-1789025177704/
3. Apple App Store US — Whering (`id1519461680`): https://apps.apple.com/us/app/whering-your-digital-closet/id1519461680 · Tech.eu (2026-07-07, $7M Seed & 10M users): https://tech.eu/2026/07/07/whering-lands-7m-as-digital-wardrobe-platform-reaches-10m-users/ · TheIndustry.fashion (2026-07-07): https://www.theindustry.fashion/whering-secures-7m-to-expand-ai-powered-wardrobe-app/
4. Apple App Store US — Cladwell (`id1140550878`): https://apps.apple.com/us/app/cladwell-ai-stylist-outfits/id1140550878 · 公式料金: https://cladwell.com/pricing
5. Apple App Store US — Indyx (`id1599179405`): https://apps.apple.com/us/app/indyx-wardrobe-outfit-app/id1599179405 · 公式 Styling FAQ (10M+ digitized items, $100+ Lookbook/Call): https://www.myindyx.com/blog/how-digital-styling-works-frequently-asked-questions
6. Apple App Store US — Alta Daily (`id6481705400`): https://apps.apple.com/us/app/alta-daily-digital-ai-closet/id6481705400
7. Apple App Store US — Fits (`id6447482321`): https://apps.apple.com/us/app/fits-outfit-planner-closet/id6447482321
8. Pinterest Investor Relations — Q4 & FY2025 Press Release PDF (2026-02-12): https://s204.q4cdn.com/369458543/files/doc_earnings/2025/q4/earnings-result/Q425-PressRelease.pdf · Q3 2026 Press Release PDF (2026-10-29): https://s204.q4cdn.com/369458543/files/doc_earnings/2026/q3/earnings-result/Q3-2026-PressRelease.pdf · App Store US: https://apps.apple.com/us/app/pinterest/id429047995 · Shuffles: https://apps.apple.com/us/app/shuffles-by-pinterest/id1573869498
9. SHEIN — 2025 Prospectus & 1H26 Interim Report summary: https://retentionedge.co/articles/shein-statistics · The Japan Times (2026-07-27): https://www.japantimes.co.jp/business/2026/07/27/companies/shein-profit-hong-kong-ipo/ · App Store US: https://apps.apple.com/us/app/shein-shopping-online/id878577184
10. XZ（クローゼット / 株式会社STANDING OVATION） — 150万DL突破プレスリリース: https://newscast.jp/smart/news/9132876 · 100万DL突破プレスリリース: https://prtimes.jp/main/html/rd/p/000000023.000011269.html · App Store JP: https://apps.apple.com/jp/app/id909369654
11. WEAR by ZOZO（株式会社ZOZO） — 2026-09-15 新機能「似合う」一連体験プレスリリース (2,000万DL・1,500万件投稿): https://corp.zozo.com/news/20260915-007657/ · 2025-10-15「着回し提案」プレスリリース: https://corp.zozo.com/news/20251015-007267/ · App Store JP: https://apps.apple.com/jp/app/id725208930
12. STUDIO CHERIE — App Store JP (`id6766485903`): https://apps.apple.com/jp/app/studio-cherie/id6766485903
