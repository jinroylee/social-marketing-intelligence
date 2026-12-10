# S13 review round 4 — Claude votes (two fresh blind voters per candidate)

Review head 70dbdec4eccd12c4c772e544bd5196cb0abc0e96 (code head 2ba4b0059850616e0e8b584f715f64e0e4fed311). Candidates: candidates.md. Each voter was a fresh, independent general-purpose agent with the voter template as its brief, a neutral per-candidate text (work/vote/C<n>.md, without the hunters' severity debate), and no access to the other votes. The vote files are copied below verbatim from work/vote/votes/.

---

## C1 — claude-1

# C1 — claude-1

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Rule: AC6 of the contract says TR4 "`checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules". The S10 rule: `src/smi_review/api/AGENTS.md:13` "request time (`ApiRead.request_time`) comes from the owner transaction"; `docs/architecture.md:57` "the router takes its request time from the owner transaction".
- Code: `src/smi_review/task_reads.py:120` `compose_governed(view['data'], view['owners'], metadata=metadata)` passes no `request_time`. It is the only governed caller without one (`git grep -n "compose_governed(" -- src`: decisions/governed.py:111, graph_routes.py:100 and workspace.py:236 all pass it). The router then uses `self.clock()` (router.py:137). `envelope` withholds when `checked > utc(now)` (contracts.py:192). `checked` is the PostgreSQL `SELECT now()` of `IngestedEvidence.validity` (smi_ingestion/support/reader.py:297), which is the database clock.
- Own probe: OUT/work/vote/scratch-C1-claude-1/test_c1_claude1.py, run review-20261210171955-69309. It sets the router process clock N ms behind real time, which has the same effect as a database clock that leads by N ms:
    C1 process clock 0 ms behind db: TR4 200 governed has_stages=True ...; TR2 200 source_free
    C1 process clock 3 ms behind db: TR4 200 governed has_stages=True ...; TR2 200 source_free
    C1 process clock 30 ms behind db: TR4 200 withheld has_stages=False data_keys=['reason', 'selection']; TR2 200 source_free
    C1 process clock 1000 ms behind db: TR4 200 withheld has_stages=False data_keys=['reason', 'selection']; TR2 200 source_free
    C1 control (owner checked_at as request_time), 1000 ms behind: TR4 200 governed stages={'queue': 'accepted', 'source': 'completed', 'ingestion': 'completed', 'publication': 'published', 'completion': 'usable_update'}
  With the S10 rule applied (the control), the same clock lead gives a governed TR4. The defect is therefore the missing `request_time`.
- Real or synthetic: the skew is environmental, not a synthetic input. `docs/development.md` documents PostgreSQL in Docker (`docker compose up -d --wait postgres`; on macOS this runs in a VM with its own clock) or "a different PostgreSQL instance". Both give the database a clock separate from the process clock. If the database clock leads by more than the read latency (about 5-20 ms here), every TR4 read for a task with support is `withheld`/`unavailable`. In that state T1 cannot show the lineage, and the parity tests fail with `KeyError: 'stages'`. This matches the unreproduced full-suite flake in S13-decided.md (the cause is plausible, not proven). On this host the database clock lags, so the unpatched TR4 stays governed (the 0 ms line).
- Why MAJOR and not BLOCKER: it fails closed (withheld, not wrong data) and needs a clock lead. It is a wrong result on a reachable configuration that AC5/AC6 cover, and a direct deviation from the S10 rule that AC6 references.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C1 — claude-2

# C1 — claude-2

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Code at 2ba4b00: `src/smi_review/task_reads.py:120` calls `compose_governed(view['data'], view['owners'], metadata=metadata)` with no `request_time`; `git grep -n "compose_governed(" -- src` shows the other three callers (decisions/governed.py:111, graph_routes.py:100, workspace.py:236) pass the owner `checked_at`. `router.py:137` then uses `self.clock()` (process clock, not bound by conftest), and `contracts.py:192` withholds when owner `checked` > that `now`. The ingestion owner's `checked_at` is the database `SELECT now()` (`src/smi_ingestion/support/reader.py:297`).
- Requirement: contract AC6 "`checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules"; the S10 rule (`src/smi_review/api/AGENTS.md:13`, `docs/architecture.md:57`) "request time (`ApiRead.request_time`) comes from the owner transaction". TR4 breaks that rule.
- Own probe `OUT/work/vote/scratch-C1-claude-2/test_c1_claude2.py`, run review-20261210172009-70240 (app clock set N ms behind real time = database clock N ms ahead; control passes the owner checked_at as request_time):
  CB baseline TR4: {(200, 'governed'): 10}; checked_at lag behind process now: 7.4 ms
  CB db lead 2 ms: TR4 {(200, 'governed'): 10} ... stages=present; TR2 200 source_free
  CB db lead 25 ms: TR4 {(200, 'withheld'): 10} data keys=['reason', 'selection'] stages=KeyError 'stages'; TR2 200 source_free
  CB db lead 250 ms: TR4 {(200, 'withheld'): 10} data keys=['reason', 'selection'] stages=KeyError 'stages'; TR2 200 source_free
  CB control (owner checked_at as request_time, lead 250 ms): TR4 {(200, 'governed'): 10} stages=True
  1 passed, 1 warning in 6.56s
- Real or synthetic: the trigger is not a request input but the environment: a database clock that leads the app clock by more than the read latency (~7 ms here). docs/development.md:23 documents a different PostgreSQL instance (separate clock), and Docker on macOS runs PostgreSQL in a VM clock. So it is not synthetic under REVIEW.md 4.3. Once such a lead exists, every governed TR4 read is withheld (10/10 at 25 ms), not an occasional one, so I do not treat it as "rare".
- Severity reasoning: wrong result (governed TR4 withheld with `reason: unavailable`) on a reachable configuration that AC6 covers -> MAJOR. It fails closed (no data exposure). The one-line fix is to pass the owner checked_at, as the other governed reads do. S13-decided.md records one unreproduced `KeyError: 'stages'` at TR4 in a full-suite run. That fits this cause, but I did not prove that the cause of that run is this one. On this host the database clock was behind, so an unpatched run here does not withhold.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 — claude-1

# C2 — vote by claude-1

Vote: REAL
Severity: MINOR
own_repro: true (probe output in work/vote/scratch-C2-claude-1/probe.txt)

Evidence (review head 70dbdec, code head 2ba4b00; no src/docs/tests change between them):
- Contract AC11: "`[data-task-facts]`: the G27 facts of TR2 and TR4 (... original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label (S13-G27)." docs/local-review.md:650 repeats this for TR4.
- Probe (node, catalogs.mjs, EN and KO the same):
  en [["task.fact.authority",false],["task.fact.resource_limits",false],["task.fact.limits",true],["task.fact.producer",false],["task.fact.resumed_by",false],["task.fact.recorded_phases",false]]
  en [["task.lineage.authority","Original authority: {value}"],["task.lineage.limits","Resource limits: {value}"],["task.lineage.producer","Original producer: {value}"],["task.lineage.resumedBy","Resumed by: {value}"],["task.lineage.phases","Recorded phases: {value}"]]
- workspace.mjs renderLineage: `[data-task-facts="lineage"]` (:377) holds only `data-fact` authority and resource_limits (:378-379), labelled task.lineage.authority / task.lineage.limits. `data-fact` producer, resumed_by, recorded_phases (:388, :390, :391) are inside `[data-lineage-attempts]` (:381), not inside a `[data-task-facts]` element, labelled task.lineage.producer/resumedBy/phases.
- tests/test_task_parity.py:249-250 checks only `having(report, 'data-fact', key)` anywhere in the page, so the label namespace and the container are not tested.
- Reachable: every real TR4 read opened from T1 (F13 tasks); not synthetic.

Why MINOR, not MAJOR/BLOCKER:
- The substance of S13-G27 holds: each TR4 fact is on screen, in its own `[data-fact]` element, with a catalog label that has EN and KO text, and its value goes through taskDisplay. The user sees no wrong value.
- The difference is the catalog key prefix (task.lineage.* vs task.fact.*; REVIEW.md lists naming as not a finding by itself) and the DOM nesting of three per-attempt facts (a `[data-task-facts] [data-fact="producer"]` selector finds nothing). docs/local-review.md:650 misstates the TR4 label keys = doc drift that misstates behaviour (MINOR).
- A stricter reading (the literal AC11 element contract fails -> BLOCKER) is possible; I do not take it because the per-attempt facts must stay with their attempt, and no visible result is wrong.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — claude-2

# C2 — vote by claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract AC11 (S13-contract.md:147): "`[data-task-facts]`: the G27 facts of TR2 and TR4 (... original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label (S13-G27)." docs/local-review.md:650 repeats "the facts of TR2 and TR4, each in `[data-fact="<key>"]` with a `task.fact.*` label."
- Own probe at review head 70dbdec (code 2ba4b00), node over catalogs.mjs:
    authority false false / resource_limits false false / producer false false / resumed_by false false / recorded_phases false false   (task.fact.<key> in en, ko)
    task.lineage.authority true true / task.lineage.limits true true / task.lineage.producer true true / task.lineage.resumedBy true true / task.lineage.phases true true
- workspace.mjs:377-379: `[data-task-facts="lineage"]` holds only `data-fact` authority and resource_limits, labelled `task.lineage.authority` / `task.lineage.limits`.
- workspace.mjs:388-391: producer, resumed_by, recorded_phases are `data-fact` elements inside each `[data-lineage-attempt]` article under `[data-lineage-attempts]`, labelled `task.lineage.producer|resumedBy|phases`, i.e. outside `[data-task-facts]`.
- tests/client/tasks.test.mjs:389-390 pins exactly this: facts section `[data-fact]` == ['authority','resource_limits']; the other three are only required to exist somewhere in the inspector.
- So the claim holds: 5 TR4 G27 facts have no `task.fact.*` label, 3 are outside `[data-task-facts]`, and the doc line states the contract wording, not the implementation.

Severity reasoning (REVIEW.md scale): the substance of the clause holds — every TR4 G27 fact renders in a `[data-fact]` element with a catalog label in EN and KO, and its value goes through taskDisplay (no raw code). The difference is the label key namespace and the DOM container of the per-attempt facts (one set per attempt, up to 20, which a single facts section does not model well). No user sees a wrong value. This is a literal element-contract deviation plus doc drift (docs/local-review.md:650 misstates the label keys for the TR4 facts) -> MINOR, not a failed acceptance criterion in effect and not a wrong result on an input.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-1

# C3 — vote by claude-1

Vote: REAL. Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"). own_repro=true.

Evidence:
- Doc `docs/local-review.md:650` (unchanged since ab2c07e; absent at base 4499aa6): "The values of ... `execution` and `progress` show the ... `task.execution.*` and `task.phase.*` text. ... A code that the client does not know shows `task.value.unknown`, never the code."
- Code at 2ba4b00: `catalogs.mjs:2202` `progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})`; `codeText` (2244-2247) takes the first map holding the code, else the first `unknown` entry (TASK_PHASE_TEXT has one), else `task.value.unknown`. TASK_PHASE_TEXT has no `queued`/`ingesting`/`publishing`/`failed`.
- Reachable: `store.py:568` `progress = (... dict ...) or {'phase': row['status']}`; `schema.sql:88` default `'{}'`; `tests/test_task_status.py:485` expects `{'phase': 'queued'}` for stored `{}`. So every queued task shows `task.lifecycle.queued`, not a `task.phase.*` text.
- Same section `docs/local-review.md:659` (kind table, `code` row) states the implemented rule ("the `unknown` entry of the first map that has one, else `task.value.unknown`"), so the section contradicts itself; `static/client/AGENTS.md` also states the implemented rule.
- Own probe (scratch-C3-claude-1/probe.mjs, imports catalogs.mjs from the tree, tr.t = identity, EN text from `catalogs.en`):
```
progress.phase "queued" -> task.lifecycle.queued | "Queued" data-value= queued
progress.phase "collecting" -> task.phase.collecting | "Source collection started" data-value= collecting
progress.phase "ingesting" -> task.lifecycle.ingesting | "Ingesting records" data-value= ingesting
progress.phase "publishing" -> task.lifecycle.publishing | "Publishing" data-value= publishing
progress.phase "failed" -> task.lifecycle.failed | "Failed" data-value= failed
progress.phase "unknown" -> task.phase.unknown | "Unknown step" data-value= unknown
progress.phase "zzz" -> task.phase.unknown | "Unknown step" data-value= zzz
status "zzz" -> task.value.unknown | "Unknown value" data-value= zzz
execution.state "zzz" -> task.value.unknown | "Unknown value" data-value= zzz
```
- Judgement: the code behaviour itself is sensible (no raw code shown; matches the schema table and AGENTS.md); only the line-650 prose is stale. Instance (a) is real-input doc drift; instance (b) is synthetic-only. Both are doc drift -> MINOR. No AC fails (contract E23-E25 concern TR3 event phases, not the TR2 progress fact).

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — claude-2

# C3 — claude-2

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour, REVIEW.md:31).

Evidence:
- docs/local-review.md:650 (code head 2ba4b00) says: the `progress` value shows the `task.phase.*` text, and "A code that the client does not know shows `task.value.unknown`, never the code."
- Code: catalogs.mjs:2202 `progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})`. codeText (catalogs.mjs:2244-2247) takes the first map that has the code, else the `unknown` entry of the first map that has one (TASK_PHASE_TEXT.unknown = `task.phase.unknown`, line 1776).
- The kind table in the same section (docs/local-review.md:659-660) and client AGENTS.md state the code rule correctly. So the section contradicts itself. S13-stepback.md:95 confirms the code is the intended design (phases give `task.phase.unknown`). Only the prose at line 650 is stale.
- S13-r3-accepted.md:28 asked the fix to update docs/local-review.md:650-651. The sentence still has the old rule.
- Instance (a) is reachable. tests/test_task_status.py:485 shows that TR2 gives `progress` `{'phase': 'queued'}` for stored `{}`/null, which is every queued task.
- Own probe (scratch-C3-claude-2/probe.mjs, Node, imports catalogs.mjs from the tree and writes nothing to it; tr.t returns the key):
```
progress.phase "queued" -> text=task.field.phase: task.lifecycle.queued data-value=queued
progress.phase "collecting" -> text=task.field.phase: task.phase.collecting data-value=collecting
progress.phase "failed" -> text=task.field.phase: task.lifecycle.failed data-value=failed
progress.phase "waiting" -> text=task.field.phase: task.phase.waiting data-value=waiting
progress.phase "zzz" -> text=task.field.phase: task.phase.unknown data-value=zzz
progress.phase "unknown" -> text=task.field.phase: task.phase.unknown data-value=unknown
status "queued" -> text=task.lifecycle.queued
status "zzz" -> text=task.value.unknown
```
- Correction to the candidate: `collecting` is in TASK_PHASE_TEXT, so it shows `task.phase.collecting`, not `task.lifecycle.*`. The `task.lifecycle.*` fallback applies to `queued`, `ingesting`, `publishing` and `failed`. This does not change the finding.
- The screen behaviour is correct and intended. Only the doc is wrong, so MINOR and not MAJOR.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 — claude-1

# C4 — claude-1

Vote: REAL
Severity: MINOR (synthetic input: only an SQL tamper can store these values; every producer writes `now()`)

Evidence:
- Own probe: OUT/work/vote/scratch-C4-claude-1/probe_c4.py (output in probe_c4.out), managed run review-20261210172159-77085, source 70dbdec (code head 2ba4b00). Literal output:
  ```
  ### task submitted_at=9999-12-31T23:59:59-05:00 (catalog C3.7 value): TR1=(503, 'unavailable', 'request') TR2=(503, 'unavailable', 'request') TR3=(200, None, None) TR4=(503, 'unavailable', 'request')
  ### task finished_at=infinity: TR1=(503, 'unavailable', 'request') TR2=(503, 'unavailable', 'request') TR3=(200, None, None) TR4=(503, 'unavailable', 'request')
  ### attempt finished_at=0001-01-01T00:00:00+05:00: TR1=(200, None, None) TR2=(503, 'unavailable', 'request') TR3=(200, None, None) TR4=(503, 'unavailable', 'request')
  ### event recorded_at=infinity: TR1=(200, None, None) TR2=(200, None, None) TR3=(503, 'unavailable', 'request') TR4=(200, None, None)
  ### control (restored now()): TR1=(200, None, None) TR2=(200, None, None) TR3=(200, None, None) TR4=(200, None, None)
  ```
- One tampered task row takes down the whole TR1 list (all tasks of the workspace), not only that item.
- Code: status.py:79 (TR1 page fetch selects `submitted_at`, `finished_at` through STATE_COLUMNS), status.py:274-278 (TR2 task row and attempts), progress.py:163-174 (TR3 `recorded_at`); psycopg's timestamptz loader raises at fetch, and owner_call maps the error to 503.
- Requirement: edge-case catalog C3.7 lists the out-of-range UTC values `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00` and says "the public read returns ... nothing raises at the driver decode", and "Cover every loader on the read path, including existing owner loaders that decode in the database driver". Contract AC5: "Each response is HTTP 200". The catalog's own values, stored in the task's timestamptz columns, make TR1, TR2 and TR4 answer 503.
- Why not higher: the contract rows for C3.7 (E19-E21, E71, E72) tamper JSON columns and `retry_not_before`, not native timestamp columns; AC5's 200 applies "at each admitted bound", and G20 covers wrong-type values only. No tree file or documented path writes these values, so REVIEW.md caps it at MINOR. The same class was accepted as MINOR before (R2-C1, R2-C6: a tamper makes TR2/TR4 answer 503).
- Pre-existing in part: `AcquisitionTasks.read` (TR4 path) decoded these columns at base 4499aa6. TR1 page, TR2 and TR3 are new in S13.

```jsonl
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C4 — claude-2

# C4 — claude-2

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper of typed timestamptz columns; every producer writes now())
own_repro: true

Evidence:
- Own probe `OUT/work/vote/scratch-C4-claude-2/probe_c4.py::test_c4`, managed run `review-20261210172228-78660` at HEAD 70dbdec,
  using the catalog's own out-of-range UTC literals (not only `infinity`/year 10000):
  ```
  ### baseline [(200, None), (200, None), (200, None), (200, None)]
  ### event recorded_at=9999-12-31T23:59:59-05:00: TR1 (200, None) TR2 (200, None) TR3 (503, 'unavailable') TR4 (200, None)
  ### attempt started_at=9999-12-31T23:59:59-05:00: TR1 (200, None) TR2 (503, 'unavailable') TR3 (200, None) TR4 (503, 'unavailable')
  ### task submitted_at=infinity: TR1 (503, 'unavailable') TR2 (503, 'unavailable') TR3 (200, None) TR4 (503, 'unavailable')
  ### task finished_at=0001-01-01T00:00:00+05:00: TR1 (503, 'unavailable') TR2 (503, 'unavailable') TR3 (200, None) TR4 (503, 'unavailable')
  ```
  One tampered task makes the whole TR1 list answer 503 (it is not isolated as a `task_list_unreadable` item).
- Requirement: edge-case-catalog C3.7 lists the out-of-range UTC conversions `9999-12-31T23:59:59-05:00` and
  `0001-01-01T00:00:00+05:00` and expects "the public read returns ... nothing raises at the driver decode", and
  says "Cover every loader on the read path, including existing owner loaders that decode in the database driver".
  psycopg's timestamptz loader raises at the fetch (`status.py:79`, `:274`/`:278`, `progress.py:163-174`).
- Limits of the claim: C3.7's first sentence scopes it to reads that decode stored JSON, and the contract's C3.7 rows
  (E19-E21, E71, E72) tamper only JSON fields; AC5 "Each response is HTTP 200 ... at each admitted bound" is about
  admitted values, and a tampered timestamp is not admitted. So no contract row fails; the gap is against the catalog
  class. The failure is fail-closed (503 `unavailable`, no 500, no leak, no write). Partly pre-existing: at 4499aa6
  `AcquisitionTasks.read`/`list` already decoded these columns. Same class as the accepted MINOR known issues
  R2-C1, R2-C6, R2-C11 in S13-decided.md (tampered stored value -> TR2/TR4 503).

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-1

# C5 — claude-1

Vote: NOT REAL (if a tally counts it REAL, MINOR at most: synthetic input)
Severity: MINOR (cap; synthetic)

Evidence:
- Mechanics reproduce (own probe OUT/work/vote/scratch-C5-claude-1/probe_c5.py, run review-20261210172256-79852):
  ### before: [{'sequence': 1, 'phase': 'accepted'}]
  ### run_one #1: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### task: [{'status': 'queued', 'outcome': None, 'failure_code': None}]
  ### attempts: [{'n': 0}]
  ### events: [{'sequence': 2147483647, 'phase': 'accepted'}]
  ### run_one #2: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### TR2: 200 queued
- But no cited requirement says otherwise:
  - AC2 "after_sequence is an integer from 0 to 2,147,483,647 ... raises invalid_task_event_cursor ... before any SQL" is the
    domain of the client read parameter, not a rule for the worker's write at a stored head. E13-E15 (the only S13 C3.11 rows)
    test only TR3 `after`/`limit` and owner `events` arguments; all pass (TR3 after=2147483647 gives 200).
  - AC1 requires each event in its phase transaction; the failing transaction writes nothing (no attempt, no event, task
    unchanged), so AC1's atomicity holds.
  - Catalog C3.11 is scoped "(S17 only; a second ticket confirms the class)" and names `invalid_graph_cursor`; the S13 contract
    did not adopt it for stored sequences. The OfflineTaskWorker docstring documents that exceptions propagate leaving committed
    work recoverable (same as E31 psycopg faults).
- Reachability: the state needs ~2^31 distinct effect commits in one task; no tree file or documented path produces it
  (hunter used SQL UPDATE). run_one takes an explicit task_id, so other tasks are not blocked.

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C5 — claude-2

# C5 — vote by claude-2

Vote: REAL
Severity: MINOR (synthetic input: only an SQL tamper can produce it. A real task would need about 2^31 committed phase events.)

Evidence (own reproduction, run review-20261210172330-81213, probe OUT/work/vote/scratch-C5-claude-2/probe_c5.py):
```
### control head 2^31-2, run_one: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
### control events: [{'sequence': 2147483646, 'phase': 'accepted'}, {'sequence': 2147483647, 'phase': 'collecting'}]
### poisoned head 2^31-1, run_one #1: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
### poisoned row: [{'status': 'queued', 'outcome': None}] attempts: [{'n': 0}]
### poisoned head 2^31-1, run_one #2: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
### poisoned row: [{'status': 'queued', 'outcome': None}] attempts: [{'n': 0}]
```
- Cause: `src/smi_tasks/progress.py` `record()` inserts `head.s+1` into `task_progress_events.sequence integer`
  (`src/smi_tasks/schema.sql:156`). It has no bound check, so the overflow raises the raw driver error inside the
  worker's phase transaction (`worker.py:299`, the attempt transaction). The transaction rolls back, so the task stays
  `queued` with no attempt, and each retry raises the same error.
- Requirement: the contract caps the sequence domain at 2,147,483,647 (AC2, E13, E55). It does not say what the writer
  does when it reaches that cap. Catalog C3.11 expects a stored state at its bound to give a named error and no other
  exception. Here the raw error is `psycopg.errors.NumericValueOutOfRange`, so the behaviour differs as the finding
  claims.
- Scope: `smi_runtime/runtime.py:_execute` catches every item exception, so the failure stays with this one task
  (recorded as `runtime_item_failed`). It does not stop the loop or other tasks. The control case also stops at
  the next phase once the cap is reached.
- Input: the probe needs an SQL tamper. No tree file and no documented path gets near 2^31 events for one task, so
  the input is synthetic and the finding is MINOR at most (REVIEW.md severity rule).

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-1

# C6 — vote by claude-1

Vote: NOT REAL
Severity: n/a (if counted at all: MINOR at most; synthetic SQL tamper input only)

Evidence:
- Behaviour reproduces at review head (own run of OUT/work/L2/probe_db.py::test_probe_dangling_support via dbtest_lock, output in OUT/work/vote/scratch-C6-claude-1/repro.out):
  ### TR4 one dangling prepared pair: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '55066471-...'}, 'reason': 'unavailable'}, None, None)
  ### TR4 one unknown interpretation id: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '55066471-...'}, 'reason': 'unavailable'}, None)
  1 passed
- But the cited requirements do not say a missing owner row must be left out per item:
  - S13-Q8 (constraints:9) covers "each support item whose rights were revoked"; AC6 (contract:118) lists the leave-out causes as
    "current policy denies process, display or retention, ... support is revoked, or ... synthetic while synthetic=false".
    The "other keys stay; envelope stays governed" bullet (contract:120) is a sub-bullet of those rules. A pair whose
    observation/derivation row does not exist (owner raises ingested_support_not_found) is none of these causes.
  - S13-G20 (constraints:26, contract:126) covers "a stored JSON value of a wrong type, or a JSON column that does not decode".
    A canonical-UUID pair / UUID interpretation ID is well-typed and decodes; G20 does not apply.
  - The contract itself provides the outcome used: "A withheld TR4 envelope carries selection {kind task_lineage, task_id}
    and the closed reason (restricted or unavailable)" (contract:124; docs/local-review.md:631), and the decided list
    records "TR4 withheld reason is unavailable". An owner not-found answer is the natural trigger of `unavailable`
    (same pattern as docs/local-review.md:732: invalid owner metadata -> withheld `unavailable`).
- Unreachable in product: `git grep -i "delete from"` over src finds no delete of source_observations, derivations,
  ingestion_runs or knowledge_assertions (only task_progress_events); retention `purge` (retrieval/lifecycle.py:9)
  only sets retrieval_purged and clears index terms, so validity still finds the row and reports it not usable
  (left out and counted, per AC6). Only a hand SQL tamper creates the dangling ID.

{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C6 — claude-2

# C6 — vote by claude-2

Vote: NOT REAL
Severity: MINOR (the ceiling if a reader judged it real: the input is SQL tamper only)

Evidence:
- My own reproduction at the review head 70dbdec (code 2ba4b00), probe OUT/work/vote/scratch-C6-claude-2/probe_c6.py, managed run review-20261210172450-84980:
  ### control: (200, 'governed', [... 'support', 'support_count', 'support_restricted', ...], {'support_count': 1, 'support_restricted': 0})
  ### real obs + unknown derivation: (200, 'withheld', ['reason', 'selection'], {})
  ### unknown pair: (200, 'withheld', ['reason', 'selection'], {})
  ### unknown interpretation id: (200, 'withheld', ['reason', 'selection'], {})
  The behaviour is as described. But it does not differ from a cited requirement:
- S13-Q8 covers items "whose rights were revoked". AC6 lists the closed causes for leaving out an item and counting it in
  `support_restricted`: "current policy denies process, display or retention, whose support is revoked, or that is synthetic
  while synthetic=false". A pair whose row does not exist is none of these. "The other keys of TR4 stay in the read; the
  envelope stays governed" is under that bullet and applies to those left-out items.
- AC6 also defines "A withheld TR4 envelope carries selection {kind: task_lineage, task_id} and the closed reason
  (restricted or unavailable)". An owner port answering not-found (`ingested_support_not_found`,
  `knowledge_interpretation_not_found`) mapped to withheld/`unavailable` is a sanctioned TR4 outcome. The decided list also
  records "TR4 withheld reason is `unavailable`".
- S13-G20 / AC6 last bullet covers "a stored JSON value of a wrong type, or a JSON column that does not decode". The tamper
  is a well-typed list of canonical UUID pairs (and a well-typed interpretation_ids list). G20 does not cover it.
- Not reachable through producers: no code deletes source_observations, derivations or knowledge_assertions rows
  (`git grep "DELETE FROM source_observations|derivations|knowledge_assertions"` in src: no hit). Retention purge
  (`smi_ingestion/retrieval/lifecycle.py:9 purge`) only sets `retrieval_purged` and clears index terms; the row stays, so a
  purged item reads as not usable and goes to `support_restricted`, not to not-found.

{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-1

# C7 vote: claude-1

Vote: REAL. Severity: MINOR (test gap; the product code is correct).

Evidence:
- tests/test_task_recovery.py:72-97: the live loop is `while process.poll() is None and reads < 6` with a 0.1 s sleep. The only live assertion is `reads >= 2`. All other assertions check the union of live and post-exit pages.
- Spec S13-A01: "Observe events through public reads while a real PostgreSQL worker runs". AC9: "While a worker runs ... TR3 pages ... hold each sequence once, in order". E35: "the test polls TR3 during the run".
- Own probe 1 (copy of the hunter's loop, scratch-C7-claude-1/test_c7_e35.py), at the review head through dbtest_lock.sh --managed review:
  E35PROBE reads=6 live_pages=[['accepted'], [], [], [], ['collecting', 'evidence_committed'], []] loop_end_s=0.86 worker_alive_at_loop_end=True worker_total_s=3.58 events_after_loop=13 final_cursor=16
  The live polls end at 0.86 s of a 3.58 s run, and 13 of the 16 events come only from the read after the worker exits.
- Own probe 2 (same file): the E35 loop with a modelled defect that hides every worker-committed event during the run, so the live reads see only 'accepted'. The E35 assertions (returncode 0, reads >= 2, sequences 1..16, cursor 16) still pass:
  C7DEFECT reads=6 live_phases=['accepted'] total=16 -> E35 assertions pass
  2 passed, 1 warning in 10.12s
- So E35 cannot detect a defect where events become visible only at completion. That is the property A01 names. This is the REVIEW.md class "tests that pass ... instead of the spec".
- Why MINOR and not MAJOR: the code at the head gives the correct result. In probe 1, mid-run events (collecting, evidence_committed) were visible while the worker was alive. No wrong result reaches a user. The gap is in the acceptance coverage only. The E35 row in the contract is met literally: the test does poll during the run, and the union of the pages is 1..16 in order.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — claude-2

# C7 — vote by claude-2

Vote: REAL. Severity: MINOR (test gap; product behaviour is correct; input real).

Evidence:
- Requirement: spec S13-A01 "Observe events through public reads while a real PostgreSQL worker runs"; contract E35 "the test polls TR3 during the run"; AC9 "While a worker runs ... TR3 pages ... hold each sequence once, in order".
- tests/test_task_recovery.py:76-97: live loop is `while process.poll() is None and reads < 6` (+0.1 s sleep); the only liveness assertion is `reads >= 2`. Nothing asserts that any event was read while the worker was alive.
- Own probe (mutation): OUT/work/vote/scratch-C7-claude-2/test_c7_mutant.py runs the E35 body with a client wrapper that,
  while the worker process lives, returns TR3 pages with `events=[]` and `cursor=after` (completion-only visibility),
  then applies the unchanged E35 assertions. Command:
  dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python -m pytest -p no:cacheprovider -q -s .../test_c7_mutant.py
  Literal output:
    C7MUTANT reads=6 live_event_counts=[0, 0, 0, 0, 0, 0] loop_end_s=0.79 worker_total_s=4.08 events_after_exit=16 final_cursor=16 -> E35 assertions PASS
    1 passed, 1 warning in 5.69s
  So E35 passes when no event is visible over TR3 during the run; it does not demonstrate A01's "observe ... while the worker runs".
- The live loop also covers only ~0.8 s of a ~4 s run (matches the hunter's 0.89 s / 4.49 s).
- Why MINOR, not MAJOR: no wrong product result. The hunter's own unmutated probe shows live pages do carry events
  (['accepted'], ['collecting','evidence_committed']). Pre-completion visibility of committed events is also exercised
  by E36/E37 (owner read `tasks.events` after a kill, before completion), though not over TR3 while the process lives.
  The gap is the E35 assertion strength only. Fix shape: assert some live page is non-empty (or poll until exit / use a pause point).

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 — claude-1

# C8 — vote by claude-1

Vote: NOT REAL (severity: none; if counted at all, MINOR at most, test-fidelity only, synthetic input)

Evidence:
- The factual part is true: tests/test_task_events.py:216-220 replays the effect by calling `progress.record(...)` directly. It does not drive a replayed observation commit through `worker._checkpoint`.
- But REVIEW.md defines a finding as "a difference between what the spec, the approved contract ... requires and what the code at the review head does, shown by a reproduction". The code does what E70 and S13-G5 require.
  The test also asserts the contract's own outcome (no added row, no error), not the implementation's reading of it.
- Own probe through the real worker path: OUT/work/vote/scratch-C8-claude-1/test_c8_replay.py. It monkeypatches `EvidenceStore.save` so that the second run commit returns the first, already committed observation (the "run commit returns the existing observation" of E70). Then `OfflineTaskWorker.run_one` runs on a 2-input F13 task.
  Run: dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -c pyproject.toml --rootdir . -p conftest -s -q <probe> tests/test_task_events.py -k "baseline or replayed or e70"
  Literal output:
    BASELINE completed 2 ['accepted', 'collecting', 'evidence_committed', 'canonical_committed', 'evidence_committed', 'canonical_committed', 'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed']
    REPLAY completed save calls 2 ... evidence_committed events 1 ['accepted', 'collecting', 'evidence_committed', 'canonical_committed', 'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed']
    3 passed, 42 deselected
  (The "same id" field in the REPLAY line is a probe print bug: it compares the two real saves, not the returned objects. It does not change the event count.)
- Why: worker.py:183 builds effect `evidence_committed:<attempt_id>:<observation_id>`. There is one attempt per task (worker.py:296 inserts `number` 1; a resume only increments `recovery_count`, worker.py:307). A replayed observation therefore has the same effect. `progress.record` (progress.py:132-141) then does `ON CONFLICT (task_id,effect) DO NOTHING`. That is the same single write that the test calls.
- Reaching the replay needed a monkeypatch. `evidence.save` advances the run checkpoint and `records_used` in the commit, so the worker does not normally call save again for the same item_index. The input is synthetic.
- Net: there is no wrong result on any input. The gap is that the E70 test is a weaker setup than the contract row describes. That is a test-quality note, not a finding under the REVIEW.md scale.

{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C8 — claude-2

# C8 vote (claude-2)

Vote: REAL
Severity: MINOR (test-gap only; no wrong product output found; real input, but the uncovered path, a replayed observation commit, is rare)

Evidence:
- Contract E70 (S13-contract.md:231): setup "then a replay of one committed observation (the run commit returns the existing
  observation)"; expected "the replayed commit adds no `evidence_committed` event and raises no error". S13-G5 / contract line 66.
- tests/test_task_events.py:215-220 calls `progress.record(connection, task_id, 'waiting', <effect of sequence 3>, ...)`.
  It replays a `waiting` effect through the generic ON CONFLICT write. It never runs EvidenceStore.save's existing-row branch
  (evidence.py:193-199), the runner's `on_commit("evidence_committed", observation.id)` (runner.py:263-264) or the worker
  `committed` -> `_checkpoint` path (worker.py:383-385, effect formula at worker.py:184).
- Own probe (scratch-C8-claude-2/test_c8_probe.py, the E70 setup verbatim, run via dbtest_lock.sh --managed review):
    PROBE observations 0
    PROBE effects ['accepted', 'collecting', 'waiting', 'resumed', 'waiting']
    PROBE evidence_committed events 0
    2 passed, 1 warning in 1.83s   (probe + the E70 test)
  With the cost allowance at 0 the scenario commits no observation, so the test cannot replay an observation commit, and
  it cannot check "adds no `evidence_committed` event". A change to the observation effect key at worker.py:184 (for
  example one that varies per call) would still pass E70. This fits REVIEW.md "Tests that pass because they assert the
  implementation's own reading instead of the spec".
- Implementation, by inspection: the observation effect is `evidence_committed:<attempt_id>:<observation_id>`, and the attempt
  row persists across recovery (worker.py:307 increments recovery_count on the same attempt). So a replay would dedupe.
  No wrong output, so this is not MAJOR.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 — claude-1

# C9 vote (claude-1)

Vote: REAL. Severity: MINOR (test gap; no product instance at HEAD, reproduced only on a mutated product). own_repro=true.

Evidence:
- Binding method (S13-r3-accepted C1 METHOD, from S13-stepback.md section 3, test plan item 2): the walk test "asserts that the element text contains the catalog text of the code and does not contain the code itself" and "asserts that no element text in the whole document contains a token of the union of the code sets".
- Committed test `tests/client/tasks.test.mjs:592-626` does neither in full: `:602` `known = tokens(baseline)` excludes every token of the baseline render (a raw code in the baseline is never checked), `:617` `tokens(s.document, expected)` strips the catalog text before the check (a catalog text equal to its code hides the code), and `:618` checks only the leaf's own `value`, not the union. NOT_SHOWN keys (`tests/test_task_parity.py:109`, `events[].status`, `events[].outcome`) have no render check at all, and the static guard (`:452-467`) only greps for taskValue/taskText/taskCodeText/JSON.stringify/show(.
- My copies (scratch-C9-claude-1/m0, m3, m4; tree client copied, test imports rewritten):
  m3: tasks.mjs adds `row.append(rows.value('span', event.status, {'data-event-status': ''}));` in the timeline row.
  m4: catalogs.mjs KO `'task.discoveryReason.capture_stale': 'capture_stale'`.
- `node --test mX/tasks.test.mjs`: m0 `ℹ pass 22 ℹ fail 0`; m3 `ℹ pass 22 ℹ fail 0`; m4 `ℹ pass 22 ℹ fail 0`.
- Probe of the rendered text:
  m0 EVENT ROWS: ["Accepted in the queue2026-11-01T00:00:05+00:00Attempt 1","Source collection started2026-11-01T00:00:05+00:00Attempt 1"]
  m3 EVENT ROWS: ["Accepted in the queue2026-11-01T00:00:05+00:00collectingAttempt 1","Source collection started2026-11-01T00:00:05+00:00collectingAttempt 1"]
  m0 DISCOVERY REASON: "이유: 수집 시점이 너무 오래됨"   m4 DISCOVERY REASON: "이유: capture_stale"
- The stepback's own union check (KO, whole document, union of all TASK_DISPLAY code sets minus 'unknown', 551 renders) catches both:
  m0 `problems 0`; m3 `problems 523` (e.g. "task.state=null: collecting"); m4 `problems 1` ("task.discovery_history.reason=capture_stale: capture_stale").
- Severity reasoning: at HEAD the strict check finds 0 problems, so no screen shows a raw code on real input; the gap shows only on synthetic (mutated) code. The partial-correction MAJOR rule needs a real-input failure of the binding sentence, which does not exist. REVIEW.md lists "tests that pass because they assert the implementation's own reading instead of the spec" as a finding, so it is REAL at MINOR.

{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 — claude-2

# C9 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro=true.

Evidence (mutated copies built in OUT/work/vote/scratch-C9-claude-2/, test imports and the readFile path pointed at each copy, so the control passes 22/22):
- base (HEAD client): `node --test base/tasks.test.mjs` -> `ℹ pass 22 ℹ fail 0`; walk `48 code leaves, 1102 renders in EN and KO`.
- g1 (tasks.mjs eventRow adds `rows.value('span', event.status, ...)`, a NOT_SHOWN key): suite `ℹ pass 22 ℹ fail 0`, walk passes.
  Probe KO event rows: `["대기열에 접수됨2026-11-01T00:00:05+00:00collecting시도 1","소스 수집 시작2026-11-01T00:00:05+00:00collecting시도 1"]`.
  The static guard (`test_r3_c1_no_task_render_site_bypasses_the_display_function`, tests/test_task_parity.py:452-467) bans only
  taskValue/taskText(/taskCodeText/JSON.stringify, so it does not see `rows.value(..., event.status)` (inspection).
- g2 (KO `'task.discoveryReason.capture_stale': 'capture_stale'`): suite `ℹ pass 22 ℹ fail 0`. Probe KO
  `[data-discovery="reason"]` -> `"이유: capture_stale"`.
- Cause: tests/client/tasks.test.mjs:602 `known = tokens(baseline)` only flags a token that the walked value adds over the
  baseline screen, and :617 `tokens(s.document, expected)` strips the expected catalog text first. A raw code from a key outside
  TASK_DISPLAY (G1), or a catalog text that equals its code (G2), is never flagged.
- Requirement: S13-r3-accepted C1 METHOD is binding "from implementor/S13-stepback.md"; stepback §3 test plan 2 says the walk
  "asserts that no element text in the whole document contains a token of the union of the code sets". The delivered test
  checks only the walked code against a baseline diff, so G1 shows the gap from that sentence.
- Limits on severity: no product instance at HEAD (hunter P1/P3; my own scan of the 344 map entries finds the code as a
  word only in legitimate EN texts: `resumed="Work resumed"`, `pending="Interpretation pending"`, `prepared="Caption
  interpretation prepared"`, so the literal plan assertion needs some exclusion of catalog text and G2 alone is weak).
  Both gaps show only under mutated code, never on a real or synthetic input to HEAD: a test-oracle gap, MINOR at most.

{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C10 — claude-1

# C10 vote — claude-1

Vote: REAL. Severity: MINOR (a test-oracle gap; no wrong output at the review head; the drift is shown only by a synthetic mutation).

Evidence (own reproduction, own_repro=true):
- Requirement: S13-r3-accepted.md:11 marks the step-back method as binding. S13-stepback.md:138 (test plan 3): "The keys of each `code` map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets".
- Code at 2ba4b00: tests/test_task_parity.py uses `_assigned_literals` (ast) only for the discovery reason (:403). The ingestion run status is a typed literal `{'running','completed','partial','waiting'}` (:426). The allowance enforcement is a typed literal `{'atomic_unique_new_posts'}` (:420) plus a substring presence check (:432), which proves the literal exists but not that it is the only writer value. Availability (:428) and observation status (:443) are typed literals too.
- At HEAD the typed sets equal the writers (runner.py:140-143, worker.py:353, promotion/store.py:101, schema.sql default 'running'; allowance.py:120; lineage/__init__.py:88-99). So no current display is wrong.
- Probe (git archive of 2ba4b00 into scratch-C10-claude-1/tree, run through dbtest_lock.sh --managed review):
  Mutation A: worker.py:353 -> `self.evidence.finish(run_id, 'failed' if False else 'completed', ...)`;
  allowance.py:120 -> `'enforcement': 'atomic_unique_new_posts' if row['allowance_limit'] >= 0 else 'advisory_only',`
    pytest tests/test_task_parity.py -k r3_c1_the_display_schema -> "1 passed, 18 deselected, 1 warning in 0.94s"
  Control B (A plus history.py:99 'prior_support_superseded' -> 'prior_support_replaced'):
    -> "E AssertionError: ('discovery_history', 'reason')  tests/test_task_parity.py:437: AssertionError  1 failed"
  So the test reads the scratch sources and catches drift in the ast-read discovery set, but new run-status and enforcement writer values pass with no map entry.
- Why not MAJOR: REVIEW.md MAJOR needs a wrong result on a reachable input. Every writer value at HEAD has a map entry, so the drift needs a code change (synthetic). The partial-correction rule does not apply, because no real input fails the AC11/C5.1 display sentence.
- Weaker instances: execution and stage (:331-332, test_c12) have no Python owner constant, and the step-back ast clause names only the discovery, allowance and run sets. Treat them as part of the same gap, not as separate findings.

{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C10 — claude-2

# C10 — vote by claude-2

Vote: REAL. Severity: MINOR (test gap; reproduces only on synthetic, mutated source; own_repro=true).

Evidence:
- Requirement (S13-stepback.md:138, test plan 3, the accepted R3-C1 method): "The keys of each `code` map equal its owner literal set: the Python constants, or an `ast` read of the writer literals for the discovery, allowance and ingestion run sets".
- At 2ba4b00, `tests/test_task_parity.py` uses `_assigned_literals` (ast) only for the discovery reason (:415). Run status (:441) is the literal `{'running','completed','partial','waiting'}`; allowance enforcement (:432) is the literal `{'atomic_unique_new_posts'}` plus a substring presence check (:446); availability (:443) and observation counts (:455) are literals. The ingestion run writer is ast-readable (`src/smi_ingestion/runner.py:140-144` assigns `status = "completed"/"partial"/"waiting"`).
- Own repro: `git archive 2ba4b00` to scratch, then mutate the writers only:
  - `src/smi_tasks/worker.py:353` adds `self.evidence.finish(run_id, "failed", ...)`;
  - `src/smi_ingestion/runner.py` adds `if run.get("failed"): status = "failed"`;
  - `src/smi_tasks/schedules/allowance.py:120` -> `'enforcement': 'atomic_unique_new_posts' if counts else 'best_effort_new_posts'`.
  Run (dbtest_lock --managed review, uv run --locked python -m pytest -p no:cacheprovider -q <copy>/tests/test_task_parity.py::test_r3_c1_the_display_schema_equals_the_wire_and_the_owner_sets):
    1 passed, 1 warning in 0.83s
- Control (same copy method, only `discovery/history.py:90` -> `reason = 'zz_new_reason'`): the test fails at :437 with
    AssertionError: ('discovery_history', 'reason') ... Extra items in the right set: 'zz_new_reason'
  so the test does read the copy; the ast-read set is guarded and the literal sets are not.
- Why MINOR, not MAJOR: at HEAD the literal sets equal the writers, so no real input shows a raw or unmapped code today; a future new value would show the unknown text (not the raw code), and the Node walk still guards raw codes for declared sets. The gap is in the regression guard that the accepted method asked for, not in current behaviour. The partial-correction rule (REVIEW.md:36-39) does not apply because no real input fails the R3-C1 binding sentence.
- test_c12 execution/stage (:331-332) predate the R3-C1 method (ab2c07e/earlier); they are literals too, but the step-back sentence names only the discovery, allowance and ingestion run sets for the ast read, so I count the run-status and allowance lines as the core of this finding.

{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
