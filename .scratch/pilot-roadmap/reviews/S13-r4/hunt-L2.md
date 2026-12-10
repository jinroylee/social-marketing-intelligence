# S13 round 4, lens L2 (hostile input): findings

Hunter: L2, fresh. Tree HEAD 70dbdec, code head 2ba4b0059850. Probes are in
`OUT/work/L2/` (OUT = `/Users/makinarocks/smi-h2/outputs/review/057821a82ce040759ceee9afeabaa242/dispatches/S13-r4-review`).
Each Python probe ran through `dbtest_lock.sh --managed review -- OUT/work/L2/run.sh <probe>`. `run.sh` runs
`uv run --locked python -m pytest -c pyproject.toml --rootdir . -p no:cacheprovider -p conftest -q -s` in the tree with
`PYTHONDONTWRITEBYTECODE=1`, so nothing is written in the tree.

Summary: 1 MAJOR, 3 MINOR.

---

## S13-R4-L2-1: TR4 compares the database `checked_at` with the app clock, so a database clock that is 10 ms ahead withholds every TR4 read. This is the cause of the `KeyError: 'stages'` in S13-decided.md

- Class tag: hostile-input (clock-domain input of a governed read). It is also a timing-dependent test.
- Severity: **MAJOR**. The input is real: a database server whose clock is ahead of the app host. The `SMI_TEST_DATABASE_URL` and app DSN can name any PostgreSQL server, for example a Docker VM or a remote host. The reproduction injects the clock lead through the router's own `clock` parameter, because I cannot move the database clock.
- Location:
  - `src/smi_review/task_reads.py:120`: `return compose_governed(view['data'], view['owners'], metadata=metadata)`. No `request_time` is passed.
  - `src/smi_review/api/router.py:137`: `now = result.request_time or self.clock()`. This is the Python wall clock.
  - `src/smi_review/api/contracts.py:193`: `if checked > utc(now) ...: raise ValueError` withholds the read.
  - `checked` is the database `now()` of `IngestedEvidence.validity` (`src/smi_ingestion/support/reader.py`, `SELECT now()`), through `src/smi_tasks/lineage/current.py:135`.
- Expected:
  - AC6: a task with support gives the governed TR4 with `stages`, `authority`, `attempts`, `publications` and `support`. Withheld is only for a broken owner value.
  - AC5: each response is HTTP 200 with its data.
  - The repository convention for governed reads: every other `compose_governed` caller passes the owner's database time as `request_time`, so the envelope compares one clock with itself. See `src/smi_review/decisions/governed.py:111` (`request_time=view['checked_at']`), `src/smi_review/workspace.py:236` (`request_time=checked_at`) and `src/smi_review/graph_routes.py:100` (`request_time=checked_at`).
- Actual: TR4 is the only governed read that compares the database time with the Python time. When the database clock leads the app clock by more than the time from the validity transaction start to the envelope (5.4 to 22.7 ms in the measurement below), `checked > now` makes the read `withheld`. `data` is then only `{selection, reason: 'unavailable'}`.
  - The inspector loses the whole lineage view.
  - `tests/test_task_parity.py:225` (`lineage = client.get(...)[1]['data']`) and then `lineage['stages']` at line 229 raise `KeyError: 'stages'`. This is the single unreproduced failure recorded in S13-decided.md. `tests/test_task_reads_http.py:199` has the same unguarded access.
  - On a local database whose clock is about 0.4 ms behind, the failure does not occur. That explains why 5 reruns did not reproduce it.
- Reproduction 1: the real clocks and the margin (`OUT/work/L2/probe_clock.py`, run `review-20261210165522-46000`):
  ```
  ### db_now - py_before (ms): min -0.514 median -0.430 max 0.883
  ### py_after - db_now (ms): min 1.240 median 1.293 max 2.551; negatives 0/300
  ### TR4 states over 100 reads: {'governed': 100}
  ### TR4 py_after_response - checked_at (ms): min 5.399 median 7.156 max 22.704
  ```
- Reproduction 2: a database clock lead (`OUT/work/L2/probe_skew.py`, run `review-20261210165807-48279`, log `/Users/makinarocks/smi-h2/outputs/review/057821a82ce040759ceee9afeabaa242/runs/review-20261210165807-48279/stdout.log`). The app clock is set `lead` ms behind real time with `client.app.api.clock = lambda: datetime.now(timezone.utc) - timedelta(milliseconds=lead)`, then F13 `campaign_task` + `run`, then 20 TR4 reads per lead:
  ```
  ### DB clock 0 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'governed'): 20}
  ### DB clock 2 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'governed'): 20}
  ### DB clock 5 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'governed'): 20}
  ### DB clock 10 ms ahead: TR4 (status, content_state) over 20 reads: {(200, 'withheld'): 20}
  ### the test_task_parity access lineage["stages"] on this body raises KeyError 'stages'; data = {'selection': {'kind': 'task_lineage', 'task_id': 'ccbfcd81-...'}, 'reason': 'unavailable'}
  ### same lead, TR2: 200 source_free
  ### DB clock 50 ms ahead: ... {(200, 'withheld'): 20}
  ### DB clock 1000 ms ahead: ... {(200, 'withheld'): 20}
  ```
  A lead between about 6 ms and 22 ms withholds only some reads: the fast ones, whose margin is smaller than the lead. This is the intermittent form.
- All instances: TR4 is the only `compose_governed` caller without `request_time` (`git grep -n "compose_governed(" -- src`). The S13 tests that read TR4 `data` without checking `content_state` and fail with a `KeyError` instead of a clear message are `tests/test_task_parity.py:225`, `tests/test_task_reads_http.py:199` and `tests/test_task_lineage_support.py` (the lineage helper reads `['data']`).

---

## S13-R4-L2-2 (MINOR, synthetic input): an out-of-range stored timestamp makes TR1 (the whole list), TR2, TR3 and TR4 answer 503

- Class tag: hostile-input (C3.7, out-of-range UTC conversions, on typed columns).
- Severity: **MINOR**. The input is synthetic: no producer writes these values. The columns get `now()`. SQL tamper only.
- Locations (the psycopg timestamptz loader raises `DataError` at the fetch, and `owner_call` maps it to 503):
  - `src/smi_tasks/status.py:79`: the TR1 page fetch, with one tampered row in the workspace.
  - `src/smi_tasks/status.py:274` and `:278`: the TR2 task row and attempts.
  - `src/smi_tasks/progress.py:163-174`: the TR3 one-statement read.
  - TR4 through `AcquisitionTasks.read`.
- Expected:
  - AC5: "Each response is HTTP 200."
  - E19: TR1 200 under a tamper.
  - Catalog C3.7: out-of-range UTC conversions read as unknown and never raise.
  - The contract has rows for the JSON time `retry_not_before` (E21) only. The typed time columns of the new reads have no row.
- Actual: one task row with `finished_at='10000-01-01T00:00:00Z'` or `submitted_at='-infinity'` makes the TR1 list 503 for the whole workspace. No task can be listed. The same values in the task or attempt rows make TR2 and TR4 503. An event `recorded_at` of `infinity` or `10000-01-01Z` makes TR3 503. A different task of the same workspace still reads 200 on TR2. The control `9999-12-31T23:59:59Z` gives 200.
- Reproduction (`OUT/work/L2/probe_db.py::test_probe_timestamps`, run `review-20261210165404-44956`, `stdout.log`):
  ```
  ### event recorded_at=infinity | TR3: (503, 'source_free', [], {'code': 'unavailable', ...})
  ### event recorded_at=10000-01-01Z | TR3: (503, 'source_free', [], {'code': 'unavailable', ...})
  ### attempt started_at=infinity | TR2: (503, ...)        | TR4: (503, ...)   | TR1: (200, ...)
  ### task finished_at=10000-01-01Z | TR1 /tasks: (503, 'source_free', [], {'code': 'unavailable', 'phase': 'request', ...})
  ### task finished_at=10000-01-01Z | TR2: (503, ...)  | TR2 of the untouched task: (200, ...)  | TR4: (503, ...)
  ### task submitted_at=-infinity | TR1 /tasks: (503, ...) | TR2: (503, ...) | TR4: (503, ...)
  ### control recorded_at=9999-12-31T23:59:59Z | TR3: (200, 'source_free', [...], None)
  ```
- All instances found:
  - `acquisition_tasks.submitted_at` and `finished_at`: TR1, TR2, TR4.
  - `acquisition_attempts.started_at`: TR2, TR4. `finished_at` uses the same loader.
  - `task_progress_events.recorded_at`: TR3.
  - The installed `AcquisitionTasks.list` and `read` decode the same columns, so this is partly pre-existing. The whole-list blast radius of TR1 and the TR3 read are new S13 code.

---

## S13-R4-L2-3 (MINOR, synthetic input): a stored event sequence at the integer bound stops the worker at every `run_one` of that task

- Class tag: hostile-input (C3.11, a stored state that the code reads back and increments).
- Severity: **MINOR**. The input is synthetic: about 2^31 events per task are needed. SQL tamper only.
- Location:
  - `src/smi_tasks/progress.py:137`: `head.s+1` into `sequence integer` (`src/smi_tasks/schema.sql:156`).
  - `src/smi_tasks/worker.py`: the `collecting` write in the attempt-insert transaction. The error is `psycopg.errors.NumericValueOutOfRange`, which the worker does not classify.
- Expected:
  - AC2 sets the cursor domain to 0 to 2,147,483,647.
  - AC1: the worker writes each event in its phase transaction.
  - Catalog C3.11: a stored state at its bound gives a named error, and no other exception. Here the task does not reach a named failure or wait.
- Actual: after `UPDATE task_progress_events SET sequence=2147483647` on the `accepted` event of a queued F13 task, `run_one` raises `NumericValueOutOfRange`. No attempt row is written, and the task stays `queued` with `progress` `{}`. A second `run_one` raises again, so the task is a permanent poison task. TR3 and TR2 still answer 200.
- Reproduction (`OUT/work/L2/probe_db.py::test_probe_sequence_overflow`, run `review-20261210165404-44956`):
  ```
  ### run_one after accepted at sequence 2^31-1: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### task row after: [{'status': 'queued', 'outcome': None, 'failure_code': None, 'progress': {}}]
  ### events after: [{'sequence': 2147483647, 'phase': 'accepted'}]
  ### attempts after: []
  ### second run_one: RAISES psycopg.errors.NumericValueOutOfRange: integer out of range
  ### task row after second: [{'status': 'queued', 'outcome': None, 'failure_code': None}]
  ### TR3 after=2147483647: (200, 'source_free', ['cursor', 'events', 'head', 'removed_through', 'reset'], None)
  ```
- All instances: `progress.record` is the only sequence writer. Every event write of the worker and the four admission paths goes through it.

---

## S13-R4-L2-4 (MINOR, synthetic input): one unknown support pair or one unknown interpretation ID withholds the whole TR4

- Class tag: hostile-input (C3.7, a tampered stored reference).
- Severity: **MINOR**. The input is synthetic: no producer deletes source, derivation or knowledge rows, so a dangling reference needs SQL.
- Location: `src/smi_tasks/lineage/current.py:142-145`. `ingested_support_not_found` and `knowledge_interpretation_not_found` from the validity ports return `{'outcome': 'withheld', 'reason': 'unavailable'}` for the whole read.
- Expected:
  - S13-Q8 and AC6: the read leaves out each support item that it cannot show, counts it in `support_restricted`, and keeps the rest of the read visible ("The other keys of TR4 stay in the read; the envelope stays governed").
  - S13-G20 and AC6: a tampered stored value in `publication_support` reads as empty or unreadable, and TR4 answers 200 with its data.
- Actual: with one extra canonical but unknown pair in `acquisition_attempts.publication_support`, or with one unknown canonical ID in `coverage.interpretation.interpretation_ids`, TR4 is `withheld`. `data` holds only `selection` and `reason`. The stages, authority, attempts, publications and the known support items are gone.
- New evidence against the known limit "TR4 withheld reason is unavailable": that limit names the reason value. This probe shows that a single item makes the whole read withheld. It is a second path to the `KeyError: 'stages'` shape of S13-R4-L2-1, but its input is synthetic.
- Reproduction (`OUT/work/L2/probe_db.py::test_probe_dangling_support`, run `review-20261210165404-44956`):
  ```
  ### TR4 before: (200, 'governed', ['attempt_count', 'attempts', 'attempts_truncated', 'authority', 'costs_href', 'include_synthetic'], None)
  ### TR4 one dangling prepared pair: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '619cb3cb-...'}, 'reason': 'unavailable'}, None, None)
  ### TR4 one unknown interpretation id: (200, 'withheld', {'selection': {'kind': 'task_lineage', 'task_id': '619cb3cb-...'}, 'reason': 'unavailable'}, None)
  ```
- All instances: the two codes in `current.py:143`. The same withholding applies to a dangling pair in a publication's `support` from `KnowledgePublications.read`.

---

## Probes with no finding

- **Correction range (client, `catalogs.mjs` `taskDisplay`, `tasks.mjs`, `workspace.mjs`)**, `OUT/work/L2/probe_display.mjs` (Node, imports the tree module). The inputs were:
  - Codes `__proto__`, `constructor`, `toString`, `unknown`, empty, and full-width `ｆａｉｌｅｄ`.
  - Count maps with an own `__proto__` key, `2**53`, `-1`, `1.5`, `1e400`, and objects or arrays in data, count and code leaves.
  - Actors without `kind` and with a list `kind`, and unreadable-shaped records (`{state:'unreadable'}`).
  - Nesting of depth 100,000 under a record, and a 200,000-item list.

  Each call returned text, with no throw and no raw code shown. Codes stay only in `data-value`, and all DOM text uses `textContent` or `setAttribute`. Only edge shapes that the server never sends differ from the unreadable text: a `-1` count shows "-1", an unknown market-coverage code shows the `unknown` entry, and a string at a record step shows "None". These are not reported.
- **EN/KO catalogs** (`probe_placeholders.mjs`): 413 `task.*` keys. Every key is in both locales with the same `{placeholder}` set, and no KO value equals EN. The i18n `t()` substitution runs in one pass, so a value that contains `{value}` is not expanded again.
- **Request values through the real HTTP routes** (`probe_query.py`, run `review-20261210165634-47048`). Each of these gave 400 `invalid_request`, and none gave 500:
  - NUL, full-width, case and trailing-space status values.
  - Full-width and Arabic-Indic digits, `1e1`, `+1`, `0x10`, `1_000` and ` 1` for `limit` and `after`.
  - A campaign ID with U+2010 hyphens or a trailing LF.
  - `;` separators, a full-width key, a bare key, and repeated keys.
  - `synthetic` values `ｔｒｕｅ`, `TRUE` and `1`.
  - Path IDs with U+200B, full-width characters or `%2F`.
  - 5,000 repeated query keys.

  `/tasks?&&&` gave 200. Request lines of 100,000 and 200,000 characters were refused by the HTTP transport before the router, as installed.
- **`KeyError: 'stages'`**: the cause is S13-R4-L2-1 (reproduced). A second, synthetic path is S13-R4-L2-4.
