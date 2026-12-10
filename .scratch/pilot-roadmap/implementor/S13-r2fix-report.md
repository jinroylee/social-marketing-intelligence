# S13 correction round 2 report (S13-r2fix)

Dispatch: S13-r2fix. Generation: 1a05a042635841a6b68b635b5f453d4c. Ticket base: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`. Start: `git merge --ff-only coord/pilot-roadmap` to `d86dc65`. Branch `integration/pilot-roadmap`, not pushed.

Inputs:
- `reviews/S13-r2/accepted.md`. Only C7, C10 and C12 are corrected in this round. The other candidates are known issues; the S13-R2-C5 rule is recorded and not fixed.
- `reviews/S13-r2/candidates.md`.
- `reviews/S13-constraints.md`, with every line applied.
- `contracts/S13-contract.md`.
- The active lessons and the edge-case catalog of the control checkout.

Each finding has failing-test commits and then a fix commit. All runs are managed runs (`dbtest_lock.sh --managed implementor`).

One QUESTION came up in this round. The answer was option (a): owner approval S13-Q3c (`answers/OWNER-2026-12-09-s12-signoff.md` line 7) of 8 existing-test lines. They are listed under C12.

## C7 — TR2 supplementation carries the owner state and decision

Test commits:
- `8e5b802`:
  - `tests/test_task_status.py::test_e53_supplementation_projects_the_owner_state[completed|stopped]`. Its input is the instruction input: `configured`, `boundary(...)` with `[post()]` then `[profile()]` or `[profile(id='5555')]`, `approved_task(tasks, proposal(profile_supplement=target()))`, and the worker with `profile_supplementation_authorized=True`.
  - It expects HTTP TR2 `supplementation` to equal the literal `{state: 'completed', decision: 'retrieve', reason: 'field_observed', current_support_count: 1, available_count: 1}`, or the stopped literal (`stopped`, `retrieve`, `source_failure`, 0, 0).
  - It also checks that `state` equals the owner `tasks.read(...)['supplementation']['state']`, and that the owner `operation_id` (a non-empty string) is in neither the TR2 nor the TR4 body.
  - The Node test `C7: the supplementation state, decision and reason render through the catalog in EN and KO`.
  - The `interpretation, discovery history, daily allowance and supplementation panels` stub now uses the owner keys (`state`, `decision`, `reason`).
- `34fb261`: `tests/test_task_parity.py::test_c7_the_supplementation_maps_equal_the_owner_values`.
  - It reads the `state`, `decision` and `reason` literals of `src/smi_tasks/supplementation/__init__.py` with `ast`.
  - It checks them against literal sets, then compares the TR2 closed sets and the client maps with them (catalog row C5.1).

Failing runs:
- `implementor-20261210080624-69533`: 2 failed. TR2 gave `{'status': None, ...}`, not `{'state': ...}`.
- Node: `tasks.test.mjs` 16 pass, 2 fail.
- `implementor-20261210080728-70004`: 1 failed (no `status.SUPPLEMENTATION_STATES`).

Fix commit: `2c80d2d`.
- `status._supplementation` returns `{state, decision, reason, current_support_count, available_count}`.
  - `state` must be in `SUPPLEMENTATION_STATES` (`selected`, `stopped`, `returned`, `completed`) and `decision` in `SUPPLEMENTATION_DECISIONS` (`retrieve`, `stop`). Another value reads as null.
  - `operation_id`, `http_attempts`, `policy`, `checks` and `basis` stay out (AC7).
- New catalog maps `TASK_SUPPLEMENTATION_STATE_TEXT`, `TASK_SUPPLEMENTATION_DECISION_TEXT` and `TASK_SUPPLEMENTATION_REASON_TEXT` (the 18 static owner reasons), with EN and KO keys. They are under the import-time map check.
- T1 renders state, decision and reason through these maps. A shared failure, wait or cost reason goes through `TASK_CODE_TEXT`, and another code shows `task.value.unknown`.
- The code itself stays in the `data-value` attribute (renamed from `data-code` in `d4ce260`). So the existing `tests/test_supplementation.py:139` check (`'field_observed' in page`) needs no edit.
- The fix commit also corrects the selector of the new C7 Node test. It now reads the lines inside the section, because the test DOM has no descendant selector. The assertions are unchanged.
- Docs:
  - `docs/tasks.md`: the TR2 parity keys.
  - `docs/local-review.md`: task detail supplementation. The source outcome shows as the state and the reason.
  - `src/smi_review/AGENTS.md`: the supplementation render rule.

Passing runs:
- `implementor-20261210081305-71529`: status, parity, supplementation, callers and reads_http, 236 passed.
- Node: `tasks.test.mjs` 18 pass. All Node tests: 133 pass.

Class check (each TR2 and TR4 consumer key against its owner emitter). A read-only audit compared every key read by `status.status()` and `lineage/current.current()` with the owner emitters. No other key is read under a wrong name. Instances found and not changed (outside the C7 scope limit):
- `scope.schedule.operator_id` is read by TR2 `_SCHEDULE_FORMS`, by the lineage authority and by TR4 `_authority`. No owner writes it: the occurrence context at `schedules/__init__.py:216-226` has no `operator_id`. The key is always absent, so nothing breaks.
- The waiting code `live_discovery_request_too_large` (`tiktok_keyword/__init__.py:111`, stored by `worker.py:487` as resumable) is not in `progress.EVENT_CODES`. TR2 `_waiting` shows it as `unclassified_wait` with `resumable` false.
- `scope.subject_ids`, `discovery.subject_ids` and `route_version` accept only the identifier form, while the writers allow other text. This is the known limit of S13-r1fix C6.
- Every other key matches its emitter. This covers scope, limits, the 19 coverage keys and the two statements, interpretation, the 8 history keys, allowance, execution, proposal approval, progress phases and support availability. In TR4 it covers the run keys, sources, attempt keys, phases, current support, stages, authority and limits.

## C10 — TR2 historical coverage and interpretation use the owner coverage after G1 adoption

Test commits:
- `d4c3208`: `tests/test_task_recovery.py::test_e44_g1_tr2_coverage_shows_the_committed_publication`. It uses the E44 setup (`run(..., before_commit=interrupt)` at `completion`).
  - The owner coverage is `(1, 0)`.
  - TR2 state is `recoverable`, and `historical_coverage` published and unpublished members equal the owner value `(1, 0)`.
  - After the successor run, TR2 state is `completed_usable`, coverage is `(1, 0)`, and the recoverable `historical_coverage` and `interpretation` equal the completed ones.
- `4c25848`: `test_c10_g1_tr2_interpretation_counts_the_committed_claims`. It uses the claims task of `test_automated_interpretation.py` (`discovery_setup` with `CAPTION`, `pause_at('publication_committed')`).
  - TR2 `interpretation.published_claims` must equal the committed `interpretation_ids` count. That count is 3, and the test asserts it is above 0.

Failing runs:
- `implementor-20261210081727-72492`: 1 failed (`(0, 1) != (1, 0)`).
- `implementor-20261210081802-73059`: 2 failed (`(0, 1) != (1, 0)`; `published_claims` `0 == 3`).

Fix commit: `fcf6389`.
- When the stored `coverage` is a JSON object, `status()` gives `AcquisitionTasks.read(...)['coverage']` to `_coverage` and `_interpretation`. Otherwise it gives the stored value, which stays unreadable (AC4, E71).
- For a task with no adoption, the owner value is a copy of the stored object, so the results do not change.
- `AcquisitionTasks.read`, TR4 and the E10 and E20 count rules are unchanged.
- Docs: `docs/tasks.md` (the TR2 `historical_coverage` bullet).

Passing run `implementor-20261210081824-73471`: recovery, status, parity, callers, reads_http and automated_interpretation, 270 passed.

Class check (other TR2 fields that read a raw column while the body shows an owner view):
- `historical_coverage` and `interpretation` were fixed.
- `progress` already uses the owner view. `execution.state`, `proposal_approval`, `discovery_history`, `daily_allowance` and `supplementation` read the owner view.
- `status` and `outcome` read the same column as the owner.
- Found and not changed (outside the C10 scope limit): TR2 `publication_ids` reads `acquisition_task_publications`. In the owner conflict branch (`publication_request_conflict`), `AcquisitionTasks.read` gives `publication_ids` `[]` while the table can hold a row. In the adoption branch both give the committed publication.

## C12 — T1 renders status, outcome, origin, execution, progress and stage values through task.* catalog keys

Test commit `f7db9eb`:
- `tests/client/tasks.test.mjs::T1 renders status, outcome and origin through the catalog in KO`. It uses a stub TR1 page with `{status: 'completed', outcome: 'usable_update', origin: 'campaign'}` and locale `ko`.
  - The option `value` attributes are `['', ...codes]`. The option text and the row `[data-field]` text equal the KO catalog values.
  - No element text equals a raw status, outcome, origin, execution, stage or phase code.
- `C12: the T1 facts and the inspector stages render through the catalog in KO`: the facts status, outcome, origin, execution and progress, and the five stage lines.
- `tests/test_task_parity.py::test_c12_the_value_maps_equal_the_owner_lists`. Each `status.STATUSES`, `OUTCOMES` and `ORIGINS` value, the five execution states and the ten stage values have a client map entry and EN and KO keys. `progress.PHASES` and `task.value.unknown` have keys too.
- In the S13 test files, the assertions that read a raw code in T1 text now read the EN catalog text. These are `tasks.test.mjs` (element text contract, list screen, locale switch, E47, lineage without synthetic) and `test_task_parity.py` (the list and lineage parity rows). The lineage stub uses installed stage values.

Failing runs:
- `implementor-20261210082259-75610`: `test_task_parity.py` 9 failed (`KeyError: 'task.status.completed'`, `'task.stage.accepted'`, no `TASK_STATUS_TEXT`), 7 passed.
- Node: `tasks.test.mjs` 13 pass, 7 fail.

Fix commit: `d4ce260`.
- New EN and KO namespaces `task.status.*` (7; renamed to `task.lifecycle.*` in `ab2c07e`), `task.outcome.*` (4), `task.origin.*` (3), `task.execution.*` (5) and `task.stage.*` (10), plus `task.value.unknown`.
- The finite maps `TASK_STATUS_TEXT`, `TASK_OUTCOME_TEXT`, `TASK_ORIGIN_TEXT`, `TASK_EXECUTION_TEXT` and `TASK_STAGE_TEXT` are under the import-time map check. `tools/check.py` `client_catalog` imports that check and validates every EN and KO key.
- `taskCodeText(value, ...maps)` renders a code through the first map that has it. Null gives the none text, the unreadable value its text, and an unknown code `task.value.unknown`, never the code.
- Renders changed:
  - the filter option text;
  - the list-row `status`, `outcome` and `origin`;
  - the facts `status`, `outcome`, `origin`, `execution` and `progress` (phase map, then status map);
  - the inspector stage lines (stage map, then outcome map for `completion`).
- Each coded value keeps its code in `data-value`. Option `value` attributes and query values stay the codes (AC3). The wire values do not change.
- Docs: `docs/local-review.md` (T1 list and element text contract) and `src/smi_review/static/client/AGENTS.md` (the maps and the render rule).
- Existing-test edits approved by the owner (S13-Q3c). The visible-text literal changes from the code to the EN catalog text, and each check tests the same fact:
  - `tests/test_task_lineage.py:177`: `'Queue acceptance: Accepted', 'Source collection: Completed', 'Ingestion: Completed',`
  - `tests/test_task_lineage.py:178`: `'Publication: Published', 'Historical completion: Usable update',`
  - `tests/test_task_lineage.py:232`: `'Ingestion: Partial'`
  - `tests/test_task_lineage.py:255`: `'Publication: Failed'`
  - `tests/test_task_lineage.py:256`: `'Historical completion: Failure'`
  - `tests/test_task_lineage.py:297`: `'Historical completion: Usable update'`
  - `tests/test_task_lineage.py:384`: `'Source collection: Partial'`
  - `tests/test_tasks.py:207`: `'Origin: Campaign'`
  - No other existing test was edited.

Runs:
- Before the approval:
  - `implementor-20261210082453-76622`: 281 passed, and the 4 `test_task_lineage.py` tests of the approved lines failed.
  - `implementor-20261210083024-77913`: 12 other T1-rendering files, 277 passed, and `test_tasks.py:207` failed.
- With the approved edits: `implementor-20261210083822-79762`, `test_task_lineage.py` and `test_tasks.py`, 58 passed.
- Node: 135 pass.

Follow-up fix commit `ab2c07e` (found by the first full serial run):
- Run `implementor-20261210084025-81366` at `d4ce260`: 2 failed, 6305 passed. Both failures are S13 guards in `tests/test_task_callers.py`, a file that is new in S13:
  - `test_e62_no_agent_task_tool_and_no_tool_registry_module`: `git grep 'task\.status\|task\.events' -- src` must find nothing, because S14 registers the `task.status` agent tool. The new `task.status.*` catalog keys matched.
  - `test_e46_every_item_assertions_of_the_s13_tests_follow_a_non_empty_check`: `test_task_parity.py:285` (`assert all(expected.values())` in the C12 test) had no non-empty check in the three lines before it.
- Fix: the status keys are now `task.lifecycle.*` (EN and KO, `TASK_STATUS_TEXT` and its import-time check prefix). `docs/local-review.md` names `task.lifecycle.*`. The C12 parity test asserts `set(prefixes) == set(expected)` before `assert all(...)`.
- The test edits are in S13 test files only: `tests/client/tasks.test.mjs` (the KO filter test uses the `lifecycle` prefix for `status`; the key literals at lines 171, 430, 475 and 492) and `tests/test_task_parity.py` (the list parity row and the C12 test). The asserted facts do not change.
- Runs: `implementor-20261210102424-91147` (before the parity test update) 4 failed (`KeyError: 'task.status.completed'`), 74 passed. `implementor-20261210103037-92598`, callers, parity, lineage, tasks, supplementation, status and recovery: 235 passed. Node: 135 pass.
- Class check: `git grep 'task\.status\|task\.events' -- src` now exits 1 (no match). Every `assert all(` in the eight S13 modules of the E46 guard has a non-empty check (the guard passes).

Class check (other T1 and inspector text that shows a code as text). Found and not changed, because the C12 instruction names only the filter options, list rows, the five facts and the stage values:
- the inspector recorded phases (attempt `phases`);
- the run `status` and the run waiting code;
- the run count names and source providers (verbatim by an earlier design comment);
- the T1 discovery `decision`, `reason` and `outcome`;
- the allowance `enforcement`;
- a supplementation reason outside the owner and task-code maps, which shows `task.value.unknown`.

## Lessons and catalog

- IMPLEM-011 (one total boundary): one `taskCodeText` for every coded T1 and inspector value. One owner coverage value for both TR2 `historical_coverage` and `interpretation`.
- IMPLEM-001 (rerun the reproductions and consumers): each accepted reproduction is a test with the candidate input. After each fix, its consumers ran: the E29 literals, the parity tests, the T1 Node tests and every T1-rendering test file.
- IMPLEM-022 (expected values from literals): the TR2 supplementation and coverage expectations are literals. The catalog text comes from the catalog file, and the owner lists are checked against literal sets. Every set that an every-item check ranges over is asserted non-empty.
- IMPLEM-014 (docs in the same commit set): the docs and AGENTS.md lines are in each fix commit.
- IMPLEM-021 and catalog C5.1 and C5.5 (registry drift): the owner state, decision and reason literals are read from the owner source and compared with the TR2 sets and the client maps. The client value maps are compared with `status.STATUSES`, `OUTCOMES`, `ORIGINS` and `progress.PHASES`.
- IMPLEM-023 (one predicate for two reads): TR2 and the owner read now share one coverage value.
- Catalog C6.1 (each existing caller before and after): the TR2 wire keys change only in `supplementation` (`status` becomes `state` plus `decision`). The wire values of status, outcome and origin do not change.

## Record

Final code head: `ab2c07e`.

- Recorder (`tools/check_record.py --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --label S13-r2fix`) at `ab2c07e`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/ab2c07eb96bc-1796866508905333000-a037cc60969d4e52a40fa89e011a75de.json`. Exit 1 (CHECK_FAILED), `valid` true, `source_unchanged` true. The python and node stages are `not_run`, because the static gate stops first. The diagnostics are the expected ones:
  - 5 PROTECTED_CHANGE: the five AGENTS.md paths.
  - 29 TEST_CHANGE and 21 ASSERTION_CHANGE. These are the approved S13-Q3 and S13-Q3b lines, plus the 5 new S13-Q3c lines of `tests/test_task_lineage.py`, which are base lines 225, 248, 249, 289 and 374.
  - These diagnostics are the same as in the record at `d4ce260` (`d4ce260a471f-1796859607959967000-86be65a2eec34253a9ccae30030de079.json`). The follow-up commit `ab2c07e` adds none.
- `uv run --locked python tools/check.py --static` at `ab2c07e` exits 1. It compares with the parent commit `d4ce260` and lists 6 TEST_CHANGE and 2 ASSERTION_CHANGE lines of the `ab2c07e` edits in `tests/client/tasks.test.mjs` and `tests/test_task_parity.py`. Both files are new in S13 (they are not at the base), so these are edits of S13 test files only. The later stages, run by hand, pass:
  - ruff: all checks passed;
  - mypy: no issues in 13 source files;
  - import contracts: 11 kept, 0 broken;
  - docs freshness: passed;
  - client catalogs: 657 keys in EN and KO, 459 references.
- Full serial managed pytest:
  - First run `implementor-20261210084025-81366` at `d4ce260`: 2 failed and 6305 passed (E62 and E46, see the C12 follow-up). It was not killed.
  - Final run `implementor-20261210103555-94487` at `ab2c07e`: 6307 passed, exit 0.
- Node at `ab2c07e`: `node --test tests/client/*.test.mjs` 135 tests, 135 pass, 0 fail. `node tools/check_client.mjs` passed.

## Known limits

- TR2 `supplementation.reason` is the stored reason. T1 shows a reason outside the 18 owner reasons and `TASK_CODE_TEXT` as `task.value.unknown`, for example a cost-admission reason that is not a task code.
- The C7 and C10 class instances found and not changed: `scope.schedule.operator_id` is never written; `live_discovery_request_too_large` reads as `unclassified_wait`; TR2 `publication_ids` comes from the table in the conflict branch.
- The C12 class instances found and not changed are listed under C12.
