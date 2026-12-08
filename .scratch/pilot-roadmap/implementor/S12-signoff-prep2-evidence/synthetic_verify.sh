#!/bin/sh
# Usage: synthetic_verify.sh <worktree> <scratch-dir>. Runs the guard three times against a synthetic trust context.
set -eu
WT=$1; SD=$2
BASE=5460afeec3b5c26901d48767cdc8d208e706d04f
HEAD_SHA=1008fe188f1460f5c3e4c3d2451689aca3356c1d
APPROVAL=b0b71d248534defe910af49b02da147cd6fafbb0
MSHA=060329fccd4f29e4f8419f075e36876b2946e887005f2ab8d96b022102fb10ec
DID=S12-signoff-2026-12-09
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth
rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "refs/heads/approval/S12-signoff-2026-12-09:refs/heads/approval/S12-signoff-2026-12-09" "$BASE"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
echo "synthetic git-common-dir: <scratchpad>/s12sp2/synth/.git"
summary() { grep -oE '^"[^"]+":[0-9]+: [A-Z_]+' | awk '{print $2}' | sort | uniq -c; }
guard() {
  (cd "$WT" && uv run --locked python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") > "$SD/guard.out" 2>&1 && code=0 || code=$?
  grep -v '^"' "$SD/guard.out" || true
  echo "diagnostics: $(grep -c '^"' "$SD/guard.out" || true)"; summary < "$SD/guard.out"
  echo "exit=$code"
}
echo "== case 1: synthetic context absent (no S12 approval)"
ls "$CD/h1-trust" 2>&1 | sed "s#$SD#<scratchpad>/s12sp2#" || true
guard
mkdir "$CD/h1-trust"
ENTRY="{\"approval_commit\": \"$APPROVAL\", \"manifest_sha256\": \"$MSHA\", \"decision_id\": \"$DID\"}"
echo "== case 2: synthetic context with the S12 approval"
printf '{"schema_version": 1, "approvals": [%s], "revoked": []}\n' "$ENTRY" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
echo "== case 3: synthetic context with the S12 decision_id revoked"
printf '{"schema_version": 1, "approvals": [%s], "revoked": ["%s"]}\n' "$ENTRY" "$DID" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
rm -rf "$SYN" "$SD/guard.out"
