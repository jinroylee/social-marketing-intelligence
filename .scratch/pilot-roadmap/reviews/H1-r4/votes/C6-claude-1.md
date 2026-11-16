# C6 vote (claude-1)

Vote: NOT REAL (severity n/a; if upheld at all, MINOR). own_repro=true

Evidence
- Reproduced the mechanics at review head with tests/h1_support.py::Repo (base `assert x == 1` -> `assert x == 2`):
  unapproved            [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE')]
  ASSERTION_CHANGE-only [(1,'TEST_CHANGE')]
  both rules approved   []
  TEST_CHANGE-only      [(2,'ASSERTION_CHANGE')]
  R81 shape (`assert x  # type: ignore`): [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE'),(2,'SUPPRESSION_ADDED')]
  So the behaviour is as described; the question is whether it contradicts a requirement. It does not.
- AC2 (contract): "Existing executable test-body or test-helper edits also require approval." An edited assertion is an
  edit of an existing test body, so a unit-level TEST_CHANGE is required by AC2 independently of the assertion rule.
- R60: "Exit 1 TEST_CHANGE (or more-specific assertion rule)" explicitly accepts TEST_CHANGE for a modification.
- R26/R37 require ASSERTION_CHANGE/EXCEPTION_GUARD_CHANGE to be emitted: it is. R27 "respectively" requires the named
  rule: it is emitted. Nothing in the contract, ticket or constraints says the rules are mutually exclusive.
- R81 "ASSERTION_CHANGE and SUPPRESSION_ADDED once each" is about no duplicates per rule (test is named
  ..._R81_duplicates); each appears once. An additional TEST_CHANGE does not contradict it.
- AC5/Q14: an approval entry carries a `rules` list and "may cover any listed rule"; the owner grants each rule the change
  triggers. R32 (as replaced by N1) is satisfied: an approval covering the changed assertion (with its rules) gives exit 0.
  Requiring all emitted rules to be covered is the exact-scope behaviour AC5 asks for ("Approval applies only to its exact covered changes").
- REVIEW.md "Not a finding": extra diagnostics.
- Residual: the guard-test helper defaults to all RULES; a rule-specific approval test is absent. That is a test-depth
  observation, not a behaviour difference from a requirement. A reading where ASSERTION_CHANGE alone should clear an
  assertion edit would be a new requirement, not a documented one.

{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
