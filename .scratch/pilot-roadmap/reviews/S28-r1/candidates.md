# S28 round 1 merged candidates

Base: `8cacd7d4bfa4331551b55ff473bbdcf80806ac1b`. Review head: `79efeaa4abb02918c4c833222b350d8b3adf5592`.

Four candidates after merging duplicate L1/L2 metadata-refusal and stored-support findings. All are in S28-changed files and checked at the ticket baseline with `git show`. None matches the decided-list exclusions. No finding was dropped as decided or outside scope. PRE-EXISTING: 0.

Counts by primary tag/proposed severity: spec-intent MINOR 1; hostile-input MINOR 1; composition-order MINOR 1; doc-drift MINOR 1. Total 4 MINOR, 0 MAJOR, 0 BLOCKER. Contract-only questions remain separate in plan-gate.md.

# C1 — Unrequested valid JSON metadata can refuse a detail response

- Lens(es): L1, L2.
- Tag: spec-intent (hostile-input; C3.1/C3.3).
- Proposed severity: MINOR.
- PRE-EXISTING: no. The new detail collector, mapper and `_detail_rows` are absent at baseline. The old nickname decoder is a separate path. The detail unrequested-key rule is introduced by S28.
- Scope/decided check: the candidate paths are changed by S28. No supplied decided finding or known limit covers this claim; no earlier decision is reopened.
- Merged class: the expected/actual behavior, file:line locations, all instances, real-or-synthetic classification and verbatim reproductions follow. For C1 and C2 the two lens records concern the same class and are merged into one candidate each. Synthetic-only evidence is capped at MINOR.

## Candidate evidence (verbatim lens records; no votes)

# S28-R1-L1-1

- Class: `spec-intent` (C3.1/C3.3; unrequested source values affect eligibility).
- Severity: MINOR.
- Location: `src/smi_ingestion/adapters/bright_data.py:728`.
- Input classification: **synthetic**. These are constructed valid JSON provider replies, not a live-provider receipt. Requested identities and values are the PM/PH rows from `tests/s28_support.py`; only an additional metadata value is constructed.
- Expected: contract AC4 says, “The mapper makes facts only from the requested names. A key that was not requested causes no refusal.” S28-G-Q8 preserves the raw response and limits fact mapping to requested names. Adding unused metadata to an otherwise accepted row should leave its requested facts accepted.
- Actual: `_detail_rows` decodes every value before selecting requested names. `cut_deep` changes an unrequested deeply nested value to NaN, and `_strict_constant` refuses the entire response. The default integer decoder likewise refuses an unrequested 5,000-digit integer. Both inputs are valid JSON, below the byte bound, with unchanged valid identity and requested values. The collector marks the response ineligible and the mapper raises `ValueError('invalid_detail_response')`.
- All instances found: the one shared `_detail_rows` path applies to both `profile_metrics` and `post_history`; both were reproduced. The separate E48 rule for a huge *requested count* was not used as the oracle here: these values occur only under `unrequested_metadata`.

Reproduction script: `OUT/l1/probe.py`. Command (from the pinned source cwd):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l1/probe.py
```

Literal relevant output (`OUT/l1/probe-output.txt`):

```text
profile_metrics control mapped 4 eligible 1 bytes 149
profile_metrics extra_deep ValueError invalid_detail_response eligible 0 bytes 304
profile_metrics extra_huge_integer ValueError invalid_detail_response eligible 0 bytes 5173
post_history control mapped 5 eligible 1 bytes 278
post_history extra_deep ValueError invalid_detail_response eligible 0 bytes 433
post_history extra_huge_integer ValueError invalid_detail_response eligible 0 bytes 5302
```



## Independent L2 reproduction


- Class: hostile-input (C3.1, C3.3, C3.6).
- Severity: MINOR. Input classification: synthetic provider-response variants; no live-provider receipt is claimed. Both variants run through the real approved-task/collector/save/mapper/publication path with the installed in-memory HTTP stub.
- Location: `src/smi_ingestion/adapters/bright_data.py:728`.
- Expected: contract AC4, following S28-G-Q8, says: “A key that was not requested causes no refusal.” E53 explicitly permits a provider that ignores output filtering, with the raw body saved as received and only requested facts mapped. Adding an unrequested valid JSON member to otherwise valid PM should retain the profile counts and complete the detail step. These bodies remain below the byte cap.
- Actual: parsing the entire response with the default integer decoder and with `cut_deep` plus a rejecting `parse_constant` refuses the response because of the unused member. PM plus `"unrequested": <5000-digit integer>` and PM plus `"unrequested": <100-deep array>` both stop with `response_not_eligible`, giving `partial_update`. A normal unrequested object completes successfully.
- Reproduction: command B below; failing tests `l2/test_provider_inputs.py::test_unrequested_valid_json_extra[large_integer]` and `[deep_extra]`. Literal output:

```text
.EXTRA large_integer outcome=partial_update state=stopped reason=source_failure source_outcome=response_not_eligible calls=2
FEXTRA deep_extra outcome=partial_update state=stopped reason=source_failure source_outcome=response_not_eligible calls=2
FEXTRA normal_extra outcome=usable_update state=completed reason=field_observed source_outcome=None calls=2
...
FAILED ::test_unrequested_valid_json_extra[large_integer] - AssertionError: a...
FAILED ::test_unrequested_valid_json_extra[deep_extra] - AssertionError: asse...
2 failed, 2 passed, 1 warning in 3.15s
```

- All instances found: `_detail_rows` is shared by both new kinds, and is invoked for collector eligibility (`bright_data.py:885`) and mapper normalization (`bright_data.py:929`). The executable full-task reproductions use `profile_metrics`; the common decoder also applies to `post_history`. This finding concerns only an unrequested member; refusal for a huge requested count or a deep response structure is already prescribed by E48.
- Decided-list overlap: none.


Full-task reproduction command B (verbatim):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPYCACHEPREFIX=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/pycache uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/provider-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/test_provider_inputs.py
```


# C2 — Damaged stored support can be published as recorded

- Lens(es): L1, L2.
- Tag: hostile-input (test-gap; C3.7).
- Proposed severity: MINOR.
- PRE-EXISTING: no. The baseline has no `field_support` column, projection or validator. The support member and producer invariants are new in S28.
- Scope/decided check: the candidate paths are changed by S28. No supplied decided finding or known limit covers this claim; no earlier decision is reopened.
- Merged class: the expected/actual behavior, file:line locations, all instances, real-or-synthetic classification and verbatim reproductions follow. For C1 and C2 the two lens records concern the same class and are merged into one candidate each. Synthetic-only evidence is capped at MINOR.

## Candidate evidence (verbatim lens records; no votes)

# S28-R1-L1-2

- Class: `test-gap` / `hostile-input` (C3.7; stored field support does not follow its producer's contract).
- Severity: MINOR.
- Location: `src/smi_tasks/plans/store.py:358`.
- Input classification: **synthetic stored damage**, verified on real PostgreSQL through a real completed task and public reads. The source task and original `field_support` come from `Detail`/`OfflineTaskWorker`; SQL changes only `field_support.unsupported`. No documented writer produces the damaged lists.
- Expected: the contract definition of field support says `unsupported` is the `unavailable_fields` list of the capability entry of the route; AC1 specifies the five names for the new route. AC11 says a stored field support that is not readable becomes the unreadable marker at this key only, with HTTP 200. The owner guidance in `src/smi_tasks/plans/store.py:1` likewise promises checked stored values. A missing list or a nickname-route-only value is not the new route's supported stored shape.
- Actual: the reader accepts any unique subset of the union of unavailable names of both routes. It therefore accepts an empty list, an incomplete list, or `['profile_metrics']` (the nickname route's unavailable name) as `state: recorded` on a profile-metrics result. Both the owner read and TR2 publish these changed uncertainty facts. Reversing the producer's list is also accepted. The existing damage tests cover an unknown unsupported name and an object but omit valid codes from the wrong route and omissions.
- All instances found: one shared `_field_support` check, reached by `AcquisitionPlan.read`/`AcquisitionTasks.read` and TR2. It validates all three kinds against the same union; the full stored-row/public-read reproduction used `profile_metrics`. The same list rule also serves `post_history` and `nickname`.

Failing test: `OUT/l1/test_stored_support.py::test_damaged_unsupported_list_is_not_a_recorded_fact`. It creates the result through the real producer, edits its one JSON leaf, and reads it through `AcquisitionTasks.read` and loopback `GET /tasks/{id}`. Command (the lead granted the DB slot):

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -B -m pytest -q -s -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l1/db-pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l1/db-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l1/test_stored_support.py
```

Literal relevant output (`OUT/l1/stored-support-output.txt`; managed run `review-20261229151521-13417`):

```text
producer_unsupported ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname']
missing_all owner recorded [] TR2 200 recorded []
wrong_route owner recorded ['profile_metrics'] TR2 200 recorded ['profile_metrics']
missing_one owner recorded ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history'] TR2 200 recorded ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history']
wrong_order owner recorded ['nickname', 'comparison_grade_post_history', 'caption', 'biography', 'account_equivalence_unestablished'] TR2 200 recorded ['nickname', 'comparison_grade_post_history', 'caption', 'biography', 'account_equivalence_unestablished']
E       AssertionError: assert [('recorded',..., 'recorded')] == [('unreadable...'unreadable')]
E         At index 0 diff: ('recorded', 200, 'recorded') != ('unreadable', 200, 'unreadable')
1 failed, 4 warnings in 5.10s
```

Probe notes: the initial managed attempt (`review-20261229151454-12827`) stopped in collection with `ModuleNotFoundError: No module named 'conftest'`, before a test database was touched. The OUT-only test was corrected to insert explicit pinned source/test paths; the successful reproduction above followed. The focused non-database installed route tests also ran: `tests/test_s28_route.py`, **175 passed in 4.16s**, with bytecode disabled and all pytest caches/temp files under `OUT/l1/`. The DB slot was released after the focused run. No full suite or live-provider call was run.


## Independent L2 reproduction and additional saved-bound instance


- Class: hostile-input (C3.7).
- Severity: MINOR. Input classification: synthetic SQL damage, as required by the hostile stored-value lens; these inconsistent values are not claimed to be writable by a normal producer.
- Locations: `src/smi_tasks/plans/store.py:348`, `:358`, `:373`.
- Expected: the contract definition of field support requires `requested == bounds.records` and `unsupported` equal to the unavailable-fields list of the step's route. AC11 requires unreadable stored support to become the marker for this member only, with a 200 read. The store module and local `AGENTS.md` also require a damaged stored value to be marked at the smallest member.
- Actual: after a real `post_history` task saves two returned posts with requested bound 10, SQL can replace `requested` with 2, replace `unsupported` with `[]`, or replace it with `['profile_metrics']` (a nickname-route-only unavailable name). Both the owner read and HTTP TR2 read label each damaged support `recorded` and expose the inconsistent counts/uncertainty. The reader checks the kind maximum and a union of route names, rather than these saved-step/route invariants.
- Reproduction: command A below. `l2/test_hostile_reads.py::test_damage_matrix` first runs the real `Detail` producer, then uses `UPDATE acquisition_plan_steps SET field_support=%s::jsonb WHERE number=2`, then reads through both `tasks.read` and the real HTTP `/tasks/{task_id}` handler. Literal output:

```text
DAMAGE unsupported_empty owner=recorded http=recorded
DAMAGE unsupported_nickname_route owner=recorded http=recorded
DAMAGE requested_disagrees_with_saved_bound owner=recorded http=recorded
```

- All instances found: the three mutations above are one incomplete stored-support validation class. The shared `step_view` path feeds both owner and HTTP TR2 reads. Wrong-type, unknown-name/code, deep and oversized count controls correctly yield the unreadable marker.
- Decided-list overlap: none.


Full stored-row/read reproduction command A (verbatim):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPYCACHEPREFIX=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/pycache uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/tmp -s -q /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l2/test_hostile_reads.py
```


# C3 — Selected-step recovery can dispatch a retired policy version

- Lens(es): L3.
- Tag: composition-order (C2.9/C6.5).
- Proposed severity: MINOR.
- PRE-EXISTING: no. The baseline has only nickname route selection and no `INSTALLED_DETAILS` or detail-version retirement contract. New policy-version behavior is introduced by S28.
- Scope/decided check: the candidate paths are changed by S28. No supplied decided finding or known limit covers this claim; no earlier decision is reopened.
- Merged class: the expected/actual behavior, file:line locations, all instances, real-or-synthetic classification and verbatim reproductions follow. For C1 and C2 the two lens records concern the same class and are merged into one candidate each. Synthetic-only evidence is capped at MINOR.

## Candidate evidence (verbatim lens records; no votes)

# S28-R1-L3-1 — A recovered selected step can dispatch a retired policy version

- Class: `composition-order` (C2.9 / C6.5).
- Severity: **MINOR**, capped for the synthetic version-registration transition below.
- Location: `src/smi_tasks/plans/__init__.py:299`, `src/smi_tasks/plans/__init__.py:364`.
- Input: **synthetic** registration of `supplementary-detail-v2`, using the same three-name version transition as the tree's `tests/test_s28_plans.py::test_e197_a_new_version_requests_its_own_names`. The approved task, broad evidence, selected checkpoint, recovery and cost admission are produced by their real owners; no plan row is fabricated or changed by SQL.

Expected: contract AC2 and S28-G-Q5 require an approval under a version outside `INSTALLED_DETAILS` to stop with `capability_unavailable` before a detail request. E197 covers the version transition; AC3 and E96 permit recovery from an already saved `selected` state. These rules must compose: selecting before the installation changes must not preserve permission to dispatch the retired version.

Actual: `is_installed` is checked only by `_select` at line 342. `_execute_detail` skips `_select` when recovering a `selected` step, and `_permission` rechecks support, permission and binding without rechecking the installed triple. Recovery therefore sends the retired v1 request and reserves another unit. The worker has correctly omitted the retired version's detail mapper (`src/smi_tasks/worker.py:389`), so this paid request then ends as `source_failure` / `source_failed` instead of the required pre-request refusal.

Reproduction: failing test `/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l3/test_selected_version.py::test_selected_old_version_stops_before_request`. It creates a v1 task, interrupts at `plan_permission` (after `selected` committed), verifies that saved state, applies E197's v2-only installed triples, and resumes the task. The HTTP boundary is scripted; no external connection occurs. The review lead approved this one database command, which ran through the required managed wrapper.

```sh
OUT=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review
SRC=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree
PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$OUT/l3/pycache" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -q -s -o cache_dir="$OUT/l3/pytest-cache" --basetemp="$OUT/l3/tmp" "$OUT/l3/test_selected_version.py"
```

Literal relevant output (full wrapper output in `l3/selected-version-retry.log`; managed run `review-20261229151402-12018`):

```text
selected_old_version_result= ('stopped', 'source_failure', 'source_failed')
http_requests= 2
outstanding= 2
F
=================================== FAILURES ===================================
________________ test_selected_old_version_stops_before_request ________________
>       assert result(done, 2) == ('stopped', 'capability_unavailable', 'capability_unavailable')
E       AssertionError: assert ('stopped', '...ource_failed') == ('stopped', '..._unavailable')
E         At index 1 diff: 'source_failure' != 'capability_unavailable'
1 failed in 4.67s
```

Instances: the shared selected-recovery path applies to both `profile_metrics` and `post_history`; the reproduction exercises `profile_metrics`. The only installed-triple gate in plan execution is `_select:342`; `_permission:364-385` and its caller at `299-300` bypass it after selection. `worker.py:389-390` independently omits the mapper and does not prevent the request. No separate instance was found in nickname, whose installed-version rule deliberately ignores version.

New evidence relative to the decided material: S28-G-Q5 establishes the refusal rule, not an exception for a selected task. The existing E197 tests change the installed versions before initial selection. This probe changes them after a real selected checkpoint and demonstrates both the extra paid request and the wrong stop reason. The base has no detail versions or `INSTALLED_DETAILS`; the new version-retirement contract is introduced by S28.


# C4 — Source contract states an unqualified empty-response refusal

- Lens(es): L4.
- Tag: doc-drift (C4.1/C4.3).
- Proposed severity: MINOR.
- PRE-EXISTING: no. The baseline source-integrations document goes directly from nickname supplementation to official X search. The detail section and blanket refusal sentence are new in S28.
- Scope/decided check: the candidate paths are changed by S28. No supplied decided finding or known limit covers this claim; no earlier decision is reopened.
- Merged class: the expected/actual behavior, file:line locations, all instances, real-or-synthetic classification and verbatim reproductions follow. For C1 and C2 the two lens records concern the same class and are merged into one candidate each. Synthetic-only evidence is capped at MINOR.

## Candidate evidence (verbatim lens records; no votes)

# S28-R1-L4-1

- Class: `doc-drift` (C4.1, C4.3)
- Severity: MINOR
- Location: `docs/source-integrations.md:215`
- Expected: the source contract must state the accepted empty-post-list exception. S28 contract AC6/E185 and binding S28-G-Q3 require HTTP 200 `[]` for `post_history` to complete with `field_still_unknown`, rather than refuse the response.
- Actual: the new source-contract paragraph says, without this exception, "A response with no mapped record, or with more rows than the record bound, is refused as a whole." An empty list has no mapped record but follows the successful empty-list branch at `src/smi_ingestion/adapters/bright_data.py:888` and completes the step at `src/smi_tasks/plans/__init__.py:426`. The earlier sentence at document line 211 says only that an empty list gives no observation; it does not correct the later claim that such a response is refused.
- Input: real, the contract's E185 response and the in-tree recorded E185 plan. The probe injects that HTTP response without opening a connection; it does not invent a stored shape.
- Reproduction command (from the pinned source cwd):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l4/venv/bin/python /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/l4/empty_history.py
```

Literal output:

```text
docs/source-integrations.md:215: A row with a provider error, another profile, another author or a repeated post ID stays unresolved with one reason. A response with no mapped record, or with more rows than the record bound, is refused as a whole. The posts are not a complete history of the account.
collector: items=0, checkpoint={'profile_result': 'no_rows_returned'}
recorded E185: state=completed, reason=field_still_unknown, source_outcome=None, field_support.state=no_rows_returned
```

- All instances: this sentence is the sole unqualified no-mapped-record refusal rule found by `git grep -n -E 'no mapped record|no mapped|empty list.*(refus|complet)|empty.*history' -- docs GLOSSARY.md src/smi_tasks src/smi_ingestion/adapters`. `docs/tasks.md:754` correctly distinguishes the empty list, and `docs/tasks.md:684` describes the `no_rows_returned` state. No decided finding covers this documentation contradiction.
