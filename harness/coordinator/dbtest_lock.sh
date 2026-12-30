#!/bin/bash
# Database-touching test commands.
# Usage: harness/coordinator/dbtest_lock.sh [--managed implementor|review|validator --] <command> [args...]
#        harness/coordinator/dbtest_lock.sh --env-db HARNESS_IMPLEMENTOR2_DB -- <command> [args...]
# --managed: run through `manage_role_worktrees.py run` in that role's managed source with its
#   own database binding; no global lock (separate verified databases; the review pool shares one lease in the tool).
# --env-db (second writer): run the command in the current directory with SMI_TEST_DATABASE_URL from the named variable of
#   the database_env_file of harness/config.json; no global lock (own database). The databases of the managed roles are refused. No value is printed.
# Without --managed and --env-db: one job at a time across all agents via a global lock.
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../.." && pwd)"
ENV_FILE="${HARNESS_DB_ENV_FILE:-$(python3 "$HERE/settings.py" database_env_file)}"; LAYOUT="$(python3 "$HERE/settings.py" layout)"
if [ "$1" = "--managed" ]; then
  ROLE="$2"; shift 2; [ "$1" = "--" ] && shift
  RUN_ID="$ROLE-$(date +%Y%m%d%H%M%S)-$$"
  echo "managed run: role=$ROLE run_id=$RUN_ID (outputs/<role>/<generation>/runs/$RUN_ID/stdout.log)" >&2
  [ -r "$ENV_FILE" ] && . "$ENV_FILE"
  cd "$REPO" && uv run --locked python harness/tools/manage_role_worktrees.py run --layout "$LAYOUT" --role "$ROLE" --run-id "$RUN_ID" -- "$@"
  code=$?
  log=$(ls -d "$LAYOUT"/outputs/"$ROLE"/*/runs/"$RUN_ID" 2>/dev/null | head -1)
  [ -n "$log" ] && { echo "--- $log/stdout.log (tail)"; tail -40 "$log/stdout.log" 2>/dev/null; }
  exit $code
fi
if [ "$1" = "--env-db" ]; then
  { set +xv; } 2>/dev/null  # a trace would print the value
  refuse() { echo "dbtest_lock --env-db refused: $1" >&2; exit 2; }
  # Letters are spelled out: a range such as A-Z also matches lower case in some locales.
  case "$2" in
    HARNESS_IMPLEMENTOR_DB|HARNESS_REVIEW_DB|HARNESS_VALIDATOR_DB) refuse "the variable belongs to a managed role" ;;
    *[!ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_]*) refuse "the variable name is not HARNESS_<NAME>_DB" ;;
    HARNESS_?*_DB) ;;
    *) refuse "the variable name is not HARNESS_<NAME>_DB" ;;
  esac
  [ "$3" = "--" ] && [ $# -ge 4 ] || refuse "usage: --env-db HARNESS_<NAME>_DB -- COMMAND [args...]"
  name="$2"; shift 3
  # A syntax error in the file would print its line, so the output of the file is dropped.
  [ -r "$ENV_FILE" ] && . "$ENV_FILE" >/dev/null 2>&1
  value="${!name}"
  [ -n "$value" ] || refuse "$name is not set or is empty"
  # The same variables as the managed mode removes (harness/tools/role_worktrees/database.py, `environment`).
  for v in $(compgen -v | grep -E '^(PG.*|HARNESS_.*_DB|SMI_DATABASE_URL|SMI_TEST_DATABASE_URL)$'); do unset "$v"; done
  export SMI_TEST_DATABASE_URL="$value" PGPASSFILE=/dev/null
  unset value
  exec "$@"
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
