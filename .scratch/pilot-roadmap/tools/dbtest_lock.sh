#!/bin/bash
# Run one database-touching test command at a time across all agents (harness v2 4.5, until H2).
# Usage: .scratch/pilot-roadmap/tools/dbtest_lock.sh <command> [args...]
LOCK=/tmp/smi-dbtest.lock
until mkdir "$LOCK" 2>/dev/null; do
  holder=$(cat "$LOCK/pid" 2>/dev/null)
  if [ -n "$holder" ] && ! kill -0 "$holder" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  sleep 5
done
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT
"$@"
