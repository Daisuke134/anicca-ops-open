# open/team public board の再公開（publish_team.sh）

対象: https://aniccaai.com/open/team/ （health FAIL `open/team public board stale` の唯一の修復手順）
正本スクリプト: `team/scripts/open/publish_team.sh`（ビルド→leak check→surge→anicca-products）

## 実行（Pickle クラウド VM。2026-11-29 実測で完走）

```sh
cd /workspace/work/anicca-ops-sync
git fetch origin main && git checkout -B main origin/main
# sparse-checkout のままだと入力ファイルが足りずビルドが落ちる
git sparse-checkout add /team/scripts/open/site /marketing/repo_leakcheck.py /marketing/POST-LOG.csv \
  /team/LOOPS.md /team/LIVE-STATE.md /team/BOARD /team/health /team/wake /team/ACCOUNT-OWNERS.md \
  /team/ROLES.md /team/marketing /team/gaps /team/metrics
ANICCA_PUBLISH_REQUIRED=github bash team/scripts/open/publish_team.sh
```

- `ANICCA_PUBLISH_REQUIRED=github` が必要な理由: この VM には **node / surge CLI** が無く `SURGE_TOKEN` も未設定なので surge 宛先は必ず `SKIPPED reason=no-surge-token` になり、既定の `surge,github` ゲートでは exit 1 になる。実公開面は github 宛先（anicca-products → Netlify）だけ。
- 期待する出力: `team-publish: github PUSHED reason=<sha>` と `team-publish: exit OK required=github`。
- github 宛先の plain `git clone --depth 1` は **HTTP 413（packfile 過大）** で落ちる。スクリプトは自動で `--filter=blob:none --sparse` にフォールバックする（2026-11-29 追加。anicca-ops `9ab22d95cf`、`python3 -m pytest team/scripts/open/test_publish_team.py -q` = 8 passed）。

## 検証

```sh
curl -s https://aniccaai.com/open/team/team.json | python3 -c 'import json,sys; print(json.load(sys.stdin)["built_at"])'
gh run list -R Daisuke134/anicca-products --workflow netlify-deploy.yml --limit 1
```

`built_at` が実行時刻（JST）になり、`Netlify Deploy (Landing)` の run が `success` なら完了。push から反映まで数分（Next.js ビルド）。

## 既知の落とし穴

- `marketing/repo_leakcheck.py` が「無い」ように見えるのは **sparse-checkout 未取得**が原因（リポジトリには存在する）。`git sparse-checkout add /marketing/repo_leakcheck.py` で解消。取得しないと `team-publish: build FAILED reason=missing:marketing/repo_leakcheck.py` で止まる。
- `team/LOOPS.md` 等が無いと `build_now.py` が `loops 0` で静かに通る（エラーにならない）。`ok <n> loops <m> accounts <k>` の m が 0 なら入力を疑う。
- surge ミラー `https://anicca-open.surge.sh/team/team.json` は **2026-11-12 08:59 JST 以降未更新**。node + `SURGE_TOKEN` を持つ box 側レーンでしか更新できない（本 VM からは不可）。
- `anicca-products` の `netlify-deploy.yml` は `apps/landing/**` の push で起動し、`concurrency` で直列化される。他のエージェントの push が先に走っている間は `pending` のまま待つ。
