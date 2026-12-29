# S28 round 1: validator vote

Review head `79efeaa4abb02918c4c833222b350d8b3adf5592`. Four candidates: 4 REAL, all MINOR. All four were reproduced with my own commands. They have four different root causes, so there are four instructions.

Evidence: `probe/test_probe.py` and `probe/c4.py` (probes), `probe/proto.py` (in-memory prototypes of the corrections; no source file changed), `probe/e48.py`. Managed runs: `validator-20261229154000-37507` (probes at the head, 19 passed), `validator-20261229154144-46649` (prototypes with the probes and selected S28 database tests), `validator-20261229154436-51069` (C4, and prototypes with `tests/test_s28_route.py`), `validator-20261229154501-51559` (E48 control).

# C1 — REAL, MINOR

**Severity.** AC4 fails: "A key that was not requested causes no refusal." The input is synthetic: no file in the tree and no known provider reply has such a value, so MINOR is the maximum.

**Evidence** (key `validator_extra` added to a valid row; limits 10/10/11):

```text
C1u profile_metrics int4300 mapped metrics=4 returned 1 eligible 1
C1u profile_metrics int4301 REFUSED invalid_detail_response returned 0 eligible 0
C1u profile_metrics deep62 mapped metrics=4 returned 1 eligible 1
C1u profile_metrics deep63 REFUSED invalid_detail_response returned 0 eligible 0
C1t post_history object ('completed', 'field_observed', None) None usable_update None http 2 outstanding 11
C1t post_history int4301 ('stopped', 'source_failure', 'source_failed') response_not_eligible partial_update {'phase': 'ingestion', 'code': 'normalization_failed'} http 2 outstanding 11
C1t profile_metrics deep63 ('stopped', 'source_failure', 'source_failed') response_not_eligible partial_update {...} http 2 outstanding 2
```

The two kinds give the same results at each boundary. The boundaries are an integer of more than 4,300 digits and a value nested more than 62 levels. The task pays for the request and loses the requested facts. E48 does not permit this: it refuses a long integer "as a count" and a too deep list, not an unused key. The contract note "C3.1 to C3.3 not applicable: no parser" does not cancel AC4.

**CORRECTION INSTRUCTION**

- Behaviour (AC4, S28-G-Q8, E48, E53): an integer that is too long, or a container that is too deep, under a row key that the reader does not use causes no refusal. The requested facts are mapped, and the payload is saved as received.
- These results stay (E48): the refused detail result with `returned_records` 0 and `returned_records_known` false for text that is not JSON, a body that is not a list, a too deep body or row, and a too long integer as a requested count. A literal `NaN` or `Infinity` is not JSON and stays refused.
- "Used" depends on the kind and its requested names: `_DetailKind.output_fields(names)`, and also the keys that the reader reads without a request (`author_id`, `error`, `error_code`, `status`).
- Layers: `_detail_rows` in `src/smi_ingestion/adapters/bright_data.py:724`, with its callers `BrightDataDetailCollector.collect` (:885) and `BrightDataDetailMapper.normalize` (:929). Both must use one rule. `_detail_rows` does not receive the kind now.
- Regression test to commit first, in `tests/test_s28_route.py`: `test_ac4_an_unrequested_value_that_is_not_readable_causes_no_refusal`, for both kinds. Input: `metrics_row()` or `posts(1)[0]` with one more key whose raw JSON value is (a) an integer of 5,000 digits, (b) 100 nested lists. Expected: `returned_records` 1, `eligible_records` 1; the mapper gives 4 metrics for `profile_metrics` and 5 for `post_history`; nothing is written for the extra key. Add one task test in `tests/test_s28_plans.py` with `Raw`: `completed`, `field_observed`, `usable_update`, payload byte-equal.
- **Existing test input that must change.** `test_e48_a_body_that_is_not_a_bounded_list_is_refused` (`tests/test_s28_route.py`) and `test_e48_e190_a_response_that_is_not_mapped_is_refused` (`tests/test_s28_plans.py`) use the key `followers` for both kinds. For `post_history` this key is not requested, so the case is not "as a count". With my prototype only these two cases failed (`(1, True, 0) == (0, False, 0)` in the first). Use a requested key for `post_history`, for example `play_count`, and keep the expected values. I ran that input at the head and with the prototype: refused with the same coverage in both. Both files are new in S28, so this is not an edit under T1 to T13.
- Scope limits: do not change `cut_deep`, `marked_loads` or another function of `smi_ingestion/stored_json.py`, the nickname classes or the direct adapter. Do not change a stored value or the byte bound.
- Non-binding: decode a refused value to a marker (`DAMAGED` and `intact` exist in `stored_json.py`) and check only the used keys. `marked_loads` alone is not sufficient, because it also accepts a literal `NaN`.

# C2 — REAL, MINOR

**Severity.** The read fails the contract definition "`unsupported` is the `unavailable_fields` list of the capability entry of the route" together with AC11: "A stored `field_support` that is not readable shows as the unreadable marker for this key only." The input is synthetic SQL damage, so MINOR is the maximum. This is the weakest of the four: E110 and E111 do not list these exact values. I vote REAL because E111 already treats a well-formed value that contradicts its own step ("a name that is not in the kind and version") as not readable, and `store.py` defines unreadable as a value that "does not have the shape that its writer gives".

**Evidence** (owner read, then TR2):

```text
C2 profile_metrics empty ['recorded', 'recorded'] [] 1
C2 profile_metrics other route ['recorded', 'recorded'] ['profile_metrics'] 1
C2 post_history one missing ['recorded', 'recorded'] ['biography', 'caption', 'comparison_grade_post_history', 'nickname'] 10
C2 post_history requested!=bounds ['recorded', 'recorded'] [...] 2        (bounds.records is 10)
C2 nickname other route ['recorded', 'recorded'] ['caption'] 1
C2 nickname unknown ['unreadable', 'unreadable'] None None               (control)
```

All three kinds have the defect. `requested` can differ from the bound only for `post_history`, because the other kinds have the maximum 1. The `other route` value says that profile metrics are not supported on a step that observed them.

**CORRECTION INSTRUCTION**

- Behaviour (definition of field support, AC11, E110, E111): a stored `field_support` reads as the unreadable marker, for this key only and with 200, when (a) `unsupported` is not equal to the `unavailable_fields` list of the capability entry of the step's route, or (b) the step has readable `bounds` and `requested` is not `bounds.records`.
- These results stay: a step with null `bounds` (an imported step) and a step with unreadable `bounds` skip check (b); `legacy_unrecorded` and null do not change; the other step members stay equal.
- Layer: `_field_support` and `_field_support_view` in `src/smi_tasks/plans/store.py:344,366`. The owner read and TR2 share `step_view`, so one change covers both. `capabilities.entry(route).unavailable_fields` and `codes.DETAIL_ROUTES` exist. The producer in `plans/__init__.py` is correct and does not change.
- Regression test to commit first: more cases in `test_e110_e111_a_damaged_value_hides_only_this_member` (`tests/test_s28_reads.py`). Input for `profile_metrics` after `PM`: `unsupported` `[]`; `['profile_metrics']`; the list without its first name. Input for `post_history` after `ph(2)`: `requested` 2 with `bounds.records` 10. Expected for each: `UNREADABLE` in `field_support` only, in the owner read and in TR2. Add one `nickname` case with `['caption']`.
- Scope limits: no new column, no backfill, no write on a read, no change of a code set or client text. Do not raise from a read.
- Non-binding: the order of `unsupported`. Equality with the list also refuses a reversed list, as the check of `fields` does. Also non-binding: the entry has no history, so a later change of `unavailable_fields` needs a rule for older rows. A comment can say this.
- Feasibility: the prototype gave the marker for each damaged case and `recorded` for the three controls. The selected installed read tests (E101, E103, E110, E111) passed.

# C3 — REAL, MINOR

**Severity.** AC2 fails: "Only the triples of `INSTALLED_DETAILS` can run. An approval under another version stops with `capability_unavailable` before a detail request." S28-G-Q5 says the same. No second version exists in the tree, so only a test registration in the form of E197 can reach this. The input is synthetic and MINOR is the maximum. The effect would be a paid request, up to 10 units for `post_history`.

**Evidence** (process stops at a commit, only `supplementary-detail-v2` is installed, `run_one` again):

```text
C3 profile_metrics selected_control saved selected http 1 -> 2 ('completed', 'field_observed', None) None usable_update None outstanding 2
C3 profile_metrics selected_retired saved selected http 1 -> 2 ('stopped', 'source_failure', 'source_failed') response_not_eligible partial_update {...} outstanding 2
C3 post_history selected_retired saved selected http 1 -> 2 ('stopped', 'source_failure', 'source_failed') response_not_eligible partial_update {...} outstanding 11
C3 post_history dispatched_retired saved selected http 2 -> 2 ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown') None usable_update None outstanding 11
```

`is_installed` is checked only in `_select` (`plans/__init__.py:342`). A recovered `selected` step skips `_select`, and `_permission` does not check it again. The local rule in `src/smi_tasks/plans/AGENTS.md` is: "A plan, a saved `selected` state and the status `authorized` permit no request."

**CORRECTION INSTRUCTION**

- Behaviour (AC2, S28-G-Q5): a step that is saved as `selected`, has no dispatched request and has a policy that is no longer an installed triple stops with `capability_unavailable`, class `capability_unavailable`. It sends no detail request and adds no commitment. The task ends `usable_update` with no failure.
- **This result must stay (AC8, E93):** when the request was already dispatched and has no saved response, the step stops with `cost_operation_in_flight_or_uncertain` and `response_unknown`, also after the version is retired. The stored state is `selected` in both cases. A plain `is_installed` check in `_permission` would hide the unknown paid result and remove it from `earlier_unknown`.
- Layer: `_permission` or `_dispatch` in `src/smi_tasks/plans/__init__.py`. `_select` keeps its check. The mapper registration in `worker.py:389` does not change.
- Regression test to commit first, in `tests/test_s28_plans.py`: `test_e197_a_selected_step_of_a_retired_version_makes_no_request`, for both kinds. Input: `interrupt('plan_permission')`, then the v2-only registration of the installed E197 tests, then `owner.work(task_id)`. Expected: `('stopped', 'capability_unavailable', 'capability_unavailable')`, 1 HTTP request in total, outstanding `1`, `usable_update`, failure null. Second case: `interrupt('plan_decision', 2)`, then the same registration. Expected: the E93 result, 2 HTTP requests in total, and an unchanged commitment.
- Scope limits: no new reason, stop class or state; no retry; no change of `smi_costs`. The nickname kind still ignores the version.
- Non-binding: `execute` of the cost adapter already has the parameter `dispatch_guard`, which runs after the check for an earlier dispatch and records no liability on a refusal. The prototype used it and gave both expected results; the selected installed tests E93, E94, E96, E154 and E197 passed. Limit of this form: from the code of `smi_costs/admission.py`, an exhausted allowance is reported before the guard, so that combined case would show `cost_allowance_exhausted`. A check in `_permission` that first looks for a dispatched detail operation avoids this.

# C4 — REAL, MINOR

**Severity.** `docs/source-integrations.md:215` contradicts AC5: "with 1 or more rows and no mapped record ... is refused as a whole. An empty list is refused for `profile_metrics` only." The input is real: it is contract row E185. A document that misstates behaviour is MINOR on the scale.

**Evidence:**

```text
C4 doc: ... A response with no mapped record, or with more rows than the record bound, is refused as a whole. ...
C4 post_history [] drafts 0 {'profile_result': 'no_rows_returned'} eligible []
C4 profile_metrics [] drafts 1 {'profile_result': 'returned'} eligible [0]
C4 post_history [{'error': 'x'}] drafts 1 {'profile_result': 'returned'} eligible [0]
```

The installed test `test_e185_an_empty_history_completes_with_no_observation` shows the completed step. Line 211 says only that an empty list "gives no observation". It does not say that the step completes. My search of `docs/`, `GLOSSARY.md` and the `AGENTS.md` files found no other wrong sentence; `docs/tasks.md:684,754` are correct.

**CORRECTION INSTRUCTION**

- Behaviour to state (AC5, AC6, S28-G-Q3): a response with one or more rows and no mapped record is refused as a whole. An empty list is refused for `profile_metrics`. For `post_history`, an empty list completes the step with `field_still_unknown`, and it does not show that the account has no posts.
- Layer: the one paragraph at `docs/source-integrations.md:215`. The code is correct and does not change.
- Regression test to commit first, in `tests/test_s28_docs.py`: `test_ac5_the_source_contract_states_the_empty_list_of_posts`. Input: the section `## Profile counts and post history`. Expected: it does not contain `A response with no mapped record`, and it contains `one or more rows and no mapped record` and `field_still_unknown`.
- Scope limits: keep the AC16 key phrases of this document. Change no other section. The exact wording is non-binding, but the test and the text must agree.

# Observation, not a vote

If a v1 response is already saved as `returned` and the version is then retired, recovery ends with `source_failure` and `response_not_eligible`, because no mapper is registered (`C3 ... evidence_retired`). AC3 requires that registration rule, and AC2 speaks only about the time before a request. I raise no candidate for it. The C3 correction does not change it.

# Limits of my checks

I did not rerun the full suite. The prototypes ran with `tests/test_s28_route.py` in full (174 passed, 1 failed) and with a selection of `tests/test_s28_plans.py`, `tests/test_s28_reads.py` and my probes (102 passed, 1 failed, 170 deselected). The two failures are the E48 inputs named in C1. The final corrections need the complete S28 and S27 files.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
