# S27 review round 1 — Validator vote

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/7dfb7623558a4c14b4b6eeadba38134f/tree`; `git rev-parse HEAD` = `b489f0002e9ddbf234e640c61ca57ae3597516d7` (equals the pinned SHA); `git branch --show-current` = empty (detached HEAD).

All six candidates were reproduced with my own probes on real PostgreSQL through the managed wrapper: run `validator-20261227025108-66060` (36 cases) and run `validator-20261227025245-68032` (4 cases). The probes print results and assert little, so "passed" there means "ran". Full output is in `runs/<run id>/stdout.log` of this generation. The full suite was not run again. No vote file or hunt file was opened.

| Candidate | Vote | Severity | Input |
| --- | --- | --- | --- |
| C1 | REAL | MINOR | real, rare |
| C2 | REAL | MINOR | synthetic |
| C3 | REAL | MINOR | synthetic |
| C4 | NOT REAL | none | synthetic |
| C5 | REAL | MINOR | real (doc) |
| C6 | REAL | MINOR | real (doc) |

C1 and C2 have one root cause and get one instruction (below C2).

## C1 — REAL, MINOR

Evidence (one instant, written with more fraction zeroes; `Live.submit` saves, approves and submits):

```text
len=64: proposed -> authorized; stored scope, canonical steps -> authorized
len=65: proposed -> invalid_acquisition_plan_steps; stored scope, canonical steps -> acquisition_plan_not_available
len=100: the same as 65; the task itself runs: usable_update, recorded, ['completed', 'completed']
len=101: admission refuses it: invalid_keyword_discovery_scope
```

So 65 to 100 characters is a window that admission accepts and `check_steps` refuses. For such a task no input can give `authorized`.

Severity: AC6 fails: "`published_from` and `published_before` are compared as instants", and `acquisition_plan_not_available` is for "a task with a scope that is not readable", but this scope is readable and runs. The input is reachable through the public proposal path. No normal client writes 40 or more fraction digits, so it is "a wrong result on a rare reachable input". The refusal is fail-closed.

## C2 — REAL, MINOR (synthetic)

Evidence (SQL edit of the scope, then `check_steps` with the original exact steps):

```text
query '' / subject_ids [] / repeated subjects / reversed window -> successor_required
policy route '' / target native_id 'bad'                       -> successor_required
policy without expected_information_value                       -> authorized
policy field 'bio'                                              -> authorized
capability 5                                                    -> authorized
control: query []                                               -> acquisition_plan_not_available
```

Severity: AC6 fails: "a task with a scope that is not readable raise `acquisition_plan_not_available`" (also S27-G29 "for a damaged scope", E206). E206 already treats an incomplete policy (`{}`) as damaged; a policy that lacks one member is the same case and gets `authorized`. `src/smi_tasks/AGENTS.md` gives the rule for the word: "A stored executable value is readable exactly when the admission validation of the owner accepts it" (written for the S14 reads, so it supports the reading and is not the only basis). Only SQL can make these values: synthetic, MINOR at most. The call dispatches nothing and the execution digest still stops such a task.

### CORRECTION INSTRUCTION for the class C1 + C2

Root cause: `src/smi_tasks/plans/__init__.py` has its own approximate grammar for a stored scope. It is narrower than admission for times (`_instant`, 64 characters) and wider for all else (`_broad_scope`, `_target` and the policy check in `_approved`).

Behaviour to reach:
1. `_approved` accepts the stored scope exactly when the installed owners accept its parts: `validate_keyword_scope` (`smi_ingestion.adapters.keyword_fixture`) for `discovery`; `SupplementationPolicy(...).validate()` for a `supplementation_policy` with exactly its dataclass members; `ProfileSupplement(...).validate()` for a `profile_supplement` with exactly its two members (both in `smi_tasks.supplementation.policy`). Any refusal, also a `TypeError` from an unknown or absent member, gives `acquisition_plan_not_available` and no other exception.
2. A `capability` that is present and is not an object is a wrong type: also `acquisition_plan_not_available`. An absent `capability` stays valid (tasks from before the pin), as do an absent policy and an absent target.
3. `_instant` accepts each time that admission accepts, thus up to 100 characters. It serves the proposed steps, the stored scope and `_refusals`; correct it once there.
4. Do NOT apply `validate_keyword_scope`, `ProfileSupplement.validate` or the policy validation to the PROPOSED steps. E204 (repeated subject), E65 (U+0000, surrogate) and E61 need a `step_*` reason there and not a refusal.

Failing regression tests to commit first, in `tests/test_s27_reads.py`:
- `test_ac6_a_time_that_admission_accepts_is_compared_as_an_instant`: `'2026-10-01T00:00:00.' + '0' * n + '+00:00'` with a total length of 64, 65 and 100, for `published_from` and the like for `published_before`; (a) as a proposed time against a normal task, (b) as the saved scope against the canonical steps. Expected: `authorized` in each case. Now: 65 and 100 fail.
- More values of `damage` in `test_e206_a_scope_that_is_not_readable_is_not_available`: `discovery.query` `""`; `discovery.subject_ids` `[]`; `published_before` earlier than `published_from`; `supplementation_policy.route` `""`; `supplementation_policy` without `expected_information_value`; `profile_supplement.native_id` `"bad"`; `capability` `5`. Expected: `acquisition_plan_not_available`. Now: each gives a result.
- Keep green without a change: `test_e58_to_e65_e204_...`, `test_e61_...`, `test_e64_...`, `test_e204_...`.

Scope limits: only the step comparison in `src/smi_tasks/plans/__init__.py`. No change of the admission validators, the 100-character admission bound, scope documents, digests, `execute_next` or the reads. Non-binding: the answer for a proposed time above 100 characters (no admitted scope has one; the present refusal can stay); a comparison with `execution_digest`.

## C3 — REAL, MINOR (synthetic)

Evidence (the saved reference of a completed detail step, one ID replaced by a canonical UUID that no row has):

```text
assertion_ids  -> support readable, counts 1,1, TR2 1,1, decision readable; IngestedEvidence.read says invalid_support_reference
metric_ids     -> support readable, counts 1,1, TR2 1,1, decision readable; IngestedEvidence.read says invalid_support_reference
observation_id -> support, counts and decision unreadable; ingested_support_not_found
derivation_id  -> support, counts and decision unreadable; ingested_support_not_found
```

Severity: AC11 fails: "The member `support` of one step is unreadable when it has ... a reference that the workspace does not have", and the counts "come from the current support owner". A reference is the whole four-member value of AC1 ("exact references"); its owner says "IDs must belong to the nominated derivation" (`SupportReference`) and refuses this one. Gap G23 names `invalid_support_reference` as a refusal to cover. Only SQL can make it: synthetic, MINOR at most.

### CORRECTION INSTRUCTION for C3

Behaviour to reach: a support value with an assertion ID or a metric ID that does not belong to its named derivation in this workspace is unreadable, for `basis`, `matched` and `collected` of a step, of a decision row and of a legacy document. The two counts of that step are then unreadable; the other members stay. All these paths go through `AcquisitionPlan._availability` (`src/smi_tasks/plans/__init__.py:639`), so correct it there. Its cache key must also contain the two ID lists: now a good reference and a bad one with the same pair share one result.

The check belongs to the support owner: compose a public operation of `IngestedEvidence` (`src/smi_ingestion/support/reader.py`); do not put SQL on `field_assertions` or `metric_observations` in `smi_tasks`. `IngestedEvidence.read` already refuses such IDs, but it takes 1 to 100 references with no repeated observation; the present batching handles one observation with two derivations and must stay. Which operation is used is non-binding.

Failing regression test to commit first: two more cases of `test_e197_a_damaged_support_list_hides_the_two_counts` in `tests/test_s27_reads.py`: `[{**own, 'assertion_ids': [str(uuid.UUID(int=123))]}]` and the same with `metric_ids`. Expected: as the other cases (`support` and two counts `UNREADABLE` for the step, the decision row and the legacy document; TR2 200; step 1 unchanged). Add one case where the ID exists but belongs to another derivation (the broad member). Expected: the same.

Scope limits: a withdrawn, denied or superseded member stays readable and changes only `available_count` (E103, E199); no source code deletes assertion or metric rows, so an existence check does not conflict with this. A read writes no row other than the lifecycle purge (E95). `validity`, `known_pairs` and `reconcile_support_runs` do not change their results.

## C4 — NOT REAL

The described output is correct; I reproduced it:

```text
version of 101 or 5,000 characters   -> TR2 plan recorded, all members present, the text is shown
version of 200,000 U+0001 characters -> TR2 {'state': 'unreadable', 'code': 'task_status_unreadable'}; the owner read keeps both steps
```

It does not break the cited requirement:
- AC11 defines "a stored value that is not readable" as "a wrong type, an unknown code, a number outside its bound, a time that Python cannot hold, a value nested too deep". A long string is none of these, and no contract row gives a length bound for the three versions. The smallest-member rule therefore does not start.
- The whole-plan marker is the documented reply-budget rule: "A value that cannot fit becomes `{"state": "unreadable", "code": <code>}` with the code of the read: ... `task_status_unreadable`" (`docs/local-review.md:1040`). The code differs from `task_value_unreadable` for this reason. The reply is 200 and the rest of the task stays.
- The normal writers bound the values (policy versions at most 100 characters; the registry version is a constant), so no reachable input arrives here.

Counter-argument that I considered: `estimate.policy_version` has a 200-character check in `store.py`, so the module treats one copy of the text more strictly. This is an internal difference and not a contract requirement.

### CORRECTION INSTRUCTION for C4 (only if the tally accepts it; all of it is beyond the contract text)

A version text outside 1 to 200 characters (the bound of `_text` in `src/smi_tasks/plans/store.py`) reads as `task_value_unreadable` in `value_policy_version` and in the three entries of `method_versions` (`_plan` and `pinned` in `src/smi_tasks/status.py`); steps and other items stay. Test first, in `tests/test_s27_reads.py`: SQL sets `value_policy.version`, `capability.registry_version` and `selection_policy.version` to `'\x01' * 200_000`; expected TR2 200, plan `recorded`, two steps, only the named version unreadable. Do not change the reply budget (`src/smi_review/decisions/reply.py`).

## C5 — REAL, MINOR (doc drift)

Evidence: five withdrawn copies: `limit=2` gives `[2, 2, 1, 0]`; no limit gives `[5, 0]`. `docs/knowledge.md:214` says "It purges at most `limit` copies and returns the number of purged copies. A second call returns 0." The second sentence is false for the bounded call that the sentence before it describes.

Severity: E116 (AC13) requires "2, 2, 1" and the code does this; the document misstates it, which is "doc drift that misstates behaviour". It is real: `--limit N` and the runtime stage are bounded callers, and an operator could stop after one call. AC13 itself does not fail.

### CORRECTION INSTRUCTION for C5

Behaviour to reach: `docs/knowledge.md:214` says that a call without `limit` purges each copy that is due, so a repeat returns 0, and that a bounded call can leave copies, so the caller repeats it until it returns fewer than `limit`. I found no other instance (`docs/tasks.md:974` is correct).

Failing regression test to commit first, in `tests/test_s27_docs.py`: `test_ac13_the_knowledge_guide_separates_a_bounded_call`: read the paragraph of `docs/knowledge.md` that starts with `` `KnowledgeStore.reconcile_support_runs(``; expected: the text "A second call returns 0." is absent and the paragraph states the result for a call without a limit and for a bounded call. `test_e116_the_limit_bounds_each_call` already holds the behaviour.

Scope limits: this paragraph only; no code change. Keep the text `KnowledgeStore.reconcile_support_runs(actor`, which `test_e144_...` needs. The exact wording is non-binding.

## C6 — REAL, MINOR (doc drift)

Evidence (tasks recorded by the base code, `tests/s27_legacy.py:restore`, normal worker):

```text
publishing-document: publishing -> usable_update, plan legacy,       plan rows 0/0/0, requests 0
publishing:          publishing -> usable_update, plan not_recorded, plan rows 0/0/0, requests 0
queued, waiting (controls): plan recorded, 1 plan row, 2 step rows
```

`docs/adr/0028-finite-acquisition-plans.md:20` says "A task from before S27 that is not finished gets a plan at its next run", and `docs/data-model.md:1639` says "one row for each task with a keyword scope that a worker ran". Both are false for these tasks.

Severity: the code obeys AC10 ("A task whose attempt has `publication_support` gets no plan", S27-G15, E185); the two documents omit the exception, which is "doc drift that misstates behaviour". Real: the rows are recorded samples of an installed state (an upgrade during publication).

### CORRECTION INSTRUCTION for C6

Behaviour to reach: both sentences state the exception: an unfinished task from before S27 gets its plan at its next run, except when its attempt already has prepared publication support; that task finishes with no plan row and then reads `legacy` or `not_recorded`. `docs/data-model.md:1639` must also not claim a row for tasks that finished before S27 or that end before `prepare` (E9, E10: `source_capability_changed`, `task_configuration_changed`).

Related text: `docs/tasks.md:668` ("The plan starts at the next run of the worker") has the same gap; both `publishing` samples read `not_started` before their run. Qualify it in the same change (recommended, non-binding). Do NOT change `task.planState.not_started` in the client catalogs: AC12 fixes what that text says.

Failing regression test to commit first, in `tests/test_s27_docs.py`: `test_ac10_the_documents_name_the_task_that_gets_no_plan`: input: the paragraph of ADR 0028 that has "gets a plan at its next run" and the `acquisition_plans` bullet of "Acquisition plan persistence" in `docs/data-model.md`; expected: each names the prepared publication support exception. `test_e185_a_task_with_prepared_support_gets_no_plan` already holds the behaviour.

Scope limits: documents only; no change of `prepare`, the reads, the ERD or the table count.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
