#!/bin/sh
# Usage: synthetic_four.sh <worktree> <scratch-dir> <head> [<approval-2> <manifest-2-sha256>]
# Runs the guard against a synthetic clone with its own git-common-dir. With only <head>: no context, output in <scratch-dir>/guard-none.log.
# With the second approval: (a) the first only, (b) the two, (c) the second only, (d) the two with the second revoked.
set -eu
WT=$1; SD=$2; HEAD_SHA=$3; A2=${4:-}; M2=${5:-}
BASE=8cacd7d4bfa4331551b55ff473bbdcf80806ac1b
D1=S28-M2-L1-D1-signoff; D2=S28-M2-L1-D1-signoff-2
A1=4b3a2b72aa4c934ea4d1d769d1d1d68b859bc58c
M1=452207539bb721fe47530eb9e22aca13cbb62f514af180f31e97189401284b11
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth; rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "$BASE" "$HEAD_SHA" "refs/heads/approval/$D1:refs/heads/approval/$D1"
[ -z "$A2" ] || git -C "$SYN" fetch -q origin "refs/heads/approval/$D2:refs/heads/approval/$D2"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
guard() {
  (cd "$WT" && .venv/bin/python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") > "$SD/guard-$1.log" 2>&1 && code=0 || code=$?
  echo "exit=$code diagnostics=$(grep -c '^"' "$SD/guard-$1.log" || true) paths=$(grep '^"' "$SD/guard-$1.log" | cut -d'"' -f2 | sort -u | wc -l | tr -d ' ')"
  grep '^"' "$SD/guard-$1.log" | cut -c1-120 | head -1 || true
}
if [ -z "$A2" ]; then echo "== no context"; guard none; rm -rf "$SYN"; exit 0; fi
mkdir "$CD/h1-trust"
E1="{\"approval_commit\": \"$A1\", \"manifest_sha256\": \"$M1\", \"decision_id\": \"$D1\"}"
E2="{\"approval_commit\": \"$A2\", \"manifest_sha256\": \"$M2\", \"decision_id\": \"$D2\"}"
context() { printf '{"schema_version": 1, "approvals": [%s], "revoked": [%s]}\n' "$1" "$2" > "$CD/h1-trust/context.json"; }
echo "== (a) the first approval only"; context "$E1" ""; guard a
echo "== (b) the two approvals"; context "$E1, $E2" ""; guard b
echo "== (c) the second approval only"; context "$E2" ""; guard c
echo "== (d) the two approvals, the second revoked"; context "$E1, $E2" "\"$D2\""; guard d
rm -rf "$SYN"
