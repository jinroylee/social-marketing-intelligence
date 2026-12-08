#!/bin/sh
# Usage: synthetic_verify.sh <worktree> <scratch-dir>. Runs the guard three times against a synthetic trust context.
set -eu
WT=$1; SD=$2
BASE=5460afeec3b5c26901d48767cdc8d208e706d04f
HEAD_SHA=c641938bff68678c1d384c9eded85165e25b55da
APPROVAL=1f5889f287b9903ea826d3d82b73d2ca54461c8d
MSHA=ad0321fa5d5b60751018dbbfe19803be50e3d053fdb7c665e0edd50f8b13ce3b
DID=S12-signoff-2026-12-08
REAL=$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)
SYN=$SD/synth
rm -rf "$SYN"
git clone -q --no-checkout "$WT" "$SYN"
git -C "$SYN" fetch -q origin "refs/heads/approval/S12-signoff-2026-12-08:refs/heads/approval/S12-signoff-2026-12-08" "$BASE"
git -C "$SYN" checkout -q --detach "$HEAD_SHA"
CD=$(git -C "$SYN" rev-parse --path-format=absolute --git-common-dir)
[ "$CD" != "$REAL" ] || { echo "refusing: synthetic common dir is the real one"; exit 3; }
case "$CD" in "$SD"/*) ;; *) echo "refusing: $CD is outside $SD"; exit 3;; esac
echo "synthetic git-common-dir: <scratchpad>/s12/synth/.git"
guard() { (cd "$WT" && uv run --locked python tools/check_test_integrity.py --repo "$SYN" --base "$BASE" --head "$HEAD_SHA") && echo exit=0 || echo exit=$?; }
echo "== case 1: synthetic context absent (no S12 approval)"
ls "$CD/h1-trust" 2>&1 | sed "s#$SD#<scratchpad>/s12#" || true
guard
mkdir "$CD/h1-trust"
ENTRY="{\"approval_commit\": \"$APPROVAL\", \"manifest_sha256\": \"$MSHA\", \"decision_id\": \"$DID\"}"
echo "== case 2: synthetic context with the S12 approval"
printf '{"schema_version": 1, "approvals": [%s], "revoked": []}\n' "$ENTRY" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
echo "== case 3: synthetic context with the S12 decision_id revoked"
printf '{"schema_version": 1, "approvals": [%s], "revoked": ["%s"]}\n' "$ENTRY" "$DID" > "$CD/h1-trust/context.json"
cat "$CD/h1-trust/context.json"; guard
rm -rf "$SYN"
