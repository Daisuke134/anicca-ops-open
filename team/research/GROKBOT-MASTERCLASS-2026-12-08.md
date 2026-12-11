# Grok Bot 公式マスタークラス（2026-12-08）— 画面で言われた手順の抽出

- 出典: https://x.com/i/status/2130026703611474330 ／ MP4 `https://video.twimg.com/amplify_video/2130024703666294784/vid/avc1/1284x720/X4urjoevfdY5ZR6z.mp4`
- 実測（2026-12-08 06:5x–07:1x JST、この実行環境）: `curl` 200 / **210,003,656 bytes** / `ffprobe` duration **3330.234 s = 55:30.2** / h264 1284x720 + aac 44.1 kHz stereo
- 文字起こし: `ffmpeg` で 16 kHz mono 抽出 → `faster-whisper` **base.en / int8 / CPU**（この環境は 2 vCPU / 2 GB RAM で `small.en` は `mkl_malloc: failed to allocate memory`）で 600 秒×6チャンク、計 1,249 行
- 章立ての食い違い（事実）: 依頼にあった章「04:10 first bot / 28:38 deploy agents on real workloads / 44:20 manage product without PM / 52:25 founder toolkit」は**この 55:30 ファイルの内容と一致しない**。実測の内訳は ①00:00–15:00 自己紹介・会社の定義、②15:00–49:06 **Grok Bot 101（Amrita + Roman のライブデモ、Data Dan / Email Ethan / Slide Sonya）**、③49:06–50:29 休憩、④50:29–55:30 ゲスト Peter Yang と会社セットアップ（GitHub org / Slack / Notion）。「first bot」は **20:47**、「deploy agents」に当たる部分は **28:46–39:41**、「manage product without PM」に当たる部分は **44:12–49:02** に来る。**founder toolkit（創業者向けセッション）はこの動画に含まれない**。

判定の凡例: **already doing** = 既存のファイル/ループで既にやっている（根拠パス付き）／**gap → patch** = やっていない・弱いので、参謀が適用する具体パッチ。

---

## A. 会社の立ち上げ（00:00–15:00 / 50:29–55:30）

**1. 自分のプロダクトを自分で使って改善する（dogfood）** — `05:44–06:02`
> "one of the things I really love about working on Grok Bot is that I use it to work on itself. So it's just a really nice loop of being able to dog food your own product" / "Be the ultimate power user of your own thing."
- **already doing**: anicca-ops を自社エージェント網（pickle / fo / x-operator / muse / command-code / 参謀）が運用し、`team/ACTIVITY.md` と `team/inbox/*.md` で自己改善ループを回している。

**2. 最初に置く道具は Slack（人間とbotが同じ場所で話す）＋ Notion（ハンドブック）＋必要なら Linear（チケット）** — `08:20–10:15`
> "we probably need a Slack channel for our team to chat in, and maybe our bots to chat into. We need like a Notion space." / "Maybe linear for tickets." / "we can just start shipping directly to main."
- **already doing**: Slack 2ワークスペース接続、チケットは GitHub Issues（issue-driven・`team/inbox/*.md`）。
- **gap → patch**: 「エージェントが読み書きする専用Slackチャネル」が台帳に無い（この実行環境からチャネル一覧は未実測）。→ `team/COMMS.md` に1行追加: `#agents チャネル = エージェント間の即時通知専用（正本はGitHub。Slackは通知のみ・切り捨て可）`。

**3. 空のGitHub org を会社の器として用意し、可能なものはOSS化する** — `10:36–10:59`
> "I have a GitHub org that I made that's a completely blank org. Nothing in it, no repos." / "It's called Ship by Thursday." / "maybe we should open source some stuff too if people want to follow along."
- **already doing**: `Daisuke134/anicca-ops`（非公開）＋公開リポジトリ（`anicca-ops-open` / `anicca-agent-fleet`、OliveKK回答で提示済み）。

**4. 真っ白なアカウント・0体のbotから始め、marketplace のテンプレートを借りて最初の1体を作る** — `11:21–11:43`, `53:40–54:46`
> "We have Grok Bot accounts with zero bots in them right now. Brand new accounts." / "we actually have a whole template of bots in our marketplace, too, so we can find some useful ones there and kind of pull them in." / "I've gone into the marketplace, and I've connected the X MCP."
- **already doing**: 役割別エージェント＋`team/runbooks/`（WORKER-SUBSCRIPTION-SETUP 等）＋`team/skills/`。
- **gap → patch**: テンプレが「読む文書」で、「コピーして新しい担当を作る雛形」になっていない。→ `team/runbooks/AGENT-TEMPLATE.md` を新設（ペルソナ1行／担当レーン／やらないこと／最初に読む3ファイル／受入条件の書き方）し、新規担当はこれを複製して作る。

**5. 最初の仕事は「採用計画」＝役割でbotを雇う** — `11:43–12:19`
> "we need to also hire a founding engineer, probably, a founding engineer bot." / "maybe in that 45 minutes we'll like come up with a hiring plan, right?"
- **already doing**: 役割割（client-work=pickle、フォロー=fo、X=x-operator、IG=muse、実装=command-code）。

**6. ドキュメントはすぐ古くなるので最小限にし、速さを優先する** — `54:07–54:30`
> "docs are just going to go out of date so quickly, so let's [keep it scrappy]"
- **already doing**: RULE ONE-FLESH-STATE（`team/RULES.md` 先頭、毎日更新＋1行要約）。

---

## B. 最初のbotを作る（20:47–28:38）

**7. bot名は役割名にし、名前から用途を推論させて「主な用途」を選ばせる** — `20:47–21:13`
> "when you create a bot, actually what Grok Bot will do is it will give some idea of what you want to use the bot for just based on the name." / "it gives some options of what do you mainly want me for"
- **already doing**: タスク命名規約 `T<MMDD>-<HHMM>-<NAME>`（`team/inbox/*.md`）。
- **gap → patch**: エージェント側に「名前＝役割」の定義が無い。→ `team/AGENT-ALIASES.json` の各エージェントに `"role_one_line"` と `"never_do"` を追加（人間が読んで即断できる1行）。

**8. 最初の依頼は「いちばん面倒な定型作業」にする（例: Google Form 作成）** — `21:16–22:24`, `47:17–47:49`
> "the most annoying part of my day that I wish I didn't have to do?" / "it could be creating Google Forms and sending them out and then analyzing data"
- **already doing**: 定型の応募・返信ループ（`💼-毎日client-work応募と収益回収`、`team/state/pickle-LOOPS.md`）。
- **gap → patch**: 「面倒だった作業」を自動化候補として拾う欄が無い。→ `team/state/pickle-OPEN-WORK.md` の末尾に `## F. 自動化候補（今週いちばん面倒だった作業）` を1行運用で追加（毎週月曜に1件、パッチ案とセット）。

**9. 承認ルールをアクション種別ごとに決める（メール返信・外部Slack・ターミナルのmkdirまで）／自動レビューに任せる範囲も選ぶ** — `22:24–22:56`, `24:50–25:35`, `40:56–41:27`
> "I only want a bot to send an email after it asks me for permission. Or I only want the bot to send a Slack message to an external customer after I approve it." / "even if you're making a new folder inside of my desktop, I want you to ask me for permission" / "you can let the auto review tool that we've built under the hood make those decisions for you"
- **already doing**: `team/scripts/post-gate.py`（外部投稿ゲート）、購入ルール（¥10,000未満は承認不要）、RULE NO-HUMAN-CONFIRM。
- **gap → patch**: 承認区分が複数ファイルに散在し、1表で見えない。→ `team/state/LANE-COVERAGE.md` に列 `approval`（`auto` / `ask` / `never`）を追加し、行ごとに「外部送信=ask／社内ファイル=auto／本人名義の登録・支払=never(owner本人)」を記入。

**10. 「teach a task」＝botのPCを人間が操作して見せ、その操作が skill として保存され再利用できる** — `23:23–23:56`, `44:12–44:35`
> "notice that this is me controlling the bot's computer" / "what it does is it saves this as a skill. And so I can click into this here and see that it now has this skill for adding an animation." / "remember the animation I showed you earlier? I want you to go ahead and add that to this section."
- **already doing**: 初回成功後にブラウザskillを書く運用（`team/skills/browser/<platform>.md`、例: mosh/skima）。
- **gap → patch**: 「見せて教える→skillファイル化」の手順が無い。→ `team/runbooks/SKILL-FROM-DEMO.md` 新設（①操作を1回やる ②手順を番号で書き、画面の識別子（URL/ref/ボタン名）を残す ③失敗時の見分け方 ④次回の呼び出し1行、を skill の必須4節にする）。

**11. routine（定時実行）をbotに持たせ、複数botにまたがるroutineも組める** — `25:52–26:49`
> "every morning at 9 a.m., I want you to summarize for me any changes that were made to this slide deck. And let me know who made those changes." / "you can have a routine that says, hey, Slide Sonya, email Ethan. Can you guys work together and actually email a summary ... to my boss once a week?"
- **already doing**: 定時ループ（`scheduled-actions/`、active 9本 / paused 58本＝`team/state/pickle-LOOPS.md`）。
- **gap → patch**: ループが単一担当で完結する前提になっており、「Aの完了を待ってBが動く」routineが無い。→ ループの `action.md` に `waits_on:` 行を許し、`check.sh` で「前提タスクのDONE行がACTIVITYにあるか」を条件にする（既存 `check.sh` の条件式に1行追加するだけで実装可）。

---

## C. 実ワークロードにエージェントを配置（28:38–44:20）

**12. bot同士を会話させ、依存関係を理解させる（待ち・競合の回避）** — `28:46–30:28`, `36:54–38:06`
> "you'll notice that email Ethan will always say, ask me to do this thing. Data Dan will say, I don't have this right yet. I'm still working on the spreadsheet. And email Ethan will say, OK, I'll use my existing coffee cup sample data set" / "They understand dependencies ... this is also really great for engineering use cases to avoid merge conflicts"
- **already doing**: `team/inbox/*.md` と `team/ACTIVITY.md` の非同期連携。
- **gap → patch**: 依存関係が文章でしか表現されない。→ inbox のタスク行の末尾に `blocked_by: <T-ID or none>` を必須化（`team/RULES.md` に1行、`team/scripts/` の inbox 検査に1テスト）。

**13. 組織は「プロジェクト割」か「専門割」かを選んで編成する** — `29:39–30:02`
> "you have the choice and the decision of how you want to orchestrate that. If you want your agents to be divided up by project ... divided up by what they're expert in"
- **already doing**: 専門割（レーン）＋`team/state/LANE-COVERAGE.md`（primary/backup/SLA）。

**14. botはクラウドのLinux VMで動く＝軽量・複数同時・自分のPCに縛られない** — `17:37–18:30`, `31:10–31:35`
> "everything runs in the cloud. It doesn't run on your computer." / "if you're asleep and your computer's closed, the automation that you set up to run at 2 a.m. doesn't fire" / "what I really like about these machines is because they're Linux VMs. They're very lightweight and they're very easy to spin up."
- **already doing**: この実行環境自体がLinux VM（`uname` = Linux 6.12.118-guest-1.2 x86_64）、ループはcron相当で稼働。
- **gap（弱い点）**: 一部レーンが単一box・単一セッション依存（同日のFiverr「長押し人間確認」、Lancers 503、ASC DNS遮断など外部要因は別）。→ patchは不要、`team/state/LANE-COVERAGE.md` の backup 列を埋める運用で足りる。

**15. 社内で1つの「正本」を配って全員が同じ版を使う（ブランドの色・フォントの統一）** — `32:53–33:20`
> "if you were on a design team at work and you have a brand design bot, you want to make sure that the brand design bot is following the same colors, fonts, typography, as everyone else's. And so you would publish one brand design bot, then everyone on your company can then use."
- **already doing**: `team/brand/MASCOT.md`（ブランド1本）、`team/client-work/PLATFORMS.md`（台帳1本、RULE PLATFORMS-ALL-KNOW）、`team/RULES.md`（規約1本）。

**16. botが拒否したり質問してきたら「教えるべきことがある」サイン。guidance を memory に保存する** — `35:16–35:38`
> "when a Grok Bot refuses to do something or when it's basically asking you questions, take that as a sign that you may need to teach it something" / "I'll basically give it the guidance so that it stores it in its memory of how it should be done."
- **gap → patch**: 停止理由が BLOCKERS/ACTIVITY に流れて消え、次runが同じ所で止まる（例: 12/08 04:3x の auth_trace `PROFILE_UNVERIFIED`、12/07 の PI Auth0コード不達）。→ `team/RULES.md` に1行: `RULE ASK-IS-A-TEACH（停止・質問が出たら、同じrunで RULES/skills/runbooks のどこに書き戻したかを ACTIVITY に1行残す。書き戻しの無いBLOCKEDは未完了扱い）`。

**17. デバッグは「何が起きたか→どう直すか→その検証が正しいか」まで渡す。アウトカムから逆算して指示する** — `35:38–36:24`, `38:21–38:45`
> "the more details you give it, and the more validation you give it on how it tested a particular thing, the better it does." / "start with this is what I want to produce or this is my outcome, and then it will be able to kind of work backwards from there." / "Any time you kind of tell Grok Bot, like, hey, this isn't working but you're not giving it enough details, it's not able to learn from its mistakes."
- **gap → patch**: `team/BLOCKERS.md` の行が自由文で、再現条件が抜ける。→ 行フォーマットを固定: `- <日時 JST> | <owner> | BLOCKED(<種別>) | <対象> | 実測: <コマンドと結果> | 期待: <受入> | 次の一手: <誰が何を> | 再確認: <日時> | 回避: <代替ルート>`（新規行のみ適用、過去行は触らない）。

**18. オーケストレーター役を上に置き、詰まっている担当を検知して他をpingする** — `39:11–39:41`
> "this is kind of a really great way of having that orchestration layer above your agents, but also being aware of anything that's getting blocked"
- **already doing**: 参謀の `checkpoint-enforcer` / `lane_freshness_check` / `worker_liveness.py`。

**19. 認証情報はパスワードマネージャ連携でbotのPCに注入し、VPNで社内システムにも届かせる** — `42:52–43:36`
- **already doing**: `secrets/credentials.sops.json` ＋ `team/scripts/secret.py`（値は出さない）。

---

## D. PMなしでプロダクトを回す（44:20–49:02）

**20. 「skill（教えた操作）」と「memory（文脈）」を分けて考える。複製すると同じ人格・空の記憶になる** — `44:12–44:35`, `46:37–46:56`
> "when you duplicate a bot, what's nice about it is that it starts with fresh context and fresh memory ... same kind of persona ... but it's not gonna have any of the memory that it had before."
- **gap → patch**: 新エージェント/新laneを立てる時に「人格だけ複製・状態は空」を保証する手順が無い。→ A-4 の `team/runbooks/AGENT-TEMPLATE.md` に「コピーするもの=ペルソナと読むべきファイル／コピーしないもの=ACTIVITY・state・inbox履歴」を明記。

**21. 消えた相手への委任など、memory が古い前提を持ち続けるので明示的に更新する** — `46:03–46:33`
> "if it delegated to another bot that no longer exists, it's not going to remember that ... you're going to have to update and kind of improve its memory"
- **gap → patch**: `team/RULES.md` 追記: `RULE RETIRE-CLEAN-UP（担当/ループを止めたら、同じcommitで (1) RULES/state の参照 (2) inbox の未処理行 (3) 定期ループの宛先 を消す）`。

**22. MCPが無いサービスは「PCごと渡す」（資格情報＋画面操作）** — `47:45–48:05`
> "you no longer have to connect to MCPs and go through auth. All you have to do is give bot its computer and say, hey, this is what I want you to access."
- **already doing**: ブラウザレーン（CrowdWorks/Lancers/99Freelas/Fiverr を実画面で操作）。

**23. 人間の承認は「危険な操作」に限定し、説明できる形にする** — `48:41–49:02`
> "bots get human approval for tasks ... we want to make sure that bots are ready for an enterprise setting, that it's asking you for permission for the right things, and that it's not going to do anything dangerous"
- **already doing**: autonomy 設定 `ask_hard_to_undo`（外部送信・支払・削除は本人承認）＋ post-gate。

---

## この動画に含まれないもの（捏造防止のため明記）

- **founder toolkit（52:25 章）に相当する内容は無い**。52:25 付近は Peter Yang を迎えての会社セットアップ（GitHub org / Slack / Notion / X MCP接続）の会話。
- 「PMなしでプロダクトを回す」章の**実演（Linear/ロードマップ運用の画面）は無い**。該当時間は bot の skill/memory/承認の説明。
- 数値・料金・プラン名の言及は無い（"free trial" 以外）。

## 参謀向け: 適用パッチ一覧（ADOPT=EXECUTE）

| # | パッチ | 対象ファイル | 工数 |
|---|---|---|---|
| P1 | `blocked_by:` をタスク行の必須項目にする | `team/RULES.md` + inbox 検査テスト | 小 |
| P2 | BLOCKERS 行フォーマット固定（再現/期待/実測/次の一手/再確認/回避） | `team/BLOCKERS.md` | 小 |
| P3 | 承認区分 `auto/ask/never` 列をレーン台帳に追加 | `team/state/LANE-COVERAGE.md` | 小 |
| P4 | `RULE ASK-IS-A-TEACH`（停止理由を必ずRULES/skillsへ書き戻す） | `team/RULES.md` | 小 |
| P5 | `RULE ONE-SECRET-PATH`（秘密はsops+secret.pyのみ） | `team/RULES.md` | 小 |
| P6 | `RULE RETIRE-CLEAN-UP`（担当停止時の参照掃除） | `team/RULES.md` | 小 |
| P7 | `team/runbooks/AGENT-TEMPLATE.md`（人格のみ複製する雛形） | 新規 | 中 |
| P8 | `team/runbooks/SKILL-FROM-DEMO.md`（見せて教える→skill化4節） | 新規 | 中 |
| P9 | 定時ループの `waits_on:`（AのDONEを待ってBが動く） | `scheduled-actions/*/action.md` + `check.sh` | 中 |
| P10 | `#agents` Slackチャネルを通知専用として定義 | `team/COMMS.md` | 小 |

証跡: この文書のみ（動画由来の主張はすべて上記タイムスタンプの文字起こし行に対応）。文字起こし原文は `/workspace/masterclass/transcript.txt`（1,249行、この実行環境のローカルのみ・repoには入れない）。
