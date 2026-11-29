# H4 review round 1: candidates (harness lane, lenses L1 and L3)

Review head bff051d8ac9c8ad783642dd6f5daae1fedf5395c (code head 144bc91), baseline 829634ddf9f133b77cea809ab2fc6b8ea54e8172.
Sources: `hunt-L1.md` (7 findings), `hunt-L3.md` (3 findings). 10 findings merge into 8 candidates.
PRE-EXISTING check: `git cat-file -e 829634d:<path>` shows that `tests/edge_cases/*`, `tests/test_edge_cases_*.py` are absent
at the baseline, and `git show 829634d:docs/development.md` has no "Hypothesis", "reproduce_failure" or "derandom" text.
So every candidate is new in the H4 range: PRE-EXISTING = no for all 8.
Decided list (H4-decided.md, KL1-KL12, guard PROTECTED_CHANGE note): no candidate repeats a decided point. Where a
candidate touches an approved contract row, the new evidence is stated.
Probe scripts and logs: `scratch-L1/`, `scratch-L3/` in this directory.

---

## C1: the documented `@reproduce_failure` step fails for every H4 property test
- Lenses: L1 (S04-RK-L1-1), L3 (S04-RK-L3-1). Tag: doc-drift / spec-intent (AC7, Requirement 5).
- Proposed severity: MINOR (REVIEW.md: doc drift that misstates behaviour; input is REAL).
- file:line: `docs/development.md:220`; mechanism `tests/edge_cases/__init__.py:40-52` (`run_property` puts `@given` on an
  inner `property_test`); `tests/edge_cases/AGENTS.md:3` points to this section.
- Expected: AC7 / Requirement 5: the docs state how to reproduce a failing example. The doc says: "It also shows a
  `@reproduce_failure` blob. To run only that example, add the blob as a decorator on the test function for a short time."
- Actual: no H4 test uses `@given` directly; all 50 go through `run_property`, so the pytest test function is not the
  `@given` function. With the blob on the test function, the Hypothesis plugin raises `InvalidArgument` (L3 probe) or the
  blob is ignored and all examples run (L1 probe). The blob works only on the shared inner `property_test`.
- Input: REAL (the documented developer path, on any failing H4 property).
- Reproduction (L1): `dbtest_lock.sh --managed review -- uv run --locked python <OUT>/scratch-L1/probe_reproduce.py`
  ```
  step 1: failure, calls = 108
    note: Failing test case: property_test(
      example='astera',  # or any other generated value
  )
  You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AICBYQ==') as a decorator on your test function
  step 2 (blob on the test function, as docs/development.md says): calls = 108
  step 3 (blob on the @given function inside run_property): calls = 1
  ```
- Reproduction (L3): row E17 with a regressed `index_terms` (first 512 values only), real E17 strategy and check.
  `OUT/scratch-L3/repro/test_probe_real_row.py`:
  ```
  E       AssertionError: (513, True)
  E       You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AEEAQgIAAYFhAA==') as a decorator on your test function
  FAILED ::test_e17_target_behind_value_cap_regressed - AssertionError: (513, T...
  ```
  `OUT/scratch-L3/repro/test_probe_real_row_blob.py` (same test, blob on the test function as the docs say):
  ```
  E       hypothesis.errors.InvalidArgument: Using `@reproduce_example` on a test without `@given` is completely pointless.
  1 failed, 1 warning in 0.64s
  ```
  Control `OUT/scratch-L3/repro/test_probe_repro_decorated.py`: blob on a direct `@given` test runs one example
  (`PROBE direct calls=1 examples=[50]`).
- PRE-EXISTING: no.
- All instances: the one sentence at `docs/development.md:220`; it applies to all 50 `run_property` call sites
  (`tests/test_edge_cases_text.py` 16, `tests/test_edge_cases_composition.py` 18, `tests/test_edge_cases_hostile.py` 16).

## C2: a node-ID rerun does not always generate the examples of the recorded full-suite run
- Lens: L1 (S04-RK-L1-2). Tag: doc-drift / spec-intent (AC7 reproduction text; Requirement 1 repeatability).
- Proposed severity: MINOR.
- file:line: `docs/development.md:210` ("With `derandomize=True`, each run generates the same examples") and
  `docs/development.md:220` ("the command runs the same examples again and gets the same failure").
- Expected: AC7: `uv run --locked python -m pytest <node id>` "runs the same examples again".
- Actual: Hypothesis 6.170.15 draws part of its values from a pool of constants collected from loaded local non-test
  modules (`hypothesis/internal/conjecture/providers.py:325-380`, `_maybe_draw_constant` at :773). A node-ID run loads fewer
  product modules than the full `tests/` collection that the recorded check runs, so the same derandomized test can get
  different examples. Each command alone repeats exactly.
- Input: REAL (the recorded check collects all of `tests/`; the documented reproduction is a node-ID run).
- Reproduction 1:
  - `dbtest_lock.sh --managed review -- uv run --locked python -m pytest "tests/test_edge_cases_composition.py::test_e9_explicit_text_is_kept" -p no:cacheprovider -q -s --hypothesis-verbosity=verbose` → `1 passed`, 100 `Test case:` blocks (`scratch-L1/e9_alone.log`).
  - `dbtest_lock.sh --managed review -- uv run --locked python -m pytest tests -k "test_e9_explicit_text_is_kept or test_e13_limit_around_bound or test_e7_empty_like_questions_browse" -p no:cacheprovider -q -s --hypothesis-verbosity=verbose` → `3 passed, 4973 deselected` (`scratch-L1/full_collection.log`).
  - Comparison (`scratch-L1/examples.py`):
    ```
    e9 differing positions: 2 of 100; first [42, 82]
    alone  #42: example='ActorContext',
    full   #42: example='-n',
    only-in-full sample: ["example='-n',", "example='.lock',"]
    ```
- Reproduction 2 (`scratch-L1/probe_constants.py`; mode B first imports the 149 product modules; each mode stable over two runs):
  ```
  A C2.1 explicit_with_derivable 100 8fa67361af754bb1     B C2.1 explicit_with_derivable 100 b53055f075652811
  A C2.4 around_bound 100 974cfeadc62bddfc               B C2.4 around_bound 100 747847740fe25594
  A C2.5 partial_sections 100 ad5d9b4146582fda           B C2.5 partial_sections 100 ad5d9b4146582fda
  A C1.7 empty_like_text 100 f60fda7bf8a082b5            B C1.7 empty_like_text 100 8e810da102fbd597
  ```
- PRE-EXISTING: no.
- All instances: the two doc sentences; affects each strategy that draws integers or text where a constant is permitted
  (`composition.explicit_text`/`explicit_with_derivable`/`seed_controls`, `around_bound`, `text.empty_like_text` shown).

## C3: the PostgreSQL tamper test stores nothing, and its `::text` read has no exact expected value
- Lens: L1 (S04-RK-L1-3). Tag: test-gap (C3.7; H4-Q5, H4-R0-4, AC6).
- Proposed severity: MINOR.
- file:line: `tests/test_edge_cases_database.py:57-58`.
- Expected: H4-Q5: the test "stores each tamper value with SQL and checks what the database read returns". H4-R0-4: "every
  other tamper value keeps one exact expected result". Catalog C3.7: tamper every field the same loader reads, with SQL on
  real PostgreSQL. Product read path: `o.policy::text` then `readable_policy` (`src/smi_ingestion/support/reader.py:205,216,232`).
- Actual: the test casts a bare literal (`SELECT (%s::jsonb)::text`); no row is stored. The `::text` read is checked only
  with `isinstance(text, str)` and is never given to `readable_policy` (e.g. jsonb returns `1e400` as a 401-digit integer).
- New evidence relative to the approved contract row E24 (which says `SELECT (%s::jsonb)::text` "returns a string"): a
  mutant that returns `'null'` for every value passes all 13 cases.
- Input: REAL read path; the reproduction is a test mutant.
- Reproduction: `scratch-L1/test_h4_mutant_db_text.py` (copy of the test file; only change: the `::text` query returns the
  constant `'null'`; E11 disabled in the copy).
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q <OUT>/scratch-L1/test_h4_mutant_db_text.py`
  ```
  .............                                                            [100%]
  13 passed, 1 warning in 1.66s
  ```
- PRE-EXISTING: no.
- All instances: the 13 parametrized cases of `test_e24_postgresql_tamper_values`.

## C4: the E16 near-miss control does not control the E16 claim
- Lens: L1 (S04-RK-L1-4). Tag: test-gap (AC6 near-miss; catalog C2.7).
- Proposed severity: MINOR (SYNTHETIC: test mutant).
- file:line: `tests/test_edge_cases_composition.py:203-215`.
- Expected: AC6: the near-miss applies "the same property" to a named wrong implementation and raises `AssertionError`.
  E16's claim: `derive_scope(..., controls=QueryScope(limit=k)).limit == k`.
- Actual: `explicit_limit_read` checks the E16 claim always with the real `product_controls`; only the E13 part
  (`limit_bound(build, …)`) uses the implementation argument. `test_e16_near_miss_clamped_limit` fails only on the E13 rule
  (same control as `test_e13_near_miss_clamped_limit`), and still passes when the E16 check is removed.
- Input: SYNTHETIC.
- Reproduction: `scratch-L1/test_h4_mutant_e16.py` (copy of the composition test file with the two E16 lines of
  `explicit_limit_read` removed).
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q <OUT>/scratch-L1/test_h4_mutant_e16.py -k e16`
  ```
  55 passed, 1 warning in 6.63s
  ```
- PRE-EXISTING: no.
- All instances: E16 only (hunter read every other near-miss in the four files).

## C5: the E10 filter-then-cap property cannot detect the cap applied before the overlong-run and single-CJK filters
- Lenses: L1 (S04-RK-L1-5), L3 (S04-RK-L3-2). Tag: composition-order / test-gap (C2.2; AC5, AC6, H4-R0-3).
- Proposed severity: MINOR (SYNTHETIC wrong implementation; product is correct).
- file:line: `tests/edge_cases/composition.py:9` (`FILLER_RUNS`), `:29-33` (`capped_filtered_terms`);
  `tests/test_edge_cases_composition.py:59-78` (`filter_then_cap`, `test_e10_word_filter_precedes_term_cap`).
- Expected: C2.2 "state which applies first"; H4-R0-3 "check the filter-then-cap rule in both orders"; E10 names the
  overlong run and `가` as filtered runs beside the 64-term cap, so the property should fail when the cap applies before any
  of these filters.
- Actual: `derive_scope` sorts runs (`src/smi_knowledge/queries/scope.py:222-232`). `'y'*257` and `가` always sort after
  every `w…` word, so they never take a cap slot; only the five function words test the order. A product that caps before
  the overlong and single-CJK filters passes E10. On a question with an overlong run that sorts before `w`, it gives 63
  terms instead of 64.
- Input: SYNTHETIC wrong implementation; the distinguishing question is a real user question on which the product is right.
- Reproduction (L1): `scratch-L1/probe_e10_order.py`
  ```
  E10 property PASSED for the wrong order (cap before overlong/CJK filters)
  product terms 64 wrong-order terms 63
  ```
- Reproduction (L3): `OUT/scratch-L3/mutant/test_e10_mutant.py` (real `filter_then_cap`, real `capped_filtered_terms()`):
  ```
  .PROBE mutant terms=63 expected=64
  2 passed, 1 warning in 1.30s
  ```
  Product control `OUT/scratch-L3/probe_e10_order.py`:
  ```
  function words 64 True
  overlong y*257 (sorts after w) 64 True
  overlong a*257 (sorts before w) 64 True
  single CJK 64 True
  ```
- PRE-EXISTING: no.
- All instances: E10 generated and fixed cases (`FILLER_RUNS` entries `'y' * 257` and `'가'`). E11 and E17 do detect a
  cap-before-filter implementation.

## C6: two strategies are narrower than their stated class, and the limit is not stated (H4-R0-1, H4-R0-2)
- Lens: L1 (S04-RK-L1-6). Tag: test-gap / spec-intent (C1.7, C3.4).
- Proposed severity: MINOR (REAL characters and paths; no wrong product result).
- file:line: `tests/edge_cases/text.py:20,66-69` (`EMOJI`); `tests/edge_cases/hostile.py:30-32,76-84` (`NAME_ALPHABET`).
- Expected: H4-R0-1 "keep each strategy to the character class that its catalog row names and state that limit in the
  row"; H4-R0-2 exclusions "with the reason stated"; E7 class "strings of emoji that have no compatibility decomposition";
  E21 excludes only "case, Unicode-form and backslash aliases (KL11)" and lists `é/x` (NFC) as accepted.
- Actual: instance 1: `EMOJI` is only U+1F600–U+1F64F (80 code points); other blocks, flags, skin tones, ZWJ and VS16 forms
  are never generated, and neither E7 nor the docstring states the limit. Instance 2: `NAME_ALPHABET` `[a-z0-9_-]` also
  removes NFC non-ASCII names, `.`, space, `~`, `+`, `@`, dotted names (`a.b`, `.git`, `...`); KL11 names none of these.
- Input: REAL.
- Reproduction: `scratch-L1/probe_classes.py`:
  ```
  library EMOJI range 0x1f600 0x1f64f 80
  '🌸' ['0x1f338'] ((), (), 'browse') generic
  '❤️' ['0x2764', '0xfe0f'] ((), (), 'browse') generic
  '🇰🇷' ['0x1f1f0', '0x1f1f7'] ((), (), 'browse') generic
  '👍🏽' ['0x1f44d', '0x1f3fd'] ((), (), 'browse') generic
  '👨‍👩‍👧' ['0x1f468', '0x200d', '0x1f469', '0x200d', '0x1f467'] ((), (), 'browse') generic
  'é/x' NFC True   'café/x' NFC True   '한국/x' NFC True   'a.b/x' NFC True   '.git/x' NFC True
  'a b/x' NFC True '~/x' NFC True      '.../x' NFC True    'a./x' NFC True    'a:b/x' NFC False
  ```
- PRE-EXISTING: no.
- All instances: these two (hunter checked the other class statements E1, E3, E4, E9, E12, E14, E17, E20).

## C7: the strategies for C2.1 and C1.6 express only one part of their catalog row
- Lens: L1 (S04-RK-L1-7). Tag: spec-intent / test-gap (Requirement 2 "one strategy for each applicable required row").
- Proposed severity: MINOR (REAL inputs; no wrong product result).
- file:line: `tests/edge_cases/composition.py:19-26` (`explicit_with_derivable`); `tests/edge_cases/text.py:61-63`
  (`single_cjk_and_particle`).
- Expected: catalog C2.1 "Explicit filter plus derived scope: the explicit input still restricts the result"; C1.6
  "One-character CJK term and a Korean particle after the term".
- Actual: instance 1: `explicit_with_derivable` generates explicit `text` only; with explicit text `derive_scope` derives
  nothing (`src/smi_knowledge/queries/scope.py:153-154`), so no generated case has a derived scope. The explicit filters that
  real callers pass beside a derived question (platforms, publication/captured window, `max_age_seconds`, limit;
  `src/smi_campaigns/store.py:388-390`, `src/smi_knowledge/graph/store.py:290-292`) have no strategy. Instance 2:
  `single_cjk_and_particle` generates a single character only; the particle is one fixed example in E6.
- New evidence relative to approved rows E9 and E6 (which state these narrower inputs): the library therefore does not
  express half of each catalog row, and Requirement 2 measures the library against the catalog row.
- Input: REAL.
- Reproduction: `scratch-L1/probe_classes.py` sections P2 and P3: a 100-example property over the five filters with
  question `Aster skincare` passed on the product (`explicit filter failures []`); `Aster는`, `Aster가`, `Aster를`,
  `Aster의`, `Aster에서` all give `T` (`Aster에서` also gives logical term `('에서',)`).
- PRE-EXISTING: no.
- All instances: these two.

## C8: the E29 docs test is a permanent ban whose scope is wider than the contract row
- Lens: L3 (S04-RK-L3-3). Tag: behaviour-change.
- Proposed severity: MINOR (SYNTHETIC: no file in the tree triggers it today).
- file:line: `tests/test_edge_cases_library.py:124-138`; pathspec at `:128` is `'docs', '*AGENTS.md'`.
- Expected: contract E29: `git grep -n -i "hypothesis\|…" -- docs AGENTS.md` at base and at head (docs plus the root
  `AGENTS.md`): "No hit at base. At head, only the new section and `tests/edge_cases/AGENTS.md`".
- Actual: a permanent test in the shared python stage; `*AGENTS.md` matches all 45 `AGENTS.md` files. A later ticket that
  writes "Hypothesis" or "metamorphic" in an owner `AGENTS.md`, or anywhere in `docs/` outside the one section, fails the check.
- Input: SYNTHETIC.
- Reproduction: `OUT/scratch-L3/e29repo` (scratch git repo with copies of `docs/development.md`, `tests/edge_cases/AGENTS.md`
  and `src/smi_knowledge/queries/AGENTS.md` with one added line "Tests of this owner use the shared Hypothesis strategies in
  `tests/edge_cases/` …"); `OUT/scratch-L3/probe_e29.py` runs the real test function with `ROOT` set to that repo:
  ```
  PROBE e29 AssertionError: ('src/smi_knowledge/queries/AGENTS.md', 40)
  ```
- PRE-EXISTING: no.
- All instances: this one test.

---

## Potential risk (no reproduction on a tree input; not a candidate)
- L3: a direct `@given` test that does not import `edge_cases` gets the `smi-check` profile only when an `edge_cases` importer
  is collected in the same session; alone it gets the default profile (and in a writable checkout the default `.hypothesis/`
  directory). No such test exists in the tree.

## Summary
8 candidates: C1 doc-drift, C2 doc-drift, C3 test-gap, C4 test-gap, C5 composition-order, C6 test-gap, C7 spec-intent,
C8 behaviour-change. Proposed severity: 0 BLOCKER, 0 MAJOR, 8 MINOR. PRE-EXISTING: 0.
