#!/bin/bash
# usage: wait_role.sh TERMINAL RESULT_FILE [STALL_MIN]
T="$1"; R="$2"; STALL=${3:-25}; H="$HOME/.local/bin/herdr-core"
b=0; lasth=""; since=$(date +%s)
for i in $(seq 1 1000); do
  if [ -s "$R" ]; then sleep 15; echo "RESULT at $(date +%H:%M:%S)"; head -c 4000 "$R"; exit 0; fi
  s=$($H get "$T" 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin).get('status'))" 2>/dev/null)
  if [ "$s" = "blocked" ]; then b=$((b+1)); else b=0; fi
  if [ $b -ge 3 ]; then echo "BLOCKED at $(date +%H:%M:%S)"; $H read "$T" | grep -v '^\s*$' | tail -25 | cut -c1-200; exit 2; fi
  # progress = terminal screen change OR growth of any managed run log (a long silent pytest run keeps the screen static)
  runs=$(find "$HOME/smi-h2/outputs" -path '*/runs/*/stdout.log' -mmin -15 -exec stat -f "%N:%z" {} \; 2>/dev/null | tr '\n' ' ')
  h=$( { $H read "$T" 2>/dev/null; echo "$runs"; } | md5 -q 2>/dev/null)
  if [ "$h" != "$lasth" ]; then lasth="$h"; since=$(date +%s); fi
  if [ $(( $(date +%s) - since )) -gt $(( STALL * 60 )) ]; then echo "STALLED $STALL min at $(date +%H:%M:%S)"; $H read "$T" | grep -v '^\s*$' | tail -20 | cut -c1-200; exit 4; fi
  sleep 10
done
echo timeout; exit 3
