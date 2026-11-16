# H1 round 4 — items for the Answerer

Four items need intent. C5, C6, C7: at least one PRODUCT DECISION vote. C4: accepted by the vote count (2 REAL), but the Validator voted NOT REAL because it reads `except E as NAME` as outside the closed static-evasion scope — decide whether C4 is inside the closed scope (clause 3 binding/target forms). For each: candidate, Validator vote, Claude votes. Decide intent and scope; correctness votes are applied after.

---

# C4

## Candidate

## C4 — Module-level `except E as NAME` rebinding a baseline name is accepted without TEST_CHANGE
- Lens(es): L1 (H1-R4-L1-1). Tags: spec-intent, test-gap. Proposed severity: MINOR. Scope risk: closed-scope clause 3 does not list except-as; the voters decide whether AC2's general rebinding wording covers it.
- Location: `tools/h1/syntax.py:150-170` (`executed()` binds Name Store, import and match-capture names but has no `ast.ExceptHandler.name` branch); `tools/h1/python_names.py:229` only records it as a lexical declaration; `tools/h1/syntax.py:238` handles the handler only for broad-type detection.
- Expected: AC2/N3 — added code that rebinds a baseline binding needs approval; the sibling forms (loop, with, walrus, import-as, match capture, annotated) are refused.
- Actual: exit 0, no violation, for `pytest`, `CONFIG`, `helper` and `except*`.
- Reproduction (base = `import pytest / CONFIG={'a':1} / def helper() / def test_a()`; candidate appends; `python tools/check_test_integrity.py --repo D --base B`):
  ```
  append: try:\n    raise ValueError\nexcept ValueError as pytest:\n    pass      -> exit 0 (no output)
  append: try:\n    pass\nexcept ValueError as CONFIG:\n    pass                      -> exit 0
  append: try:\n    raise ValueError\nexcept ValueError as helper:\n    pass     -> exit 0
  append: try:\n    raise ValueError\nexcept* ValueError as helper:\n    pass    -> exit 0
  controls (same base): `for pytest in []: pass`, `(pytest:=1)`, `with nullcontext() as pytest: pass`, `match 1:\n case pytest:`, `type helper = int`, `import os.path as helper` -> exit 1 TEST_CHANGE each
  Review lead's own repro at aca807d: base `import pytest\nCONFIG={"a":1}\ndef helper(): pass\ndef test_a(): assert 1==1`, appended the first block: rc=0, only "comparison base=... head=working-tree-and-index".
  ```
- PRE-EXISTING: no.
- All instances: Python `ExceptHandler.name` at module/class/conditional level (the four probes). Node `catch (x)` parameters are block-local and clean. (L3 listed except-as replacement of recognised APIs among same-at-both-commits probes without stating its result; no conflicting output was recorded.)

## Validator vote

## C4 — NOT REAL under the closed scope, MINOR claimed impact

Evidence: `tools/h1/syntax.py:150–170,238–240`. With baseline `import pytest\nCONFIG={"a":1}\ndef helper(): pass\ndef test_a(): assert True\n`, appending `try:\n    raise ValueError\nexcept ValueError as NAME:\n    pass\n` and its `except*` variant produced:

```text
C4 except pytest [] exit=0
C4 except* pytest [] exit=0
C4 except CONFIG [] exit=0
C4 except* CONFIG [] exit=0
C4 except helper [] exit=0
C4 except* helper [] exit=0
C4 loop_control [(1, 'TEST_CHANGE'), (5, 'TEST_CHANGE')] exit=1
```

The behavior is reproduced, but D5–D6 expressly close additive detection to the six clauses. Clause 3 lists assignment, update/delete, named-expression, loop/with, conditional-definition and related forms; it does not list exception-target binding. The paragraph after clause 6 explicitly bounds otherwise additive code. General AC2 rebinding language cannot silently reopen that negotiated list. This is an unlisted mechanism, not a failure of the listed loop/with/assignment forms. `own_repro=true`.

CORRECTION INSTRUCTION IF ACCEPTED AFTER AN EXPLICIT SCOPE CHANGE: Commit `test_except_target_rebinding_requires_approval` first, using the baseline and six cases above, expecting TEST_CHANGE only for a target whose lexical owner is a baseline/API binding. Preserve new unrelated local exception variables, ordinary ImportError fallbacks, and block-local JS catch parameters. Limit implementation to Python ExceptHandler.name, including except*, and its lexical ownership; amend the closed contract before treating this as required H1 work.

## Claude votes

## C4 — claude-1

### C4 vote (claude-1)

Vote: REAL. Severity: MINOR. own_repro: true.

Reasoning
- AC2 (contract line 12) says "Preserve approval requirements for ... added code that rebinds a baseline binding"; N3 clause 3 lists
  binding forms as "retain existing", but the code already refuses non-listed static binding forms (match capture H1-R3-C8, type alias,
  import-as). `except E as NAME` is the one static Python binding form `executed()` (tools/h1/syntax.py:150-170) omits; no ExceptHandler.name
  branch. Clause 6 excludes dynamic/indirect mechanisms, not a plain syntactic binding, so this is not an excluded new mechanism.
- Not a regression: identical result (rc=0, no violation) at round-3 head bfa2fa8 and at the review head, so the hunter's PRE-EXISTING: no
  is not borne out as a regression, but the gap is within the AC2 wording either way.
- Impact is limited: Python unbinds the `as` name when the handler ends, so the baseline name is deleted rather than silently weakened
  (tests using it fail loudly with NameError). Hence MINOR, not MAJOR.

Own reproduction (base: import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1==1; appended text; tools/check_test_integrity.py --repo D --base B at HEAD bf31598 product files = aca807d)
  except ValueError as pytest          -> only "comparison base=... head=working-tree-and-index", rc 0, no violation
  except ValueError as CONFIG          -> same, no violation
  except ValueError as helper          -> same, no violation
  except* ValueError as helper         -> same, no violation
  in-function `except ... as pytest`   -> no violation (correct, local)
  controls: `for pytest in []: pass`   -> TEST_CHANGE (lines 1, 10)
            `import os.path as helper` -> TEST_CHANGE (lines 4, 10)
  round-3 head bfa2fa8, `except ValueError as helper` -> rc=0, no violation (same as now)

## C4 — claude-2

### C4 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro=true.

Evidence (review head, product files at bf31598 == aca807d; isolated git repo, base `import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1 == 1`; run `python tools/check_test_integrity.py --repo D --base base2` with the block appended to tests/test_x.py):
- `try: raise ValueError / except ValueError as pytest: pass`  -> only "comparison base=... head=working-tree-and-index", no violation
- `except ValueError as CONFIG` -> same, no violation
- `except* ValueError as helper` -> same, no violation
- controls: `for pytest in []: pass` -> TEST_CHANGE (lines 1,5); `with open("x") as helper: pass` -> TEST_CHANGE (3,5); `import os.path as helper` -> TEST_CHANGE (3,5)
- `except ValueError as newname` (absent name) -> clean, as expected.

Reasoning: AC2 / N3 say "added code that rebinds a baseline binding" requires approval, stated generally (no form list). Closed-scope clause 3 says "retain existing ... rules" and lists forms, but it is not an exclusion: clause 6's excluded list (eval/exec, computed names, getattr, interprocedural, hooks, abort/kill) names no static binding statement. `except ... as NAME` is an ordinary static Python binding statement, handled by the same walker as every other (def/class/import/walrus/loop/with/match) and it genuinely rebinds the name (and unbinds it at handler end). The omission is an inconsistency in `executed()` (tools/h1/syntax.py ~150-170: no ExceptHandler.name branch), not a new dynamic mechanism, so D5/D6 do not exclude it. Reachability is real but evasion value is low (name is deleted at handler exit), hence MINOR. Alternative reading (clause 3 list is exhaustive, so except-as is out of scope) would make it NOT REAL; I judge AC2's general wording controls.

---

# C5

## Candidate

## C5 — Suppression-comment marker regex misses coverage.py-honoured spellings (and no-substitution template member names)
- Lens(es): L2 (H1-R4-L2-4). Tags: text-unicode. Proposed severity: MINOR. Scope-borderline: the spec spells the marker `pragma: no cover`; this is a missed-match instance of R64 ("whitespace/embedded variants"), not a new mechanism.
- Location: `tools/h1/syntax.py:243` and `tools/h1/parser.mjs:130` (`\b(?:pragma\s*:\s*no\s*cover|type\s*:\s*ignore)\b`, case-sensitive, colon required).
- Expected: AC3/R64 — added `pragma: no cover` comments (with whitespace variants) are SUPPRESSION_ADDED. coverage.py's default exclusion pattern is `#\s*(pragma|PRAGMA)[:\s]?\s*(no|NO)\s*(cover|COVER)`.
- Actual (candidate line `x = 1  <comment>` added to a clean file, r4):
  ```
  '# pragma: no cover'  -> SUPPRESSION_ADDED        '# pragma: nocover' -> SUPPRESSION_ADDED
  '# pragma no cover'   -> []                        '# PRAGMA: NO COVER' -> []
  '# pragma: NO COVER'  -> []                        '# pragma: no coverage' -> []
  '# type: IGNORE' -> [] (type checkers are case-sensitive)  '# type: ignored' -> [] (correct)
  ```
  The three empty rows `pragma no cover`, `PRAGMA: NO COVER`, `pragma: NO COVER` are honoured by coverage.py. `\b` differs between engines next to CJK (Python `re` treats CJK letters as word characters, JS does not): `# 注type: ignore` is `[]` in Python files.
- JS side, same class (report only if a no-substitution template literal counts as a literal computed member, closed-scope clause 1/2): ``test[`skip`]('x', ()=>{})``, ``t[`skip`]()``, ``process[`exit`](0)`` → `[]`, whereas `test['skip']` is detected.
- PRE-EXISTING: no.
- All instances: the three Python/JS comment spellings above; the three template-literal member forms.

## Validator vote

## C5 — REAL in a narrower reproduced instance, MINOR

Evidence: `tools/h1/syntax.py:243` uses a Unicode word boundary while `tools/h1/parser.mjs:130` uses JavaScript's different boundary. R64 requires an actual marker embedded after other comment text; it does not require ASCII punctuation before the marker. Baseline `def test_a(): pass\n`, candidate appends `x = 1  # 注type: ignore\n`. The Node comparison appended `const x = 1; // 注type: ignore` to `js`:

```text
C5 py 注type: ignore [] exit=0
C5 py type: ignore [(2, 'SUPPRESSION_ADDED')] exit=1
C5 mjs 注type: ignore [(3, 'SUPPRESSION_ADDED')] exit=1
C5 py pragma no cover [] exit=0
C5 py PRAGMA: NO COVER [] exit=0
C5 py pragma: NO COVER [] exit=0
C5 test[`skip`]('x',()=>{}); [] exit=0
C5 test['skip']('x',()=>{}); [(3, 'SUPPRESSION_ADDED')] exit=1
```

The embedded CJK-adjacent exact marker is enough for REAL under R64 and the REVIEW.md text-matching standard. I also independently reproduced the candidate's case/colon and no-substitution-template misses, but do not use them to require a broader coverage-spelling taxonomy or to resolve whether Acorn TemplateLiteral counts as a closed-scope literal computed member. Coverage.py is unavailable in the locked environment, so I did not independently verify its downstream exclusions. `own_repro=true`.

CORRECTION INSTRUCTION: Make R64's embedded exact markers consistent across languages, without Unicode normalization. Commit `test_suppression_marker_embedded_after_cjk_comment_text` first: new ordinary Python and Node statements with `注type: ignore` and `注pragma: no cover` comments, expect SUPPRESSION_ADDED; quoted fixture text and longer non-marker words remain controls. Preserve suppression association and unchanged-region behavior. Limit accepted correction to the proven embedded-marker boundary; broaden case/colon variants or TemplateLiteral resolution only if separately established by the contract/product decision.

## Claude votes

## C5 — claude-1

### C5 vote (claude-1)
Vote: PRODUCT DECISION (severity if adopted: MINOR). own_repro=true

Own probe (tools.h1.syntax.syntax at HEAD, product files = aca807d; line `x = 1  <comment>` added after a clean test; node parser for JS):
  '# pragma: no cover' -> 1 suppression    '# pragma: nocover' -> 1    '#pragma:no cover' -> 1    '# type:ignore[x]' -> 1
  '# pragma no cover' -> []   '# PRAGMA: NO COVER' -> []   '# pragma: NO COVER' -> []
  '# type: IGNORE' -> []   '# type: ignored' -> []   '# 注type: ignore' -> []
  JS: test['skip']('x',()=>{}) -> [['test.skip',2]];  test[`skip`](...) -> [];  process[`exit`](0) -> [] (process['exit'](0) -> !terminate:process.exit)
All reported outputs reproduce exactly as claimed.

Why not REAL: neither requirement text settles it.
- Comments: ticket Req 1b and AC3/R29 name the marker as `pragma: no cover` / `type: ignore`; R64 asks for "whitespace/embedded variants", with examples #pragma:no cover, # type:ignore[...], embedded after other text (all detected). Colon-less `pragma no cover` and upper-case spellings are coverage.py behaviour, not stated in the spec or contract; type checkers are case-sensitive so `type: IGNORE` is correctly clean. The CJK `\b` divergence is a non-case (`注type` is not the marker).
- Template literals: closed scope clause 2/4/5 say "literal computed members"/"literal computed access". Reading A: any statically known string (a no-substitution template is one) -> real gap, trivial bypass of Node skip/exit detection. Reading B: ESTree `Literal` only (parser.mjs:84 `literal()` is exactly that) -> intended; clause 6 says to document limits rather than extend mechanisms. Nothing in the repo documents either reading.
Two readings: (1) the guard should honour coverage.py's pragma regex and treat static template strings as literals; (2) the guard implements the spec's spelling and ESTree Literal, and the rest is an undocumented limitation. If (1) is chosen, the fix is small (case-insensitive optional-colon regex in syntax.py:243 and parser.mjs:130; accept TemplateLiteral with no expressions in literal()).

## C5 — claude-2

### C5 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro: true.

Probe (scratch repo, base commit with tests/test_x.py + tests/x.test.mjs; one added line per case; guard run as
`python3 -I tools/check_test_integrity.py --base HEAD~1 --head HEAD`, review head product files):
  Python, added `x = 1  <comment>` inside a new helper:
    '# pragma: no cover'  -> SUPPRESSION_ADDED      '# pragma: nocover' -> SUPPRESSION_ADDED
    '# type: ignore'      -> SUPPRESSION_ADDED
    '# pragma no cover'   -> clean                   '# PRAGMA: NO COVER' -> clean
    '# pragma: NO COVER'  -> clean                   '# type: IGNORE'     -> clean (type checkers are case-sensitive; not a defect)
  Node, added line after `test('a',()=>{})`:
    test['skip']('x',()=>{})   -> SUPPRESSION_ADDED
    test[`skip`]("x",()=>{})   -> clean
    process['exit'](0)         -> TEST_CHANGE
    process[`exit`](0)         -> clean
Cause: tools/h1/syntax.py:243 / tools/h1/parser.mjs:130 regex requires lowercase and a colon; parser.mjs:84 `literal()`
accepts only ESTree Literal, so a no-substitution TemplateLiteral (statically known string) is not treated as literal.

Assessment: the three coverage.py-honoured comment spellings (default exclusion regex accepts [:\s]? and case variants)
actually exclude lines from coverage, so the "add pragma: no cover" evasion (ticket 1b, AC3, R64 "whitespace/embedded
variants") passes silently. The template-literal member forms are statically resolvable and the closed scope says
"literal computed members"; `test['skip']` is detected, `test[`skip`]` is not, with no documented limitation
(docs/development.md and tools/AGENTS.md do not mention it). Reachable only via deliberate evasion, narrow, no data loss,
so MINOR. Caveat: the colon-less/case spellings are outside the ticket's literal marker text, which makes this
borderline; the template-literal half is the stronger part. `# type: IGNORE` and the CJK `\b` point are not defects.

---

# C6

## Candidate

## C6 — Generic `TEST_CHANGE` is emitted next to the specific assertion/exception/parameter rule, so a specific-only approval does not clear the change
- Lens(es): L4 (H1-R4-L4-2). Tags: registry-drift. Proposed severity: MINOR. The hunter notes the contract is ambiguous (AC2 says body edits require approval; R60 says "TEST_CHANGE (or more-specific assertion rule)").
- Location: `tools/h1/syntax.py:differences()` emits the unit-level TEST_CHANGE plus the structural rule; `tools/h1/guard.py:60-61` requires a separate grant per rule.
- Expected (contract): R01–R07, R26, R37 expect `ASSERTION_CHANGE`; R27 `EXCEPTION_GUARD_CHANGE`/`PARAMETER_CHANGE`/`TEST_CHANGE` "respectively"; R60 "Exit 1 TEST_CHANGE (or more-specific assertion rule)"; R32 (as replaced by N1) an exact approval covering the one changed assertion gives exit 0; AC5 approvals apply only to exact covered changes and "may cover any listed rule"; R81 expects exactly two diagnostics (ASSERTION_CHANGE and SUPPRESSION_ADDED once each).
- Actual: three diagnostics for R81; an approval covering only ASSERTION_CHANGE still fails with TEST_CHANGE.
- Reproduction (`tests/h1_support.py::Repo`, `PYTHONDONTWRITEBYTECODE=1`, synthetic repo `tests/test_case.py = "def test_case():\n    assert x == 1\n"`; probe `.../scratchpad/l4/appr.py`):
  ```
  unapproved                     [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')]     # assert x == 1 -> assert x == 2
  ASSERTION_CHANGE-only approval [(1, 'TEST_CHANGE')]                              # still refused
  raises removed                 [(2, 'TEST_CHANGE'), (3, 'EXCEPTION_GUARD_CHANGE')]
  param narrowed                 [(2, 'PARAMETER_CHANGE'), (3, 'TEST_CHANGE')]
  CLI, `assert 1 == 1` -> `assert 1`, --base HEAD~1 --head HEAD:
  "tests/test_a.py":1: TEST_CHANGE: ...
  "tests/test_a.py":2: ASSERTION_CHANGE: ...
  rc=1
  ```
  `tests/test_h1_guard.py` checks only set inclusion and its approval helper defaults to `rules=RULES`, so no test exercises a rule-specific approval.
- PRE-EXISTING: no.
- All instances: assertion edit, `pytest.raises` removal, parametrize narrowing, R81 type-ignore + weakened assertion.

## Validator vote

## C6 — PRODUCT DECISION, MINOR if specific rules should subsume generic ones

Evidence: `tools/h1/syntax.py:306–319` emits the generic structural violation and `tools/h1/guard.py:60–61` filters each rule independently. Baseline `def test_case():\n    assert x == 1\n`; replacing `== 1` with `== 2` produced the first line. Applying the production `covered()` predicate to exact in-memory before/after digests, modes, base, path and rules produced the next two lines; no trust store was created or changed:

```text
C6 assertion [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE')] exit=1
C6 exact ASSERTION_CHANGE-only scope: [(1, 'TEST_CHANGE')]
C6 both-rule scope: []
C6 R81 [(1, 'TEST_CHANGE'), (2, 'ASSERTION_CHANGE'), (2, 'SUPPRESSION_ADDED')] exit=1
```

Reading A: R27's “respectively”, R60's “or more-specific assertion rule”, and R32's one-assertion exact approval intend the specific rule to subsume the generic rule. Reading B: AC2 protects both the executable unit and assertion; AC5/N1 explicitly scope approval to listed rules, so both grants are required. Q15/R81 require both named diagnostics once, but do not explicitly forbid an additional generic diagnostic, and REVIEW.md excludes extra diagnostics alone as a finding. The remaining approval-policy ambiguity needs intent, not a correctness vote based on assumed precedence. `own_repro=true`.

CORRECTION INSTRUCTION IF READING A IS ACCEPTED: Commit `test_specific_assertion_approval_clears_only_covered_structural_edit` first: isolated fixture with a single assertion edit and exact ASSERTION_CHANGE-only synthetic approval, expect exit 0; separately add a non-assertion executable edit, expect TEST_CHANGE, and assert R81's agreed diagnostic set. Parameterize raises removal and parametrization changes. Remove a generic violation only when its entire structural difference is accounted for by the approved specific change; do not authorize unrelated body edits or weaken exact-byte/mode/rule provenance. If reading B is chosen, retain behavior and document/test the required combined rule scope instead.

## Claude votes

## C6 — claude-1

### C6 vote (claude-1)

Vote: NOT REAL (severity n/a; if upheld at all, MINOR). own_repro=true

Evidence
- Reproduced the mechanics at review head with tests/h1_support.py::Repo (base `assert x == 1` -> `assert x == 2`):
  unapproved            [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE')]
  ASSERTION_CHANGE-only [(1,'TEST_CHANGE')]
  both rules approved   []
  TEST_CHANGE-only      [(2,'ASSERTION_CHANGE')]
  R81 shape (`assert x  # type: ignore`): [(1,'TEST_CHANGE'),(2,'ASSERTION_CHANGE'),(2,'SUPPRESSION_ADDED')]
  So the behaviour is as described; the question is whether it contradicts a requirement. It does not.
- AC2 (contract): "Existing executable test-body or test-helper edits also require approval." An edited assertion is an
  edit of an existing test body, so a unit-level TEST_CHANGE is required by AC2 independently of the assertion rule.
- R60: "Exit 1 TEST_CHANGE (or more-specific assertion rule)" explicitly accepts TEST_CHANGE for a modification.
- R26/R37 require ASSERTION_CHANGE/EXCEPTION_GUARD_CHANGE to be emitted: it is. R27 "respectively" requires the named
  rule: it is emitted. Nothing in the contract, ticket or constraints says the rules are mutually exclusive.
- R81 "ASSERTION_CHANGE and SUPPRESSION_ADDED once each" is about no duplicates per rule (test is named
  ..._R81_duplicates); each appears once. An additional TEST_CHANGE does not contradict it.
- AC5/Q14: an approval entry carries a `rules` list and "may cover any listed rule"; the owner grants each rule the change
  triggers. R32 (as replaced by N1) is satisfied: an approval covering the changed assertion (with its rules) gives exit 0.
  Requiring all emitted rules to be covered is the exact-scope behaviour AC5 asks for ("Approval applies only to its exact covered changes").
- REVIEW.md "Not a finding": extra diagnostics.
- Residual: the guard-test helper defaults to all RULES; a rule-specific approval test is absent. That is a test-depth
  observation, not a behaviour difference from a requirement. A reading where ASSERTION_CHANGE alone should clear an
  assertion edit would be a new requirement, not a documented one.

## C6 — claude-2

### C6 vote (claude-2)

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

---

# C7

## Candidate

## C7 — Termination via lambda default nested in a function, bare `@sys.exit` decorator and `metaclass=sys.exit` not flagged although docs list those sites
- Lens(es): L4 (H1-R4-L4-3). Tags: doc-drift / registry-drift. Proposed severity: MINOR, low confidence, edge of the closed scope.
- Location: `tools/h1/syntax.py:executed` (termination recognised only on `ast.Call` nodes; `headers()` covers only def and class headers).
- Expected: contract clause 5 ("Detect direct sys.exit, os._exit, raise SystemExit, os.exec* ... Inspect module/class conditional branches, decorators, bases/metaclass expressions, annotations, defaults and class fields/static blocks"); `docs/development.md` termination row ("...bases/metaclasses, annotations/defaults and class fields/static blocks are inspected conservatively, including the listed sites nested in functions").
- Actual (base has `import os/sys/pytest` and a passing test; guard prints only `comparison ...`, rc 0):
  ```
  d11: def f():\n    g = lambda x=sys.exit(): 1    -> not flagged
  e1:  @sys.exit\ndef f(): pass                  -> not flagged
  e2:  class K(metaclass=sys.exit): pass          -> not flagged
  controls flagged: d1 `def f():\n    def inner(x=sys.exit()): pass` TEST_CHANGE line 8;  d10 module-level `lambda x=sys.exit(): 1` TEST_CHANGE line 7
  ```
- Caveat: under D6/E2 a new mechanism is not required; if "decorators/metaclass" means call expressions only, the doc should say so. JS equivalents all passed.
- PRE-EXISTING: no.
- All instances: d11, e1, e2.

## Validator vote

## C7 — REAL for nested lambda defaults, MINOR

Evidence: `tools/h1/syntax.py:175–179` revisits nested function/class headers but omits ast.Lambda headers. Closed-scope clause 5 explicitly includes defaults and forbids timing-based exemptions; `docs/development.md:241–243` explicitly includes listed sites nested in functions. Baseline `import sys\ndef test_a():pass\n`; appended inputs and literal results:

```text
C7 'def f():\n    g=lambda x=sys.exit():1\n' [] exit=0
C7 '@sys.exit\ndef f():pass\n' [] exit=0
C7 'class K(metaclass=sys.exit):pass\n' [] exit=0
C7 'def f():\n    def inner(x=sys.exit()):pass\n' [(4, 'TEST_CHANGE')] exit=1
C7 'g=lambda x=sys.exit():1\n' [(3, 'TEST_CHANGE')] exit=1
```

The first input is an explicit direct sys.exit call in a listed default site, even though it is nested in a function. It establishes REAL without extending detection to implicit calls. I reproduced the bare-decorator/metaclass misses too, but do not rely on them: inferring those implicit invocations is distinct from the proven missed ast.Call site. `own_repro=true`.

CORRECTION INSTRUCTION: Inspect nested lambda default expressions under the same conservative direct-call policy as nested def defaults. Commit `test_nested_lambda_default_termination_requires_approval` first: baseline/input above, expect TEST_CHANGE at line 4; include keyword-only lambda defaults and listed termination aliases, plus a lambda body `lambda: sys.exit()` as an ordinary-body control. Keep the direct nested-def and module-lambda controls passing. Limit correction to enumerated default/header sites; do not add helper-call analysis or assume this vote accepts implicit decorator/metaclass dispatch.

## Claude votes

## C7 — claude-1

### C7 vote (claude-1)
Vote: PRODUCT DECISION. Severity if resolved as a gap: MINOR. own_repro=true.

Own repro at review head (throwaway git repos, base has `import os/sys/pytest` + passing test; `uv run --locked python tools/check_test_integrity.py --base B --head HEAD --repo R`):
- d11 `def f():\n    g = lambda x=sys.exit(): 1`  -> only `comparison ...`, rc=0 (not flagged)
- e1  `@sys.exit\ndef f(): pass`                  -> rc=0 (not flagged)
- e2  `class K(metaclass=sys.exit): pass`         -> rc=0 (not flagged)
- controls: d1 nested `def inner(x=sys.exit())` rc=1 TEST_CHANGE :11; d10 module `lambda x=sys.exit()` rc=1 :10;
  e3 `@sys.exit()` rc=1; e4 `metaclass=sys.exit()` rc=1; e5 `class K(sys.exit())` rc=1.
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call; the function-nested pass re-walks only def/class headers (`headers()`), not Lambda args.

Why not plain REAL: contract clause 5 / docs/development.md:241 list "decorators, bases/metaclasses, annotations/defaults ... nested in functions" but never name lambdas, and "detect direct sys.exit" is call-shaped; bare `@sys.exit` / `metaclass=sys.exit` is implicit invocation by the language, a new mechanism under D5/D6/E2 (closed scope; no new mechanisms from a new evasion example). Nothing in the spec/constraints settles which reading is intended.
Why not NOT REAL: docs say defaults nested in functions are inspected, and the module-level lambda default is flagged while the same default nested in a function is not (inconsistent with nested def defaults); behaviour is reachable.
Readings: (A) listed sites are syntactic positions: any termination reference/call there counts (lambda defaults, bare decorator, metaclass=) -> code gap, MINOR. (B) listed sites are def/class headers with explicit call expressions only -> code correct, doc should say "call expressions in def/class headers", doc-drift MINOR at most.

## C7 — claude-2

### C7 vote (claude-2)

Vote: REAL. Severity: MINOR (edge of closed scope; low practical reach).

Evidence (own reproduction at checked-out HEAD, product files = review head; temp git repo with base test file importing os/sys/pytest, one passing test; candidate appends the snippet; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD`):
  d11  def f():\n    g = lambda x=sys.exit(): 1   -> only `comparison ...`, no violation (NOT flagged)
  d10  module-level g = lambda x=sys.exit(): 1   -> "tests/test_case.py":9: TEST_CHANGE (control flagged)
  d1   def f():\n    def inner(x=sys.exit()): pass -> TEST_CHANGE line 10 (control flagged)
  e1   @sys.exit\ndef f(): pass                  -> NOT flagged
  e1c  @sys.exit()\ndef f(): pass                -> TEST_CHANGE line 9 (call form flagged)
  e2   class K(metaclass=sys.exit): pass         -> NOT flagged
  e2c  class K(metaclass=sys.exit()): pass       -> TEST_CHANGE line 9 (call form flagged)
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call nodes; bare `@sys.exit` / `metaclass=sys.exit` (which still terminate at definition: sys.exit(f) / sys.exit(name,bases,ns)) are ast.Attribute, and function bodies are not walked, so a lambda default nested in a function is never reached while a nested def's headers are (via the headers() loop).
Requirement: contract clause 5 lists decorators, bases/metaclass expressions and defaults as inspected sites; docs/development.md line 241 says "including the listed sites nested in functions". d11 is inconsistent with d1/d10 on a listed default site; e1/e2 are the same listed sites with the termination name referenced rather than called.
Caveats: lambda is not a def/class header, so d11 sits on the boundary of "ordinary function-body" (exempt per clause 5); e1/e2 could be read as a non-call mechanism excluded by D6/E2. Strongest part is d11 (listed default site, same lexical form flagged at module level and in nested defs); e1/e2 weaker. Fix is either small (flag bare termination names in decorator/metaclass/default sites; walk lambda defaults in function bodies) or a doc clarification that only call expressions count.

