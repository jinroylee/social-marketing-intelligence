#!/bin/bash
# Usage: wait.sh <role> <ticket-file>   (run in the background right after dispatch.sh)
# Waits until the result file exists and the role's terminal is no longer working, then prints the result file
# and the screen tail (exit 0). Exit 2 if the terminal is blocked/errored/exited, or idle for 2 minutes without a result file.
REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence
HC="$REPO/.scratch/pilot-roadmap/tools/hc.sh"
ROLE="$1"; NAME=$(basename "$2" .txt); RESULT="$REPO/.scratch/pilot-roadmap/dispatch/$NAME.result.md"
ROUTE="$REPO/.scratch/pilot-roadmap/tools/tickets/$NAME.route.json"   # H2 managed routing: wait for the route's own result.md
[ -f "$ROUTE" ] && RESULT=$(python3 -c "import json;print(json.load(open('$ROUTE'))['result'])")
T=$(python3 -c "import json;print(json.load(open('$REPO/.scratch/pilot-roadmap/harness/roles.json'))['$ROLE']['handle'])")
sleep 30
idle_since=""
while true; do
  st=$("$HC" wait "$T" --timeout 600 --json 2>/dev/null | python3 -c "import json,sys
try: d=json.load(sys.stdin); print(d.get('status') or d.get('reason') or 'unknown')
except Exception: print('unknown')")
  if [ -f "$RESULT" ] && [ "$st" != "working" ]; then
    date '+%H:%M:%S result ready'; cat "$RESULT"; echo; echo "--- screen tail"; "$HC" read "$T" | tail -8
    if [ -f "$ROUTE" ]; then
      python3 -c "import json,sys;sys.path.insert(0,'$REPO/.scratch/pilot-roadmap/tools');from route import matches;sys.exit(0 if matches(json.load(open('$ROUTE')),open('$RESULT').read()) else 3)" \
        && echo "route identity: MATCH" || { echo "route identity: MISMATCH (role/generation/dispatch_id)"; exit 3; }
    fi
    exit 0
  fi
  case "$st" in
    blocked|error|exited|done) date "+%H:%M:%S terminal $st without result file"; "$HC" read "$T" | tail -12; exit 2;;
    idle) [ -z "$idle_since" ] && idle_since=$(date +%s)
          if [ $(( $(date +%s) - idle_since )) -ge 120 ]; then date '+%H:%M:%S idle without result file'; "$HC" read "$T" | tail -12; exit 2; fi
          sleep 20;;
    *) idle_since="";;
  esac
done
