#!/usr/bin/env bash
# Test for box_share_sync.sh (T1202-0430-STALE-TEAM-CHECKOUT): the box copy at
# /workspace/team/scripts is not a `main` checkout, so the scripts bots execute
# froze at 2026-12-01 22:34 and kept printing "local copy saved, merge it".
# The sync must (1) detect and replace a stale copy from a source tree,
# (2) be a no-op when fresh, (3) install a bootstrap that cannot go stale, and
# (4) never let a plain run clobber that bootstrap.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
S="$HERE/box_share_sync.sh"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail(){ echo "FAIL $*" >&2; exit 1; }

# 0. the fix must exist on main (the drift we are fixing was this exact text)
grep -q 'local copy saved' "$HERE/share.sh" && fail "share.sh on main still writes a side copy"
echo "PASS main-share.sh-has-no-side-copy"

# 0b. health_check.sh is a box-executed file, so it must be in LIVE_FILES or the
# stale /workspace/team copy keeps reading a months-old applications.csv/auth
# ledger (T1206-0825-HEALTH-STALE-R3: auth_trace high=7 and 60h csv from the stale
# copy while origin/main measured high=2 and a current 728-row csv).
for f in health_check.sh disk_guard.sh last_x_post.py secret.py secrets_pull.sh box_share_sync.sh; do
  grep -qE "LIVE_FILES=\(" "$S" && grep -q -- "$f" <(sed -n '/LIVE_FILES=(/,/)/p' "$S") \
    || fail "LIVE_FILES does not sync box-executed $f"
done
echo "PASS live-files-includes-health"

# fixture: the frozen box copy of share.sh (as measured 2026-12-01 22:34)
mkdir -p "$TMP/src" "$TMP/box"
cp "$HERE/share.sh" "$HERE/share.main.sh" "$HERE/merge_append_only.py" "$HERE/merge_share_conflicts.sh" "$HERE/gh-preflight.sh" \
   "$HERE/health_check.sh" "$HERE/disk_guard.sh" "$HERE/last_x_post.py" "$HERE/secret.py" "$HERE/secrets_pull.sh" \
   "$HERE/box_share_sync.sh" "$TMP/src/"
printf '#!/usr/bin/env bash\nCONFLICT=" CONFLICT(GitHub had newer lines; local copy saved, merge it)"\n' > "$TMP/box/share.sh"
cp "$TMP/src/merge_append_only.py" "$TMP/box/"   # partially fresh, as on the box

BOX_SYNC_TARGET="$TMP/box" bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --check >/dev/null 2>&1 \
  && fail "check should report a stale target" || :
echo "PASS stale-detected"

# 1. sync replaces the stale file and is idempotent
bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --quiet >/dev/null
cmp -s "$TMP/src/share.sh" "$TMP/box/share.sh" || fail "stale share.sh not replaced"
bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --check >/dev/null || fail "still stale after sync"
echo "PASS sync-and-idempotent"

# 2. --install: executed share.sh is a bootstrap, real one beside it as share.main.sh
bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --install --quiet >/dev/null
grep -q 'BOOTSTRAP' "$TMP/box/share.sh" || fail "install did not write the bootstrap"
cmp -s "$TMP/src/share.sh" "$TMP/box/share.main.sh" || fail "share.main.sh is not main's share.sh"
grep -q 'local copy saved' "$TMP/box/share.sh" && fail "bootstrap carries the stale text"
bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --check >/dev/null || fail "check says stale after install"
echo "PASS install-bootstrap"

# 3. a plain run must not clobber the bootstrap
bash "$S" --from-dir "$TMP/src" --target "$TMP/box" --quiet >/dev/null
grep -q 'BOOTSTRAP' "$TMP/box/share.sh" || fail "plain run clobbered the bootstrap"
echo "PASS bootstrap-survives-resync"

# 4. the bootstrap refuses to lie: with no synced copy and sync disabled it exits 3
rm -f "$TMP/box/share.main.sh"
out=$(SHARE_SYNC=0 bash "$TMP/box/share.sh" 2>&1) && fail "bootstrap should fail loud without a synced copy"
printf '%s' "$out" | grep -q 'FAIL' || fail "bootstrap failure was not loud"
echo "PASS bootstrap-fails-loud"

echo ok
