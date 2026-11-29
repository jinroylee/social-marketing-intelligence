# C1 vote (claude-2)

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md MINOR row). Input is real: the documented developer path on any failing H4 property.

Evidence
- docs/development.md:220: "It also shows a `@reproduce_failure` blob. To run only that example, add the blob as a decorator on the test function for a short time."
- tests/edge_cases/__init__.py:49-52: `run_property` puts `@given(strategy)` on an inner `property_test` and calls it, so the pytest test function has no `@given`. All H4 property tests go through `run_property`.
- Own probe (OUT/scratch-vote-C1-claude-2/test_probe_c1.py, via dbtest_lock.sh --managed review): a test calling `edge_cases.run_property(st.integers(0,100), check, identity)` with `assert x < 40`.
  Step 1 (plain run):
    E       AssertionError: 40
    E       Failing test case: property_test(
    E           example=40,
    E       You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AEEo') as a decorator on your test function
  Step 2 (same test, blob added on the test function as the doc says):
    E       hypothesis.errors.InvalidArgument: Using `@reproduce_example` on a test without `@given` is completely pointless.
    _hypothesis_pytestplugin.py:212: InvalidArgument
    2 failed, 1 warning in 0.70s
- So the documented "run only that example" step does not work for any run_property test; the blob only works on the shared inner function.
- Why not higher: AC7 requires the doc to state that `pytest <node id>` reruns the same examples and that a failure prints a blob; both statements are correct. Only the extra decorator instruction is wrong, and AC7 says no test runs a failing node. Debug-workflow doc error, no wrong product result.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
