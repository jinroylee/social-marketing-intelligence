# S13 round 1 — blind votes (Claude voters)
Each candidate C1..C7 has two fresh, independent voter subagents (claude-1, claude-2). Each voter got the voter template, its own candidate file (candidate-Cn.md), OUT/inputs/*, REVIEW.md, the commit range and the baseline. Voters saw no other vote, no hunt file, no candidates.md and no other agent's work. Each vote below is copied verbatim from its file vote-Cn-claude-k.md.
Provenance: vote-C1-claude-1, vote-C1-claude-2 and vote-C2-claude-1 come from the previous review lead's session (Codex). This lead kept them unchanged. The other 11 votes were cast in this session. Database probes ran only through `dbtest_lock.sh --managed review`. Some launches got `busy` from the shared review lease, ran no tests, and were retried. vote-C2-claude-1 did not get a database lease and relies on the hunter's reproduction (own_repro=false).

## C1

### C1 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

- AC4 explicitly requires a wrong-type stored `progress` object to read as `{"state":"unreadable","code":"task_value_unreadable"}` with HTTP 200; `docs/tasks.md:837` repeats it.
- S13-G20 allows unreadable or empty generally, but does not override AC4's specific projection; no decided-point exception covers this field.
- Independently admitted an F13 campaign task, changed only `progress` to JSON string `"not-an-object"`, and read the real HTTP TR2 route.
- Own probe: `test_vote_c1_claude_1.py::test_wrong_type_progress_marker`, run through `dbtest_lock.sh --managed review -- env ... uv run --locked --no-sync python -m pytest -p no:cacheprovider ... -s -q`.
- Managed run: `review-20261209171536-69962`, source HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`.
- Literal output: `OWN_C1 {"http": 200, "progress": {"phase": "queued"}}`
- Literal assertion: `E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}`
- Literal result: `1 failed, 1 warning in 2.23s`.
- `store.py:549` replaces every non-dict progress with a status-phase fallback; new `status.py:212,228` projects that fallback as recorded progress.
- Scope: the TR2 progress projection; non-object stored values are all routed through the same fallback.
- The valid task is producer-created, but the damaged progress requires synthetic SQL input, so severity is MINOR under REVIEW.md.
- Database lease released after this focused probe; no further database commands.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C1 — claude-2

# C1 — claude-2
Vote: REAL. Severity: MINOR. own_repro: true.
AC4's final bullet explicitly names `progress`: a wrong-type stored object/list reads as the unreadable value with code `task_value_unreadable`; TR2 answers 200. `docs/tasks.md:837` repeats this requirement.
S13-G20 allows unreadable or empty generally; AC4 supplies the more specific TR2 requirement. No decided point exempts progress.
At pinned HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`, `src/smi_tasks/store.py:549` replaces every non-dict progress value with the status fallback; `src/smi_tasks/status.py:212,228` projects that as normal progress.
Independent probe `test_c1_claude2_probe.py::test_wrong_type_progress_http` admits a real F13 campaign task, confirms the normal HTTP result, stores the JSON string `"wrong-progress-type"` through SQL, and reads the actual loopback HTTP TR2 again.
Executed under the explicitly granted database lease:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/src:/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/c1-claude2-uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/c1-claude2-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/test_c1_claude2_probe.py
```
Literal output:
```text
C1_INDEPENDENT {"after_http": 200, "after_progress": {"phase": "queued"}, "before_http": 200, "before_progress": {"phase": "queued"}}
E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}
1 failed, 1 warning in 2.21s
```
Managed run: `review-20261209171618-70894`; database lease explicitly released after completion.
The wrong-type input is synthetic; no documented producer is claimed to emit it, so MINOR is the severity ceiling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C2

### C2 — claude-1

REAL — MINOR (synthetic input); own_repro=false.

S13-G5 says each committed phase entry is one event and a replay of the same commit is not written again.
The contract's Effect identity definition and docs/tasks.md:777 give replay suppression no retention exception.
At pinned HEAD 81f0be22db7d82adfb86c822c6f21d01d7c5cb58, src/smi_tasks/progress.py:139 deduplicates only on the retained `(task_id,effect)` row.
The deletion at src/smi_tasks/progress.py:142 removes that identity when it leaves the newest 1,000 events.
Replaying it then inserts a new row and advances the head, as the candidate claims.
The supplied candidate's PostgreSQL reproduction literally reports:
`FREPLAY {"after_head": 1003, "before_head": 1002, "removed_through": 3}`
`E       assert 1003 == 1002`
This affects every expired effect identity in the shared writer; no documented end-to-end worker replay path is established.
Synthetic owner-written later events limit severity to MINOR under REVIEW.md.
I prepared independent test_c2_claude1_probe.py with a worker-produced original wait and a retained-replay control.
I requested the required database lease and waited; no explicit grant arrived, and the parent agent became errored.
I therefore did not execute a database command and rely on the supplied candidate reproduction for runtime evidence.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":false}

### C2 — claude-2

# Vote C2 (claude-2)

Vote: NOT REAL. Severity: MINOR (it would be MINOR at most if counted; synthetic input).

Evidence:
- My probe (vote-C2-claude-2-work/test_probe.py): one real worker run, a replay of its real `evidence_committed:<a>:<o>` effect, 1,000 owner-written events, then the same replay again. Run review-20261210043119-63302:
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$TREE/src:$TREE/tests UV_CACHE_DIR=$W/uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp $W/tmp -s -q $W/test_probe.py`
  WORKER_EFFECTS ["accepted", "collecting:<id>", "evidence_committed:<id>:<id>", "canonical_committed:<id>:<id>", "publication_prepared:<id>:<id>", "interpretation_prepared:<id>:<id>", "publication_committed:<id>", "completed"]
  REPLAY {"control_head": 8, "before_head": 1008, "oldest": 9, "original_rows_before": 0, "after_head": 1009, "original_rows_after": 1}
  1 passed, 1 warning in 1.94s
  So the mechanics are as the hunter says: a replay is deduplicated while its row is retained (head stays 8), and is written again after retention removed the row.
- The deviation is not from the binding contract. The contract ties deduplication to a row that exists:
  S13-contract "Effect identity": "An insert whose effect identity exists for the task writes no row and does not raise (ON CONFLICT DO NOTHING)".
  AC1: "A replay of a commit with an existing effect identity writes no event (S13-G5)".
  "Retained events": "The transaction that writes an event removes the older events of that task."
  After retention, the effect identity no longer exists. progress.py:139-145 does what these lines say; docs/tasks.md:773 states the same mechanism.
- No reachable path: the hunter claims none, and I found none. Each worker effect key is single-shot or carries the claim's incremented recovery_count (docs/tasks.md table; worker.py:183,299,309,473):
  - collecting: only on the queued insert.
  - resumed: recovery_count+1, in the claim transaction.
  - waiting/prepared: <rc> of the current execution, one write each.
  - completed/accepted: once.
  - evidence/canonical: runner.resume fires on_commit once per new commit (runner.py:195,263-266).
  Even E70's "replay" in the contract is a direct progress.record call (tests/test_task_events.py:218-221).
  A replay of a commit whose event has fallen 1,000 events behind cannot happen through any caller in the tree. The only way to get one is to call the internal writer directly.
- If the owner wants deduplication to outlive retention (G5 read as "never again, ever"), that is a new requirement. It is not a divergence from S13-contract.
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C3

### C3 — claude-1

# Vote C3 — claude-1

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper of stored coverage; REVIEW.md caps synthetic-only at MINOR). own_repro=true.

Requirement: contract AC4 "A stored JSON value of a wrong type (S13-G20): a count or scalar reads as null; ... TR2 answers HTTP 200."; constraints S13-G20 "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". TR2 `interpretation` is "(status and the six counts) or null".
Defect: src/smi_tasks/status.py:126 `interpretation.get('status') not in INTERPRETATION_STATUSES` tests frozenset membership before a type check; an unhashable list/object raises TypeError. Control: src/smi_tasks/lineage/__init__.py:104 checks `isinstance(status, str)` first (TR4 stays 200). status.py is new in the range (absent at 4499aa6), so not pre-existing.
Probe (my own): OUT/vote-C3-claude-1-work/test_probe.py; sets coverage.interpretation.status by jsonb_set on a completed F13 campaign task, then owner `tasks.status`, and `ReviewApp.api.handle` GET /api/v1/tasks/<id> and /lineage.
Command (from TREE): dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=.../uv-cache uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py   (run_id review-20261210043013-61659)
Literal output:
CASE interpretation.status=[]
OWNER status RAISES TypeError cannot use 'list' as a set element (unhashable type: 'list')
HTTP /tasks/<id> 503 unavailable
HTTP /tasks/<id>/lineage 200 ok
CASE interpretation.status={}
OWNER status RAISES TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
HTTP /tasks/<id> 503 unavailable
HTTP /tasks/<id>/lineage 200 ok
CASE interpretation.status=["prepared"]
OWNER status RAISES TypeError cannot use 'list' as a set element (unhashable type: 'list')
HTTP /tasks/<id> 503 unavailable
CASE interpretation.status="x"   -> OWNER interpretation = None; HTTP /tasks/<id> 200 ok (control)
CASE interpretation.status=5     -> OWNER interpretation = None; HTTP /tasks/<id> 200 ok (control)
5 passed, 1 warning in 4.02s
Conclusion: hashable wrong types read as null, unhashable ones (list, object) crash TR2 with 503, contrary to AC4/S13-G20. Reachable only by tampering stored JSON, so MINOR.
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C3 — claude-2

# Vote C3 (claude-2)

Vote: REAL. Severity: MINOR (input reachable only by SQL tamper of stored `coverage`, so synthetic; REVIEW.md cap). own_repro=true.

Requirement: S13-contract AC4 (S13-G20): "A stored JSON value of a wrong type: a count or scalar reads as null; an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200." Constraint S13-G20: "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty."
Cause: `src/smi_tasks/status.py:126` tests `interpretation.get('status') not in INTERPRETATION_STATUSES` (a frozenset, line 38) with no `isinstance(..., str)` guard, so an unhashable list/dict raises TypeError. Control: `lineage/__init__.py:104` guards with `isinstance(status, str)`, and TR4 stays 200. Not pre-existing: status.py and TR2 are new in the range.

Probe: OUT/vote-C3-claude-2-work/test_probe.py (finished F13 campaign task via `campaign_task`+`run`; SQL `jsonb_set(coverage,'{interpretation}', {"status": X})`; owner `tasks.status`, real HTTP TR2 and TR4 via `served_tasks`).
Command (from TREE):
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
Managed run: review-20261210042800-59016. Literal output:
VOTEPROBE ["prepared"] | owner status(): TypeError: cannot use 'list' as a set element (unhashable type: 'list') | TR2 503 unavailable | TR4 200
VOTEPROBE {"s": 1} | owner status(): TypeError: cannot use 'dict' as a set element (unhashable type: 'dict') | TR2 503 unavailable | TR4 200
VOTEPROBE 7 | owner status(): RETURN | TR2 200 None | TR4 200
VOTEPROBE "prepared" | owner status(): RETURN | TR2 200 None | TR4 200
4 passed, 1 warning in 5.54s

A list or object as the interpretation status makes TR2 answer 503 instead of 200 with `interpretation` null. The hashable wrong type (integer 7) and the valid string control both give 200. This is the hunter's claim, reproduced independently.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C4

### C4 — claude-1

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

### C4 — claude-2

# Vote C4 (voter claude-2)

Vote: REAL. Severity: MINOR (the input is synthetic: only an SQL tamper of `acquisition_attempts.resumed_by` gives a non-string `kind`).

Requirement: S13-contract.md line 37, Definitions "Known values" (S13-G22): an actor is known only with `kind` `human` or `automation`; "Another stored value reads as null". AC6 (line 122): each `resumed_by` entry is "a known actor or null". E71/S13-G20: tampered attempt JSON still gives TR4 200.
Cause: `src/smi_tasks/progress.py:79` tests `value['kind'] in {'human', 'automation'}` with no `isinstance(str)` check, so an unhashable kind raises TypeError. `lineage/current.py:57` calls it for each `resumed_by` item. TR4 answers 503. A string kind (`"root"`) gives null, as required.

Own probe: OUT/vote-C4-claude-2-work/test_probe.py (F13 campaign task, worker run, SQL `UPDATE acquisition_attempts SET resumed_by=%s::jsonb WHERE task_id=%s`, real HTTP TR4 `/tasks/{id}/lineage?synthetic=true`, and TR2).
Command (from TREE): dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=".../vote-C4-claude-2-work/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=".../vote-C4-claude-2-work" --basetemp ".../vote-C4-claude-2-work/tmp" -s -q ".../vote-C4-claude-2-work/test_probe.py"
Managed run: review-20261210043027-62200 (an earlier attempt, review-20261210043017-61881, reported busy and ran nothing).
Literal output (envelope cut at 200 chars by the probe):
```
PURE [] TypeError cannot use 'list' as a set element (unhashable type: 'list')
PURE {} TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
PURE "root" None
.TR4 [{"actor_id": "w", "kind": "root"}] HTTP 200 resumed_by [None] | TR2 HTTP 200
.TR4 [{"actor_id": "w", "kind": []}] HTTP 503 resumed_by {"api_version": 1, "kind": "error", ... | TR2 HTTP 200
.TR4 [{"actor_id": "w", "kind": {}}] HTTP 503 resumed_by {"api_version": 1, "kind": "error", ... | TR2 HTTP 200
4 passed, 1 warning in 3.95s
```
Not pre-existing: `known_actor` and the TR4 projection are new in the commit range. Severity is MINOR (not MAJOR) because no documented writer stores a non-string kind: workers write `ActorContext` values. The same validator also reads the TR2 `execution_actor`, but I did not probe that path.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C5

### C5 — claude-1

# Vote C5 (claude-1)

Vote: REAL. Severity: MINOR (synthetic input only: SQL tamper of `scope`/`supplementation`, no file or documented caller writes these shapes). PRE-EXISTING tag agreed (same operations at 4499aa6), but S13 now explicitly requires tolerance.

Requirement: contract AC4 "A stored JSON value of a wrong type (S13-G20): ... an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200"; AC6 "A stored JSON value of a wrong type ... in the task row ... TR4 answers HTTP 200 (S13-G20)"; constraint S13-G20 "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". Code at head: store.py:538 runs `scope - 'selection_policy' - 'capability'` in SQL for any non-dict scope (fails on a jsonb scalar); store.py:566-568 `dict(row['supplementation'])` and iterates `support` unchecked; lineage/__init__.py:72 `'schedule' in task['scope']` before `in task['scope']['schedule']`.

Own probe (own_repro=true): OUT/vote-C5-claude-1-work/test_probe.py; F13 campaign task run once, then SQL `UPDATE acquisition_tasks SET <col>=<json>`; owner `read`, `TaskLineage.read`, HTTP TR2/TR4.
Command: dbtest_lock.sh --managed review -- env PYTHONPATH=$TREE/src:$TREE/tests uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py  (run_id review-20261210043133-63855; 8 passed, probes print, do not assert)
Literal output (condensed one line per case; order: owner read | TaskLineage | TR2 | TR4):
  scope null      InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope 7         InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope "x"       InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope []        RETURN | RETURN | HTTP 200 | HTTP 200   (control)
  scope {"schedule": 3}  RETURN | TypeError: argument of type 'int' is not a container or iterable | HTTP 200 | HTTP 503
  supplementation "x"    ValueError: dictionary update sequence element #0 has length 1; 2 is required | same | HTTP 503 | HTTP 503
  supplementation {"support": 2}       TypeError: 'int' object is not iterable | same | HTTP 503 | HTTP 503
  supplementation {"support": [null]}  TypeError: 'NoneType' object is not subscriptable | same | HTTP 503 | HTTP 503

Conclusion: a scalar `scope` (named in AC4's list) makes TR2 and TR4 answer 503 and the owner read raise, contrary to AC4/AC6/S13-G20; the `scope.schedule` and `supplementation` shapes break TR4 (and TR2 for supplementation) the same way. The array control shows the tolerant path exists but misses scalars. Reachable only through direct database tampering, hence MINOR.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C5 — claude-2

# Vote C5 (claude-2)

Vote: REAL. Severity: MINOR (reachable only by an SQL tamper of stored task JSON, so synthetic input; REVIEW.md caps it at MINOR). own_repro=true.

Requirement: S13-contract AC4 "A stored JSON value of a wrong type (S13-G20): ... an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200." AC6: a wrong-type value "in the task row ... reads as the empty value of its type or as the unreadable value; TR4 answers HTTP 200 (S13-G20)". Constraint S13-G20: "The task reads return HTTP 200 ...". AC13 allows the shared reader to change for exactly this case. Not listed in S13-decided.md known limits.
Code at head 81f0be2: store.py:538 runs `scope - 'selection_policy' - 'capability'` in SQL for any non-dict scope (scalar -> PostgreSQL error); store.py:566/568 `dict(row['supplementation'])` and iteration of `support` without type checks; lineage/__init__.py:72 `'schedule' in task['scope']` then indexes `scope['schedule']` unguarded. Same operations in baseline 4499aa6 (store.py:497,522,524; lineage:70), so the owner defect is PRE-EXISTING, but the new S13 routes TR2/TR4 inherit it against the explicit S13 contract.

Probe (own file vote-C5-claude-2-work/test_probe.py; F13 campaign task, run once, then SQL tamper of one column):
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
run_id review-20261210043243-65341; literal output:
PROBE scope=null | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope="x" | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope=7 | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: InvalidParameterValue: cannot delete from scalar | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope={"schedule": null} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 503
PROBE scope={"schedule": 3} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 503
PROBE supplementation="x" | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: ValueError: dictionary update sequence element #0 has length 1; 2 is required | TR2 HTTP 503 | TR4 HTTP 503
PROBE supplementation={"support": 2} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: TypeError: 'int' object is not iterable | TR2 HTTP 503 | TR4 HTTP 503
PROBE supplementation={"support": [null]} | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: TypeError: 'NoneType' object is not subscriptable | TR2 HTTP 503 | TR4 HTTP 503
PROBE scope=[] | before TR2/TR4 ('HTTP 200', 'HTTP 200') | owner read: RETURN | TR2 HTTP 200 | TR4 HTTP 200   (control)
9 passed, 1 warning in 15.72s

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6

### C6 — claude-1

# Vote C6 (voter claude-1)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper of acquisition_tasks.scope). own_repro=true.

Requirement: contract AC7 "No S13 read holds source prose, a caption, ... a file or manifest path, a URL other than an in-app link ... The only free text is the human-entered purpose, search_queries and discovery.query of the TR2 scope"; contract line 95 / S13-G20 "a count or scalar reads as null". Code: src/smi_tasks/status.py:85-88 (`_scope` copies stored values under allowlisted keys without type or value checks); TR4 forwards `trace['authority']` (src/smi_tasks/lineage/current.py:115), built at src/smi_tasks/lineage/__init__.py:68-72 (identical at baseline 4499aa6: that copy is PRE-EXISTING; its public TR4 forwarding and the TR2 projection are new in range).
Synthetic only: real producers write closed values (store.py:84 route 'fixture-json'; contracts.py:95 restricts manifest adapter to {'fixture-json', ROUTE, LIVE_ROUTE}); untampered fixture shows route 'fixture-json', route_version 'offline-fixture-v1', a hex manifest_hash. So MINOR at most (REVIEW.md).
Own probe (F13 task via campaign_task + OfflineTaskWorker, then UPDATE acquisition_tasks SET scope=... ; real HTTP TR2/TR4):
  cd TREE; PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$W" --basetemp "$W/tmp" -s -q "$W/test_probe.py"
  (W=OUT/vote-C6-claude-1-work; run_id review-20261210043354-66452; first attempt review-20261210043248-65609 was "busy", no test ran)
Literal output:
  BEFORE {"route": "fixture-json", "route_version": "offline-fixture-v1", "manifest_hash": "288f5121759535d1072fe44d0f77664de856203ebb326421e429da8148fbc070"}
  TR2 200 {"route": "/home/op/manifests/private.json", "route_version": {"caption": "C6 caption text"}, "manifest_hash": "https://cdn.provider.example/v/123", "brief_id": ["C6 list scalar"], "schedule": {"operator_id": "/etc/secret.json"}}
  TR4 200 {"route": "/home/op/manifests/private.json", "route_version": {"caption": "C6 caption text"}, "brief_id": ["C6 list scalar"], "schedule": {"operator_id": "/etc/secret.json"}}
  1 passed, 1 warning in 1.62s
Conclusion: a file path, a URL and caption text are echoed by TR2 and TR4 (AC7), and wrong-type scalars (route_version object, brief_id list) are returned instead of null (S13-G20). The contract itself treats SQL tamper of stored text as in scope (E20, E72 use `secret /tmp/x.json`), so the requirement applies; the input remains synthetic.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C6 — claude-2

# Vote C6 (claude-2)

Vote: REAL. Severity: MINOR (the input is synthetic: an SQL tamper of `acquisition_tasks.scope`; no product producer writes such values). own_repro=true.

Evidence:
- Code at 81f0be2, `src/smi_tasks/status.py` `_scope`: `{key: stored[key] for key in SCOPE_KEYS if key in stored}`, and the same for `discovery`/`schedule`. This is a key allowlist only. It does not check the type or the value.
- Contract AC4 (G20): "a count or scalar reads as null". AC7: no S13 read holds "a file or manifest path, a URL other than an in-app link"; "The only free text is ... `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`". The contract already uses SQL tamper rows as AC7 tests (E20 `failure_code` `secret /tmp/x.json`, E72).
- My probe is `vote-C6-claude-2-work/test_probe.py`. It runs F13 `campaign_task` and `run`, then SQL `UPDATE acquisition_tasks SET scope=...`, then calls the real HTTP routes.
- Command (from TREE): `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR=$W/uv-cache uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py`. Run id: review-20261210043403-66883. Literal output:
```
BEFORE_TR2 200 {"route": "fixture-json", "route_version": "offline-fixture-v1", "manifest_hash": "288f51...", ..., "purpose": "Fill campaign account coverage", "reference_count": 1}
TR2 200 {"route": "/home/u/manifest.json", "route_version": {"text": "caption prose"}, "manifest_hash": "http://evil.example/x", "purpose": "human purpose", "catalog_digest": 7, "schedule": {"operator_id": "C:/creds/token.txt"}}
TR4 200 {"origin": "campaign", ..., "route": "/home/u/manifest.json", "route_version": {"text": "caption prose"}, "approval": null, "schedule": {"operator_id": "C:/creds/token.txt"}}
1 passed
```
- TR2 is new in this range. It shows a wrong-type scalar (`route_version` object, `catalog_digest` integer) as stored, but G20 says these read as null. It also shows a path and a URL in non-free-text keys, which AC7 does not permit.
- TR4: the authority copy in `TaskLineage.read` (lineage/__init__.py:67-72) is PRE-EXISTING (the baseline 4499aa6 has the same lines). AC6 says TR4 forwards "the installed `TaskLineage.read` `authority`", and AC13 freezes that owner result. So the TR4 half is only the new public forwarding of PRE-EXISTING behaviour. The TR2 half is the clear in-range divergence.
- Reachability: only through direct SQL tamper. Real producers write closed route, hash and actor values (see BEFORE_TR2). This makes it MINOR at most.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C7

### C7 — claude-1

# Vote C7 — claude-1

Vote: REAL. Severity: MINOR (the input is synthetic: the prepared support is set by SQL; I found no worker path that stores two derivations of one observation for one task). own_repro=true.

Evidence:
- Contract AC6: "A support item is a distinct (`observation_id`, `derivation_id`) pair of the prepared support of the task's attempts and of its publications". It also says that with `support_count` ≤ 10,000 the read checks all items and leaves out and counts denied/revoked items, "the other keys of TR4 stay in the read; the envelope stays `governed`" (S13-Q8: "keeps the rest of the read visible").
- `src/smi_tasks/lineage/current.py:80-88` deduplicates pairs, then sends all of them in one `IngestedEvidence.validity` call. `src/smi_ingestion/support/reader.py:75` raises `invalid_support_selection` when observation IDs repeat. `current.py:106-109` re-raises any code other than the two not-found codes, so the route answers 400.
- My probe is different from the hunter's: only the attempt support moves to a real second derivation (O, D2) made by `CanonicalWriter.apply`. The publication keeps (O, D1), so the two distinct pairs come from attempt and publication support.
- Probe: `OUT/vote-C7-claude-1-work/test_probe.py`
- Command: `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p no:cacheprovider -p conftest --basetemp "$W/tmp" -s -q "$W/test_probe.py"`
- Managed run review-20261210043431-67983 (also review-20261210043419-67461, same result). Literal output:

```text
BEFORE 200 1 0
DERIVATIONS True
PORT invalid_support_selection
AFTER 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None} {}
1 failed, 2 warnings in 2.21s
```

- Result: the expected result is HTTP 200 with `support_count` 2 and the superseded pair in `support_restricted`. The actual result is HTTP 400 with no lineage data. The claim reproduces. S13-decided.md has no item about this case.
- Reachability: in the worker (`worker.py:376-431`), each attempt stores the support of its own run, and the publication support is equal to that attempt support (`store.py:611-612`). I found no real path that makes this shape, so I rate it MINOR, as REVIEW.md requires for synthetic input.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

### C7 — claude-2

# Vote C7 (claude-2)

Vote: REAL. Severity: MINOR (synthetic input only; the product path does not produce it).

Evidence:
- Contract AC6 / docs/tasks.md §TR4: "A support item is a distinct (observation_id, derivation_id) pair of the prepared support of the task's attempts and of its publications"; each item <=10,000 is checked, a left-out item is counted in support_restricted and the read stays `governed`. Nothing limits an observation to one derivation.
- src/smi_tasks/lineage/current.py:80-88 keeps distinct pairs, then sends them all in one `IngestedEvidence.validity` call. src/smi_ingestion/support/reader.py:75 (unchanged from baseline) raises `invalid_support_selection` when observation IDs repeat. current.py:106-109 re-raises that code, so the route answers 400.
- Reachability: the worker makes one attempt per task (worker.py:296, number 1); `select_run` gives the one active derivation per observation; the publication support equals the attempt support (store.py:611-612). So two derivations of one observation reach TR4 only through SQL tamper of `publication_support`. Synthetic, so MINOR at most.
- Own probe (different shape from the hunter: attempt support tampered to the NEW derivation only, publication keeps the old one; also calls the port directly):
  $W/test_probe.py, W=OUT/vote-C7-claude-2-work
  cmd: dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" UV_CACHE_DIR="$W/uv-cache" uv run --locked --no-sync python -m pytest -p no:cacheprovider -p conftest --basetemp "$W/tmp" -s -q "$W/test_probe.py"
  managed run review-20261210043516-68945, literal output:
    BEFORE tamper HTTP 200 count 1 restricted 1
    port raises invalid_support_selection
    AFTER tamper HTTP 400 {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None} data {}
    1 passed, 2 warnings in 2.25s
- Expected per AC6 for the tampered task: HTTP 200, support_count 2, the superseded pair restricted, the rest visible. Actual: 400 with no lineage data. S13-G20 already asks TR4 to stay HTTP 200 on tampered stored values, so tolerance of tampered stored support is in the ticket's scope; the decided list does not cover this case.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## Final votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":false}
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
