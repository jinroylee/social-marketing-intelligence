# C6 vote (claude-2)

Vote: PRODUCT DECISION. Severity if the stricter reading were chosen: MINOR. own_repro=true.

Reproduction at the review head (tests/h1_support.py::Repo, python3 -I, PYTHONDONTWRITEBYTECODE=1, synthetic repo; probe outside the repo):
```
assert edit            [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]
ASSERT-only approval   [(1, 'TEST_CHANGE')]
TEST-only approval     [(2, 'ASSERTION_CHANGE')]
raises removed         [(2, 'TEST_CHANGE'), (3, 'EXCEPTION_GUARD_CHANGE')]
EXC-only approval      [(2, 'TEST_CHANGE')]
param narrowed         [(2, 'PARAMETER_CHANGE'), (3, 'TEST_CHANGE')]
PARAM-only approval    [(3, 'TEST_CHANGE')]
R81 (assert x == 2  # type: ignore) [(1,'TEST_CHANGE'), (2,'ASSERTION_CHANGE'), (2,'SUPPRESSION_ADDED')]
```
The claimed behaviour is reproduced: the unit-level TEST_CHANGE (syntax.py:319-346, from the ordered-unit comparison) is emitted
next to the specific rule, and grants are per rule (guard.py:60-61), so a specific-only approval does not clear the change.

Why this is not settled by the spec/contract:
- AC2 says existing executable test-body edits "also require approval", and R14 expects TEST_CHANGE for a body edit inside an existing
  test. An assertion edit is both a body edit and an assertion change, so emitting both is consistent with AC2/R14.
- R26/R27/R37 say the guard "emits" the specific rule; they do not say it is the only diagnostic. R60 says "TEST_CHANGE (or
  more-specific assertion rule)", i.e. either label is acceptable. R81 says each of the two rules appears "once each", which holds
  (TEST_CHANGE is a third rule, not a duplicate). No row requires exactly N diagnostics.
- AC5: approval "may cover any listed rule" and is bound to exact path, digests and "listed rules" (docs/development.md:253); the
  tooling's own approval helper defaults to all RULES. The new R32 text ("approval covering the one changed assertion gives exit 0")
  does not say whether covering means all rules emitted for the change or only the most specific one.
Reading A (layered rules; the approver lists every rule the guard reports; fail-closed; current behaviour) is within the text.
Reading B (one diagnostic or one covering rule per change; a specific-only approval must clear it) is also plausible from R32/R60.
No documented requirement is violated on Reading A; the cost is extra approval burden, never a bypass.
Not escalated to REAL because no cited row states B and the failure direction is refusal, not acceptance.
{"candidate":"C6","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
