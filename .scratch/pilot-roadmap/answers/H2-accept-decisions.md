# H2 acceptance — intent decision

Counts: one item decided, in scope; one added contract row (R138) and one neutral constraint (38); zero out of scope; zero escalations. This is an intent decision, not a diagnosis of the attempt-2 failure, a correctness vote, or an approval of protected/existing-test bytes.

## A4 — DECISION: in scope, as one narrowly scoped existing-test correction

Intended behaviour: the verdict of a default-suite test in one role's run must not depend on another role's suite running at the same time on the same local PostgreSQL. `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) must hold that property. Correct it in H2; do not waive the failure, and do not count a rerun of the uncorrected test as the answer.

Scope of the correction:

- Test-only, in `tests/test_operational_reviews.py`, limited to this test's lock/activity observation and waiting. Its verdict is determined only by sessions of the database it runs against.
- The behaviour under test is unchanged: the source-policy mutation must be observed blocked until the review commit, and the test must still fail when it is not.
- Not covered: application SQL, fixtures, `tests/conftest.py`, `tools/check.py`, any skip/xfail/deselection, any retry or rerun-until-green mechanism, and every other existing test.

Acceptance is unchanged. Attempt 2 stays retained as failed evidence. R70 still requires a later scheduled paired run in which both full suites exit 0 with zero failures; no single failure is recorded as a known issue in place of that run.

Approval prerequisite (existing rule, not a new one): this is an edit to an existing test, so AC20 and the contract's "Unapproved scope changes" risk flag require fresh exact human approval covering `tests/test_operational_reviews.py` before green full evidence. This decision is the "specific scoped correction/approval update" that G5 calls for; it does not install that approval. If the human declines, the edit is not made and the R70 disposition returns to the product owner.

Earlier decisions: none revised. This applies plan-gate clause G5, R87 and R117 (retain the failure evidence, then decide a specific scoped correction). The contract statements that existing tests stay unchanged are narrowed only by this one named exception.

### Contract row (ready to paste)

| R138 | C6 | Review and validator, bound to separate role databases on one local PostgreSQL, run `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) inside overlapping full suites, including while the other role's database has a session waiting on the same advisory key; separately run it alone on the unconfigured single database; separately the source-policy mutation is not held by the paused review commit. | Each run's verdict derives only from sessions of its own database: it passes in both roles' overlapping runs and when run alone, and still fails with the existing "escaped the review commit" assertion when the mutation is not blocked. The edit is confined to that test's observation/waiting in that file, under fresh exact human approval of the path. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry mechanism or other existing-test change. Attempt-2 evidence is retained as failed; R70 is met only by a later paired run with zero failures. | AC10–11, AC17, AC20, G5, R70, R87, R117 |

### Contract amendment (ready to paste; append to the "Unapproved scope changes" risk flag)

> Exception decided at H2 acceptance (A4, R138): `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` may be corrected, test-only and without assertion weakening, so that its verdict is independent of another role's concurrent suite. The edit requires fresh exact human approval of that path. No other existing test is covered.

### CONSTRAINT (neutral)

Correct the named test so that its verdict depends only on sessions of its own database and is unaffected by another role's concurrently running suite; keep the blocked-until-commit assertion and its failure when the mutation is not blocked; change nothing outside that test's observation and waiting.

### Rationale

H2 exists so that roles run database suites concurrently, and requirement 5 asks for two concurrent shared-check runs passing "without advisory-lock interference". A default-suite test that can fail only because a second role's suite is running is the composition problem this ticket is meant to remove, in the same way round 1 treated ADR 0024's pre-existing private link (C5/R126): a pre-existing artefact that blocks the real workflow H2 delivers is corrected narrowly rather than deferred.

The plan gate anticipated this class. G5 and R87 name "actual cross-database lock-observation failure" as a blocker to be evidenced and then scoped, and the plan-gate rationale notes that cluster-wide lock observations can undermine concurrency even when advisory-lock acquisition is database-local. Two facts visible without running anything put this test in that class regardless of what caused the single observed failure:

- The test identifies its paused writer by a fixed advisory key (937438) through `pg_locks`, and checks blocking through `pg_stat_activity`, with no restriction to its own database or sessions (`tests/test_operational_reviews.py:384` and `:396`). Both views are cluster-wide.
- In attempt 2 both readers started the same suite within a millisecond of each other (`started_at` in the two `attempt-2-*-result.json` files), so the same test runs at close to the same moment in both databases.

The items file describes the failure as load-sensitive through the shared 5-second deadline. That may be the cause; cross-database observation of the other role's waiter is an equally available explanation, and the attempt-2 evidence does not separate them. The decision does not depend on which it was: either way the verdict depended on the other role's concurrent suite, and the intent is that it must not. Diagnosis of the mechanism belongs to the implementor.

Rerun-and-record was rejected because concurrent reader suites are the normal operating mode after H2. One failure in four executions of this test under that mode means routine spurious reds, each costing a ~35-minute paired rerun or a misdirected correction round, and R70 would be satisfied by chance rather than by the property H2 promises.

The scope stays at one test because G5 withholds pre-authorisation of existing-test edits and asks for retained failure evidence first; only this test has it.

## Observation for the coordinator (not a decision, no item was submitted)

The same construction — a fixed advisory key observed through `pg_locks` with no own-database restriction — appears in `tests/test_alert_investigations.py`, `tests/test_quantitative_alerts.py` and `tests/test_semantic_alerts.py`; `tests/test_current_comparisons.py` and `tests/test_recommendations.py` have a related cluster-wide waiter query. None failed in attempt 2 and none is authorised by this decision. If the implementor's diagnosis confirms the cross-database mechanism, routing these as one listed item before the next paired attempt would let a single human approval cover the exact path list. `src/smi_tasks/execution.py` filters its `pg_locks` query by backend pid and is not in this class; production advisory-lock SQL stays unchanged (R33).

## CONSTRAINTS (neutral; addition ready to paste)

38. Correct `tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit` (both parameters) so its verdict is determined only by sessions of its own database and is unaffected by another role's concurrently running suite on the same PostgreSQL. Test-only edit in that file, limited to this test's lock/activity observation and waiting. Keep the assertion that the source-policy mutation is blocked until the review commit, and keep the test failing when it is not. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry/rerun mechanism or other existing-test change. Fresh exact human approval of that path precedes green evidence (AC20). Attempt-2 evidence is retained as failed; R70 requires a later paired run with zero failures.

## ESCALATE: none

No spec requirement changes. The human approval of the existing-test path is an existing AC20 prerequisite, not a spec change. No tests were run, no application, test or tool file was edited, no lifecycle or database operation was performed, and no credential file was read.
