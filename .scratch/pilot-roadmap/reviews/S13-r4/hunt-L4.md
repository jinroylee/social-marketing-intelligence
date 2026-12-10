# S13 round 4 — hunt L4 (contracts and drift)

Tree: `/Users/makinarocks/smi-h2/sources/review/057821a82ce040759ceee9afeabaa242/tree`, code head `2ba4b0059850`. Ranges hunted: `ab2c07e..2ba4b00` first, then `4499aa6..2ba4b00` (src, tests, tools, docs, pyproject.toml, implementation-roadmap). Probe scripts are in `OUT/work/L4/`. Tree stayed clean (`git status --short` empty after each probe).

Summary: 3 findings, all MINOR (0 BLOCKER, 0 MAJOR, 3 MINOR).

---

## S13-R4-L4-1 — TR4 takes the envelope time from the router clock, not from the owner transaction (cause of the `KeyError: 'stages'` flake)

- Class tag: registry-drift (contract drift: governed-read request time). Also a timing-dependent test.
- Severity: **MINOR** (the reproduction input is synthetic: a database clock ahead of the host clock. The flake that it explains is real; see "New evidence").
- Location: `src/smi_review/task_reads.py:120`
  ```python
  return compose_governed(view['data'], view['owners'], metadata=metadata)
  ```
  (introduced in `9a048ca`), consumed by `src/smi_review/api/router.py:137` (`now = result.request_time or self.clock()`) and `src/smi_review/api/contracts.py:193` (`if checked > utc(now) ...: raise ValueError` → withheld).
- Expected:
  - `src/smi_review/api/AGENTS.md:13`: "A governed read gets checked time, frontier and expiries only from owner validity reads; request time (`ApiRead.request_time`) comes from the owner transaction".
  - `docs/architecture.md:57` (the S13 sentence is in the same paragraph): "Owner validity reads supply checked time, an opaque frontier and expiries; the router takes its request time from the owner transaction."
  - Every other governed read does this: `src/smi_review/decisions/governed.py:111` (`request_time=view['checked_at']`), `src/smi_review/graph_routes.py:100`, `src/smi_review/workspace.py:230,237`.
  - Contract AC5/AC6: TR4 is `governed` for a task with support; a withheld TR4 only for the owner outcomes (`restricted`/`unavailable`).
- Actual: TR4 passes no `request_time`, so `envelope` compares the PostgreSQL `checked_at` (`SELECT now()` of `IngestedEvidence.validity`) with the Python host clock (`datetime.now(timezone.utc)`, router default). When the database clock is ahead of the host clock by more than the read time, `checked > now` and the router returns `content_state: withheld` with `data = {selection, reason}`: no `stages`, no `support`. The same cross-clock comparison also withholds the read when a member expiry falls between `checked_at` and the router clock (`deadline <= now`), where the other governed reads would give a governed read with that deadline.
- Reproduction (managed run `review-20261210171044-60375`, real F13 task through `campaign_task` + `run`, real HTTP server; only the router clock is set 1 s behind the host time, the same as a database clock 1 s ahead):
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -q -s OUT/work/L4/test_probe_l4_tr4_clock.py`
  ```
  normal: 200 governed ['attempt_count', 'attempts', 'attempts_truncated', 'authority'] checked_at 2026-12-10T08:10:48.441856+00:00
  skewed TR4: 200 withheld {'selection': {'kind': 'task_lineage', 'task_id': 'da9694ea-b7a1-4c2e-a9d0-0ca960dd6aea'}, 'reason': 'unavailable'}
  skewed TR2: 200 source_free True
  KeyError: KeyError('stages')
  1 passed
  ```
  Clock evidence (managed runs `review-20261210170953-59121` and `OUT/work/L4/probe_offset.py`): the test database is a separate clock from the host: `offset_s median=-0.000949 min=-0.001006 max=-0.000320` (database clock about 1 ms behind the host at the time of this probe; a container or VM clock can drift either way). `probe_skew.py`: `samples=2000 db_now_after_host_clock=0 max_ahead_s=-0.001402`. So the margin today is about 1 ms plus the read time; any drift of the database clock past that withholds every TR4 read.
- New evidence vs the decided list: S13-decided.md lists "one run showed a single `KeyError: 'stages'` at the TR4 read that was not reproduced in 5 reruns" as a known limit. The cause above gives exactly that error: `tests/test_task_parity.py:229` reads `lineage['stages']` from `client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]['data']` without a `content_state` check, so a withheld TR4 raises `KeyError: 'stages'`. (`tests/test_task_reads_http.py:67` and `:189` check `content_state` first and would fail with an `AssertionError` instead.)
- Every instance of the class:
  - TR4 governed path: `task_reads.py:120` (the defect).
  - TR4 withheld path: `task_reads.py:117` `ApiRead({}, content_state='withheld', metadata=metadata)` also has no `request_time`; only `checked_at` of the withheld envelope differs (no functional effect).
  - TR1–TR3 (`task_reads.py:103,106,110`) are source-free and also take `checked_at` from the router clock; the owner reads `page`/`status`/`events` return no transaction time. The S12 source-free reads (`decisions/history.py:112–217`) and S10 (`workspace.py:210,220`) pass the owner time. No functional effect for source-free reads; listed for completeness.
  - No other governed `/api/v1` read omits `request_time` (`git grep -n "compose_governed(" -- src`: `decisions/governed.py:111`, `graph_routes.py:100`, `workspace.py:237` all pass it; `task_reads.py:120` does not).

## S13-R4-L4-2 — The TR4 facts in `[data-task-facts]` have `task.lineage.*` labels, not the `task.fact.*` labels that AC11 and the docs state

- Class tag: doc-drift (contract AC11 element contract vs client).
- Severity: **MINOR** (catalog text exists in EN and KO; the label namespace and the stated contract differ). Real input: every task opened in the `task_lineage` inspector.
- Location: `src/smi_review/static/client/workspace.mjs:378-379` (`data-fact` `authority`, `resource_limits`) and `:388,390,391` (`data-fact` `producer`, `resumed_by`, `recorded_phases`).
- Expected:
  - Contract AC11 (S13-contract.md line 147): "`[data-task-facts]`: the G27 facts of TR2 and TR4 (initiator, immutable scope, limits, attempt limit, proposal approval, original authority and producer, resumed by, recorded phases, resource limits), each in an element `[data-fact="<key>"]` with a `task.fact.*` label (S13-G27)."
  - `docs/local-review.md:650`: "`[data-task-facts]`: the facts of TR2 and TR4, each in `[data-fact="<key>"]` with a `task.fact.*` label."
- Actual: the five TR4 facts use `tr.t('task.lineage.authority')`, `task.lineage.limits`, `task.lineage.producer`, `task.lineage.resumedBy`, `task.lineage.phases`. No `task.fact.*` key exists for them, and the import-time map check (`catalogs.mjs`, `['task.fact.', TASK_FACT_TEXT, ['task.fact.none']]`) forbids adding one without a `TASK_FACT_TEXT` entry.
- Reproduction (Node, from the tree, writes nothing):
  ```
  node --input-type=module -e "import * as c from './src/smi_review/static/client/catalogs.mjs'; ..."
  task.fact keys: task.fact.status,task.fact.outcome,task.fact.workspace,task.fact.origin,task.fact.initiator,task.fact.submitted,task.fact.finished,task.fact.scope_version,task.fact.scope,task.fact.limits,task.fact.attempt_limit,task.fact.proposal_approval,task.fact.execution,task.fact.execution_owner,task.fact.progress,task.fact.coverage,task.fact.failure,task.fact.waiting,task.fact.attempts,task.fact.none
  lineage fact labels: task.lineage.authority="Original authority: {value}" | task.lineage.limits="Resource limits: {value}" | task.lineage.producer="Original producer: {value}" | task.lineage.resumedBy="Resumed by: {value}" | task.lineage.phases="Recorded phases: {value}"
  ```
  `grep -n "'data-fact': '..." workspace.mjs` gives lines 378, 379, 388, 390, 391 with `task.lineage.*` label functions.
- Every instance: the five TR4 facts above. The 19 TR2 facts in `tasks.mjs` (`FACT_PATHS` × `TASK_FACT_TEXT`) do use `task.fact.*`.
- Not on the decided list (R2-C12 and R3-C1 were about raw codes as values, not about the label keys).

## S13-R4-L4-3 — `docs/local-review.md:650` states a value-text rule for the T1 facts that the R3 display schema no longer has

- Class tag: doc-drift.
- Severity: **MINOR**. Real input for instance (a): every queued task (stored `progress` is the column default `{}`).
- Location: `docs/local-review.md:650` vs `src/smi_review/static/client/catalogs.mjs:443` (`progress: record({phase: code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)})`) and `codeText` at `catalogs.mjs:485-489`.
- Expected (doc text): "The values of `status`, `outcome`, `origin`, `execution` and `progress` show the `task.lifecycle.*`, `task.outcome.*`, `task.origin.*`, `task.execution.*` and `task.phase.*` text. ... A code that the client does not know shows `task.value.unknown`, never the code."
- Actual:
  - (a) `progress` shows `task.lifecycle.*` text, not `task.phase.*`, for the status fallback values (`queued`, `collecting`, `ingesting`, `publishing`, `failed`). TR2 gives `progress.phase` = the stored status when the stored progress is `{}` or null (`tests/test_task_status.py:485`: `('{}', {'phase': 'queued'})`), which is the case for every queued task (`schema.sql:88`, `progress jsonb NOT NULL DEFAULT '{}'`).
  - (b) An unknown `progress` code shows `task.phase.unknown` (the `unknown` entry of the first map), not `task.value.unknown`. The new table of the same section (`docs/local-review.md:659`, kind `code`) states the real rule, so the section contradicts itself.
- Reproduction (Node, from the tree):
  ```
  progress.phase "zzz" -> task.phase.unknown data-value= zzz
  progress.phase "unknown" -> task.phase.unknown data-value= unknown
  progress.phase "queued" -> task.lifecycle.queued data-value= queued
  progress.phase "waiting" -> task.phase.waiting data-value= waiting
  status zzz -> task.value.unknown
  ```
- Every instance: the two sentences of `docs/local-review.md:650` above. `src/smi_review/static/client/AGENTS.md:19` states the rule correctly ("an unknown code as the `unknown` entry or `task.value.unknown`").
- Not on the decided list (R2-C8 is `docs/local-review.md:401`).

---

## Probes run with no finding

- Owner code registry (E28): `git grep` of `invalid_task_event_cursor`, `invalid_task_event_limit`, `invalid_task_list_query`, `unclassified_wait` and the five unreadable codes: each defined once in `src/smi_tasks/progress.py:24-35`, mapped in `task_reads.py` through `owner_call`, documented in `docs/tasks.md`, `src/smi_tasks/AGENTS.md:38`, `src/smi_review/api/AGENTS.md:21`.
- H3 registry scans on the tree (managed run `review-20261210171333-64800`, `OUT/work/L4/probe_h3_scan.py`, locked Acorn of the main checkout's `tools/`): `client_literals: []`, `python_literals: []`, `clause_a: []`, `unused_exceptions: []`. (The in-tree `tests/test_h3_registries.py` cannot run here: no `tools/node_modules` in the review tree and read-only copies; environment only.)
- Client maps vs owner sets: `TASK_STAGE_TEXT` vs `TaskLineage._stages` (`lineage/__init__.py:131-143`), `TASK_EXECUTION_TEXT` vs `store.py:600`, `TASK_DISCOVERY_REASON_TEXT` vs `discovery/history.py:71-113`, `TASK_SUPPLEMENTATION_REASON_TEXT` ∪ `TASK_CODE_TEXT` vs every `_stop`/`reason` writer of `supplementation/__init__.py` and the cost `REFUSAL_REASONS`/`PAUSED_REASONS`, run waiting codes (`smi_ingestion/support/reader.py:128`: `provider_pending`, `provider_operation_ambiguous`, `unclassified_wait`), `EVENT_CODES` vs `TASK_CODE_TEXT`, `FILTERS` vs `status.STATUSES/OUTCOMES/ORIGINS`, `TASK_ROUTE_TEXT` vs `status.TASK_ROUTES`, stored attempt phases (`worker.py` `_checkpoint` call sites, `schema.sql:59` default) vs `progress.PHASES`: all equal.
- `tests/test_task_parity.py` schema, map and static-guard tests: pass (managed run `review-20261210171202-61528`, with `tests/test_h3_docs_freshness.py`).
- Node client tests from the tree: 136 pass, 1 environment failure (`decisions-catalog.test.mjs:152`, EACCES on the read-only copy of `AGENTS.md`).
- Docs vs code: `docs/tasks.md` (event table, retention, TR1–TR4 rules, signatures `page`/`status`/`events`/`TaskLineage.current`, closed scope forms), `docs/data-model.md` (ERD, PK/UNIQUE, no FK on `publication_id`, 93 tables, 15 task tables), `docs/architecture.md`, `docs/user-guide.md` 20.2, `docs/local-review.md` (routes table, TR1–TR4 parsers and bounds, retired-route table, cost page) against `schema.sql`, `progress.py`, `status.py`, `current.py`, `task_reads.py`, `app.py`, `cost_views.py`: consistent except L4-2 and L4-3. No doc links the retired lineage page (`git grep "task-pipeline-lineage\|/tasks/.../lineage"`).
- E62: `git grep -n "task\.status\|task\.events" 2ba4b00 -- src`: 0 hits.
- E55 bounds: `git grep` of the S13 numbers in docs and AGENTS.md: no other value stated.
- CLAUDE.md symlinks of the five changed AGENTS.md: all `120000` → `AGENTS.md`.
- Every HTTP test script that copies `catalogs.mjs` also copies `api.mjs` and `freshness.mjs` (its new import): `decisions-http.mjs:19`, `http-integration.mjs:11`, `task-coverage.mjs:12`, `tasks-http.mjs:21`, `workspace-http.mjs:15`.
- Guard log of the S13-r3fix record: only PROTECTED_CHANGE for the five AGENTS.md and TEST_CHANGE/ASSERTION_CHANGE lines in the listed test files (22 ASSERTION_CHANGE lines, all in the decided files; the "16" in S13-decided.md is a stale count of the decided list, not a new diagnostic).
