# H4 round 1: Validator vote (blind third voter)

role: validator · generation: a425d9dde99b4ea7a61de6df4d3ee556 · dispatch_id: H4-r1-validate

## Activation
```
pwd                       /Users/makinarocks/smi-h2/sources/validator/a425d9dde99b4ea7a61de6df4d3ee556/tree
git rev-parse HEAD        bff051d8ac9c8ad783642dd6f5daae1fedf5395c   (= pinned SHA)
git branch --show-current (empty: detached HEAD)
```
Product files equal 144bc91. I did not rerun the full suite. I ran all probes through
`dbtest_lock.sh --managed validator` from probe files in my session scratchpad. After the probes,
`git status --porcelain` printed 0 lines and no `.hypothesis/` directory existed.

Scope limits for every correction below, unless an item says otherwise: 0 changed lines under `src/`. No edit of a
protected file other than the two new `tests/edge_cases/` files. No product fix and no xfail (H4-Q4). Changes go only
in the new H4 files: `tests/edge_cases/*.py`, `tests/test_edge_cases_*.py` and the new section of `docs/development.md`.

Root causes: C1 and C2 have two separate mechanisms but change the same paragraph ("Reproduce a failing example"),
so they can land in one commit. Each other candidate has its own root cause.

---

## C1: the `@reproduce_failure` step does not work for H4 tests
**Vote: REAL, MINOR** (own_repro=true)
- Probe `test_v_c1_*.py`: `check` fails for n ≥ 50 through `edge_cases.run_property`.
  - No blob: `AssertionError: 50`, `You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AEEy') as a decorator on your test function`, `VPROBE calls=13`.
  - Blob on the pytest test function, as `docs/development.md:220` says: `hypothesis.errors.InvalidArgument: Using @reproduce_example on a test without @given is completely pointless.`
  - Blob on the `@given` function inside `run_property`: `VPROBE inner calls=1`, `AssertionError: 50`.
- Severity: AC7 requires the docs to state "how to reproduce a failing example". The documented step "add the blob
  as a decorator on the test function" misstates behaviour for all 50 `run_property` call sites. This is doc drift
  on a real developer path, so MINOR (REVIEW.md "doc drift that misstates behaviour"). AC7 itself does not fail,
  because the blob is printed.

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding, AC7): the section "Reproduce a failing example" gives a step that works for a test that uses
  `edge_cases.run_property`. It says that the blob goes on the inner `@given` function `property_test` in
  `tests/edge_cases/__init__.py` for a short time, and not on the pytest test function. Keep "Do not commit the
  decorator". Use ASD-STE100 wording.
- Non-binding alternative: give `run_property` an optional keyword that applies a given `reproduce_failure`
  blob. This changes the library interface, so the section and `tests/edge_cases/AGENTS.md` must also change.
- Failing test first: `tests/test_edge_cases_library.py::test_e26_reproduction_step_names_run_property`.
  - Input: `section_text()`.
  - Expected: the text after `### Reproduce a failing example` contains `run_property`, and does not contain
    `as a decorator on the test function`.
  - At head it fails, because the sentence at :220 is present.
- Scope: docs section and that one test. Do not change `test_e26_docs_section_items`; it still requires `@reproduce_failure`.

## C2: a node-ID rerun does not always generate the examples of the full run
**Vote: REAL, MINOR** (own_repro=true)
- I ran `test_e9_explicit_text_is_kept` with `--hypothesis-verbosity=verbose`, twice by node ID and twice in a
  `tests -k test_e9_explicit_text_is_kept` collection (`1 passed, 4975 deselected`).
  - The node-ID runs agree with each other, and the full-collection runs agree with each other (`alone==alone2 True full==full2 True`).
  - Between the two modes, the examples differ at `positions 2 [42, 82]`:
    `#42 alone: example='ActorContext'` / `full: example='-n'`, `#82 alone: example='Criterion'` / `full: example='.lock'`.
- Severity: `docs/development.md:210` says "each run generates the same examples", and `:220` says "the command runs
  the same examples again". This is false when the recorded check, which collects all of `tests/`, finds a failure.
  The input is real (the documented path), but rare: a failure must depend on the differing examples. So MINOR doc
  drift. Requirement 1 (the recorded run is repeatable) still holds: one command repeats exactly.
- Note for the coordinator: AC7 itself uses the same wording (`pytest <node id>` "runs the same examples again").
  The correction needs that AC7 sentence to change too. This is a contract edit, so the coordinator owns it.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding, AC7 and Requirement 5; the wording must be accurate):
  - The section says that the same command with the same collected test files generates the same examples.
  - It says that a node-ID run can generate different examples from the full check, because Hypothesis also draws
    values from constants of the loaded modules.
  - To get one failing example of the full check again, it says to use the printed blob (C1).
  - Non-binding: it can also say to run `uv run --locked python -m pytest tests -k <test name>`. Before you write this,
    verify that this command repeats the examples of the recorded check. I showed only that it repeats itself.
- Non-binding: do not turn off the constant provider through private Hypothesis internals. No public setting was checked.
- Failing test first: `tests/test_edge_cases_library.py::test_e26_reproduction_names_collection_limit`.
  - Input: `section_text()`.
  - Expected: it does not contain `each run generates the same examples` or `runs the same examples again and gets
    the same failure`, and it does contain a sentence about the collected test files.
  - At head it fails.
- Scope: docs section and that one test, plus the coordinator's AC7 wording change.

## C3: the PostgreSQL tamper test stores no row and checks only `isinstance(text, str)` for the `::text` read
**Vote: REAL, MINOR** (own_repro=true)
- `tests/test_edge_cases_database.py:57-58` sends a bare cast and asserts only `isinstance(text, str)`. A constant
  `'null'` read satisfies that assertion, so the hunter's mutant result follows from the code.
- My probe `test_v_c3_stored.py` stores all 78 tampered policies (6 fields × 13 values) in a jsonb column with SQL
  `INSERT`. It reads them back with `policy::text`, the product read form (`src/smi_ingestion/support/reader.py:205`),
  and gives the text to `readable_policy`.
  - Result: `VPROBE stored 78 mismatches [] errors []`. The product is right on the stored path.
  - `('1e400'::jsonb)::text` has length 401 (`10000…`). Each other value comes back unchanged (`VPROBE C3 <name> same`).
- Severity: binding H4-Q5 says "stores each tamper value with SQL and checks what the database read returns", and
  H4-R0-4 says "every other tamper value keeps one exact expected result". Approved row E24 says only "returns a
  string". The new evidence is that the row's check cannot fail. This is a test gap on a real read path, with no
  wrong product result, so MINOR.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding, H4-Q5, H4-R0-4, catalog C3.7). Keep the one parametrized test `test_e24_postgresql_tamper_values`.
  - For each tamper value in `hostile.TAMPER_VALUES`, store it with SQL: `CREATE TEMP TABLE` with a jsonb column in
    the `stack` connection, then `INSERT … %s::jsonb`. No migration.
  - Do this for each field in `hostile.POLICY_FIELDS`, with the same tampered policy text that
    `test_e24_fixed_every_field_and_value` builds.
  - Read back with `<column>::text`, and assert `readable_policy(text)` against the `READABLE` set of
    `tests/test_edge_cases_hostile.py`: a `SourcePolicy` for the readable pairs, and `None` for each other pair.
  - For the value-level `(%s::jsonb)::text` read, replace `isinstance(text, str)` with an exact literal: the input
    text, except `float_1e400`, which gives `'1' + '0' * 400` (values I observed at head).
  - Keep the existing jsonb decode branches unchanged.
- Failing test first: in that test, the exact `::text` assertion plus the stored `readable_policy` assertion.
  - Show that it fails against the constant-`'null'` read (the hunter's mutant), for example as a local copy before commit.
  - At head it passes, because the product is correct.
- Scope: `tests/test_edge_cases_database.py` only. Run it through the managed wrapper.

## C4: the E16 near-miss does not control the E16 claim
**Vote: REAL, MINOR** (own_repro=true)
- `explicit_limit_read` (`tests/test_edge_cases_composition.py:203-206`) always checks the E16 claim with the
  hard-coded `product_controls`. Only `limit_bound(build, …)` uses the implementation argument.
- Probe `test_v_c4`: with the E16 lines removed, `run_property(around_bound(), e16_removed, clamps_limit)` still
  raises `AssertionError` (`VPROBE C4 near miss raises with and without the E16 lines`).
- Severity: AC6 requires "the same property, applied … to a named wrong implementation, raises AssertionError". The
  E16 property is never applied to a wrong implementation of the E16 claim (catalog C2.7: "every calculation reads
  the explicit value"). The input is a synthetic mutant, so MINOR at most.

**CORRECTION INSTRUCTION (C4)**
- Behaviour (binding, AC6, E16, C2.7):
  - `test_e16_explicit_limit_is_read` passes the derive path as the implementation:
    `lambda limit: product_controls(QueryScope(limit=limit))`, checked by `limit_bound`, or by an E16 check whose
    assertion message names `e16`.
  - The near-miss uses a named wrong implementation `ignores_explicit_limit(limit)`. It calls `QueryScope(limit=limit)`
    (so refusals still happen), then returns `derive_scope(question=QUESTION, catalog_contexts=(ASTER,))`. That gives
    the default limit 100.
- Failing test first: `test_e16_near_miss_ignored_explicit_limit`.
  - Input: `composition.around_bound()`, implementation `ignores_explicit_limit`.
  - Expected: `pytest.raises(AssertionError, match='e16')`, which needs a message on the E16 equality.
  - With the current `explicit_limit_read`, the `match` fails, because the failure comes only from `limit_bound`.
- Scope: `tests/test_edge_cases_composition.py`. Keep `test_e13_*` unchanged.

## C5: E10 cannot detect a cap applied before the overlong-run and single-CJK filters
**Vote: REAL, MINOR** (own_repro=true)
- Probe `test_v_c5`. `cap_before_overlong` removes function words, sorts, caps at 64, and only then drops runs
  longer than 256 and `가`.
  - With it, `run_property(capped_filtered_terms(), filter_then_cap, cap_before_overlong)` passes.
  - On 70 `w` words + `'a'*257` + the fillers, the product gives 64 terms and the wrong order gives 63:
    `VPROBE C5 E10 property PASSED for cap-before-overlong; … product 64 wrong 63`.
- Cause: `scope.py:83-93` sorts the runs, and `'y'*257` and `가` sort after every `w…` word.
- Severity: E10 states "filter then cap" for a question that has the overlong run and `가` as filtered runs, but a
  wrong order of those two filters passes. The wrong implementation is synthetic, and the product is right, so MINOR.
  Constraint H4-R0-3 ("both orders with the word filter") is met for the function words.

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding, E10 rule "filter then cap"; the added inputs go beyond the row's listed input, so the
  coordinator must accept them):
  - Add a fixed instance: 70 `w` words, `'a'*257` (sorts before `w`) and the other fillers.
  - Expected: `logical_terms == tuple(sorted(words)[:64])`, and `'derived_overlong_runs_omitted' in diagnostics`.
  - The cap-then-filter count for that instance is 58. `assert_cap_after_filter` returns it; state it as a literal.
- Non-binding: a CJK case, because a single CJK run never sorts before ASCII words. It needs kept terms that sort
  after `가` (for example multi-syllable Hangul words) beside the single run `가`.
- Failing test first: `test_e10_near_miss_cap_before_overlong`.
  - Input: the fixed instance above, implementation `cap_before_overlong` (cap after the function words, before the
    length and single-CJK filters).
  - Expected: `AssertionError`.
  - The same near-miss on the current generated E10 inputs does not raise (my probe).
- Scope: `tests/test_edge_cases_composition.py`. Optional: `composition.py` (a new constant). Keep `FILLER_RUNS` as E10 states it.

## C6: two strategies are narrower than their stated class, and the limit is not stated
**Vote: REAL, MINOR** (own_repro=true)
- `text.EMOJI` covers only `0x1f600 0x1f64f 80`. For 🌸, ❤️ (U+2764 U+FE0F), 🇰🇷, 👍🏽, the ZWJ family 👨‍👩‍👧 and 🦄,
  the product gives `browse ()` (product correct), and none of them is in `EMOJI`.
- `NAME_ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789-_'`. `_path` gives True for `é/x`, `café/x`, `한국/x`,
  `a.b/x`, `.git/x`, `a b/x`, `~/x`, `a+b/x` and `a@b/x`. The generator never makes these, and KL11 names none of them.
- Severity: H4-R0-1 says "keep each strategy to the character class that its catalog row names and state that limit
  in the row". H4-R0-2 says to exclude inputs "with the reason stated". Row E7 states a wider class than the
  strategy generates, and E21 states no reason for the extra exclusions. The inputs are real, but the product result
  is correct, so this is test-gap and doc drift: MINOR.

**CORRECTION INSTRUCTION (C6)**
- Behaviour (binding, H4-R0-1, H4-R0-2):
  - Either widen the strategies to the stated class, or state the actual limit in the strategy docstring and the
    `EMOJI` and `NAME_ALPHABET` comments. The coordinator updates rows E7 and E21 to match.
  - In both cases, give each rare input found a fixed-example test with the value the code gives now (H4-R0-1).
    - E7: `derive_scope(question=e)` for 🌸, ❤️, 🇰🇷, 👍🏽 and 👨‍👩‍👧 gives `selection_mode == 'browse'` and `logical_terms == ()`.
    - E21: `_path(p)` is True for `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x` and `~/x`.
  - Verify any other value at head before you assert it. I did not check the hunter's `.../x`, `a./x` and `a:b/x`.
- Failing test first: none exists for a stated limit. The new fixed-example tests pin the current values and pass at head.
- Scope: `tests/edge_cases/text.py`, `tests/edge_cases/hostile.py`, `tests/test_edge_cases_text.py`, `tests/test_edge_cases_hostile.py`.

## C7: the strategies for C2.1 and C1.6 express only part of their catalog row
**Vote: PRODUCT DECISION, MINOR** (own_repro=true)
- Confirmed facts:
  - `explicit_with_derivable()` returns `explicit_text()` only.
  - With explicit text, `derive_scope` returns the controls (`scope.py:154-155`): `VPROBE C7 explicit text () () zzz`.
  - `single_cjk_and_particle` generates one character only.
  - For particles, `Aster는/가/를/의` give `T` and `()`, and `Aster에서` gives `T` and `('에서',)`. The product is right.
- Why a decision: approved rows E9 and E6 state exactly these narrower inputs, and the code matches them.
  - Reading A: Requirement 2 ("one strategy for each applicable required row") means that the strategy generates every
    part of the catalog row. Then the contract rows are too narrow.
  - Reading B: a strategy plus the approved fixed examples, as in contract rows E6 and E9, is enough.
  - The spec defines only fully not-applicable rows, not partial expression. The answer depends on intent, not correctness.

**CORRECTION INSTRUCTION (C7, if Reading A is accepted)**
- Behaviour:
  - C2.1: add a strategy of explicit non-text controls that real callers pass beside a derivable question. These are
    `QueryScope` fields `platforms`, `publication_from`/`publication_to`, `captured_from`/`captured_to`,
    `max_age_seconds` and `limit`.
  - Property: with question `Aster skincare`, each set field of the result equals the control, and `derived_targets == T`.
  - Near-miss: an implementation that derives and drops the controls.
  - C1.6: generate `Aster` + a particle from a stated list. The expected per particle comes from the row, for example
    `derived_targets == T`. Give `에서` its own fixed example (`logical_terms == ('에서',)`).
- Failing test first: the near-miss controls, as `pytest.raises(AssertionError)`.
- Scope: `composition.py`, `text.py` and their test files. The coordinator amends E6 and E9.

## C8: the E29 test is a permanent ban that is wider than the contract pathspec
**Vote: PRODUCT DECISION, MINOR** (own_repro=true)
- `git grep -l -i -E "hypothesis|metamorphic" -- docs '*AGENTS.md'` → `docs/development.md`, `tests/edge_cases/AGENTS.md`.
  `git ls-files '*AGENTS.md' | wc -l` → 45. So the test watches all 45 files.
- The contract pathspec `-- docs AGENTS.md` matches only the root `AGENTS.md`. With it, the row's own expected hit
  `tests/edge_cases/AGENTS.md` can never appear. The row is internally inconsistent, and the test resolved that by
  widening the pathspec.
- No file in the tree triggers the ban today, so the input is synthetic: MINOR at most.
- Two readings:
  - Reading A: E29 is the one-time C4.4 absence check of the H4 range. Then it must not be a permanent ban on later tickets.
  - Reading B: a lasting invariant ("only the library section and its AGENTS.md mention Hypothesis") is intended.
  - The contract does not say which.

**CORRECTION INSTRUCTION (C8, if Reading A is accepted)**
- Behaviour:
  - Binding: limit the pathspec to the contract: `-- docs AGENTS.md`, plus `tests/edge_cases/AGENTS.md` by name.
  - Non-binding: scope the check to the H4 range (hits at head that are absent at `829634d`), so that later tickets
    can mention the library.
- Failing test first: `test_e29_owner_agents_mention_is_outside_scope`.
  - Input: a temporary git repository with copies of `docs/development.md`, `tests/edge_cases/AGENTS.md` and one owner
    `AGENTS.md` with an added "Hypothesis" line.
  - Expected: the E29 check reports no violation.
  - At head it fails with `AssertionError: (<owner AGENTS.md>, <line>)`.
- Scope: `tests/test_edge_cases_library.py` only.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
```
