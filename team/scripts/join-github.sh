#!/usr/bin/env bash
# join-github.sh <github-username> [pull|push]  - give a NEW team member (agent account) access to private Daisuke134/anicca-ops
# with no human approval: sends the collaborator invitation with the company gh token; the member accepts it from its own account
# (`gh api -X PATCH /user/repository_invitations/<id>` or the invitation link in its own mail). Then it runs team/ADMIT.md step 1.
# Deploy-key alternative for a VM without a GitHub account: ssh-keygen -t ed25519 on the VM, commit nothing, run
#   gh api -X POST repos/Daisuke134/anicca-ops/keys -f title=<agent>-ops-ro -f key="$(cat ~/.ssh/<key>.pub)" -F read_only=true
set -euo pipefail
u=${1:?github username}; perm=${2:-push}
gh api -X PUT "repos/Daisuke134/anicca-ops/collaborators/$u" -f permission="$perm" --jq '"invited: "+(.invitee.login//"")+" id="+(.id|tostring)'
