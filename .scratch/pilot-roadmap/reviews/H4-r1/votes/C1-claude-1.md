# C1 vote (claude-1)

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour; real developer path, not synthetic input).

Requirement: H4-contract AC7 lists the reproduction text ("`pytest <node id>` runs the same examples again, and a
failure prints a `@reproduce_failure` blob") and says "The review checks ... the reproduction text."
docs/development.md:220 adds: "To run only that example, add the blob as a decorator on the test function for a short
time." `run_property` (tests/edge_cases/__init__.py:44-52) puts `@given` on an inner `property_test`, so every H4 test
function is not a `@given` test, and that step fails. The AC7 items the contract lists (node-id rerun, blob printed)
are correct, so no AC fails outright; the added instruction is wrong. Hence MINOR, not BLOCKER.

Own reproduction (OUT/scratch-vote-C1-claude-1/probe.py, via dbtest_lock.sh --managed review, source_sha bff051d):
real strategy `text.cjk_attached_latin()` + E1 check against the E1 near-miss wrong implementation (space split),
run through `edge_cases.run_property` as the H4 tests do.
```
step1: ['PROBE calls = 84', "E       You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AAFBAEMArAAAAA==') as a decorator on your test function", '1 failed, 1 warning in 0.84s']
step2 (doc path): ['>       raise InvalidArgument(msg)', 'E       hypothesis.errors.InvalidArgument: Using `@reproduce_example` on a test without `@given` is completely pointless.', '.../site-packages/_hypothesis_pytestplugin.py:212: InvalidArgument', 'FAILED t2_doc.py::test_e1_regressed - hypothesis.errors.InvalidArgument: Usin...', '1 failed, 1 warning in 0.15s']
step3 (inner): ['PROBE calls = 1', 'E       AssertionError: Aster가', 't3_inner.py:9: AssertionError', 'FAILED t3_inner.py::test_e1_regressed - AssertionError: Aster가', '1 failed, 1 warning in 0.18s']
```
Step 2 (blob on the test function, as the doc says) raises InvalidArgument and never runs the example; step 3 (blob on
the inner `@given` function) runs exactly one example. Applies to all 50 `run_property` call sites.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
