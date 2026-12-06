#!/bin/sh
# Usage: synthetic_verify.sh <worktree> <scratch-dir>. Runs the guard three times against a synthetic trust context.
set -eu
WT=$1; SD=$2
BASE=d952b3da4ddb3351559a86db174db381552596ea
HEAD_SHA=56f53324a16cd49d822db1c93574d172f7e9e188
APPROVAL=e08b8403109ae8e8e484e3ad0692429f90fb1329
MSHA=6d63443dfe1a7c49e1598d2b7e97bf9edf0710e40c873da1fab28d648b6b652e
DID=S17-signoff-2026-12-07
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth
rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "refs/heads/approval/S17-signoff-2026-12-07:refs/heads/approval/S17-signoff-2026-12-07" "$BASE"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
echo "synthetic git-common-dir: <scratchpad>/s17/synth/.git"
guard() { (cd "$WT" && uv run --locked python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") && echo exit=0 || echo exit=$?; }
echo "== case 1: synthetic context absent (no S17 approval)"
ls "$CD/h1-trust" 2>&1 | sed "s#$SD#<scratchpad>/s17#" || true
guard
mkdir "$CD/h1-trust"
ENTRY="{\"approval_commit\": \"$APPROVAL\", \"manifest_sha256\": \"$MSHA\", \"decision_id\": \"$DID\"}"
echo "== case 2: synthetic context with the S17 approval"
printf '{"schema_version": 1, "approvals": [%s], "revoked": []}\n' "$ENTRY" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
echo "== case 3: synthetic context with the S17 decision_id revoked"
printf '{"schema_version": 1, "approvals": [%s], "revoked": ["%s"]}\n' "$ENTRY" "$DID" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
rm -rf "$SYN"
