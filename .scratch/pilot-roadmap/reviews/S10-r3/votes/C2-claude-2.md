# Vote C2 (claude-2)

Vote: REAL. Severity: MINOR (test gap; the product code is correct on every input I tried). own_repro: true.

Requirement: contract R124/R125 "account items null"; AC4 `observed.published_at` "null when that subject has no such assertion, also when a sibling subject of the same observation has one"; R111 "equal to the stored value of its own subject".

Evidence (probes in scratch-vote-C2-2/, run through dbtest_lock.sh --managed review, source_sha 10fd76ae):
- test_vote_c2.py::test_v_support_and_items, real code, on the R124/R125 fixture `multi_post_observation`:
  `V observed support [('post-a', 'author_account'), ('post-b', 'author_account')]`
  `V observed has_account_item False` / `V not_returned has_account_item False`
  So `by_entity.get('multi-account', {'null'}) == {'null'}` (tests/test_workspace_inspector.py:1214) always passes on its default; it checks nothing.
- Own mutant v2_mutant.py (different from L1's: a subject with no published_at assertion of any state takes the last observed sibling date), patched into `smi_ingestion.support.reader.subject_published_at`:
  `pytest -p v2_mutant tests/test_workspace_inspector.py -k 'multi_post or published_at'` -> `10 passed, 140 deselected`
  Mutant is live (same fixture + one synthetic support row on the account `handle` assertion):
  mutant: `A rule wrong 200 [('multi-account', 'handle', '2025-01-01T00:00:00+00:00'), ...]`
  real:   `A rule subject_published_at 200 [('multi-account', 'handle', None), ...]`
  The unit test test_subject_published_at_binds_... covers the rule itself, but no end-to-end test covers the reader wiring for a dateless subject next to a dated sibling.
- (b) R111 helper `stored_published_at(db, observation_id)` (lines 927-930) has no entity filter and orders by uuid `f.id`: on the multi-post observation it returned `2025-01-01T00:00:00+00:00` in my run (the hunter saw post-b's date), so it is an observation-level, order-dependent value. It is correct for the R111 fixtures only because they have one dated subject; it cannot detect a member-level/observation-level regression. Confirmed as claimed.

Input: the test fixtures are real (in the tree); the demonstration that a wrong rule yields a dated account item uses a synthetic support row. Either way this is a coverage gap with correct product code: MINOR.
Decided list: not the same as any item in S10-decided.md (R2-C2..C8, G2/M1/G16/G18 are unrelated).

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
