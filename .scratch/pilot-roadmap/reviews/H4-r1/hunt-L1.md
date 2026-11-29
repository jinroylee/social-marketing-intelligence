# H4 round 1, hunter L1 (spec intent): findings

Review head bff051d (code head 144bc91, base 829634d). I ran every probe through
`.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- …` with the cwd set to the review tree. Probe scripts,
mutants and raw logs are in `scratch-L1/` next to this file. None of these findings is on the decided list (KL1–KL12,
H4-Q*, H4-R0-*).

Summary: 7 candidates, all MINOR. Two are doc findings (the reproduction text of AC7). Five are test gaps where a
strategy or control does not express or check what its row or constraint says.

---

## S04-RK-L1-1: the documented `@reproduce_failure` step does nothing for any H4 property test

- Class: C4 doc-drift / spec-intent (AC7, Requirement 5). Severity: MINOR (doc misstates behaviour). Input: REAL (this is the documented developer path).
- `docs/development.md:220`. Every generated test reaches Hypothesis through `tests/edge_cases/__init__.py:43-52` (`run_property`).
- Expected (AC7, Requirement 5): the doc says how to reproduce a failing example. It says: "To run only that example, add the blob as a decorator on the test function for a short time."
- Actual: in the H4 design the pytest test function (for example `test_e2_near_miss_substring`) is not the `@given` function. `run_property` applies `@given` to a nested `property_test`. Hypothesis reads `_hypothesis_internal_use_reproduce_failure` only from the function that `@given` wraps (`hypothesis/core.py:2196-2202, 2458`). So a blob on the test function is ignored, and all examples run again. The only place where the blob would work is the shared inner function of `run_property`, and that function is used by every property in the repository.
- Reproduction: `scratch-L1/probe_reproduce.py` runs the real E2 property (`test_edge_cases_text.embedded_no_target`, `text.embedded_latin_term`) with a call counter on a wrong implementation.
  `dbtest_lock.sh --managed review -- uv run --locked python <OUT>/scratch-L1/probe_reproduce.py`
  ```
  step 1: failure, calls = 108
    note: Failing test case: property_test(
      example='astera',  # or any other generated value
  )
    note:
  You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AICBYQ==') as a decorator on your test function
  step 2 (blob on the test function, as docs/development.md says): calls = 108
  Failing test case: property_test(
      example='astera',
  )
  step 3 (blob on the @given function inside run_property): calls = 1
  ```
- All instances: all 50 `run_property` call sites: `tests/test_edge_cases_text.py` (16), `tests/test_edge_cases_composition.py` (18) and `tests/test_edge_cases_hostile.py` (16). No H4 test uses `@given` directly.

## S04-RK-L1-2: a node-ID rerun does not always generate the examples of the recorded (full-suite) run

- Class: C4 doc-drift / spec-intent (AC7 reproduction text; Requirement 1 "recorded run is repeatable"). Severity: MINOR. Input: REAL (the recorded check runs `tools/check.py` over the whole `tests/` collection, and the documented reproduction is `uv run --locked pytest <node_id>`).
- `docs/development.md:210` ("With `derandomize=True`, each run generates the same examples") and `docs/development.md:220` ("The profile is derandomized, so the command runs the same examples again and gets the same failure").
- Expected (AC7): the node-ID command "runs the same examples again".
- Actual: Hypothesis 6.170.15 also draws about 5 % of its values from a pool of constants. It builds this pool from every local non-test module in `sys.modules` (`hypothesis/internal/conjecture/providers.py:325-380`, `_maybe_draw_constant` at line 773). A node-ID run imports fewer product modules than the full collection. So the same derandomized test gets a different pool and different examples. The profile does not fix this. A failure that the recorded check finds on an example that comes from the pool may not occur again when you rerun the node ID. The pool also changes when an unrelated product module adds a string or integer constant.
- Reproduction 1 (the real H4 test, verbose output, the same three tests selected in two collections):
  - `dbtest_lock.sh --managed review -- uv run --locked python -m pytest "tests/test_edge_cases_composition.py::test_e9_explicit_text_is_kept" -p no:cacheprovider -q -s --hypothesis-verbosity=verbose` gives `1 passed` with 100 `Test case:` blocks (`scratch-L1/e9_alone.log`).
  - `dbtest_lock.sh --managed review -- uv run --locked python -m pytest tests -k "test_e9_explicit_text_is_kept or test_e13_limit_around_bound or test_e7_empty_like_questions_browse" -p no:cacheprovider -q -s --hypothesis-verbosity=verbose` gives `3 passed, 4973 deselected` (`scratch-L1/full_collection.log`).
  - Comparison (`scratch-L1/examples.py`, first 100 cases of the second run = E9):
    ```
    e9 differing positions: 2 of 100; first [42, 82]
    alone  #42: example='ActorContext',
    full   #42: example='-n',
    only-in-full sample: ["example='-n',", "example='.lock',"]
    ```
- Reproduction 2 (library strategies only, `scratch-L1/probe_constants.py`; mode B first imports the 149 product modules). Each mode is stable over two runs. The two modes differ from each other:
  ```
  A C2.1 explicit_with_derivable 100 8fa67361af754bb1     B C2.1 explicit_with_derivable 100 b53055f075652811
  A C2.4 around_bound 100 974cfeadc62bddfc               B C2.4 around_bound 100 747847740fe25594
  A C2.5 partial_sections 100 ad5d9b4146582fda           B C2.5 partial_sections 100 ad5d9b4146582fda
  A C1.7 empty_like_text 100 f60fda7bf8a082b5            B C1.7 empty_like_text 100 8e810da102fbd597
  ```
- All instances: each H4 strategy that draws integers or text where a product constant is permitted, for example `composition.explicit_text`/`explicit_with_derivable`/`seed_controls`, `around_bound`, `text.empty_like_text` (shown) and any later strategy. The two doc sentences above are the claims.

## S04-RK-L1-3: the PostgreSQL tamper test stores nothing, and its `::text` read has no exact expected value

- Class: C3.7 / test-gap (H4-Q5, H4-R0-4, AC6). Severity: MINOR. Input: REAL (the product read path is `o.policy::text` then `readable_policy`, `src/smi_ingestion/support/reader.py:205,216,232`). The reproduction is a test mutant.
- `tests/test_edge_cases_database.py:57-58`.
- Expected:
  - H4-Q5: the test "stores each tamper value with SQL and checks what the database read returns".
  - H4-R0-4: "every other tamper value keeps one exact expected result".
  - Catalog C3.7: tamper "every field the same loader reads, with SQL on real PostgreSQL … nothing raises at … the loader".
- Actual:
  - The test does not store anything. It casts a bare literal (`SELECT (%s::jsonb)::text`). It never tampers a policy document field in a stored row.
  - For the `::text` read, the only check is `isinstance(text, str)`. That `::text` read is the value that the product loader receives.
  - The text is never given to `readable_policy`. The pure test in `test_edge_cases_hostile.py` uses text that Python builds, not the text that PostgreSQL returns. For example, jsonb returns `1e400` as a 401-digit integer.
  - Contract E24 says "returns a string". The new evidence is that any string passes, as the mutant shows.
- Reproduction: `scratch-L1/test_h4_mutant_db_text.py` is a copy of the test file. Its only change is that the `::text` query returns the constant `'null'` for every value (E11 is disabled in the copy).
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q <OUT>/scratch-L1/test_h4_mutant_db_text.py`
  ```
  .............                                                            [100%]
  13 passed, 1 warning in 1.66s
  ```
- All instances: the 13 parametrized cases of `test_e24_postgresql_tamper_values`. There is no other H4 database tamper test.

## S04-RK-L1-4: the E16 near-miss control does not control the E16 claim

- Class: test-gap (AC6 near-miss; catalog C2.7 "every calculation reads the explicit value"). Severity: MINOR. Input: SYNTHETIC (test mutant).
- `tests/test_edge_cases_composition.py:203-215`.
- Expected (AC6): the near-miss applies "the same property" to a wrong implementation, and the property fails there. E16's own claim is that `derive_scope(..., controls=QueryScope(limit=k)).limit == k`.
- Actual: `explicit_limit_read` always checks the E16 claim with the real `product_controls`, whatever `build` is. Only the E13 part (`limit_bound(build, …)`) uses the implementation argument. So `test_e16_near_miss_clamped_limit` fails `clamps_limit` on the E13 rule only. It is the same control as `test_e13_near_miss_clamped_limit`. It still passes when the E16 check is removed from the property.
- Reproduction: `scratch-L1/test_h4_mutant_e16.py` is a copy of the composition test file, with the two E16 lines of `explicit_limit_read` removed (the two-line diff is the `if … assert product_controls(…)` block).
  `dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q <OUT>/scratch-L1/test_h4_mutant_e16.py -k e16`
  ```
  55 passed, 1 warning in 6.63s
  ```
  These include `test_e16_explicit_limit_is_read` and `test_e16_near_miss_clamped_limit`.
- All instances: E16 only. I read every other near-miss in the four files. Each of them passes its wrong implementation into the part of the property that its row states.

## S04-RK-L1-5: the E10 strategy cannot detect the cap applied before the overlong-run or single-CJK filter

- Class: C2.2 composition-order / test-gap (AC5, AC6, H4-R0-3). Severity: MINOR. Input: SYNTHETIC wrong implementation. The distinguishing question is a REAL user question, and the product gives the right answer on it.
- `tests/edge_cases/composition.py:9,29-33`; `tests/test_edge_cases_composition.py:59-78`.
- Expected (C2.2 "state which applies first"; E10 lists the overlong run and `가` as filtered runs beside the 64-term cap).
- Actual:
  - `derive_scope` sorts the runs (`src/smi_knowledge/queries/scope.py:222-232`). `'y'*257` and `가` always sort after every `w…` word, so they are never inside the first 64 runs. The generated case therefore checks the cap order against the function-word filter only. A product that applies the cap before the overlong-run and single-CJK filters gives the same 64 terms.
  - `st.permutations` adds no order variation, because the product sorts.
- Reproduction: `scratch-L1/probe_e10_order.py` runs the real E10 property (`filter_then_cap`, `composition.capped_filtered_terms`) on a product copy whose order is: function words removed, then the 64 cap, then the overlong and single-CJK filters.
  ```
  E10 property PASSED for the wrong order (cap before overlong/CJK filters)
  product terms 64 wrong-order terms 63
  ```
  The second line uses the question `'a'*300 + ' 가 ' + 70 w-words`. The real product keeps 64 terms, and the wrong order keeps 63.
- All instances: E10 generated and fixed cases (`FILLER_RUNS` always sorts the two non-function-word filtered runs after the words).

## S04-RK-L1-6: two strategies are narrower than their stated class, and the limit is not stated (H4-R0-1, H4-R0-2)

- Class: C1/C3 test-gap / spec-intent. Severity: MINOR. Input: REAL characters and paths. No wrong product result was found on them; the gap is in what the library generates.
- Instance 1, C1.7: `tests/edge_cases/text.py:20,66-69`.
  - The class in contract E7 and in the docstring is "emoji that have no compatibility decomposition". `EMOJI` is only the 80 code points U+1F600–U+1F64F (Emoticons block).
  - Not generated: emoji in other blocks (U+2600–U+27BF, U+1F300–U+1F5FF, U+1F900–U+1FAFF), regional-indicator flags, skin-tone modifiers, ZWJ sequences and VS16 forms.
  - H4-R0-1 says to state the limit in the row. Neither E7 nor the docstring states it.
- Instance 2, C3.4: `tests/edge_cases/hostile.py:30-32,76-84`.
  - The comment says the narrowing to `[a-z0-9_-]` excludes "case, Unicode-form and backslash aliases (known limit KL11)". It also removes every NFC non-ASCII name, uppercase-free punctuation (`.`, space, `~`, `+`, `@`) and dotted names such as `a.b`, `.git` and `...`.
  - KL11 names none of these. E21 itself lists `é/x` (NFC) as an accepted path. The constraint asks for exclusions "not more widely than needed".
- Reproduction: `scratch-L1/probe_classes.py`, output from the managed run stdout.log.
  ```
  library EMOJI range 0x1f600 0x1f64f 80
  '🌸' ['0x1f338'] ((), (), 'browse') generic
  '❤️' ['0x2764', '0xfe0f'] ((), (), 'browse') generic
  '🇰🇷' ['0x1f1f0', '0x1f1f7'] ((), (), 'browse') generic
  '👍🏽' ['0x1f44d', '0x1f3fd'] ((), (), 'browse') generic
  '👨‍👩‍👧' ['0x1f468', '0x200d', '0x1f469', '0x200d', '0x1f467'] ((), (), 'browse') generic
  …
  'é/x' NFC True   'café/x' NFC True   '한국/x' NFC True   'a.b/x' NFC True   '.git/x' NFC True
  'a b/x' NFC True '~/x' NFC True      '.../x' NFC True    'a./x' NFC True    'a:b/x' NFC False
  ```
  These inputs are in the row's class and the product gives the row's expected value on them (browse; `True` for a lexically valid name). So the library could generate them, and leaving them out is not needed for any known limit. The one exception is `a:b`: `_path` refuses it as a drive prefix, so a wider alphabet would also need `:` handled.
- All instances: the two above. I checked the other class statements: E1 CJK ranges, E3 Latin letters, E4 U+0021–U+007E, E9 "no NUL, `strip() != ''`", E12 suffix alphabet, E14 1..2**63-1, E17 fillers, E20 4,290–4,310 digits with only (4300, negative) filtered. Each of them matches its row.

## S04-RK-L1-7: the strategies for C2.1 and C1.6 express only one part of their catalog row

- Class: spec-intent / test-gap (Requirement 2 "one strategy for each applicable required row"; Objective "so that contract rows in these classes can be tested with generated input"). Severity: MINOR. Input: REAL. The real callers pass these inputs. No wrong product result was found.
- Instance 1, C2.1: `tests/edge_cases/composition.py:19-26`.
  - Catalog C2.1 is "Explicit filter plus derived scope: the explicit input still restricts the result". `explicit_with_derivable` generates explicit `text` only. With explicit text, `derive_scope` returns the controls unchanged and derives nothing (`src/smi_knowledge/queries/scope.py:153-154`), so no case has a derived scope.
  - The real explicit filters beside a derived question are platforms, publication window, captured window, `max_age_seconds` and limit. `src/smi_campaigns/store.py:388-390` and `src/smi_knowledge/graph/store.py:290-292` pass them. The library has no strategy for them, so a later contract row of that kind cannot name one.
  - Probe: a 100-example property over those five filters with the question `Aster skincare` passed on the product (`explicit filter failures []`). So the product is correct today, and the gap is in the library only.
- Instance 2, C1.6: `tests/edge_cases/text.py:61-63`.
  - The row is "One-character CJK term and a Korean particle after the term". `single_cjk_and_particle` generates a single character only. The particle part exists only as one fixed example in E6.
  - Probe: `Aster는`, `Aster가`, `Aster를`, `Aster의` and `Aster에서` all give `T`. `Aster에서` also gives the logical term `('에서',)`.
- Reproduction: `scratch-L1/probe_classes.py` sections P2 and P3 (output quoted above, from the same run as S04-RK-L1-6).
- All instances: the two above. Contract E9 and E6 approved these narrower inputs. The new point is that the library therefore does not express half of each catalog row, and Requirement 2 measures the library against the catalog row.

---

## Probes with no candidate

- AC2/AC9: the profile values, the storage directory and the `CLAUDE.md -> AGENTS.md` relative symlink match the code and tests.
- AC4: the key set and the 12-word reason match.
- E30: the full-suite log gives 4976 passed, which is S10-final 4791 + 185.
- AC1: one exact `==` pin, `hypothesis==6.170.15`, in `[dependency-groups].dev`. The uv.lock entry has upload time 2026-11-06, which is 23 days before the choice date. `sortedcontainers` was already locked.
- C3.2: `--bas=HEAD`, `--hea=HEAD` and `--rep=.` are refused with exit 2 and the fixed line. The guard has `allow_abbrev=False`, so the `=` form is covered too.
- The documented command `uv run --locked pytest <node id>` (without `python -m`) runs `tests/test_edge_cases_hostile.py::test_e21_hostile_paths`: 1 passed.
- E17: `index_terms` has no function-word filter, so the "terms not empty" assertion holds for every filler class.
- E24 pure part: the replacements in `test_e24_fixed_every_field_and_value` apply, because values that expect `None` would fail if no replacement was made.
- No health-check suppression, `@seed`, `--hypothesis-seed` or `.hypothesis/` usage is in the H4 files.
