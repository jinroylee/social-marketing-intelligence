# C4 vote (claude-2)

Vote: NOT REAL. Severity if real: MINOR (synthetic, test-only, no product behaviour affected).

The mechanism is true. AC6 does not require what C4 asks for.
- Mechanism, reproduced: in `explicit_limit_read` (tests/test_edge_cases_composition.py:203-206) the E16 lines always
  call the module's `product_controls`. Only `limit_bound` uses `build`. So `test_e16_near_miss_clamped_limit` fails
  only on the E13 rule.
- AC6 is per strategy or helper, not per row: "Each strategy and helper that `CATALOG_ROWS` names has at least one
  test ... It also has at least one near-miss control. The same property, applied ... to a named wrong implementation
  ..., raises `AssertionError`." Spec Requirement 4 says the same thing: "a near-miss control that shows the helper
  fails on a wrong implementation". C2.7 maps to `composition.around_bound` (tests/edge_cases/__init__.py:34), the
  same object as C2.4. That strategy has a valid near-miss in `test_e13_near_miss_clamped_limit`. Even
  `test_e16_near_miss_clamped_limit` literally applies the same property (`explicit_limit_read`) to a named wrong
  implementation (`clamps_limit`), and that raises `AssertionError`.
- Catalog C2.7 asks for tests below, at and above the bound, plus the error before any work. It asks for no near-miss
  row. Catalog item C3.9 requires near-miss rows only for recognition predicates. The product claim is tested against
  the real `derive_scope` (`test_e16_explicit_limit_is_read` and the fixed tests at lines 217-226).
- So C4 points to a weak, redundant control, which is test quality. No AC, contract row or catalog row fails.

Own probe (scratch-vote-C4-claude-2/test_probe_c4.py, through dbtest_lock.sh --managed review), at head bff051d:
- `e16_check_removed` = `explicit_limit_read` with its two E16 lines removed. The near-miss with `clamps_limit` still
  raises `AssertionError`.
- If I monkeypatch `m.product_controls` to a `derive_scope` that drops the limit, the E16 property raises. It catches
  that bug only through the module global; the `build` argument has no effect on it.
Literal output:
  .E16 wrong derive_scope caught only by patching the module global; build arg unused by E16 lines
  .........
  10 passed, 47 deselected, 1 warning in 1.07s

{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
