# S27 correction round 1 report

Goal: fix the accepted findings C1 to C6 of review round 1, and each instance of their classes, with no other behaviour change.

Recorder base `4e1fd3027f19a5752535dc59ecb6999ec661068b`. Start head `b489f000`. Code head `5e247acb8df44552f84a45cead7dee205fdf4fc1`. Branch `integration/pilot-roadmap`. No merge of coord. No push.

## Commits

| Commit | Subject |
| --- | --- |
| 2cd07dba | test(S27): failing regression for C1 and C2 |
| 8dad85f1 | fix(S27): a stored scope is readable exactly when the admission validators accept it (S27-R1-C1, S27-R1-C2) |
| a3e8a602 | test(S27): failing regression for C3 |
| aadbc464 | fix(S27): a saved reference with an ID that its derivation does not have is not readable support (S27-R1-C3) |
| c83da37b | test(S27): failing regression for C4 |
| d04f08cd | fix(S27): a version text outside 1 to 200 characters hides only that version (S27-R1-C4) |
| 256ee581 | test(S27): failing regression for C5 and C6 |
| 5e247acb | docs(S27): the bounded purge call and the tasks that get no plan (S27-R1-C5, S27-R1-C6) |

C1 with C2, and C5 with C6, share their commits. C1 and C2 have one root cause and one instruction.

## C1 and C2: instants and stored scope checks

Root cause: `src/smi_tasks/plans/__init__.py` had its own rules for a stored scope. They were narrower than the admission for times and wider for all other values.

Fix: `_instant` accepts at most 100 characters, as the admission does. `_approved` calls the validators of the owners: `validate_keyword_scope`, `ProfileSupplement.validate` and `OfflineRoute.validate`. A proposed step does not go through them, so the `step_*` reasons stay.

Instances:

- Times: the proposed `published_from` and `published_before`, the two saved times, and their comparison in `_refusals`. All three use `_instant`.
- The scope parts of the instruction: `discovery`, `supplementation_policy`, `profile_supplement` and `capability`. A `capability` with JSON null is also refused.
- **More instances of the class, which the instruction does not name:** `selection_policy`, `discovery_policy`, `route_version` and the stored limits. `check_steps` ignored damage in the first three. It accepted a stored limit above the admission bound (100, 100, 100 and 10,485,760). `OfflineRoute.validate` checks all of them in the same call.
- Neighbours with no change: `status._time` (TR2 time window) already has the 100-character bound. `store.legacy_step` reads a decision time of at most 200 characters.

Tests in `tests/test_s27_reads.py`: `test_ac6_a_time_that_admission_accepts_is_compared_as_an_instant` (6 cases), `test_e206_a_scope_that_is_not_readable_is_not_available` (4 cases before, 24 now), `test_e206_a_stored_limit_that_admission_refuses_is_not_available` (5 cases), `test_ac6_a_scope_from_before_the_pins_is_readable`. Before the fix: 25 failed, 11 passed. The control for an absent `capability`, policy and target passed before and after.

## C3: a reference that the workspace does not have

Root cause: `_availability` sent only the observation and the derivation to the support owner, and its cache key had only these two IDs.

Fix: the new public method `IngestedEvidence.require_exact` (`src/smi_ingestion/support/reader.py`) checks that each assertion and metric ID belongs to its named derivation in the workspace. `_availability` calls it before `validity`. The cache key holds the complete references. There is no new SQL in `smi_tasks`. `validity`, `known_pairs` and `reconcile_support_runs` do not change.

Instances: `basis`, `matched` and `collected` of a step, of a decision row and of a legacy document. All go through `_availability`. The value is also not readable when `SupportReference` refuses it: a repeated ID, no ID, or more than 1,000 IDs. The two first cases have a test.

The worker uses saved references through `IngestedEvidence.read`, which already refuses such an ID. That path did not change. This statement comes from reading the code and not from a new test.

Tests: six more cases of `test_e197_a_damaged_support_list_hides_the_two_counts`, `test_e197_a_good_reference_does_not_hide_a_damaged_one_of_the_same_pair` (2 cases) and `test_e197_each_list_of_a_support_value_is_checked` (3 cases). Before the fix: 11 failed.

## C4: version texts

Fix: `_version` in `src/smi_tasks/status.py` accepts 1 to 200 characters. Another value reads as `task_value_unreadable` for that one member. The reply budget does not change. The owner read still returns the stored objects.

Instances: `value_policy_version` (recorded and legacy) and the three entries `capability_registry`, `selection_policy` and `value_policy` of `method_versions`. `estimate.policy_version` already had this bound. The plan `method_version` must be equal to the installed one.

Tests: `test_ac11_a_version_text_outside_its_bound_hides_only_that_version` (12 cases: 200,000 control characters, 201, 200 and 0 characters, for three columns) and `test_ac11_a_version_text_of_a_legacy_document_has_the_same_bound`. Before the fix: 10 failed, 3 passed. The three are the 200-character controls.

This bound is not in the contract text. The contract did not change in this ticket.

## C5: the bounded purge call

Instance: `docs/knowledge.md:214`. It now separates a call without `limit` from a bounded call. `docs/tasks.md:974`, `docs/user-guide.md:355`, `src/smi_knowledge/AGENTS.md:17` and the method docstring are correct. Test: `test_ac13_the_knowledge_guide_separates_a_bounded_call`.

## C6: tasks that get no plan

Instances:

- `docs/adr/0028-finite-acquisition-plans.md:20`: the exception for prepared publication support.
- `docs/data-model.md:1639`: the tasks that have no row.
- `docs/tasks.md`, section "Acquisition plans": the first sentence ("Each keyword task has one"), the sentence about the first run, and the table rows `not_started`, `legacy` and `not_recorded`. The row `not_recorded` said that the task ran before S27. A new task that ends before its plan also has this state (E9, E10).

The client catalogs did not change. Test: `test_ac10_the_documents_name_the_task_that_gets_no_plan`. Before the fix, the two document tests failed.

`docs/tasks.md` also states the readable scope, the readable reference and the version bound of C1 to C4. `src/smi_tasks/plans/AGENTS.md` and `src/smi_ingestion/AGENTS.md` have one rule each.

## Existing tests

Only `tests/test_s27_reads.py` and `tests/test_s27_docs.py` changed. S27 added both files. No assertion is weaker: the changed lines add cases.

## Checks at the code head

Each database command ran alone through `dbtest_lock.sh --managed implementor`.

| Command | Result |
| --- | --- |
| `pytest tests/test_s27_reads.py` | 179 passed |
| `pytest tests/test_s27_docs.py tests/test_s27_legacy.py` | 85 passed |
| `pytest tests/test_s27_plans.py` | 93 passed |
| `pytest tests/test_s27_avoidance.py` | 41 passed |
| `pytest tests/test_s27_recovery.py tests/test_s27_checkpoints.py` | 66 passed |
| `pytest tests/test_s27_reconcile.py` | 57 passed |
| `pytest tests/test_task_status.py` | 119 passed, 4 failed (the known Python 3.14.9 cases `depth-10000`) |
| `pytest` of `test_supplementation`, `test_runtime_docs`, `test_discovery_docs`, `test_h3_docs_freshness`, `test_h3_registries` | 753 passed |
| `pytest tests/test_tasks.py` | 37 passed |
| `node --test tests/client/task*.test.mjs` | 39 passed |
| ruff (`src tests tools`), mypy (4 files), import-linter (11 contracts), `tools/check_docs.py`, `tools/check_client.mjs` | passed |

No full pytest run, as the ticket says. No client file or catalog changed, so only the client task tests ran.

Recorder (label S27-r1corr): exit code 1 at the approval guard, as expected. The record `5e247acb8df4-1798308935134236000-ca86a16bfd524884a02fc731d60516d5.json` is valid and the source did not change. It has 115 diagnostics, the same counts as before: 56 `ASSERTION_CHANGE`, 47 `TEST_CHANGE`, 1 `PARAMETER_CHANGE`, 11 `PROTECTED_CHANGE`. The guard stops the run before the test stages.
