#!/usr/bin/env bash
# collect_measurements_cron.sh - box cron wrapper for team/scripts/collect_measurements.py (git-scraping pattern:
# scheduled collector commits its JSON to the repo so every agent reads the same numbers from GitHub).
# Then rebuilds team/ontology/ (build_ontology.py). Uses its own worktree; commits ONLY the named output paths; never a bare "git commit".
set -uo pipefail
WT=/workspace/measure-cron-wt
MAIN=/workspace/anicca-ops-main
if [ ! -d "$WT/.git" ] && [ ! -f "$WT/.git" ]; then git -C "$MAIN" worktree add -q --detach "$WT" origin/main || exit 1; fi
cd "$WT" || exit 1
git fetch -q origin main && git reset -q --hard origin/main
python3 team/scripts/collect_measurements.py; rc=$?
D=$(TZ=Asia/Tokyo date +%F)
P="team/metrics/measurements/latest.json team/metrics/measurements/$D.json team/state/MEASUREMENT-CONNECTIONS.md"
# Company Ontology (t5066u): rebuild the linked graph from the fresh measurements; commit it only if it validates.
python3 team/scripts/build_ontology.py && P="$P team/ontology/latest.json team/ontology/ONTOLOGY.md"
git add -- $P
git diff --cached --quiet && exit 0
git commit -q -m "measurements: shared collector run $(TZ=Asia/Tokyo date '+%m-%d %H:%M') JST (rc=$rc)" -- $P
for i in 1 2 3; do
  git push -q origin HEAD:main && { echo "pushed $(git rev-parse --short HEAD)"; exit 0; }
  git fetch -q origin main && git rebase -q origin/main || { git rebase --abort; exit 1; }
done
exit 1
