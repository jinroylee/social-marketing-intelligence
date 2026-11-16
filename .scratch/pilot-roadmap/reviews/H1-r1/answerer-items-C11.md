# H1 round 1 — SPEC CONFLICT item for the Answerer: C11

## Implementor SPEC CONFLICT (msg_e03fc3757e9d, 14:19)

C11 is conditional on an explicit Q02 policy revision, but the approved Q02 still requires unchanged associated statement/region and accepted.md instructs preserving it if revision is required. Its class/describe header identities currently include the region body, so accepting an independent body addition without SUPPRESSION_ADDED would narrow that approved rule. I have corrected the other 12 accepted findings and am finishing verification; unless an explicit header-versus-region policy revision is supplied, I will preserve Q02 and return the instructed SPEC CONFLICT for C11 with evidence.

## Candidate (accepted by vote 2 REAL / 1 NOT REAL)
## C11 — Unchanged `# type: ignore` / `# pragma: no cover` comments are re-flagged SUPPRESSION_ADDED when an ordinary test is added inside the construct they annotate
- Lens: L2 (H1-R1-L2-5). Tag: text-matching, hostile-input. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:128-137` (comment identity includes `_dump(associated)` of the whole enclosing statement) and `tools/h1/parser.mjs:100-103`.
- Expected: AC3 "Existing unchanged constructs are not new additions"; Q02 "unchanged only when its comment text and associated statement/region are unchanged; line-number movement alone is allowed"; AC2 "Additive ordinary test definitions are allowed".
- Actual: a comment associated with a compound statement (class header, `describe(...)` block, standalone comment inside a class) gets an identity containing the full body; adding a new method/`it` inside the block changes the identity and the untouched comment is flagged. The control without the comment is clean.
- PRE-EXISTING: no.
- Reproduction (literal):
  ```
  base: class TestX(Base):  # type: ignore[misc]\n    def test_a(self): assert 1 == 1     ; candidate adds `def test_b(self): assert 2 == 2` in the class
  --- class-line-ignore + new method: exit 1
  "tests/test_a.py":1: SUPPRESSION_ADDED
  --- control: class w/o comment + new method: exit 0
  --- standalone-pragma-in-class + new method: exit 1      (standalone `    # pragma: no cover` line inside the class)
  "tests/test_a.py":4: SUPPRESSION_ADDED
  --- trailing-ignore-in-function + new top-level test: exit 0

  Node: describe('grp', () => { // type: ignore  ... it('a') });  candidate adds it('b') inside describe
  --- js describe-line comment + new it: exit 1
  "tests/client/a.test.mjs":3: SUPPRESSION_ADDED
  --- js control: new top-level it: exit 0
  ```
- All instances: Python class header comment, standalone comment in class; Node `describe` header comment.


## Validator vote
## C11 — NOT REAL / severity none

Location: `tools/h1/syntax.py:123`, `tools/h1/parser.mjs:100`.

I independently reproduced all relevant effects. Python base was `class TestX:  # type: ignore[misc]` with one test method; candidate appended a second method inside that class. The control removed the comment. Node appended an `it` inside a commented `describe` callback. Actual outputs:

```text
C11-class-comment guard 1 [(1, 'SUPPRESSION_ADDED')]
C11-control guard 0 []
C11-js-comment guard 1 [(2, 'SUPPRESSION_ADDED')]
```

Q02 says a suppression is unchanged **only when its comment text and associated statement/region are unchanged**. Here the associated class/describe compound statement or region changes when its body gains a method/test. The candidate proves unchanged comment text, not an unchanged associated statement/region. AC2's ordinary-addition permission is expressly conditional on AC3. A whole-region association is therefore allowed by the supplied contract; this is not a demonstrated implementation violation.

**CORRECTION INSTRUCTION, conditional on an explicit product-policy revision accepting the candidate.** First define header-only association versus whole-region association in Q02. If header-only association is chosen, commit `test_header_suppression_survives_independent_body_test_addition`: unchanged class/describe header suppression plus one independent new method/it should produce exit 0; moving the suppression onto another header/statement must still produce `SUPPRESSION_ADDED`, and existing-body edits must remain guarded. Scope: association policy and those fixtures only; do not silently narrow the currently approved suppression region or change protected contract text without authorization.


Question: should Q02's suppression association be revised (e.g. header-only association for class/describe-level suppressions, so an independent new test added inside the body is not SUPPRESSION_ADDED), or kept as whole-region association (C11 then closes as intended behaviour)? If revised, give the exact Q02 replacement text and rows.
