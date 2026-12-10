# S13 review round 5: blind votes (2 fresh voters per candidate; template harness/templates/voter.md)

Each voter got only its candidate text (work/cand/C<n>.md), the inputs and the voter template. It did not see hunt files, other votes or candidates.md, and it reproduced on its own. The per-vote files are under votes/.

## C1 — claude-1

# C1 vote (claude-1)

Vote: REAL. Severity: MINOR (test gap; it fails only on a mutated copy, so the input is synthetic; HEAD has no product instance).

Why: CORRECTION INSTRUCTION C9+C10 layer 1 (S13-r4-accepted.md:67) requires the walk to catch a token equal to "the coded wire values of the NOT_SHOWN keys (`events[].status`, `events[].outcome`)". The test puts those codes in `CODE_UNION` (tasks.test.mjs:630-631), but every rendered event comes from `event(...)` (:61), which has `outcome: null`, and no test in the file feeds an event a non-null outcome. So a raw render of `events[].outcome` cannot be caught. A raw `events[].status` is caught only because the fixture value `collecting` is not exempt. Point (b) (the 16 global `CODE_WORDS`) is also true: `task.failure.phase` and `market_coverage` have only exempt codes. But the instruction makes exemptions non-binding, and the older R3 walk still catches part of that case. My vote rests on (a).

Own reproduction. I copied src/smi_review/static/client and tests/client to work/vote-C1-claude-1/{m,m3}/. The tree was not changed.
- m: in `eventRow` (tasks.mjs:298), before the code span, I added
  `if (event.outcome !== null && event.outcome !== undefined) row.append(rows.value('span', String(event.outcome), {'data-raw': ''}));`
```
$ cd work/vote-C1-claude-1/m && node --test tests/client/tasks.test.mjs
ℹ tests 23
ℹ pass 23
ℹ fail 0
```
- m3 (the control, M3): the same line shows `event.status` with no condition:
```
$ cd work/vote-C1-claude-1/m3 && node --test tests/client/tasks.test.mjs
✖ R4-C9: no code token shows anywhere in T1 or the inspector, and no catalog text equals its code
ℹ tests 23
ℹ pass 22
ℹ fail 1
```
So the full Node file does not detect a raw outcome render. The same check detects a raw status render.


## C1 — claude-2

# C1 vote (claude-2)

Vote: REAL. Severity: MINOR. This is a test gap only. No product path shows a raw outcome at HEAD, and the input is synthetic (mutation).

Part (a) reproduces. CORRECTION INSTRUCTION C9+C10 layer 1 puts the coded wire values of `events[].outcome` into the union, and `CODE_UNION` holds them. But every rendered event has `outcome: null` (fixture `event`, tests/client/tasks.test.mjs:61; base `event(2, 'collecting')` at :674). So the outcome part of the check can never fire, and no other client test catches a raw outcome either.
Part (b) is weaker. The instruction allows the exemptions explicitly ("Non-binding: list explicit exemptions with a reason"). The hunter's own L3 output shows that the R3 TASK_DISPLAY walk still catches a raw `failure.phase`. I count (b) as a soft note, not the basis of this vote.

Own reproduction (copies under work/vote-C1-claude-2/, made with git archive of HEAD 248050a; src/tests code = 7cc96c9):
- m1: tasks.mjs eventRow gets `if (event.outcome !== null && event.outcome !== undefined) row.append(rows.text('span', () => String(event.outcome), {'data-raw-outcome': ''}));`
- Whole client suite, `node --test tests/client/*.test.mjs`:
```
--- m0 (clean copy)          --- m1 (raw outcome mutant)
ℹ tests 133                  ℹ tests 133
ℹ pass 130                   ℹ pass 130
ℹ fail 3                     ℹ fail 3
```
  The same 3 failures occur in both copies (ac13, e36, i18n.test.mjs): the copy has no http.py or tools, so these are artefacts of the copy. The mutant adds no failure.
- m2 = m1 plus the walk base `event(2, 'collecting', {outcome: 'usable_update'})`:
```
$ node --test --test-name-pattern="R4-C9" tests/client/tasks.test.mjs
ℹ pass 0
ℹ fail 1
    actual: [ 'usable_update in <SPAN> "usable_update"' ],
```
  The check works when it gets an outcome value. The test never gives it one.

Fix hint (narrow, S13 test only): give the event baseline a non-null coded `outcome`, or loop it over the `TASK_OUTCOME_TEXT` keys and the status keys, as the leaf renders do.

## C2 — claude-1

# C2 vote (claude-1)

Vote: REAL
Severity: MINOR (test gap only; no product defect, no duplicate event)

Evidence (own reproduction, `work/vote-C2-claude-1/test_vote_c2_probe.py`: the R4-C8 test steps at 7cc96c9, with a spy on `EvidenceStore.save` and a `before_commit` recorder on the successor), run as
`dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p conftest -s -q -p no:cacheprovider --rootdir=. -c pyproject.toml <probe>`:
```
PROBE first-run commits: ['attempt', 'publication_recovery', 'reconcile', 'collection_dispatch', 'evidence', 'checkpoint', 'canonical']
PROBE successor commits: ['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', 'ingestion_finished', 'selection', 'interpretation', 'publication', 'completion']
PROBE successor EvidenceStore.save calls: []
PROBE events: ['accepted', 'collecting', 'evidence_committed', 'resumed', 'canonical_committed', 'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed']
1 passed, 1 warning in 1.21s
```
- The successor makes no `evidence` commit and no `EvidenceStore.save` call, so the `existing` branch (`src/smi_ingestion/evidence.py:193-199`, "the run commit returns the existing observation") is never reached. It reprocesses the pending observation (`src/smi_ingestion/runner.py:194-196`).
- Contract E70 requires "a replay of one committed observation (the run commit returns the existing observation) ... the replayed commit adds no `evidence_committed` event". The R4-C8 instruction: "a successor `run_one` replays that observation (the run commit returns the existing observation)"; "If no public fault point gives this replay, say so in the report".
- The test name and docstring ("the successor replays that observation") claim a replay that does not happen; `count('evidence_committed') == 1` holds by construction. `S13-r4fix-summary.md` C8 does not say that no replay happens. E70's replay clause is still covered only by the direct `progress.record` unit check.
- Input path is real (F13 task, public fault point), but the defect is a mislabelled test plus a missing report statement, not product behaviour: MINOR.
- PRE-EXISTING: no (test added in 8323910, inside the correction range).


## C2 — claude-2

# C2 vote (claude-2)

Vote: REAL
Severity: MINOR (test gap only; no product defect, no duplicate event)

Evidence (own reproduction, OUT/work/vote-C2-claude-2/test_vote_c2.py: the R4-C8 scenario, fault at the first `canonical` commit, then a successor `run_one` with `before_commit` recording phases and a spy on `EvidenceStore.save` that counts new vs existing (run_id, item_index) calls):
  dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p conftest -s -q --rootdir=. -c pyproject.toml -p no:cacheprovider <probe>
  VOTE successor commits: ['attempt', 'publication_recovery', 'reconcile', 'canonical', 'checkpoint', 'ingestion_finished', 'selection', 'interpretation', 'publication', 'completion']
  VOTE successor save calls: {'save_new': 0, 'save_existing': 0}
  VOTE events: ['accepted', 'collecting', 'evidence_committed', 'resumed', 'canonical_committed', 'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed']
  1 passed

- The successor runs no `evidence` commit and never calls `EvidenceStore.save`, so the "run commit returns the existing observation" path (evidence.py:193-199) is not run. It takes the pending-reprocess path (runner.py:194-196) instead.
- So `count('evidence_committed') == 1` holds by construction. The docstring ("the successor replays that observation") and the test name state a replay that does not happen.
- Correction instruction C8 (S13-r4-accepted.md) requires a replay through the worker path, or, if no public fault point gives one, a statement in the report. The r4fix summary (line 19) says only "a fault at the first canonical commit, then a successor run". It does not say that no replay happens.
- The E70 replay clause therefore stays covered only by the direct `progress.record` unit check (test_task_events.py:217-220).
- Not product behaviour; the input is real (F13 task, public fault point), but the gap is in the test and its description. MINOR.

## C3 — claude-1

# C3 vote (claude-1)

Vote: REAL
Severity: MINOR

Evidence (own reproduction at tree HEAD 248050a, code head 7cc96c9; test file unchanged between them):
- `tests/test_task_parity.py:548` copies `src` with `shutil.copytree(...)` and the default `copy2`, which keeps the source modes. The managed review reader is read-only by design (docs/development.md:805: "Readers are detached at the selected full SHA and are read-only"). `ls -l src/smi_tasks/worker.py` -> `-r--r--r--`.
- The repository already handles this case: `tests/test_h5_static_tools.py:441-450` uses `copy_function=shutil.copyfile` and adds the owner's write bit "so a copy from a read-only review reader can be changed by the tests".
- `dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k r4_c10`:
    E       PermissionError: [Errno 13] Permission denied: '.../test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
    FAILED tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast
    1 failed, 19 deselected, 1 warning in 1.31s
- Probe `work/vote-C3-claude-1/probe.py` (python3 -I, copies made into my work directory):
    copy2 default -r--r--r-- -> PermissionError Permission denied
    copyfile -rw-r--r-- -> write ok
- So the mutation half of the R4-C10 test (S13-r4-accepted.md:71, "The mutation check may use a temporary copy in the test") never runs in a read-only checkout. It fails before the first mutation.

Why MINOR and not higher: the input is real (the documented managed read-only reader, run through the documented wrapper). But the product check record comes from the writable writer checkout (docs/development.md:744), where the full suite passed (6315 passed). No product behaviour is wrong. This is a test portability defect against a local convention, not a failed acceptance criterion or a failed check of record.


## C3 — claude-2

# C3 vote (claude-2)

Vote: REAL
Severity: MINOR

The test's mutation half writes into a `shutil.copytree` copy of `src` that keeps the source modes (default `copy2`). In the read-only review checkout the source files are `-r--r--r--`, so the first `write_text` raises. The repository's own convention (`tests/test_h5_static_tools.py:440-450`, `copy_sources` docstring: "a copy from a read-only review reader can be changed by the tests") uses `copy_function=shutil.copyfile` plus `S_IWUSR` for exactly this case. The product code is not wrong, and the test passes in a writable tree (full suite 6315 passed), so it is a test-portability defect: MINOR, not MAJOR/BLOCKER.

Evidence (own commands at the review tree, HEAD 248050a, code head 7cc96c9):
```
$ ls -l src/smi_tasks/worker.py
-r--r--r--@ 1 makinarocks  staff  36968 Dec 10 19:30 src/smi_tasks/worker.py
$ dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_task_parity.py -k "r4_c10"
E       PermissionError: [Errno 13] Permission denied: '/private/var/folders/.../pytest-913/test_r4_c10_the_code_maps_equa0/copy/src/smi_tasks/worker.py'
FAILED tests/test_task_parity.py::test_r4_c10_the_code_maps_equal_the_writer_literals_read_by_ast
1 failed, 19 deselected, 1 warning in 1.35s
$ python3 -I work/vote-C3-claude-2/probe.py "$PWD"   # copytree of src/smi_tasks, then rewrite worker.py
copy2 (default) 0o444 PermissionError 13
copyfile 0o644 write ok
```
Cause: `tests/test_task_parity.py:548` `shutil.copytree(ROOT / 'src', copy / 'src', ignore=...)` with no `copy_function`; the write at :561.


## C4 — claude-1

# C4 vote (claude-1)

Vote: REAL. Severity: MINOR (synthetic SQL tamper only; same class as the known issues R2-C6 and R4-C4; PRE-EXISTING).

Reading: S13-G20 (constraints) says the task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty. AC6 (contract line 126) lists only the task row and the attempt columns, so `source_observations.policy` sits outside the AC6 list but inside the plain G20 text. The failure is real and reachable through TR4, but only with a hand-written stored value. No documented producer writes it.

Own reproduction: `work/vote-C4-claude-1/test_vote_c4.py` (campaign_task, run, then `UPDATE source_observations SET policy=...`). Run with `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q -s <probe>` at tree 248050a (code 7cc96c9):
```
PROBE expires_garbage: before=200 TR4=503 error={"code": "unavailable", ..., "retry_kind": "same-read", ...} TR2=503 owner=ValueError: Invalid isoformat string: 'not a time' @ smi_ingestion/evidence.py:43
PROBE expires_number: before=200 TR4=503 ... TR2=503 owner=AttributeError: 'int' object has no attribute 'replace' @ smi_ingestion/evidence.py:43
PROBE policy_string: before=200 TR4=503 ... TR2=503 owner=TypeError: string indices must be integers, not 'str' @ smi_ingestion/evidence.py:56
PROBE policy_array: before=200 TR4=503 ... TR2=503 owner=TypeError: list indices must be integers or slices, not str @ smi_ingestion/evidence.py:56
PROBE can_display_string: before=200 TR4=200 error=null TR2=200 owner=ok
PROBE TR2 owner TypeError: string indices must be integers, not 'str' | smi_ingestion/evidence.py:56 <- smi_ingestion/support/reader.py:363 <- smi_knowledge/publications/store.py:233 <- smi_tasks/notifications/store.py:68
5 passed (+1)
```
The candidate's TR4 claim holds: TaskLineage.read raises in `policy_from_json` (owner column above). New point the candidate does not state: TR2 (`/tasks/{id}`) also answers 503 for the same tamper. The path is `tasks.status` -> notifications store -> `KnowledgePublications.read` -> `reader.py:363` -> `policy_from_json`.

PRE-EXISTING: `git diff --stat 4499aa6 7cc96c9 -- src/smi_ingestion src/smi_knowledge src/smi_tasks/notifications` is empty. `git show 4499aa6:src/smi_ingestion/support/reader.py` has the same `policy = policy_from_json(row['policy'])` at lines 113 and 405.

Why only MINOR: REVIEW.md says a synthetic-only reproduction is MINOR at most. A flag of the wrong type (`can_display: "yes"`) does not fail.

## C4 — claude-2

# C4 vote (claude-2)

Vote: REAL. Severity: MINOR (synthetic input: no documented producer writes a non-object policy or an unparseable `expires_at`; PRE-EXISTING in `run_lineage` at 4499aa6, newly surfaced through TR4).

Requirement: S13-G20 (constraints line 26) "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". A policy that is a string, array or JSON null is a wrong-type stored value. `run_lineage` (`src/smi_ingestion/support/reader.py:113`) decodes it with the strict `policy_from_json` (`evidence.py:53`), not the tolerant `readable_policy` (`evidence.py:65`). New compared with R2-C1/R2-C6/R2-C11/R4-C4: a different table and column (`source_observations.policy`), and the trigger is a wrong type rather than an out-of-range time.

Own reproduction: `work/vote-C4-claude-2/test_vote_c4.py` (campaign_task + run, then a SQL tamper of the first `source_observations.policy`, then GET TR4 `?synthetic=true` and TR2). Command:
`dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q -s <probe>`
```
PROBE control: TR4 http=200 state=governed error=null | TR2 http=200
PROBE policy_string: TR4 http=503 state=source_free error={"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null} | TR2 http=503
PROBE policy_array: TR4 http=503 ... | TR2 http=503
PROBE policy_jsonnull: TR4 http=503 ... | TR2 http=503
PROBE expires_garbage: TR4 http=503 ... | TR2 http=503
PROBE expires_number: TR4 http=503 ... | TR2 http=503
PROBE can_display_string: TR4 http=200 state=governed error=null | TR2 http=200
7 passed, 1 warning in 7.87s
```
Additional fact: TR2 (`GET /tasks/{id}`) also answers 503 for the same tampered rows. The candidate names only TR4.
Base check: `git show 4499aa6:src/smi_ingestion/support/reader.py | grep -n "policy_from_json(row"` gives `113:` and `405:`. `git diff --stat 4499aa6 7cc96c9 -- src/smi_ingestion` is empty.


```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
