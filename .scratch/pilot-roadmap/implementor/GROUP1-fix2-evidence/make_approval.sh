#!/bin/sh
# Usage: make_approval.sh <worktree> <manifest> <parent>
# Commits the manifest as tools/check_approvals.json on top of <parent> with a temporary index (Git plumbing),
# and points approval/S28-M2-L1-D1-signoff-2 at it. The worktree branch, index and files do not change.
set -eu
WT=$1; M=$2; PARENT=$3
TMP=$(mktemp -d "${TMPDIR:-/tmp}/g1idx.XXXXXX")
export GIT_INDEX_FILE=$TMP/index
git -C "$WT" read-tree "$PARENT"
OID=$(git -C "$WT" hash-object -w "$M")
git -C "$WT" update-index --add --cacheinfo "100644,$OID,tools/check_approvals.json"
TREE=$(git -C "$WT" write-tree)
COMMIT=$(printf 'approval(S28-M2-L1-D1): request exact protected-path and approved test-change sign-off\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\n' | git -C "$WT" commit-tree "$TREE" -p "$PARENT")
git -C "$WT" update-ref refs/heads/approval/S28-M2-L1-D1-signoff-2 "$COMMIT"
rm -rf "$TMP"
echo "$COMMIT"
