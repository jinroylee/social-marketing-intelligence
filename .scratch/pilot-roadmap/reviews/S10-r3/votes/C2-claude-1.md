# Vote on C2 (voter claude-1)

**Vote:** REAL
**Severity:** MINOR (test gap / test drift; the product code is correct on every input I ran)
**Input:** real. The fixtures are in the tree (`multi_post_observation`, `candidate_with_support`). No synthetic row was needed for my reproduction.
**Decided list:** not the same as any item in OUT/inputs/S10-decided.md (the S10-R2-C2..C8 items and the known limits do not cover the tests for R111/R124/R125).

**Evidence.** I reproduced this myself at review head 10fd76ae (code a7c72cd), through the managed wrapper. The probes are pytest plugins in OUT/scratch-vote-C2-1/.
- (a) The R124/R125 check that "account items are null" is vacuous. `c2v1_log.py` prints the entries that `IngestedEvidence.read(..., published_at=True)` returns. It runs on `-k 'multi_post and (both_dated or second_not_returned)'`:
  ```
  C2V1 member d7e7...  entries=[('author_account', '2025-01-01T00:00:00+00:00'), ('author_account', '2026-06-06T00:00:00+00:00')]
  C2V1 member 4062...  entries=[('author_account', '2025-01-01T00:00:00+00:00'), ('author_account', None)]
  2 passed, 148 deselected
  ```
  No `handle` (account) entry is read. So `by_entity.get('multi-account', {'null'}) == {'null'}` (tests/test_workspace_inspector.py:1214) always takes its default value.
- In the mutant `c2v1_mutant.py`, a subject that has no `published_at` row borrows the observed text date of a sibling subject. With this mutant, `-k 'multi_post or published_at'` gives `10 passed, 140 deselected`. The S10 date tests therefore cannot detect the "also when a sibling subject of the same observation has one" clause of AC4 for a subject that has no date row.
- (b) The R111 helper `stored_published_at(db, observation_id)` (lines 927-930) has no `entity_id` filter. This is the observation-level rule that the contract replaced. In the mutant `c2v1_obsrule.py`, the reader date is "first observed text `published_at` of the derivation, any subject". The same selection gives `6 failed, 4 passed`. All 6 failures are `test_multi_post_observation_items_carry_their_own_post_published_at[*]`. Both `test_real_candidate_observed_items_carry_stored_published_at[frozen|current]` pass. So the R111 test does not check the contract text "its own subject", and only the R124-R126 test catches the superseded rule. This agrees with the candidate's statement that the subject binding of the posts is still covered.
- Requirement: contract R124 and R125 say "account items null". AC4 says "null when that subject has no such assertion, also when a sibling subject of the same observation has one". R111 says "equal to the stored value of its own subject".
- Why MINOR and not MAJOR: no wrong result is returned on any reachable input. The defect is that the tests can pass on wrong code (an account-subject item that borrows a date). REVIEW.md gives no higher severity for a test gap when the code is correct.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
