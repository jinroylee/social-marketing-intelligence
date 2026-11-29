# C4 vote (claude-1)

Vote: NOT REAL
Severity if real: MINOR (test-gap, synthetic input, no wrong product result)

Evidence:
- What the hunter says about the code is correct. My probe (OUT/scratch-vote-C4-claude-1/test_probe_c4.py, run through dbtest_lock.sh --managed review at bff051d) shows:
  (1) the near-miss still raises when the E16 lines of explicit_limit_read are removed;
  (2) test_e16_near_miss_clamped_limit still passes when product_controls is patched to drop the explicit limit (a wrong E16 implementation);
  (3) test_e16_explicit_limit_is_read DOES fail under that same wrong derive_scope, so the E16 property itself works.
  Literal output: `...  [100%]` / `3 passed, 1 warning in 0.60s`
- The cited requirement counts near-miss controls per strategy or helper, not per row or per claim:
  AC6: "Each strategy and helper that `CATALOG_ROWS` names has at least one test against the product function ... It also has at least one near-miss control.
  The same property, applied ... to a named wrong implementation in the test file, raises `AssertionError`."
  Spec Req 4: "a near-miss control that shows the helper fails on a wrong implementation."
- CATALOG_ROWS maps both 'C2.4' and 'C2.7' to the same strategy, composition.around_bound (tests/edge_cases/__init__.py:33-34).
  That strategy has a near-miss: test_e13_near_miss_clamped_limit (the same property limit_bound, wrong implementation clamps_limit, raises AssertionError).
  test_e16_near_miss_clamped_limit also meets the literal text: it applies the same property (explicit_limit_read) to the named wrong implementation clamps_limit, and that raises AssertionError.
- Nothing in AC6, E16 or the spec asks for a near-miss that targets the derive_scope part of E16 in particular. The E16 row (derive_scope `.limit == k`, 101 refused before derivation) is asserted by test_e16_explicit_limit_is_read and by the fixed tests, and probe (3) shows that the property catches a limit-dropping derive_scope.
- So the E16 near-miss is redundant with E13's. That is a weak test, which is worth a note for H6 mutation testing, but the code does not differ from the spec or the contract.

{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
