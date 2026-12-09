# S13 round 2 accepted findings (reviews/S13-r2/)

Tally: `python3 tools/tally.py reviews/S13-r2` (2 Claude votes and 1 Validator vote for each candidate; severity = the most common among the REAL votes). Round 2 sends only accepted MAJOR and BLOCKER findings to the Implementor (harness v2.1 4.2); the accepted MINOR findings become known issues. Binding lines: reviews/S13-constraints.md.

| ID | Severity | Result |
|---|---|---|
| C1 | MINOR | known issue |
| C2 | MINOR | known issue |
| C3 | MINOR | known issue |
| C4 | MINOR | known issue |
| C5 | MINOR (product decision) | Answerer card |
| C6 | MINOR | known issue |
| C7 | MAJOR (Validator MAJOR) | fix |
| C8 | MINOR | known issue |
| C9 | MINOR | known issue |
| C10 | MAJOR by tally (Validator MINOR) | fix |
| C11 | MINOR | known issue |
| C12 | MAJOR by tally (Validator MINOR) | fix |
| C13 | MINOR | known issue |
| C14 | MINOR | known issue |

Answerer RULE lines (binding):
- S13-R2-C5: Record a known issue (MINOR, no fix in this round): TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` must show the value only in the closed identifier form and null for any other text, and E82 then holds for values in that form. (C5 is not corrected in this round; the rule is recorded as a known issue.)

## C7 — TR2 `supplementation.status` reads a key that the supplementation owner never writes; the selection/stop fact is in no S13 read (reviews/S13-r2/candidates.md C7)
**CORRECTION INSTRUCTION C7**
- Behaviour to reach (AC12, E53, AC7):
  - TR2 `supplementation` carries the owner's `state` as a closed value. The owner writes `selected`, `stopped`, `returned` and `completed`. A value outside this set reads as null.
  - It also carries the owner's `decision` as a closed value (`retrieve`, `stop`), plus the existing `reason`, `current_support_count` and `available_count`.
  - For every real supplementation task, `state` and `decision` are non-null.
  - T1 renders state, decision and reason with `task.*` catalog keys in EN and KO.
  - Non-binding: rename the wire key to `state` and add `decision`, or keep `status` and fill it from `state`. Either way, update `src/smi_review/static/client/tasks.mjs` (`supplementation()`), the catalogs, `tests/client/tasks.test.mjs` (the stub must use the owner keys) and `docs/tasks.md:835`.
  - `operation_id`, `http_attempts`, `policy`, `checks` and `basis` stay out of TR2 (AC7: no provider operation ID).
  - Make `docs/local-review.md:406` and `src/smi_review/AGENTS.md:47` true for T1, or state the reason in the docs.
- Write these failing tests first:
  - `tests/test_task_status.py::test_e53_supplementation_projects_the_owner_state`, with two parameters. Completed: `boundary(monkeypatch, [(200,[post()]),(200,[profile()])])`. Stopped: `profile(id='5555')`. Run both through `configured`, `approved_task(tasks, proposal(profile_supplement=target()))` and the worker with `profile_supplementation_authorized=True`. Expected: HTTP TR2 `supplementation` has the state `completed` and decision `retrieve` with reason `field_observed`, and the state `stopped` with reason `source_failure`. In each case the projected state equals `tasks.read(...)['supplementation']['state']`. No body contains the owner `operation_id`.
  - A Node test in `tests/client/tasks.test.mjs`: the stub supplementation `{state: 'completed', decision: 'retrieve', reason: 'field_observed', ...}` renders the catalog text of the state in EN and KO, not `task.fact.none`.
- Scope limits: change the TR2 supplementation projection, its T1 render, the catalog and the docs only. Do not change `AcquisitionTasks.read` (AC13) or the supplementation owner.

## C10 — G1 recoverable task: TR2 `historical_coverage` projects the raw column (0 published / N unpublished) while the same body and the owner reads show the committed publication (reviews/S13-r2/candidates.md C10)
Tally severity MAJOR; Validator severity MINOR (the Validator rationale is in reviews/S13-r2/validator-vote.md). The tally rule decides: fix.
**CORRECTION INSTRUCTION C10**
- Behaviour to reach (AC12, E53, S13-G1, AC4):
  - When the stored `coverage` is a JSON object, TR2 `historical_coverage` and `interpretation` project the owner value `AcquisitionTasks.read(...)['coverage']`. After G1 adoption that value has `published_members` equal to the committed members and `unpublished_members` 0.
  - When the stored value is not an object, `historical_coverage` stays the unreadable value (AC4, E71).
  - For a task with no committed-publication adoption the results do not change.
- Write this failing test first: `tests/test_task_recovery.py::test_e44_g1_tr2_coverage_shows_the_committed_publication`. Input: the E44 setup (`run(..., before_commit=interrupt)` at `completion`). Expected: TR2 `state` is `recoverable`. `historical_coverage.published_members` and `unpublished_members` equal `tasks.read(task_id, HUMAN)['coverage']` (1 and 0). After the successor run, TR2 `historical_coverage` equals the completed task's value.
- Scope limits: change only TR2 `historical_coverage` and the `interpretation.published_claims` input. Do not change `AcquisitionTasks.read` (AC13), TR4, or the E10 and E20 count rules.

## C12 — T1 in KO shows raw English codes for the filter options, the list row values and the detail facts (reviews/S13-r2/candidates.md C12)
Tally severity MAJOR; Validator severity MINOR (the Validator rationale is in reviews/S13-r2/validator-vote.md). The tally rule decides: fix.
**CORRECTION INSTRUCTION C12**
- Behaviour to reach (AC11):
  - The filter option labels, the list-row `status`, `outcome` and `origin`, and the T1 facts `status`, `outcome`, `origin`, `execution` and `progress` render through `task.*` catalog keys with EN and KO values.
  - The catalog has one key for each value of `status.STATUSES`, `status.OUTCOMES` and `status.ORIGINS`, the execution states, and `progress.PHASES`. An unknown value renders `task.value.unknown` (non-binding name).
  - Option `value` attributes and the request query values stay the raw codes (AC3).
  - The import-time map check and `tools/check.py` `client_catalog` cover the new namespaces.
- Write this failing test first: in `tests/client/tasks.test.mjs`, `T1 renders status, outcome and origin through the catalog in KO`. Input: the stub TR1 page with `{status:'completed', outcome:'usable_update', origin:'campaign'}` and locale `ko`. Expected: the option text and the row `[data-field="status"|"outcome"|"origin"]` equal the KO catalog values, and no element text equals the raw code. Add a test that each `status.STATUSES`, `OUTCOMES` and `ORIGINS` value has an EN and a KO key, beside `tests/test_task_parity.py::test_e24_the_client_maps_equal_the_owner_lists`.
- Scope limits: client, catalogs and S13 tests only. `test_task_parity.py` and `tests/client/tasks.test.mjs` are S13-new and can change. The wire values do not change.
