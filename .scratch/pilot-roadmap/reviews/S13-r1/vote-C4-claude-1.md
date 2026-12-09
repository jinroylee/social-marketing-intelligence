# Vote C4 (voter claude-1)

Vote: REAL. Severity: MINOR (input is synthetic: only an SQL tamper of the stored JSON can give a list/object `kind`; no tree file or documented caller writes one). own_repro=true.

Requirement: S13-contract Definitions "Known values" (S13-G22): an actor is known only with `kind` `human` or `automation`; "Another stored value reads as null." AC6: each `resumed_by` entry is "a known actor or null". E71/E72 put SQL tamper of `resumed_by` / `execution_actor` in scope with "each read 200".
Cause: `src/smi_tasks/progress.py:79` `value['kind'] in {'human', 'automation'}` hashes the unchecked `kind`; a list or dict raises TypeError. Caller `src/smi_tasks/lineage/current.py:57` (`_attempt`) maps every `resumed_by` entry through it, so TR4 fails. Both files are new in the range (not pre-existing). The same function serves TR2 `execution.owner` (`status.py`, while a live session holds the task); I did not probe that variant.

Probe (own file OUT/vote-C4-claude-1-work/test_probe.py: real F13 task, run to completion, then SQL `UPDATE acquisition_attempts SET resumed_by=%s::jsonb WHERE task_id=%s`, then real HTTP GET /tasks/{id}/lineage?synthetic=true):
  PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
  (managed run review-20261210042909-60470, source_sha 81f0be22db7d)
Literal output:
  KNOWN_ACTOR "root" None
  KNOWN_ACTOR 7 None
  KNOWN_ACTOR null None
  KNOWN_ACTOR [] TypeError cannot use 'list' as a set element (unhashable type: 'list')
  KNOWN_ACTOR {} TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
  .TR4 "root" HTTP 200 [null]
  .TR4 [] HTTP 503 "unavailable"
  .TR4 {} HTTP 503 "unavailable"
  4 passed, 1 warning in 3.50s
Control: a string kind outside the list ("root") reads as null with HTTP 200, as the contract asks; list/object kind gives HTTP 503 instead of `[null]` with 200.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
