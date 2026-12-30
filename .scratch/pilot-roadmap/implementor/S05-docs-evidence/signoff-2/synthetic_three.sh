#!/bin/sh
# Usage: synthetic_three.sh <worktree> <scratch-dir> <head> [<approval> <manifest-sha256>]
# Runs the guard against a synthetic clone with its own git-common-dir: without the approval, with it, and revoked.
set -eu
WT=$1; SD=$2; HEAD_SHA=$3; A=${4:-}; M=${5:-}
BASE=3b9b037897972d18ce1c58f65a53ac00bf38a287; D=S05-docs-signoff-2
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth; rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "$BASE" "$HEAD_SHA"
[ -z "$A" ] || git -C "$SYN" fetch -q origin "refs/heads/approval/$D:refs/heads/approval/$D"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
guard() {
  (cd "$WT" && .venv/bin/python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") > "$SD/guard-$1.log" 2>&1 && code=0 || code=$?
  echo "exit=$code diagnostics=$(grep -c '^"' "$SD/guard-$1.log" || true)"; grep '^"' "$SD/guard-$1.log" | cut -c1-90 || true
}
echo "== without the approval"; guard none
if [ -n "$A" ]; then
  mkdir "$CD/h1-trust"; E="{\"approval_commit\": \"$A\", \"manifest_sha256\": \"$M\", \"decision_id\": \"$D\"}"
  echo "== with the approval"; printf '{"schema_version": 1, "approvals": [%s], "revoked": []}\n' "$E" > "$CD/h1-trust/context.json"; guard with
  echo "== revoked"; printf '{"schema_version": 1, "approvals": [%s], "revoked": ["%s"]}\n' "$E" "$D" > "$CD/h1-trust/context.json"; guard revoked
fi
rm -rf "$SYN"
