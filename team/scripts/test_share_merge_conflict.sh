#!/usr/bin/env bash
# Test for the append-only conflict merge that replaced share.sh's side copies
# (T1202-0230-SHARE-CONFLICT). Covers merge_append_only.py directly and
# asserts share.sh no longer writes a "conflicts/" side copy.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
M="$HERE/merge_append_only.py"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail(){ echo "FAIL $*" >&2; exit 1; }

# 1. local is a pure append of base -> merged == local
printf 'a\nb\nc\n' > "$TMP/base"
printf 'a\nb\nc\nd\ne\n' > "$TMP/local"
python3 "$M" --base "$TMP/base" --local "$TMP/local" > "$TMP/out"
[ "$(cat "$TMP/out")" = "$(printf 'a\nb\nc\nd\ne')" ] || fail "pure append"
echo "PASS pure-append"

# 2. both sides moved -> GitHub newer line kept AND local-only line appended, order preserved
printf 'a\nb\nc\ngithub-new\n' > "$TMP/base2"
printf 'a\nb\nc\nlocal-new\n' > "$TMP/local2"
python3 "$M" --base "$TMP/base2" --local "$TMP/local2" > "$TMP/out2"
[ "$(sed -n '1p' "$TMP/out2")" = a ] || fail "order head"
grep -qx 'github-new' "$TMP/out2" || fail "github newer line dropped"
grep -qx 'local-new'  "$TMP/out2" || fail "local line dropped"
[ "$(sed -n '4p' "$TMP/out2")" = 'github-new' ] || fail "github line not first"
[ "$(sed -n '5p' "$TMP/out2")" = 'local-new' ]  || fail "local line not appended after"
echo "PASS both-moved-union"

# 3. --check: 1 when local adds lines, 0 when it adds none
if python3 "$M" --base "$TMP/base" --local "$TMP/local" --check; then fail "check should say new lines"; fi
if ! python3 "$M" --base "$TMP/local" --local "$TMP/base" --check; then fail "check should say no new lines"; fi
echo "PASS check-mode"

# 4. share.sh must not redirect to a side conflict copy any more
if grep -q 'conflicts/\$r' "$HERE/share.sh"; then fail "share.sh still writes conflicts/ side copy"; fi
grep -q 'merge_append_only.py' "$HERE/share.sh" || fail "share.sh not wired to merge_append_only.py"
echo "PASS share-wired"

echo ok
