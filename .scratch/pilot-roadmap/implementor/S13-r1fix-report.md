# S13 correction round 1 report (S13-r1fix)

Dispatch: S13-r1fix. Generation: 1a05a042635841a6b68b635b5f453d4c. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Start: `git merge --ff-only coord/pilot-roadmap` to `4b1da7c`. Branch `integration/pilot-roadmap`, not pushed.

Inputs: `reviews/S13-r1/accepted.md` (C1–C7; the superseded C2 reading 2 was not followed), `reviews/S13-r1/candidates.md`, `reviews/S13-constraints.md` (S13-R1-C2 and S13-R1-C56 applied), `contracts/S13-contract.md`, the active lessons and the edge-case catalog of the control checkout.

Each finding has a failing-test commit and then a fix commit. Each failing run and each passing run is a managed run (`dbtest_lock.sh --managed implementor`).

## C1 — TR2 progress of a non-object stored value

- Test commit: `cbe57bd`. The new test is `tests/test_task_status.py::test_e19_a_non_object_progress_reads_as_unreadable`.
  - Rows: `"not-an-object"`, `[]`, `5`, `true`.
  - Controls: `{"phase":"queued"}`, JSON `null` and `{}`.
  - The test checks the owner `status` and HTTP TR2, and that the TR1 state stays `queued`.
- Failing run `implementor-20261210044108-72757`: 4 failed, 3 passed. Each failure was `assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}`.
- Fix commit: `3eb7060`. The new `status._progress` tests `row['progress_type']` (`jsonb_typeof`):
  - a stored type other than SQL NULL, `object` or `null` reads as `unreadable()`;
  - JSON `null` and `{}` keep the installed `{'phase': status}` fallback.
- Passing run `implementor-20261210044137-73010`: `tests/test_task_status.py`, 89 passed.
- Instances found by the class check (a non-object stored JSON value shown through a fallback):
  - TR2 `progress` was the only one. It is fixed.
  - TR2 `scope`, `limits` and `historical_coverage` already read the raw row and give the unreadable value. `interpretation` gives null. `waiting` uses the installed runtime rule.
  - TR4 `limits` gives unreadable. TR4 attempt `phases` and `resumed_by` read as `[]` through the reader (E71).
  - TR4 `authority` for a non-object scope has no scope keys (the C5 reader gives `{}`). TR2 `scope` gives the unreadable value for the same row.

## C2 — Retention removes the replay identity (decision S13-R1-C2: text only)

- No code change. The Validator reading 2 is superseded.
- `7099ea6` (chore(scratch)): contract AC1 now says "An event identity is kept only while its event is retained: after retention removes the event, its identity is no longer recorded (S13-R1-C2; no schema change)."
- `4f79402` (docs): the same statement goes into `docs/tasks.md` (effect identity bullet) and `src/smi_tasks/AGENTS.md` (the `ON CONFLICT DO NOTHING` sentence).

## C3 and C4 — a set-membership test on an unchecked stored value (one class)

- Test commits: `169ee81` and `8f72aee`.
  - `test_e71_a_wrong_type_interpretation_status_reads_as_null`: coverage `{"interpretation":{"status":[]}}` and `{...{}}`. The owner `status` and HTTP TR2 are checked.
  - `test_e71_e72_an_actor_kind_of_a_wrong_type_reads_as_null`: `resumed_by` `[{"actor_id":"w","kind":[]}]` and `{}`. TR4 must answer 200 with `resumed_by == [None]`.
  - `test_e72_known_actor_of_a_kind_of_a_wrong_type_is_none`: the unit check for kinds `[]`, `{}`, `['human']`, `1` and `None`, with the control `'human'`.
  - Two new rows of `test_e72_an_unknown_stored_owner_or_failure_phase_reads_as_null`: `execution_actor` with kind `[]` and `{}`. This is the TR2 owner projection.
  - `test_e71_a_wrong_type_interpretation_status_of_a_prepared_task_keeps_the_reads_at_200` (`8f72aee`): the shared reader instance.
- Failing runs:
  - `implementor-20261210044303-73362`: 9 failed, 8 passed (`TypeError: unhashable type: 'list'` and `'dict'`; TR4 HTTP 503).
  - `implementor-20261210044359-73712`: 2 failed, with a `TypeError` at `store.py:624`.
- Fix commit: `e8eab8c`.
- Passing runs:
  - `implementor-20261210044417-73964`: the status, lineage-support and callers tests, 111 passed.
  - `implementor-20261210044803-74557`: the status tests, 102 passed.
- Instances found by the class check:

| Location | Stored value | Result |
| --- | --- | --- |
| `progress.known_actor` | actor `kind` | fixed (`isinstance(kind, str)`). Covers TR2 `initiator` and `execution.owner`, and TR4 `producer` and `resumed_by[]` |
| `status._interpretation` | `coverage.interpretation.status` | fixed |
| `store.read_committed_publication` (`store.py:624`, reached by `AcquisitionTasks.read` for a prepared task) | `coverage.interpretation.status` | fixed. It raises `publication_request_conflict`, which the reader already reads as no committed publication |
| `store.read` (`store.py:552`) | `progress.phase` | fixed in C5 (layer b) |
| `status.py` `page_query`, `_coverage`, `_progress`; `progress.event_code`, `failure_code`; `current._attempt` phases; `lineage.read` interpretation status | — | already type-checked |
| `status.py` `failure_phase`, `row['status']`; `progress.state`; lineage `failure.code`; `runnable.waiting_code` | text columns or `->>` text | no JSON shape can reach them |
| `store._selection` (`store.py:505`, `:521`) | capability pin; omission reasons | the pin is type-checked. The omission reasons come from `IngestedEvidence.run_selection`, which validates the saved shape |

## C5 — the shared task reader reads the wrong-type shapes as unreadable or empty (S13-R1-C56)

- Test commits: `052f086` and `66295d2`.
  - `test_e71_wrong_type_task_row_values_keep_the_reads_at_200`. Rows:
    - `scope` = `"text"`, `12`;
    - `scope.schedule` = `4`;
    - `supplementation` = `"x"`, `{"support": 1}`, `{"support": [null]}`, `{"support": [{"observation_id": 1}]}`, an integer of 5,001 digits, nesting depth 10,000;
    - `progress` = `{"phase": []}` on a queued task, where the prepared-phase test runs.
  - The test checks that the owner `read` and `TaskLineage.read` return and that HTTP TR2 and TR4 give 200. For the scope rows, TR2 `scope` is the unreadable value and `selection` is `unreadable`.
  - `test_e71_the_untampered_task_read_equals_the_e29_literal`: the control (AC13).
  - `test_e71_a_schedule_task_with_a_wrong_type_schedule_has_no_allowance_and_reads_at_200`: a schedule task with `scope` = `"text"`, `scope.schedule` = `4` or `[]`, or `accounting_day` = `5`, `"not-a-day"` or `"2026-13-40"`. TR2 `daily_allowance` must be null.
- Failing runs:
  - `implementor-20261210045024-75294`: 14 failed, 1 passed (the control). The errors were `cannot delete from scalar`, `unhashable type: 'list'`, `'int' object is not iterable` and `not subscriptable`, the `dict(...)` `ValueError`, `KeyError: 'derivation_id'` and `date = smallint`.
  - `implementor-20261210045103-75563`: 2 failed (`InvalidDatetimeFormat`, `DatetimeFieldOverflow`).
- Fix commit: `26148c0`.
- Passing run `implementor-20261210045138-75869`: the status, callers, lineage, schedule-allowance and supplementation tests, 184 passed.
- Instances fixed:
  - (a) `store.py`: the jsonb key removal runs only on an object (`CASE WHEN jsonb_typeof(scope)='object'`). Any other scope reads as `{}`, and `selection` stays `unreadable`.
  - (b) `progress.phase` is a set member only as a string.
  - (c) The daily allowance needs a schedule object and an ISO `accounting_day` (`_accounting_day`).
  - (d) A non-object `supplementation` reads as null. A non-list `support` reads as `[]`. A support entry of another shape is skipped (`_support_entry`).
  - (e) `TaskLineage.read` copies the authority only from a scope object, and `schedule` only when it is an object.
- `docs/tasks.md` lists the cases.

## C6 — the scope and authority projections keep only values of the closed shape (S13-R1-C56)

- Test commits: `8dce1a5` and `4899501`.
  - `tests/test_task_reads_http.py::test_e45_tampered_scope_metadata_is_not_echoed`: the instruction tamper, with the untampered control (E82 values and the installed authority).
  - `test_e45_every_closed_scope_key_reads_a_tampered_value_as_null`: every closed key of TR2 `scope`, `discovery` and `schedule`, and the scope keys of TR4 `authority`. Tamper values: a path, a URL, caption text, a list, an object, a float and `true`. The free-text keys keep their stored text.
  - `4899501` changes the initiator tamper to an empty ID, because the known-actor definition (1 to 200 code points) may not change (C4 scope limit). It also changes the every-item checks to explicit key maps (E46).
- Failing run `implementor-20261210045515-76621`: 8 failed. The tampered values were echoed.
- Fix commit: `46e3274`.
- Passing runs:
  - `implementor-20261210050306-77993`: 9 passed;
  - `implementor-20261210050405-78518`: the reads-http, parity, callers, lineage and docs tests, 113 passed.
- Instances fixed. One projection, `status.closed_scope`, is used by TR2 `scope` and by the scope keys of TR4 `authority` (`current._authority`). Each key keeps its stored value only when it has the closed shape:

| Keys | Closed shape |
| --- | --- |
| `route` | a task route: `fixture-json`, `offline-keyword-json` or `brightdata-tiktok-keyword` |
| campaign, brief, shortlist and occurrence IDs | canonical lowercase UUID |
| `manifest_hash`, `execution_digest`, `catalog_digest` | 64 hex digits |
| `brief_version`, `configuration_version` | integer |
| `intent` | the proposal intent list |
| the window and assessment times | timezone-aware ISO 8601 |
| `accounting_day` | ISO date |
| `route_version`, `coverage_profile`, `keyword_key`, `operator_id`, each subject and platform item | identifier `[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}` |
| `purpose`, `search_queries`, `discovery.query` | any stored text (AC7) |

- TR4 `authority.initiator` now goes through `progress.known_actor` (S13-G22), as TR2 `initiator` does.
- `TaskLineage.read` and `AcquisitionTasks.read` are unchanged.
- Found and not changed, because the C6 scope limit is "only the TR2 scope and TR4 authority projections":
  - TR2 `supplementation.status` and `reason` echo any stored string of the task-row `supplementation` JSON;
  - TR2 `discovery_history` and `daily_allowance` copy owner-read values under closed keys (`_closed`). They come from the discovery-history and allowance owners, not from the task scope.
  - These need a decision if they are to be closed too.

## C7 — two derivations of one observation

- Test commit: `63577f6`, `tests/test_task_lineage_support.py::test_e78_two_derivations_of_one_observation_are_two_items`.
  - Setup: `published_task`, one `ingested_pairs` pair `(o, d1)`, and `d2` from `CanonicalWriter.apply(o, <changed handle>, 'bulk:v2')`.
  - Prepared support: `[first, (o, d1), (o, d2)]`.
  - Expected: TR4 gives 200 with `support_count` 3, `support_restricted` 1, `support_visible` 2 and `support` `[first, (o, d2)]`. The validity call sizes are `[2, 1]`.
- Failing run `implementor-20261210050646-79102`: 1 failed (TR4 HTTP 400 `invalid_request`).
- Fix commit: `a0996b1`.
  - `current._calls` puts the k-th checked pair of one observation in validity call k. Each pair is classified with the answer of its call.
  - The ingestion owner entry has the earliest `checked_at` and one sha256 frontier digest over the call frontiers. With one call, the frontier of that call is kept unchanged.
- Passing run `implementor-20261210050719-79380`: `tests/test_task_lineage_support.py`, 6 passed. E75 still makes one call of 10,000 pairs.
- Instances: the one ingestion-validity call of `TaskLineage.current`. Both the attempt support and the publication support enter it. The knowledge-validity call sends a deduplicated interpretation-ID list, so it has no pair shape.

## Lessons and catalog

- IMPLEM-011 (one total boundary): the closed scope forms are one map (`_FORMS`), used by TR2 and TR4. The C5 reader guards are at the one shared reader that every task read passes.
- IMPLEM-001 (rerun the reproductions and consumers): every accepted reproduction is a test row. After each fix, the consumers of the changed shapes ran: the E29 literals, the parity tests, the T1 Node tests and the full suite.
- IMPLEM-022 (no expected value from the implementation): the expected values are literals or come from the stored row. The C3/C4 prepared-task row first asserts that the interpretation object exists, and C7 asserts the call sizes.
- IMPLEM-014 (docs in the same change): `docs/tasks.md` and the two AGENTS.md files state the C2, C5, C6 and C7 behaviour.
- IMPLEM-015 and C3.7 (stored JSONB): the rows use literals for each shape (string, number, list, object, digits, depth).
- IMPLEM-023 (one predicate for two reads): TR2 `scope` and TR4 `authority` use one projection, and `test_e45_*` asserts that the two schedules are equal.
- C3.12: unchanged. The reads store no text.

## Existing tests

- No existing test was edited in this round.
- The test files changed in this round are S13 files: `tests/test_task_status.py`, `tests/test_task_reads_http.py` and `tests/test_task_lineage_support.py`.
- The S13-Q3, S13-Q3b and line 1265 edits are unchanged.

## Record

- Recorder at the final code head `4f79402` (the later commit adds only this report and the summary): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4f7940209f9f-1796847058282371000-afbf01f768d14d9d92f7146d78c8edc3.json`, exit 1 (`CHECK_FAILED`), `valid` true, `source_unchanged` true.
- Diagnostics against base `4499aa6`: 5 `PROTECTED_CHANGE` (`src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_tasks/AGENTS.md`, `src/smi_tasks/lineage/AGENTS.md`), 29 `TEST_CHANGE` and 16 `ASSERTION_CHANGE`. These are the same files and lines as in the S13-r1 record (the S13-Q3 and S13-Q3b edits and line 1265). No other rule is reported. The guard stops at the protected paths, so the record has `python` and `node` as `not_run`.
- Static stages run by hand at the same head: ruff passed, mypy passed (13 source files), import contracts 11 kept and 0 broken, documentation freshness passed, client catalogs passed (602 keys, 458 references).
- Full serial managed pytest at `4f79402`: run `implementor-20261210051114-80961`, 6301 passed in 5909.94s, exit 0.
- Node stage: `node --test tests/client/*.test.mjs` 132 tests, 132 pass, 0 fail; `node tools/check_client.mjs` passed.

## Known limits

- `route_version`, `coverage_profile`, `keyword_key`, `operator_id`, `subject_ids` and the platform lists have no closed form in the contract. The identifier form is this round's rule. A stored value with a space, a slash or a non-ASCII character (for example a subject ID in Korean) now reads as null in TR2 and TR4, although the producers accept it. If the owner wants such text shown as stored, that is a product decision (the C6 instruction says AC7 does not allow it).
- C7 worst case: the number of validity calls is the largest number of derivations of one observation in the checked items. That is at most 10,000 calls of one pair each, for a stored list that the worker does not produce.
- The C6 class instances outside the scope limit (TR2 `supplementation`, `discovery_history`, `daily_allowance`) are listed above and not changed.
- `store.read_committed_publication` also indexes other stored values of a prepared task without type checks (`interpretation_ids`, `producer`). Only the closed-set instance of the C3/C4 class is changed in this round.
