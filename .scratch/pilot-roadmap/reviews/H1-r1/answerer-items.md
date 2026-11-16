# H1 round 1 — items for the Answerer

One item: C10 (all three voters: PRODUCT DECISION). Candidate text, then each voter's statement of the two readings. Decide the intended behaviour; correctness is then applied.

## C10 — Rebinding a module-level name in a brand-new test file is reported TEST_CHANGE
- Lens: L3 (H1-R1-L3-5). Tag: behaviour-change. Proposed severity: MINOR.
- Location: `tools/h1/syntax.py:198` (`new_bindings[value] > max(1, old_bindings[value])` also applies when the old side is empty).
- Expected: docs/development.md ("Independent additions ... remain allowed"); contract syntax section: "newly added code rebinding a known existing assertion/test binding requires approval" — a new file has no existing binding.
- Actual: a new test or helper file that assigns or imports the same module-level name twice is refused; `tests/support/clock.py` (existing, binds `SESSION_BASE` at lines 7 and 10) is the only current file with the pattern, so copying, moving or splitting it hits the rule.
- PRE-EXISTING: no (guard is new).
- Reproduction (literal, synthetic repo with `tests/test_new.py` added):
  ```
  import os
  import os
  try:
      import tomllib
  except ImportError:
      tomllib = None
  x = 1
  x = 2
  def test_n():
      assert x == 2

  $ tools/check_test_integrity.py --repo . --base base
  "tests/test_new.py":1: TEST_CHANGE: ...
  "tests/test_new.py":2: TEST_CHANGE: ...
  "tests/test_new.py":8: TEST_CHANGE: ...
  "tests/test_new.py":9: TEST_CHANGE: ...
  exit=1

  $ (differences(EMPTY, syntax(f)) over every tracked tests/ source file)
  71 1
  ('tests/support/clock.py', [(7, 'TEST_CHANGE'), (10, 'TEST_CHANGE')])    # SESSION_BASE bound at lines 7 and 10
  ```
- All instances: any new file or added module-level constant assigned twice, duplicate imports, `try/except ImportError` fallback rebinding as shown.


## Voter readings

### Validator

Location: `tools/h1/syntax.py:197`.

The behavior reproduces. I created an actual new untracked `tests/test_new.py` in a repo containing only README; the source was `x=1\nx=2\ndef test_new():\n    assert x == 2\n`. Output:

```text
C10-actual-new 1 [(1, 'TEST_CHANGE'), (2, 'TEST_CHANGE')]
```

Two contract readings conflict: AC2/docs allow independent ordinary new tests/helpers and discuss **existing test/assertion** rebinding, supporting approval-free internal constants/import fallbacks in a wholly new file; N3 also says “Detect duplicate static test names/bindings” without restricting that phrase to preexisting or assertion/test bindings. That can authorize this conservative duplicate-name refusal. The contract does not expressly decide whether ordinary repeated constants/import names in a new helper count as forbidden duplicate bindings. Calling it definitively incorrect would settle product policy through review.

**CORRECTION INSTRUCTION, only if the product owner chooses to accept this candidate.** Reach: benign repeated local constants/import fallback names in wholly new ordinary test/helper code are permitted, while duplicate test definitions and rebinding preexisting/assertion/test APIs still fail. Commit first `test_new_helper_can_rebind_ordinary_local_names` with the new-file constant example, duplicate ordinary import and `try: import tomllib / except ImportError: tomllib=None`; expect exit 0. Include duplicate-test-name and existing-helper-rebinding refusal controls. Scope: explicitly clarify N3's binding policy before implementation, then adjust only the duplicate-binding checks; do not exempt new suppressions/broad handlers or weaken C1's existing-binding protection.


### Claude voters
## C10 — claude-1: PRODUCT DECISION, MINOR (own_repro: true)
```
# new file: import os; import os; x = 1; x = 2; def test_n(): assert x == 2
"tests/test_new.py":1..4: TEST_CHANGE   exit=1
control: import os; x = 1 -> exit=0
try: import tomllib / except ImportError: tomllib = None -> exit=0     <- candidate's try/except sub-claim NOT reproduced
```
`syntax.py:198` has no old-side guard, so a new file binding a module-level name twice is refused. Reading 1 (defect): docs/development.md line 212 "Independent additions ... remain allowed", N3 requires approval for "rebinding a known existing assertion/test binding", and a new file has none. Reading 2 (intended, fail-closed): N3 also says "Detect duplicate static test names/bindings" without "existing", and a silently shadowed binding/test in a new file can disable an assertion; the guard cannot tell test names from ordinary bindings without semantic guessing (Q03/N3), and approval clears it. Spec does not settle which holds. `tests/support/clock.py` binds `SESSION_BASE` at lines 7 and 10 (confirmed by reading, not by running the guard).

## C10 — claude-2: PRODUCT DECISION, MINOR (own_repro: true)
```
dup import   [(1,'TEST_CHANGE'), (2,'TEST_CHANGE')]
const twice  [(1,'TEST_CHANGE'), (2,'TEST_CHANGE')]
dup test     [(1,..), (3,..), (1,..), (3,..)]
single       []        # import os; x=1
```
Probed `differences(EMPTY, syntax(...))` (syntax layer, empty base; CLI not run). `new_bindings[value] > max(1, old_bindings[value])` is unguarded for an empty old side. Reading A (defect): "Independent additions ... remain allowed", contract wording "known existing". Reading B (intended): N3 "Detect duplicate static test names/bindings and modifications of existing imports/helpers" has no "existing" qualifier on duplicates; flagging a duplicate test name in a new file is wanted (shadowing; R55); approval clears it. The only existing file with the pattern (`tests/support/clock.py`) is covered by R60; a moved/split copy would hit R61/R67 anyway.

