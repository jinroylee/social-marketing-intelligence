# H4 round 1: accepted findings (binding corrections)

Tally: reviews/H4-r1/tally.txt. Reviewer: fallback (Claude Opus 5.5 high). Code head under review: 144bc91 (ticket base 829634d). Round 1 of at most 2 (harness lane): ALL accepted findings are corrected, including MINOR ones. The binding lines of each instruction are binding; lines marked non-binding are suggestions you may replace. Rejected: C3, C4, C5 (2 of 3 votes NOT REAL): do not change them. C7 and C8 went to the Answerer (decisions at the end).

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

## Answerer decisions (answers/H4-r1-ans-decisions.md; constraints H4-R1-C7 and H4-R1-C8)

### H4-R1-C7 — decision (a): no new strategies
- Binding: keep the C2.1 and C1.6 strategies as they are. Update contract rows E9 and E6 so that each states which part of its catalog row the strategy generates and which part the fixed examples cover. No code change for C7.

### H4-R1-C8 — decision (a): E29 checks only the H4 change
- Binding: a later ticket that mentions the library ("Hypothesis", "metamorphic") in any AGENTS.md or docs page must not fail the shared check. A comparison of the current head against 829634d does NOT meet this (a later addition is also absent at 829634d).
- Binding: the C4.4 absence check of the H4 range is a one-time check: run `git grep` for the H4 range once and record its output in the report (row E29 says so). The permanent test keeps only checks that stay true when later tickets add mentions (for example: the library section exists in docs/development.md and tests/edge_cases/AGENTS.md exists). Update row E29 to match.
- The Validator's C8 instruction below is superseded where it conflicts with these two lines (its pathspec `-- docs AGENTS.md` would still fail on a later docs mention). Its failing-test-first idea stays: a temporary repository with one added owner AGENTS.md line and one added docs line must give no violation.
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
