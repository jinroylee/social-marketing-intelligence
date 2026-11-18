# H2 acceptance — Answerer items

## A4 (PRE-EXISTING scope question)
See .scratch/pilot-roadmap/reviews/H2-accept/accepted.md §H2-A4 and attempt-2-validator-failures.log.
`tests/test_operational_reviews.py::test_record_holds_full_input_policy_through_its_commit[recommendation]` (present at b662c7a, outside the H2 module) failed once in the validator reader run while two full suites ran concurrently on one machine; it passed in the review reader run and in the writer record. H2 acceptance requires two overlapping full default suites to pass on one machine.
Question: is making this load-sensitive pre-existing test robust under two concurrent full suites in H2 scope (fix now), or out of scope (acceptance is rerun and a single flake is recorded as a known issue / separate ticket)?
