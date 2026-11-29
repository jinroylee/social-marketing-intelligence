# H4 review round 1: blind votes (fallback review lead, claude-opus-5-5)

Two fresh voter subagents per candidate (claude-1, claude-2), launched independently; each saw only its own candidate text (OUT/voter-inputs/C<n>.md, no proposed severity), the inputs and harness/templates/voter.md. Each vote below is the voter's own file OUT/votes/C<n>-claude-<k>.md, copied verbatim.

Summary: C1 REAL/REAL; C2 REAL/REAL; C3 NOT REAL/NOT REAL; C4 NOT REAL/NOT REAL; C5 NOT REAL/NOT REAL; C6 REAL/REAL; C7 NOT REAL/NOT REAL; C8 NOT REAL/PRODUCT DECISION. All 16 votes own_repro=true; every REAL vote is MINOR.

---

## C1 — voter claude-1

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

---

## C1 — voter claude-2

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

---

## C2 — voter claude-1

# C2 vote (claude-1)

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour. The input is real: the recorded check collects all of `tests/`, and the documented reproduction runs one node ID. The `@reproduce_failure` blob still replays the exact example, so this is not an AC failure.)
own_repro: true

Evidence:
- docs/development.md:210 "With `derandomize=True`, each run generates the same examples"; :220 "the command runs the same
  examples again and gets the same failure". Contract AC7 asks the doc to say this.
- Hypothesis 6.170.15 `providers` has `_get_local_constants` / `CONSTANTS_CACHE`. It reads a pool of constants from the
  local modules that are loaded, so the examples a derandomized test gets depend on which product modules are imported first.
- Probe: scratch-vote-C2-claude-1/probe.py. It runs `@given` under the smi-check profile on three library strategies.
  Mode A imports only `edge_cases`. Mode B first imports the 149 product modules (this is close to full `tests/` collection).
  I ran each mode through dbtest_lock.sh --managed review at least twice:
    A explicit_text   100 f5ac24fe781833fe   (A, 2 runs: same)
    B explicit_text   100 efdd583ede3c21df   (B, 3 runs: same)
    A empty_like_text 100 b25ea63f1b9991b4
    B empty_like_text 100 619cd28c82a931ac
    A/B around_bound  100 e6ff568ce2d97221   (no difference in my probe)
  Diff:
    explicit_text differing 1 of 100 first [87]
      A#87 'Z'
      B#87 '<mark>'          <- a string constant from product source
    empty_like_text differing 1 of 100 first [85]
      A#85 '😃😾'
      B#85 '\n '
- Each command repeats exactly. But a node-ID run can load a different set of modules than the full-suite run, so it can
  generate different examples. A failure that the full run found on a product-constant example (example #87 above) might
  not happen again when you rerun the node ID. The two doc sentences claim that it always does. Only the
  `@reproduce_failure` blob replays the example reliably.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 — voter claude-2

# C2 vote (claude-2)

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour; real input, real documented user path).

Requirement: contract AC7 "`uv run --locked python -m pytest <node id>` runs the same examples again"; docs/development.md:210
"With `derandomize=True`, each run generates the same examples, so the recorded run is repeatable" and :220 "the command
runs the same examples again and gets the same failure". Under Hypothesis 6.170.15 the examples depend on which modules are
loaded (constants pool), so a node-ID rerun can draw different examples than the recorded full `tests/` run.

Own reproduction at head bff051d (all through dbtest_lock.sh --managed review; files in scratch-vote-C2-claude-2/):
1. pytest, `-p no:cacheprovider -q -s --hypothesis-verbosity=verbose`:
   node ID `tests/test_edge_cases_composition.py::test_e9_explicit_text_is_kept` -> `1 passed, 1 warning in 0.69s`
   `tests -k test_e9_explicit_text_is_kept` -> `1 passed, 4975 deselected, 1 warning in 3.75s`
   cmp.py e9_alone.log e9_full.log:
     alone 100 full 100
     differing positions 2 [42, 82]
      #42 alone=example='ActorContext', | full=example='-n',
      #82 alone=example='Criterion', | full=example='.lock',
2. probe.py (A: edge_cases only; B: first import 41 smi_review modules), each mode run twice, identical per mode:
   A C2.1 explicit_with_derivable 100 19d57f1d97bc871f   B ... 100 10f09f9a9ba02ddf
   A C2.4 around_bound 100 41992f27a45ebd23              B ... 100 36e9c666ee95e809
   A C1.7 empty_like_text 100 84e442a3ad4f5e21           B ... 100 4619d434b995a3fc
   (A sample #42 '+00:00' vs B '<span>': module constants enter the drawn text.)

Why MINOR, not higher: each command alone repeats exactly (A twice identical), so the recorded run itself is repeatable
(Requirement 1 holds); only the claim that a node-ID rerun replays the recorded run's examples is wrong, on a small share
of examples (2 of 100 for e9). The printed `@reproduce_failure` blob (print_blob=True) still reproduces a failing example
exactly, so the doc's fallback path works.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 — voter claude-1

# C3 vote, claude-1

Vote: NOT REAL. Severity if it were real: MINOR (a test-strength gap only; it hides no product defect, see the probe).

Evidence:
- The facts are correct. `tests/test_edge_cases_database.py:57-58` casts a bound literal with no INSERT, and its only check on the `::text` read is `isinstance(text, str)`. A constant `'null'` would therefore pass. My probe prints `isinstance('null', str)` = True.
- That is the approved contract, word for word. Contract row E24: "Real PostgreSQL, one parametrized test (H4-Q5): `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each tamper value ... PostgreSQL: the `::text` read returns a string for each value." The row cites H4-Q5, so it is the approved way to meet "stores each tamper value with SQL". REVIEW.md defines a finding as a difference from "the spec, the approved contract or a documented interface". The code does not differ from the contract.
- H4-R0-4 ("only the deeply nested tamper value may either fail or return ... every other tamper value keeps one exact expected result") is about fail-or-return determinism. The test meets it: the `::text` read always returns, and the jsonb decode checks an exact value (`DECODED[name]`) or `ValueError` for every value except depth 10,000.
- The mutant is new only in form. It is a mutant of the test, not of the product. It shows the contracted assertion is weak, which the contract text already makes clear. It does not show a divergence from the contract.
- Nothing is masked. My own probe stores all 78 field x value policy documents in a real jsonb column, reads them back with `policy::text` (the product read form, reader.py:205), passes each one to `readable_policy`, and checks the contracted outcome with the repository's `tamper_read`:
  managed run review-20261129154027-39014 (source_sha bff051d), test file OUT/scratch-vote-C3-claude-1/test_c3_stored_read.py
  ```
  cases=78 ok=78 differs=[] errors=[]
  1e400 ::text len=401 head='10000'
  mutant 'null' passes isinstance(str): True
  .
  1 passed, 1 warning in 3.07s
  ```
  So the PostgreSQL-normalized text, including the 401-digit `1e400`, gives the contracted `readable_policy` result for every field and value.
- If the plan gate meant "stores" as "persists in a table column and reads it through the product loader" rather than the contract's bound `::jsonb` cast, that is a contract-scope question to raise at the gate. It is not a code defect at the review head.

{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C3 — voter claude-2

# C3 vote (claude-2)

Vote: NOT REAL. Severity if real: MINOR (test gap only, no product behaviour hidden).

Evidence:
- The test matches the approved contract row word for word. H4-contract.md E24: "Real PostgreSQL, one parametrized test (H4-Q5):
  `SELECT (%s::jsonb)::text` and `SELECT %s::jsonb` for each tamper value ... PostgreSQL: the `::text` read returns a string
  for each value." tests/test_edge_cases_database.py:57-58 does exactly that. The contract cites H4-Q5 for this design, so
  the plan gate accepted this reading of "stores ... with SQL".
- H4-R0-4 ("every other tamper value keeps one exact expected result") is met by the jsonb decode: lines 60-76 give each
  non-depth-10000 value one exact result (ValueError for +/-5000 digits, DECODED[name] or depth 5000 otherwise). The
  `::text` check is an extra assertion the contract defines as "returns a string".
- The "new evidence" (a mutant returning 'null' passes) follows directly from the contract text "returns a string"; it
  is not new relative to the approved row, so the decided rule applies.
- Own probe: the gap hides no defect. scratch-vote-C3-claude-2/test_probe_c3.py builds the full tampered policy document
  for all 6 fields x 13 values, round-trips it through PostgreSQL `(%s::jsonb)::text` (the product path, reader.py:205),
  gives that text to readable_policy, and compares with the contract expectation (READABLE set):
    dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest \
      -p no:cacheprovider -q -s <OUT>/scratch-vote-C3-claude-2/test_probe_c3.py
    bare 1e400 ::text len 401 10000
    cases 78 mismatches []
    1 passed, 1 warning in 0.84s
  The jsonb normalisation (1e400 -> 401-digit integer) is real, but readable_policy gives the contract result on the
  normalised text for every case, the same as on the raw text.
- A stronger test (store a row, read `o.policy::text`, call readable_policy) would be a nice-to-have, but no spec, contract
  or constraint text requires more than the approved E24 row, and no behaviour differs.

{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C4 — voter claude-1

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

---

## C4 — voter claude-2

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

---

## C5 — voter claude-1

# C5 vote (claude-1)

Vote: NOT REAL. Severity if it were real: MINOR. The input is synthetic: a wrong implementation, and the product is correct on every input.

Evidence
- The observation reproduces. My own probe is `scratch-vote-C5-claude-1/probe.py`, managed run review-20261129154001-36093, head bff051d. It runs the real `filter_then_cap` and `capped_filtered_terms()` against a wrong impl that does function-word filter -> cap 64 -> overlong/single-CJK filters:
  ```
  E10 property PASSED for wrong impl (cap before overlong/CJK filters)
  real question with overlong run "a"*257: product 64 wrong 63
  real question with single CJK "ㄱ": product 64 wrong 64
  sorted tail of E10 fixed tokens: yyy '가'
  ```
- But the cited requirements do not say what the candidate claims:
  - Contract row E10 fixes the input itself: the runs `about, and, any, the, not`, "one 257-letter word `y…y` and `가`". It fixes the expected values as `logical_terms == tuple(sorted(words)[:64])` and "The cap-then-filter result for the same runs has 59 terms". 59 = 64 - 5 means that only the five function words take cap slots. So the contract's own both-orders figure assumes that `y…y` and `가` sort after the `w` words. The test (`tests/test_edge_cases_composition.py:59-78`, `tests/edge_cases/composition.py:9,29-33`) does exactly this row.
  - For the overlong and CJK runs, the row requires only diagnostics (`derived_overlong_runs_omitted`, `insufficient_single_character_cjk`). The fixed test asserts them. It does not require a per-filter order check.
  - H4-R0-3 says "check the filter-then-cap rule in both orders with ... the word filter". AC5 says the helper "returns the cap-then-filter result ... so a row can state both orders". Spec Req 3/4 says "a cap and a filter give the documented result in each order" and asks for a near-miss control. These are all met. The word filter is checked in both orders (64 vs 59), and `test_e10_near_miss_cap_then_filter` fails a cap-before-filter implementation. No text requires that each sub-filter (overlong, single CJK) separately breaks the property.
- Product behaviour is correct (`src/smi_knowledge/queries/scope.py:222-232`: all filters, then `terms[:64]`). My probe agrees: 64 terms for the 'a'*257 question. The only gap is that the test is weaker than it could be against a hypothetical mutant. A stronger test would need a different contract input, for example an overlong run that sorts before `w`. That is a change to the contract, not a defect of the implementation against it.
- Note: no ASCII-word question can expose the single-CJK order, because every CJK run sorts after ASCII (the probe shows 'ㄱ' gives 64 in both orders).

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C5 — voter claude-2

# C5 vote (claude-2)

Vote: NOT REAL (severity if real: MINOR; synthetic wrong implementation, product correct)

Evidence (own probe, `scratch-vote-C5-claude-2/probe.py`, run through dbtest_lock.sh --managed review, head bff051d):
mutant = function-word filter, then sort, then cap 64, then overlong (>256) and single-CJK filters.
```
E10 property PASSED for mutant (cap before overlong/CJK filters)
fixed instance PASSED for mutant
a*257 + 70 w-words: product 64 mutant 63
가 + 70 w-words: product 64 mutant 64
```
So the mechanics are as the hunter says: E10 only tells the function-word filter order apart from the cap order.
But the test does what the approved contract asks, so it is not a difference from the contract:
- H4-contract E10 fixes the input: "70 generated distinct lowercase ASCII words of 10–12 letters that start
  with `w`, plus `about`, `and`, `any`, `the`, `not`, one 257-letter word `y…y` and `가`". The run is `y…y`,
  which always sorts after `w…`. The contract does not ask for a run that sorts before `w`.
- The same row gives the expected value "The cap-then-filter result for the same runs has 59 terms", which is
  64 − 5 function words. That count holds only if `y…y` and `가` never take a cap slot. If the contract wanted
  E10 to detect a cap before the overlong and CJK filters, the count would be 57. The test asserts
  `len(other) == 59` (tests/test_edge_cases_composition.py:65), which is the contract literal.
- The row covers the overlong and CJK filters through the diagnostics (`derived_overlong_runs_omitted`,
  `insufficient_single_character_cjk`), and the test checks them (:75-77).
- H4-R0-3 says "check the filter-then-cap rule in both orders with both the word filter and the date-window
  selection". The test checks both orders (filter_then_cap plus the 59-term cap-then-filter result and the near
  miss). Nothing in H4-R0-3 or C2.2 ("state which applies first and the result count") requires a separate
  order check for each of the three filters.
- The product is correct on the distinguishing question (64 terms). Only a synthetic mutant shows the gap. A
  stronger E10 input would be a contract change, not a defect at this head.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C6 — voter claude-1

# C6 vote: claude-1

Vote: REAL. Severity: MINOR (the contract and docstring misstate the generated class, which is doc drift; no wrong product result). own_repro=true.

Requirement: docs/development.md:195 says "In the row, state the character class or value class of the generated input. Also state each excluded input and its known limit." H4-R0-1 says "state that limit in the row".
- E7 (contract row) gives the class as "emoji that have no compatibility decomposition". text.py:18 and the empty_like_text docstring (text.py:67) say the same. But text.py:20 generates only U+1F600-U+1F64F.
- E21 gives only "case, Unicode-form and backslash aliases (KL11)" as excluded, and it accepts `é/x` (NFC). hostile.py:32 limits names to `[a-z0-9_-]`, so it also drops NFC non-ASCII, `.`, space, `~`, `+` and `@`. The row does not state this limit.
- "Keep to the class" is not broken, because the generated set is a subset of the class. The defect is that the stated class is not the generated class.

Own probe (OUT/scratch-vote-C6-claude-1/probe.py, run through the managed wrapper at bff051d, run review-20261129154322-50941):
```
EMOJI 0x1f600 0x1f64f 80
So chars U+1F000-1FAFF no decomposition: 2199
'🌸' True False ((), (), 'browse')
'❤️' True False ((), (), 'browse')
'🇰🇷' True False ((), (), 'browse')
'👍🏽' True False ((), (), 'browse')
'👨‍👩' True False ((), (), 'browse')
chars in valid generated paths: -/0123456789_abcdefghijklmnopqrstuvwxyz
'café/x' True never generated
'a.b/x' True never generated
'.git/x' True never generated
'a b/x' True never generated
'~/x' True never generated
'a+b/x' True never generated
'a@b/x' True never generated
'.../x' True never generated
```
Columns: no decomposition, in EMOJI, scope. Paths: 2,000 examples of hostile_paths().

Why MINOR and not MAJOR: every input that is never generated gets the documented result today (`browse`, `_path` True). So the gap hides no wrong product result. It only overstates what the generated tests cover in E7 and E21. The fix is in the row and the docstring: state the block and alphabet limits, or widen the strategies.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 — voter claude-2

# C6 vote by claude-2

Vote: REAL
Severity: MINOR

Evidence (own probe at bff051d, OUT/scratch-vote-C6-claude-2/probe.py, run through dbtest_lock.sh --managed review; 3000 examples per strategy):
```
EMOJI 80 0x1f600 0x1f64f
generated non-space cps >0x2000 outside 1F600-1F64F: []
'🌸' True () () browse      '❤️' True () () browse      '🇰🇷' True () () browse
'👍🏽' True () () browse     '👨‍👩‍👧' True () () browse    '🚀' True () () browse
chars in valid generated paths: -/0123456789_abcdefghijklmnopqrstuvwxyz
'é/x' True  'café/x' True  'a.b/x' True  '.git/x' True  'a b/x' True  '~/x' True  'a+b/x' True  'a@b/x' True
```
Requirement text:
- Contract: "class:" states the domain of the generated values; "excluded:" names generated inputs that are left out, and the KL they belong to.
- H4-R0-1: keep each strategy to the class its row names "and state that limit in the row". H4-R0-2: exclude inputs "with the reason stated".
- E7 class: "strings of emoji that have no compatibility decomposition". The strategy generates only U+1F600-U+1F64F (80 code points); emoji outside that block (U+1F338, U+1F680, U+2764+VS16, flags, skin tones, ZWJ sequences) also have no compatibility decomposition (True above) and are never generated. Neither the row, the text.py comment nor the docstring states the range.
- E21 excluded: only "case, Unicode-form and backslash aliases (KL11)"; the row has no class: field. The generated valid names use only [a-z0-9_-], so NFC non-ASCII names, '.', space, '~', '+', '@' and dotted names are never generated, though `_path` accepts them (True above) and none of them is a KL11 alias. The hostile.py comment gives KL11 as the reason for the whole alphabet, which is not accurate for these.
Why MINOR: the strategies are subsets, not supersets, of the stated classes, so nothing wrong is asserted; the defect is an inaccurate class/excluded statement and a coverage gap. The out-of-range values I probed give the same results as the generated ones (browse / True), so no hidden product defect is masked. Fix is doc-level (state the range and the name alphabet in E7/E21 and the docstrings) or widening the strategies.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 — voter claude-1

# C7 vote (claude-1)

Vote: NOT REAL. Severity if real: MINOR (a test gap only; no wrong result on any input).

Evidence:
- REVIEW.md: a finding is a difference between what the spec, the approved contract or a documented interface requires and what the code does. The code matches the approved contract word for word. E9 input is `controls=QueryScope(text=t)` with expected `Result == QueryScope(text=t)`. E6 input is generated single characters plus the fixed question `Aster는 좋아`. See `tests/test_edge_cases_composition.py:31-38` and `tests/test_edge_cases_text.py:207-229`.
- Spec Req 2 asks for "one strategy for each applicable required row". `CATALOG_ROWS` maps C1.6 and C2.1 to strategies (`tests/edge_cases/__init__.py:30,32`). The catalog asks each row to be "a concrete input and the exact expected output", and E6/E9 give that. Neither the spec nor the catalog says one strategy must generate every clause of a row. H4-R0-1 tells each strategy to keep to a named class and to state that limit in the row, and E6 and E9 do state it. The narrowing was in the approved rows, so the candidate brings no new evidence (H4-decided).
- Instance 2 is also wrong on the facts. The C1.1 strategy `text.cjk_attached_latin` already generates a Hangul run (and so Korean particles) after the term, and E1 checks `derived_targets == T` on it.
- Instance 1: E16 already tests an explicit non-text filter beside a derived question (`product_controls(QueryScope(limit=k)).limit == k`, `test_edge_cases_composition.py:203-220`). The product also keeps the other filters (P2).
- Own probe (`scratch-vote-C7-claude-1/probe.py`, managed run review-20261129154330-51354, head bff051d):
```
P1 examples 100 with derived targets 0
P2 True ('instagram',) 2026-01-01T00:00:00+00:00 2026-02-01T00:00:00+00:00 60 7
P3 examples 100 Aster+Hangul suffix 13 ['Aster가', 'Asterをゑ챐や', 'Aster쉐쿊バブ', 'Aster쿊쿊バブ']
P3 fixed Aster는 True
P3 fixed Aster가 True
P3 fixed Aster를 True
P3 fixed Aster의 True
P3 fixed Aster에서 True
```
- P1 confirms the factual part of instance 1: E9's generated cases never have a derived scope. P2 shows the explicit platforms, window, max_age and limit stay beside derived targets `T`, so the product has no defect. P3 shows the C1.1 strategy generates Korean particles after `Aster`, and each one gives `T`.
- What is left is a wish for more coverage than the approved contract asks for. That is a contract or catalog question for a later round, not a difference between the code and the spec or contract.

{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C7 — voter claude-2

# C7 vote (claude-2)

Vote: NOT REAL. Severity if real: MINOR (a test gap only; no wrong result on any input).

The facts are correct: `explicit_with_derivable` generates explicit text only, and with explicit text nothing is derived; `single_cjk_and_particle` generates one character only. The claimed requirement violation is not.
- Spec Requirement 2 asks for "One strategy for each applicable required row". C2.1 and C1.6 each have one. The spec Objective allows rows to be "tested with generated input as well as with fixed examples". It does not say that one strategy must generate every clause of a row.
- The approved contract fixes these inputs: E9 (C2.1, `controls=QueryScope(text=t)`) and E6 (C1.6, question `가` plus the fixed `Aster는 좋아`). The code does what E9 and E6 say. The "new evidence" is a new reading of the catalog text that was already visible at the plan gate. It is not a new behaviour.
- The parts said to be missing are covered elsewhere in the library. The C1.1 strategy generates a Hangul run (particles included) right after `Aster`. C2.7/E16 (`around_bound`) generates an explicit `limit` beside a derived question.
- No reachable wrong result: when explicit filters are passed beside a derived question, the product keeps all of them.

Own probe (`scratch-vote-C7-claude-2/probe.py`, through the managed wrapper, head bff051d):
```
P1 C2.1 examples 100 with derived targets 0
P2 C1.1 examples 100 Aster+Hangul-run 10 ['Aster가', 'Aster룬', 'Aster쉍', 'Aster가ガ']
P3 C1.6 examples 100 max len 1
P4 True ('instagram',) 3600 2026-06-01T00:00:00+00:00 2026-06-30T00:00:00+00:00 7
P5 Aster는 True
P5 Aster가 True
P5 Aster를 True
P5 Aster에서 True
```
P1 and P3 confirm the narrow strategies. P2 shows that particle-after-term cases are generated (C1.1). P4 shows that platforms, `max_age_seconds`, the publication window and `limit` survive beside `derived_targets == T`. Generated coverage of the platform and window filters beside derivation would be good to add, but no requirement or contract row demands it. It does not change behaviour.

{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C8 — voter claude-1

# C8 vote (claude-1)

Vote: NOT REAL. Severity if real: MINOR (the input is synthetic).

Evidence:
- At the review head the test asserts exactly what the E29 Expected column says: "At head, only the new section and
  `tests/edge_cases/AGENTS.md`". No wrong result is reachable at head (probe: `copy-of-head PASS`).
- The "wider than the contract row" part is wrong. The row's literal pathspec `-- docs AGENTS.md` matches only the
  root AGENTS.md, so it can never produce the `tests/edge_cases/AGENTS.md` hit that the same row expects:
    git grep -n -i "$P" bff051d -- docs AGENTS.md        -> 6 hits, all docs/development.md:179..210
    git grep -n -i "$P" bff051d -- docs '*AGENTS.md'     -> same 6 + tests/edge_cases/AGENTS.md:3,5,13
    git grep -n -i "$P" 829634d -- docs AGENTS.md | wc -l -> 0   (git ls-files '*AGENTS.md' | wc -l -> 45)
  `*AGENTS.md` is the only reading under which the row's Expected result can be observed, so the test does not
  exceed the row; it makes the row checkable.
- The "permanent ban" part reproduces mechanically, but only on synthetic input. My probe
  (scratch-vote-C8-claude-1/probe2.py, run through dbtest_lock.sh --managed review) runs the real test function
  with ROOT set to a scratch git repo that holds copies of docs/development.md, tests/edge_cases/AGENTS.md and
  src/smi_knowledge/queries/AGENTS.md, plus one appended "Hypothesis" line in the owner AGENTS.md:
    copy-of-head PASS
    owner-AGENTS-mentions-Hypothesis AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 39)
  No file in the tree and no documented caller produces that input. A later ticket that adds such a line changes a
  test that encodes a row of this ticket's contract. That is a test-lifecycle cost, not a behaviour that differs from
  the spec, contract or docs. REVIEW.md excludes that kind of wish ("refactoring wishes ... cleanup").
- No spec, contract or constraint text says that E29 must be a one-time audit and not a recorded test. The spec says
  "The result of the ticket is itself an executable check."

{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C8 — voter claude-2

# C8 vote (claude-2)

Vote: PRODUCT DECISION. Severity if real: MINOR (synthetic input; the test passes at the review head).

Evidence
- Probe `scratch-vote-C8-claude-2/probe.py` copies the tracked `docs/` and `*AGENTS.md` files of the head into scratch git
  repos and runs the real `test_e29_absence_phrases_only_in_new_section_and_library_instructions` with `ROOT` set to each
  (through `dbtest_lock.sh --managed review`, run review-20261129154013-37300):
  ```
  PROBE head-copy PASS
  PROBE owner-AGENTS AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 40)
  edited docs/architecture.md
  PROBE docs-other-file AssertionError: ('docs/architecture.md', 219)
  ```
  So the hunter is right about the mechanics: a later "Hypothesis"/"generated input" line in an owner AGENTS.md or
  any other docs file makes the shared python stage fail.
- The "wider than the contract row" part is not supported. E29's literal pathspec `-- docs AGENTS.md` is root-relative.
  At head it returns only `docs/development.md:179,181,188,195,201,210` and can never return `tests/edge_cases/AGENTS.md`.
  But the row's Expected column names `tests/edge_cases/AGENTS.md` as an allowed hit, so the row itself needs a scope
  that includes nested AGENTS.md files. `*AGENTS.md` is the reading that gives the row's expected output any meaning.
- What remains is permanence. The contract (E29, C4.4) says "No hit at base. At head, only the new section and
  `tests/edge_cases/AGENTS.md`". It does not say whether "head" means the H4 head (a one-time check at the ticket boundary)
  or every later head (a standing rule). The spec Requirement 5 and AC7 only ask for the docs section's content.
  Nothing in the spec, constraints or decided list settles this.
  Reading A: E29 is a boundary check for this ticket. A permanent test is too broad and blocks later tickets that use the
  library ("every later ticket", spec Objective) from mentioning it in owner AGENTS.md or ADRs without a guarded test change.
  Reading B: E29 is a standing rule that all Hypothesis guidance stays in the one docs section and the library AGENTS.md.
  A later ticket that wants to change the rule changes the test under its own contract. The test is then correct.
- No failure at the review head. The failing inputs are lines that no tracked file contains, so they are synthetic. MINOR at most.

{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
