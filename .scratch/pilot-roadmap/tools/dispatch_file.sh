#!/bin/bash
# Usage: [TID=<existing task>] dispatch_file.sh <terminal_handle> <spec_file> <title> <label>
# Creates a task, dispatches it without injection, saves the preamble to the repo, and types a one-line pointer + raw Enter.
set -e
H="$1"; SPEC="$2"; TITLE="$3"; LABEL="$4"
REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence
cd "$REPO"
TID=${TID:-$(orca orchestration task-create --spec-file "$SPEC" --task-title "$TITLE" --run run_72c6e4008d8f --json | python3 -c "import json,sys;d=json.load(sys.stdin);r=d['result'];t=r.get('task') if isinstance(r.get('task'),dict) else r;print(t.get('id') or t.get('taskId') or r.get('taskId'))")}
OUT=$(orca orchestration dispatch --task "$TID" --to "$H" --run run_72c6e4008d8f --return-preamble --json)
DID=$(echo "$OUT" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['result']['dispatch']['id'])")
F=".scratch/pilot-roadmap/dispatch/${DID}-${LABEL}.md"
echo "$OUT" | python3 -c "import json,sys;d=json.load(sys.stdin);open('$F','w').write(d['result']['preamble'])"
grep -q "$DID" "$F" || { echo "preamble missing dispatch id"; exit 1; }
orca terminal send --terminal "$H" --text "New Orca dispatch from your coordinator (dispatch $DID, task $TID). Read $REPO/$F in full now and follow it exactly as your dispatched worker preamble and TASK; use the task and dispatch IDs it contains for every orca orchestration command." --json >/dev/null
sleep 2
orca terminal send --terminal "$H" --text $'\r' --json >/dev/null
sleep 8
echo "task=$TID dispatch=$DID file=$F"
orca terminal read --terminal "$H" --screen --json | python3 -c "import json,sys; d=json.load(sys.stdin); t=d['result']['terminal']['tail']; print('\n'.join(t[-5:]))"
