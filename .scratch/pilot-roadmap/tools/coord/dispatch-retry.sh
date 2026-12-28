#!/bin/bash
# usage: dispatch-retry.sh <role> <ticket-id> <phase>; retries every 30 s up to 120 times; commits check records and scratch files before each try.
# DO NOT start a second copy for a ticket that already landed (it would dispatch a duplicate).
role="$1"; id="$2"; phase="$3"
R=/Users/makinarocks/workspace/personal/social-marketing-intelligence
cd "$R" || exit 1
for i in $(seq 1 120); do
  git add .scratch/pilot-roadmap >/dev/null 2>&1; git commit -q -m "chore(scratch): records

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_018YnhK1FAFk6rfCjAKALEmt" >/dev/null 2>&1
  out=$(.scratch/pilot-roadmap/tools/dispatch.sh "$role" ".scratch/pilot-roadmap/tools/tickets/$id.txt" "$phase" 2>&1)
  echo "$out" | grep -v "^PASS" | cut -c1-160 | head -3 | sed "s/^/DISPATCH try $i: /"
  if echo "$out" | grep -q "dispatched role"; then break; fi
  sleep 30
done
.scratch/pilot-roadmap/tools/wait.sh "$role" ".scratch/pilot-roadmap/tools/tickets/$id.txt"
