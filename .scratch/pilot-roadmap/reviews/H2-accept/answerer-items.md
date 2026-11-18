# H2 acceptance — Answerer items

## A4 (PRE-EXISTING scope question)
See .scratch/pilot-roadmap/reviews/H2-accept/accepted.md §H2-A4 and attempt-2-validator-failures.log.
`tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit[recommendation]` (present at b662c7a, outside the H2 module) failed once in the validator reader run while two full suites ran concurrently on one machine; it passed in the review reader run and in the writer record. H2 acceptance requires two overlapping full default suites to pass on one machine.
Question: is making this load-sensitive pre-existing test robust under two concurrent full suites in H2 scope (fix now), or out of scope (acceptance is rerun and a single flake is recorded as a known issue / separate ticket)?

## A5 (PRE-EXISTING scope question; follows your A4 observation)
The Implementor's A4 diagnosis (implementor report for H2-accept-fix3, summarised here without reasoning): a holder+waiter on advisory key 937438 in a DIFFERENT database of the same server reproduces the exact attempt-2 failure of the A4 test; the fix filters pg_locks/pg_stat_activity to current_database() and gives each wait phase its own bounded deadline.
Read-only survey of the tests you named (not edited, none failed in attempt 2):
- Same exposure (fixed advisory key observed through pg_locks without own-database restriction): tests/test_quantitative_alerts.py:296/308, tests/test_semantic_alerts.py:521/533, tests/test_alert_investigations.py:329/342.
- Related, broader (cluster-wide "any ungranted lock" counts): tests/test_current_comparisons.py:235/244, tests/test_recommendations.py:176/186.
- Not exposed (anchored to the test's own backend pid): tests/test_alert_investigations.py:387, tests/test_semantic_alerts.py:214.
Question: are these five in H2 scope now (corrected test-only before the next paired acceptance attempt, under one further exact human approval), or out of scope (left as they are; a failure in the next paired run would then be routed again)?
