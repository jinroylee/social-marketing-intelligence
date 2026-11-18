#!/bin/bash
# Database-touching test commands (harness v2 4.5).
# Usage: .scratch/pilot-roadmap/tools/dbtest_lock.sh [--managed implementor|review|validator --] <command> [args...]
# --managed (H2, activated 2026-11-18): run through `manage_role_worktrees.py run` in that role's managed source with its
#   own database binding; no global lock (separate verified databases; the review pool shares one lease in the tool).
# Without --managed: legacy behaviour for unconfigured jobs, one at a time across all agents via a global lock.
REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence
if [ "$1" = "--managed" ]; then
  ROLE="$2"; shift 2; [ "$1" = "--" ] && shift
  RUN_ID="$ROLE-$(date +%Y%m%d%H%M%S)-$$"
  echo "managed run: role=$ROLE run_id=$RUN_ID (outputs/<role>/<generation>/runs/$RUN_ID/stdout.log)" >&2
  [ -r "$HOME/.config/smi/h2-db.env" ] && . "$HOME/.config/smi/h2-db.env"
  cd "$REPO" && uv run --locked python tools/manage_role_worktrees.py run --layout "$HOME/smi-h2" --role "$ROLE" --run-id "$RUN_ID" -- "$@"
  code=$?
  log=$(ls -d "$HOME"/smi-h2/outputs/"$ROLE"/*/runs/"$RUN_ID" 2>/dev/null | head -1)
  [ -n "$log" ] && { echo "--- $log/stdout.log (tail)"; tail -40 "$log/stdout.log" 2>/dev/null; }
  exit $code
fi
LOCK=/tmp/smi-dbtest.lock
until mkdir "$LOCK" 2>/dev/null; do
  holder=$(cat "$LOCK/pid" 2>/dev/null)
  if [ -n "$holder" ] && ! kill -0 "$holder" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  sleep 5
done
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT
"$@"
