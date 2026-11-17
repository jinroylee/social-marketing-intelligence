#!/bin/bash
# Usage: dispatch.sh <role> <ticket-file>   (run preflight.py first; dispatch only on its own exit 0)
# Types a one-line pointer to the ticket into the role's herdr terminal, only if it is idle.
# The worker writes .scratch/pilot-roadmap/dispatch/<ticket-name>.result.md (see harness/templates/COMPLETION.md).
set -euo pipefail
ROLE="$1"; TICKET="$2"
REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence
HC="$REPO/.scratch/pilot-roadmap/tools/hc.sh"
T=$(python3 -c "import json;print(json.load(open('$REPO/.scratch/pilot-roadmap/harness/roles.json'))['$ROLE']['handle'])")
NAME=$(basename "$TICKET" .txt)
RESULT=".scratch/pilot-roadmap/dispatch/$NAME.result.md"
[ -e "$REPO/$RESULT" ] && { echo "result file already exists: $RESULT"; exit 1; }
grep -q "Completion protocol (herdr" "$REPO/$TICKET" || { echo "ticket lacks the herdr completion protocol line"; exit 1; }
"$HC" send --if idle "$T" "New task from your coordinator. Read $REPO/$TICKET in full now and do it exactly as written. When finished, follow its Completion protocol: write $REPO/$RESULT and end your turn." >/dev/null
echo "dispatched role=$ROLE terminal=$T ticket=$TICKET result=$RESULT at $(date '+%H:%M:%S')"
