#!/bin/sh
# Usage: synthetic_verify.sh <worktree> <scratch-dir> <head> [<approval-commit> <manifest-sha256>]
# Runs the guard against a synthetic clone with its own git-common-dir. With only <head>, it runs case 1 (no context)
# and keeps the guard output as <scratch-dir>/guard-head.log. With the approval, it also runs case 2 (granted) and case 3 (revoked),
# and keeps the case 3 output as <scratch-dir>/guard-revoked.log.
set -eu
WT=$1; SD=$2; HEAD_SHA=$3; APPROVAL=${4:-}; MSHA=${5:-}
BASE=7987374145f72e799e5345429368349ca5390016
BRANCH=approval/S21-S26-signoff-2026-12-25
DID=S21-S26-signoff-2026-12-25
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth
rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "$BASE" "$HEAD_SHA"
[ -z "$APPROVAL" ] || git -C "$SYN" fetch -q origin "refs/heads/$BRANCH:refs/heads/$BRANCH"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
echo "synthetic git-common-dir: <scratchpad>/signoff/synth/.git"
summary() { grep -oE '^"[^"]+":[0-9]+: [A-Z_]+' | awk '{print $2}' | sort | uniq -c; }
guard() {
  (cd "$WT" && uv run --locked python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") > "$SD/guard.out" 2>&1 && code=0 || code=$?
  grep -v '^"' "$SD/guard.out" || true
  echo "diagnostics: $(grep -c '^"' "$SD/guard.out" || true)"; summary < "$SD/guard.out"
  echo "exit=$code"
}
echo "== case 1: synthetic context absent (no S21-S26 approval)"
ls "$CD/h1-trust" 2>&1 | sed "s#$SD#<scratchpad>/signoff#" || true
guard
cp "$SD/guard.out" "$SD/guard-head.log"
if [ -n "$APPROVAL" ]; then
  mkdir "$CD/h1-trust"
  ENTRY="{\"approval_commit\": \"$APPROVAL\", \"manifest_sha256\": \"$MSHA\", \"decision_id\": \"$DID\"}"
  echo "== case 2: synthetic context with the S21-S26 approval"
  printf '{"schema_version": 1, "approvals": [%s], "revoked": []}\n' "$ENTRY" > "$CD/h1-trust/context.json"
  cat "$CD/h1-trust/context.json"; guard
  echo "== case 3: synthetic context with the S21-S26 decision_id revoked"
  printf '{"schema_version": 1, "approvals": [%s], "revoked": ["%s"]}\n' "$ENTRY" "$DID" > "$CD/h1-trust/context.json"
  cat "$CD/h1-trust/context.json"; guard
  cp "$SD/guard.out" "$SD/guard-revoked.log"
  echo "case 3 PROTECTED_CHANGE paths:"; grep -oE '^"[^"]+":[0-9]+: PROTECTED_CHANGE' "$SD/guard-revoked.log" | cut -d'"' -f2
fi
rm -rf "$SYN" "$SD/guard.out"
