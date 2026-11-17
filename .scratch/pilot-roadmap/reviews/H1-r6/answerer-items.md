# H1 round 6 — items for the Answerer

Tally (tools/tally.py, reviews/H1-r6/tally.txt): C1 ACCEPT MAJOR; C2, C3, C4 ACCEPT MINOR; C5 REJECT; C6 PRODUCT DECISION (2 PRODUCT DECISION, 1 NOT REAL).
Product-owner decision already made: round 6 is the last round; findings accepted in round 6 are recorded as known issues and H1 closes without a further correction.

## Item C6 — PRODUCT DECISION vote

Candidate text (from reviews/H1-r6/candidates.md):

## C6 — duplicate static titles are refused for `test`+`test` and `describe`+`describe`/`suite`, but not across `test`/`it` or `describe`/`context` (low confidence)
- Lens: L3 (S6-RK-L3-2). Tag: composition-order (alias canonicalisation asymmetry). Proposed severity: MINOR. PRE-EXISTING: no (at 4403f6c no guard; identical at round-5 head 7c72e7b).
- File:line: `tools/h1/parser.mjs:50` (scope key uses `name(n.callee)`) with `tools/h1/js_names.mjs:98-110` (display of the resolved definition).
- Expected: contract "Detect duplicate static test definitions/names"; R110: `suite` behaves as `describe` (so `describe('a')`+`suite('a')` is a duplicate). Other node:test aliases (`it`, `context`) are not folded the same way. G1 names only `suite` as an alias to add.
- Actual: refusal only when the callee canonical API is the same.
- Reproduction (verbatim from hunt-L3; `(violations as (rule, line), exit code)`):
```
base `import {test, it} from 'node:test';\ntest('a',()=>{});\n`, candidate appends `it('a',()=>{});`   -> [], 0
control: candidate appends `test('a',()=>{});`                                                          -> [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)], 1
base `import {describe, context} from 'node:test';\ndescribe('a',()=>{});\n`, candidate appends `context('a',()=>{});` -> [], 0
control: `import {describe, suite}`, candidate appends `suite('a',()=>{});`                              -> [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)], 1
```
- All instances: `it` after `test`; `context` after `describe`. Same results at 7c72e7b for the `it`/`context` cases.
- Hunter caveat: Node does not replace a test when a title repeats, so the rule is a conservative heuristic; if the Answerer treats `it`/`context` identity as outside the closed alias list (G1 names only `suite`), close this.

---

## Dropped / not raised
- Hunter-noted side effect (L1, L2, L3, L4): member chains that are not real node:test exports (`describe.it`, `it.suite`, `describe.describe`, `test.test.test`) are now classified as definitions. All four hunters judged this conservative (extra refusals only on code that would throw at runtime) and did not raise it; not a candidate.
- L1 test-gap note (no suite-specific position-zero unknown-options fixture or hook/mock control in `tests/test_h1_round6.py`): behaviour verified correct by probe; not a finding.
- L1: `const S={suite};S.suite.skip(...)` object-wrapper spelling exits 0 — outside the closed list (G4), out of scope.
- Hunter disclosure (L4): one repo-wide `git grep globalThis` printed lines from earlier review files; the hunter did not open them or use the output.

Validator evidence and readings (verbatim, from reviews/H1-r6/validator-vote.md):


**Evidence (own_repro=true).** `tools/h1/parser.mjs:50` includes the resolved definition API in the static-title key; `tools/h1/js_names.mjs:16–17,98–108` explicitly merges suite/describe, retaining test/it/context identities. I committed an import of the two names and `FIRST('a',()=>{});`, then appended `SECOND('a',()=>{});`. Literal output:

```text
C6 test + test exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 test + it exit=0 []
C6 it + test exit=0 []
C6 describe + describe exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 describe + suite exit=1 [('TEST_CHANGE', 2), ('TEST_CHANGE', 3)]
C6 describe + context exit=0 []
C6 context + describe exit=0 []
```

Node confirms test===it and describe===suite; this environment has no actual node:test context export. The context arm therefore demonstrates the guard's contract-defined vocabulary, not a verified native runtime alias.

Two readings need the owner rather than a correctness guess. **A:** AC2/N3's “duplicate static test definitions/names” makes recognized synonymous APIs share a duplicate-title namespace, so at least test/it must collide. **B:** existing definition-API identity is part of the duplicate key; G1 explicitly adds only suite-to-describe canonicalization and preserves existing resolution, so no extra cross-API normalization is required. R110 decisively settles suite/describe but does not specify test/it or describe/context collision keys. The observed asymmetry alone does not decide which policy was intended. This is a product-scope question; it is not permission to expand the closed alias set.


Question: which recognized definition APIs share one static-title duplicate identity (A: synonymous APIs such as test/it and describe/context collide; B: the definition API is part of the duplicate key, with only suite/describe canonicalized per R110)? State the intended behaviour; H1 will not be corrected further, so the answer decides whether C6 is a known issue or intended behaviour.
