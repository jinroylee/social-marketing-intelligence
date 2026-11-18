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

---

# A5

Counts: one item decided, in scope (five test files); one added contract row (R139), one replacement contract amendment sentence and one neutral constraint (39); zero out of scope; zero escalations. Intent only: not a correctness vote and not an approval of existing-test bytes.

## A5 — DECISION: in scope now, all five files, as one listed test-only correction

Intended behaviour: the A4 rule applies to these tests too. The verdict of each must be determined only by sessions of the database it runs against, and must not change because another role's suite is running on the same local PostgreSQL. Correct all five before the next paired acceptance attempt, under one further exact human approval.

Exact list (nothing else is covered):

| File | Site | Observation to confine |
| --- | --- | --- |
| `tests/test_quantitative_alerts.py` | 296 / 308 | waiter on advisory key 937430; blocked-session check |
| `tests/test_semantic_alerts.py` | 521 / 533 | waiter on advisory key 937431; blocked-session check |
| `tests/test_alert_investigations.py` | 329 / 342 | waiter on advisory key 937432; blocked-session check |
| `tests/test_current_comparisons.py` | 235 / 244 | waiter on advisory key 140014; count of ungranted locks |
| `tests/test_recommendations.py` | 176 / 186 | waiter on advisory key 150015; count of ungranted locks |

Scope of the correction, per file:

- Test-only, limited to the lock/activity observation and waiting at the listed sites. Each wait may have its own bound.
- Every existing assertion, threshold and failure message stays: the paused writer must be seen at its pause, the racing writes must be seen waiting (including the `>= 3` waits and the advisory wait in the two count-based tests), the `not ….done()` checks remain, and each test still fails when its blocking condition is not met.
- Not covered: application SQL, fixtures, `tests/conftest.py`, `tools/check.py`, skip/xfail/deselection, retry or rerun mechanisms, the sites already anchored to the test's own backend pid (`tests/test_alert_investigations.py:387`, `tests/test_semantic_alerts.py:214`, and the pid-anchored checks in `tests/test_assistant.py`, `tests/test_monitoring_promotion.py`, `tests/test_ranked_recommendations.py`), and any other existing test.

Approval prerequisite (existing AC20 rule): fresh exact human approval covering the five paths precedes green full evidence. This decision does not install it. A file the human does not approve stays unedited, and its disposition returns to the product owner.

Acceptance is unchanged: R70 still needs a later scheduled paired run with zero failures, and no failure in these tests may be recorded as a known issue in place of that run.

Earlier decisions: no intent is revised. A4 limited coverage to one test and said the siblings should return as a listed item once the mechanism was diagnosed; this is that item. The clauses "no other existing test is covered" in R138, constraint 38 and the A4 amendment sentence now read as "no existing test outside R138 and R139". G5's rule against pre-authorising existing-test edits stands for everything outside those two rows.

### Contract row (ready to paste)

| R139 | C6 | Review and validator, bound to separate role databases on one local PostgreSQL, run inside overlapping full suites the lock-coordination tests at `tests/test_quantitative_alerts.py:296/308`, `tests/test_semantic_alerts.py:521/533`, `tests/test_alert_investigations.py:329/342`, `tests/test_current_comparisons.py:235/244` and `tests/test_recommendations.py:176/186`, including while the other role's database has a holder and waiter on the same advisory key or other ungranted locks; separately run each alone on the unconfigured single database; separately the racing write is not held by the paused commit. | Each test's verdict derives only from sessions of its own database: it passes in both roles' overlapping runs and when run alone, and still fails with its existing assertion when the racing write is not blocked. Foreign-database waiters or ungranted locks neither satisfy nor defeat a wait. Edits are confined to the observation/waiting at the listed sites in those five files, under fresh exact human approval of the five paths. All existing assertions, thresholds and messages are retained. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry mechanism, pid-anchored site or other existing-test change. R70 is met only by a later paired run with zero failures. | AC10–11, AC17, AC20, G5, R70, R87, R117, R138 |

### Contract amendment (ready to paste; replaces the A4 exception sentence in the "Unapproved scope changes" risk flag)

> Exception decided at H2 acceptance (A4/R138, A5/R139): the lock-coordination tests in `tests/test_operational_reviews.py` (`test_record_holds_full_input_policy_through_its_commit`), `tests/test_quantitative_alerts.py`, `tests/test_semantic_alerts.py`, `tests/test_alert_investigations.py`, `tests/test_current_comparisons.py` and `tests/test_recommendations.py` may be corrected at the sites named in R138 and R139, test-only and without assertion weakening, so that each verdict is independent of another role's concurrent suite. Each edit requires fresh exact human approval of its path. No other existing test is covered.

### CONSTRAINT (neutral)

Confine the lock/activity observations at the five listed sites to sessions of the test's own database; keep every assertion, threshold and failure condition; change nothing else in those files or elsewhere.

### Rationale

The rule decided for A4 is a property of the default suite under H2's operating mode, not of one test. The Implementor's diagnosis has since confirmed the mechanism A4 left open: a holder and waiter on the same advisory key in a different database of the same server reproduces the attempt-2 failure exactly. Three of the five tests are that same construction with a different fixed key (937430, 937431, 937432), so the confirmed mechanism applies to them without further inference.

The condition is systematic, not rare. Both readers start the same suite in the same order at the same instant, so each of these tests runs at close to the same moment in both databases on every paired run. Leaving them means the next ~35-minute paired attempt can fail on a known cause, followed by another routing round and another human approval. One approval over an exact path list costs the product owner less attention than up to five sequential ones.

The two count-based tests are included because "route it again if it fails" does not cover them. Their waits end when any session anywhere on the server is waiting on the key, or when three ungranted locks exist anywhere on the server. Another role's suite can therefore end a wait before the test's own writes are blocked. The usual result is not a failure but a pass that never made its observation, which no later acceptance run would surface. That is the same dependence on the other role's suite, in the direction that hides itself.

G5 withheld blanket permission for existing-test edits ahead of evidence and asked for a specific scoped request. This item is that request: a genuine full check exposed cross-database lock observation, the mechanism is reproduced, and the paths and sites are enumerated. The list is closed. A read-only check of the remaining `pg_locks` / `pg_blocking_pids` / `pg_stat_activity` uses under `tests/` found only sites anchored to a backend pid the test itself owns, which cannot match a foreign session; they are left unchanged.

The constraint keeps the tests' strength intact. Only where the test looks is narrowed; what it requires to see is not.

## CONSTRAINTS (neutral; addition ready to paste)

39. Correct the lock-coordination tests at `tests/test_quantitative_alerts.py:296/308`, `tests/test_semantic_alerts.py:521/533`, `tests/test_alert_investigations.py:329/342`, `tests/test_current_comparisons.py:235/244` and `tests/test_recommendations.py:176/186` so each verdict is determined only by sessions of its own database and is unaffected by another role's concurrently running suite on the same PostgreSQL. Test-only edits limited to the lock/activity observation and waiting at those sites; each wait may have its own bound. Keep every existing assertion, threshold and failure message, and keep each test failing when the racing write is not blocked. No application SQL, fixture, conftest, checker, skip/xfail/deselection, retry/rerun mechanism, pid-anchored site or other existing-test change. Fresh exact human approval of the five paths precedes green evidence (AC20); an unapproved file stays unedited. R70 requires a later paired run with zero failures. Constraint 38's exclusion of other existing tests now excludes tests outside R138 and R139.

## ESCALATE: none

No spec requirement changes. Human approval of the five existing-test paths is an existing AC20 prerequisite. No tests were run, no application, test or tool file was edited, no lifecycle or database operation was performed, and no credential file was read. The Implementor's report was not read; the diagnosis is taken from the items file.
