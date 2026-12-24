#!/bin/bash
# Usage: dispatch.sh <role> <ticket-file> <phase> [preflight options...]
# Runs preflight.py for the role, phase and ticket first and dispatches only if it exits 0 (no pipe can mask a HOLD).
# Phase correction: preflight also checks the round's accepted.md against the Answerer RULE lines (no bypass).
# Types a one-line pointer to the ticket into the role's herdr terminal, only if it is idle.
# The worker writes .scratch/pilot-roadmap/dispatch/<ticket-name>.result.md (see harness/templates/COMPLETION.md).
set -euo pipefail
ROLE="$1"; TICKET="$2"; PHASE="${3:?phase required}"; shift 3
REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence
HC="$REPO/.scratch/pilot-roadmap/tools/hc.sh"
if ! python3 "$REPO/.scratch/pilot-roadmap/tools/preflight.py" --role "$ROLE" --phase "$PHASE" --ticket "$TICKET" "$@"; then echo "PREFLIGHT HOLD: not dispatched"; exit 1; fi
T=$(python3 "$REPO/.scratch/pilot-roadmap/tools/second_writer.py" "$ROLE")  # roles.json, or roles-writer2.json for implementor2
NAME=$(basename "$TICKET" .txt)
RESULT="$REPO/.scratch/pilot-roadmap/dispatch/$NAME.result.md"; REQUEST="$REPO/$TICKET"
ROUTE="$REPO/.scratch/pilot-roadmap/tools/tickets/$NAME.route.json"
if [ -f "$ROUTE" ]; then  # H2 managed routing: exact request.txt / result.md of the route
  REQUEST=$(python3 -c "import json;print(json.load(open('$ROUTE'))['request'])"); RESULT=$(python3 -c "import json;print(json.load(open('$ROUTE'))['result'])")
  cmp -s "$REQUEST" "$REPO/$TICKET" || { echo "route request differs from ticket"; exit 1; }
  [ "$(python3 -c "import json;print(json.load(open('$ROUTE'))['terminal']['handle'])")" = "$T" ] || { echo "route terminal differs from roles.json"; exit 1; }
fi
[ -e "$RESULT" ] && { echo "result file already exists: $RESULT"; exit 1; }
grep -q "Completion protocol (herdr" "$REQUEST" || { echo "ticket lacks the herdr completion protocol line"; exit 1; }
"$HC" send "$T" "New task from your coordinator. Read $REQUEST in full now and do it exactly as written. When finished, follow its Completion protocol: write $RESULT and end your turn." >/dev/null
echo "dispatched role=$ROLE terminal=$T ticket=$TICKET result=$RESULT at $(date '+%H:%M:%S')"
