#!/bin/bash
# usage: wait_role.sh TERMINAL RESULT_FILE [STALL_MIN] [NORESULT_MIN]
# Exit 0 = result file written; 2 = terminal blocked; 3 = timeout; 4 = no progress for STALL_MIN (default 25).
# Exit 5 = the turn ended without a result: herdr status idle, error or done for NORESULT_MIN (default 10) and no
#          result file. Growth of another role's run log does not reset this timer. Only growth of a run log of the
#          same generation (a background run that this role started, beside RESULT_FILE's dispatches/ folder) resets it.
# Exit 6 = the pane shows the OpenAI content notice. Exit 7 = the pane shows a Claude or Codex usage-limit text.
# The pane checks read only the last 15 lines, and only when herdr does not report the terminal as working.
# Test hooks (defaults keep the normal behaviour): HERDR (CLI path), WAIT_ROLE_POLL (s), WAIT_ROLE_SETTLE (s),
# WAIT_ROLE_NORESULT_SEC (replaces NORESULT_MIN * 60).
T="$1"; R="$2"; STALL=${3:-25}; NORESULT=${4:-10}; HERE="$(cd "$(dirname "$0")" && pwd)"; H="${HERDR:-$(python3 "$HERE/settings.py" terminal_host)}"; LAYOUT="$(python3 "$HERE/settings.py" layout)"
POLL=${WAIT_ROLE_POLL:-10}; SETTLE=${WAIT_ROLE_SETTLE:-15}; NORESULT_SEC=${WAIT_ROLE_NORESULT_SEC:-$(( NORESULT * 60 ))}
b=0; lasth=""; since=$(date +%s); ended_since=""; ownlast="-"
case "$R" in */dispatches/*/result.md) GEN="${R%/dispatches/*}";; *) GEN="";; esac
for i in $(seq 1 1000); do
  if [ -s "$R" ]; then sleep "$SETTLE"; echo "RESULT at $(date +%H:%M:%S)"; head -c 4000 "$R"; exit 0; fi
  s=$($H get "$T" 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin).get('status'))" 2>/dev/null)
  if [ "$s" = "blocked" ]; then b=$((b+1)); else b=0; fi
  if [ $b -ge 3 ]; then echo "BLOCKED at $(date +%H:%M:%S)"; $H read "$T" | grep -v '^\s*$' | tail -25 | cut -c1-200; exit 2; fi
  pane=$($H read "$T" 2>/dev/null)
  if [ "$s" != "working" ]; then
    tail15=$(printf '%s\n' "$pane" | grep -v '^\s*$' | tail -15)
    if printf '%s\n' "$tail15" | grep -qi "This content can.t be shown"; then
      echo "CONTENT NOTICE at $(date +%H:%M:%S): the pane shows the OpenAI content notice; the turn ended without a result"
      printf '%s\n' "$tail15" | cut -c1-200; exit 6
    fi
    if printf '%s\n' "$tail15" | grep -qiE "hit your 5-hour limit|weekly limit|usage limit"; then
      echo "USAGE LIMIT at $(date +%H:%M:%S): the pane shows a usage-limit text; the role cannot continue until the limit resets"
      printf '%s\n' "$tail15" | cut -c1-200; exit 7
    fi
  fi
  own=""; [ -n "$GEN" ] && own=$(find "$GEN/runs" -name stdout.log -exec stat -f "%N:%z" {} \; 2>/dev/null | tr '\n' ' ')
  [ "$own" != "$ownlast" ] && { [ "$ownlast" != "-" ] && ended_since=""; ownlast="$own"; }
  case "$s" in
    idle|error|done)
      [ -z "$ended_since" ] && ended_since=$(date +%s)
      if [ $(( $(date +%s) - ended_since )) -ge $NORESULT_SEC ]; then
        echo "ENDED WITHOUT RESULT at $(date +%H:%M:%S): herdr status $s for $NORESULT_SEC s and no result file $R"
        printf '%s\n' "$pane" | grep -v '^\s*$' | tail -20 | cut -c1-200; exit 5
      fi;;
    *) ended_since="";;
  esac
  # progress = terminal screen change OR growth of any managed run log (a long silent pytest run keeps the screen static)
  runs=$(find "$LAYOUT/outputs" -path '*/runs/*/stdout.log' -mmin -15 -exec stat -f "%N:%z" {} \; 2>/dev/null | tr '\n' ' ')
  h=$( { printf '%s\n' "$pane"; echo "$runs"; } | md5 -q 2>/dev/null)
  if [ "$h" != "$lasth" ]; then lasth="$h"; since=$(date +%s); fi
  if [ $(( $(date +%s) - since )) -gt $(( STALL * 60 )) ]; then echo "STALLED $STALL min at $(date +%H:%M:%S)"; $H read "$T" | grep -v '^\s*$' | tail -20 | cut -c1-200; exit 4; fi
  sleep "$POLL"
done
echo timeout; exit 3
