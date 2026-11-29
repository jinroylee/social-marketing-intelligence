# H4 round 1 correction report

Goal: correct every accepted H4 round 1 finding (H4-R1-C1, C2, C6, C7, C8), so that the strategy library, its docs and its contract state accurate behaviour. Rejected findings C3, C4 and C5 are unchanged.

Result: all five findings are corrected.
- Code head: `389a9fa`.
- `src/` has 0 changed lines.
- No test, helper or fixture of base `829634d` changed.
- The only protected paths are still `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md`. `AGENTS.md` has one changed rule line, for C6.
- No `.hypothesis/` directory appeared at any time.

Inputs:
- `reviews/H4-r1/accepted.md` and `reviews/H4-constraints.md` (now with H4-R1-C7 and H4-R1-C8), copied from the control checkout in `c381b7d`;
- the DECISION and RULE lines of `answers/H4-r1-ans-decisions.md`.

## Commits

| SHA | Message |
| --- | --- |
| c381b7d | chore(scratch): H4 round 1 accepted findings and updated constraints |
| aec3eb7 | test(H4): failing regression for H4-R1-C1 |
| 12c9ab3 | docs(H4): H4-R1-C1 put the reproduce_failure blob on the run_property given function |
| 051ee62 | test(H4): failing regression for H4-R1-C2 |
| 3425fdf | docs(H4): H4-R1-C2 state that examples repeat for the same collected test files (with the AC7 contract edit) |
| 6a9d8fd | fix(H4): H4-R1-C6 state the generated emoji and path-name classes and pin rare inputs (with the E7 and E21 contract edits) |
| f2e54bc | chore(scratch): H4-R1-C7 rows E6 and E9 state the generated and the fixed parts |
| ee1691e | test(H4): failing regression for H4-R1-C8 |
| 389a9fa | fix(H4): H4-R1-C8 keep only lasting E29 checks; the H4 range check is one-time (with the E29 contract edit) |

## Per finding

### H4-R1-C1: the `@reproduce_failure` step

- **Test commit `aec3eb7`.** It adds `test_e26_reproduction_step_names_run_property`. The test reads the text after `### Reproduce a failing example`. That text must contain `run_property` and must not contain `as a decorator on the test function`.
- **Fails at `aec3eb7`:**

  ```
  E       AssertionError: assert 'run_property' in '### Reproduce a failing example\n\nRun the failing test again with its pytest node ID. ...'
  FAILED tests/test_edge_cases_library.py::test_e26_reproduction_step_names_run_property
  1 failed in 0.21s
  ```

- **Fix commit `12c9ab3`.** The section now says the following:
  - for a test that uses `edge_cases.run_property`, the `@given` function is the inner function `property_test` in `tests/edge_cases/__init__.py`;
  - put the blob on `property_test` for a short time, and run only the failing node ID;
  - do not put the blob on the pytest test function, because Hypothesis refuses a blob on a function without `@given`;
  - do not commit the decorator.

  `test_e26_docs_section_items` is unchanged and still requires `@reproduce_failure`.
- **Passes after the fix:** `test_edge_cases_library.py` gives 12 passed.
- **The documented step works.** I checked it in a scratch probe outside the repository:
  - The probe check fails for n ≥ 50. Without a blob it printed `PROBE calls=20`, `AssertionError: 50` and the blob `@reproduce_failure('6.170.15', b'AEEy')`.
  - With that blob on `property_test` for a short time it printed `PROBE calls=1` and `AssertionError: 50`.
  - `tests/edge_cases/__init__.py` was then restored with no diff, and nothing was committed.
- **Response:** corrected as instructed, with the binding behaviour. The non-binding keyword alternative was not used, so the library interface is unchanged.

### H4-R1-C2: node-ID runs and the examples of the full check

- **Test commit `051ee62`.** It adds `test_e26_reproduction_names_collection_limit`. The section must not contain `each run generates the same examples` or `runs the same examples again and gets the same failure`. It must contain `same collected test files`.
- **Fails at `051ee62`:**

  ```
  E       AssertionError: assert 'each run ge...ame examples' not in '## Hypothes...decorator.\n'
  FAILED tests/test_edge_cases_library.py::test_e26_reproduction_names_collection_limit
  1 failed in 0.21s
  ```

- **Fix commit `3425fdf`.** The section now says the following:
  - with `derandomize=True`, the same command with the same collected test files generates the same examples, so the recorded run is repeatable;
  - Hypothesis also draws values from constants of the loaded modules;
  - so a run that collects different test files, for example a run of one node ID, can generate different examples from the full check;
  - in the reproduction step: "This command repeats the examples of an earlier run of the same command. It can generate different examples from the full check, because it collects fewer test files. To get one failing example of the full check again, use the blob that the failure prints."

  The non-binding `tests -k` command was not added, because I did not verify that it repeats the examples of the recorded check. No private Hypothesis setting was used.
- **Contract edit (AC7):** "the same command with the same collected test files repeats its examples. A node-ID run (`uv run --locked pytest <node id>`) can generate different examples from the full check. A failure prints a `@reproduce_failure` blob. For a test that uses `edge_cases.run_property`, the blob goes for a short time on the inner `@given` function `property_test`, not on the pytest test function."
- **Passes after the fix:** `test_edge_cases_library.py` gives 13 passed, and `tools/check_docs.py` passes.
- **Response:** corrected as instructed. The AC7 sentence changed in the same commit.

### H4-R1-C6: the stated limits of the emoji and path-name classes

- **Test commit:** none. As the instruction says, no failing test exists for a stated limit. The new fixed-example tests pin the current values and pass at head.
- **Values checked at head before they were asserted:**
  - `derive_scope(question=e)` gives `browse`, `logical_terms == ()`, `derived_targets == ()` and the generic diagnostic for each of 🌸, ❤️ (U+2764 U+FE0F), 🇰🇷, 👍🏽 and 👨‍👩‍👧. 🦄 gives the same, but it is not asserted.
  - `_path(p)` is `True` for `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x` and `~/x`, and also for `a+b/x` and `a@b/x`, which are not asserted.
  - Every value matches the documented behaviour of its row, so there is no new known limit.
- **Fix commit `6a9d8fd`. I chose to state the limits, not to widen the strategies:**
  - `text.EMOJI` comment and `empty_like_text` docstring: the generated emoji are single code points of U+1F600–U+1F64F only. Other emoji, variation sequences, flags, skin-tone modifiers and ZWJ sequences are not generated, and row E7 covers them with fixed examples.
  - `hostile.NAME_ALPHABET` comment and `hostile_paths` docstring: generated valid names use `a`–`z`, `0`–`9`, `-` and `_` only. Other valid names (non-ASCII letters, `.`, a space, `~`, `+`, `@`) are not generated, so that `valid` stays a simple rule. Row E21 covers them with fixed examples.
  - New tests: `test_e7_fixed_emoji_outside_generated_block` (5 cases) and `test_e21_fixed_names_outside_generated_alphabet` (6 cases). All 11 pass.
  - `tests/edge_cases/AGENTS.md`: the rule line now says to state the exact generated class, also when it is narrower than the catalog class, and to name each input that is not generated with its known limit or reason.
- **Contract edits:**
  - Row E7 states the Emoticons-block class, the inputs that are not generated and the 5 new fixed examples with their values.
  - Row E21 states the generated name alphabet, the names that are not generated and the 6 new fixed examples (`True`).
  - No row was added, so the contract still has 40 rows.
- **Response:** corrected. I stated the limits and pinned every listed rare input.

### H4-R1-C7: contract wording for E6 and E9 (Answerer decision a)

- **Commit `f2e54bc`, contract only. No code change, as the decision says.**
  - **E6:** the generated part is the one-character CJK term (one Hangul syllable or one CJK unified ideograph). The fixed part is the Korean particle after the term (`Aster는 좋아`), plus `가`.
  - **E9:** the generated part is the explicit filter text `t`. The fixed part is the derived scope: the question `Aster skincare` with `aster`, which derives `T` without the control. The whitespace control and the KL7 fixed values follow. The fourth KL7 value is now written `' '`.
- **Response:** applied as decided. The strategies are unchanged.

### H4-R1-C8: E29 checks only the H4 change (Answerer decision a; coordinator binding lines)

- **Test commit `ee1691e`.**
  - The round 1 E29 check moves, with the same behaviour, into `e29_violations(root)`. `section_text` takes a `root`.
  - A new test, `test_e29_owner_agents_mention_is_outside_scope`, builds a temporary git repository (`h1_support.Repo`) with copies of `docs/development.md` and `tests/edge_cases/AGENTS.md`. It adds an owner `src/owner/AGENTS.md` with a "Hypothesis" line and `docs/owner.md` with a "metamorphic" line. The test expects no violation.
- **Fails at `ee1691e`:**

  ```
  E       AssertionError: assert [('docs/owner...GENTS.md', 2)] == []
  E         Left contains 2 more items, first extra item: ('docs/owner.md', 1)
  1 failed, 13 passed in 0.62s
  ```

- **Fix commit `389a9fa`.**
  - `e29_violations(root)` now keeps only lasting checks: `docs/development.md` has the section `## Hypothesis strategy library`, and `tests/edge_cases/AGENTS.md` exists.
  - `test_e29_library_section_and_instructions_exist` (in place of the round 1 range test) asserts no missing item at `ROOT`.
  - The owner-mention test passes.
  - A new control, `test_e29_missing_section_and_instructions_are_reported`, shows that a repository without the section and the file gives both items.
  - The imports `re`, `shutil` and `subprocess` are no longer used, so I removed them.
  - The Validator's pathspec instruction was not applied, because the coordinator's binding lines supersede it.
- **Passes after the fix:** `test_edge_cases_library.py` gives 15 passed.
- **One-time range check (row E29), run on 2026-11-29 at the code head:**

  ```
  git grep -n -i 'hypothesis\|property-based\|property based\|generated input\|metamorphic' <rev> -- docs '*AGENTS.md'
  == 829634ddf9f133b77cea809ab2fc6b8ea54e8172
  exit=1   (no hit)
  == 389a9fa2d4a23346611ec6a91d71a5c410ad4720
  docs/development.md:179:## Hypothesis strategy library
  docs/development.md:181:The shared Hypothesis strategy library is in `tests/edge_cases/`. It gives generated i…
  docs/development.md:188:- `edge_cases.metamorphic`: `assert_never_adds` (C2 row 3) and `assert_cap_after_filte…
  docs/development.md:195:In the Input column of a contract row, write the catalog row ID and the strategy name …
  docs/development.md:201:Importing `edge_cases` registers and loads the Hypothesis profile `smi-check`. The pro…
  docs/development.md:210:With `derandomize=True`, the same command with the same collected test files generates…
  docs/development.md:220:This command repeats the examples of an earlier run of the same command. It can genera…
  tests/edge_cases/AGENTS.md:3:This directory owns the shared Hypothesis strategies and metamorphic helpers for …
  tests/edge_cases/AGENTS.md:5:Interface: `CATALOG_ROWS` and `NotApplicable` in `__init__.py`, `run_property`, t…
  tests/edge_cases/AGENTS.md:13:- Keep the six profile values. Do not add a Hypothesis setting in `conftest.py` …
  exit=0
  ```

  The section spans lines 179–221, from its heading to the line before `## Validated pilot configuration` at 222. Every head hit is in the section or in `tests/edge_cases/AGENTS.md`.
- **Contract edit (E29):** the row now names the one-time range check, recorded in this report, and the lasting test `e29_violations`. It states that a later mention of the library elsewhere is not a violation.
- **Response:** corrected as decided.

## Contract edits (contracts/H4-contract.md)

The AC and row numbering is unchanged, and there are still 40 rows.

- AC7, the reproduction item (C1, C2).
- E6 and E9 (C7).
- E7 and E21 (C6).
- E29 (C8).

## Checks at the code head 389a9fa

- **`uv run --locked python tools/check.py --static --base 829634d…`:** the guard printed only `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md` PROTECTED_CHANGE and exited 1. The check stops at the guard, so I ran the later static stages one by one, with the commands of `tools/check.py`:

  | Stage | Result |
  | --- | --- |
  | lint | ruff: All checks passed |
  | types | `types_command`: mypy 2.4.1: 0 changed Python files, exit 0 |
  | imports | 11 kept, 0 broken |
  | docs | links, ERD, symlinks and freshness passed |
  | client_catalog | 117 keys in EN/KO, 121 references checked |
  | extra (not part of the check) | `mypy tests/edge_cases`: no issues in 6 files |

- **H4 test files**, all five through the managed wrapper (run implementor-20261129160043-68551): 200 passed in 11.36 s. That is the 185 from round 1 plus 15 new tests:
  - 2 docs tests (C1, C2);
  - 5 emoji and 6 path fixed examples (C6);
  - 2 E29 tests (C8). The round 1 E29 test was replaced, not added.
- After each run, `git status --porcelain` was empty and no `.hypothesis/` directory existed.

## Recorder

- **Command:** `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 829634ddf9f133b77cea809ab2fc6b8ea54e8172 --label H4-r1-fix`.
- **Run id:** implementor-20261129160105-68845. The wrapper exited 1.
- **Record:** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/389a9fa2d4a2-1795935667517118000-2af636ec6e494271b114e21de721faaa.json`.
- **Record values:**
  - `CHECK_FAILED`;
  - `exit_code` 1, `valid` true, `label` H4-r1-fix;
  - `sha` 389a9fa2d4a23346611ec6a91d71a5c410ad4720;
  - `source_unchanged` true;
  - python and node `not_run`;
  - `duration_s` 1.42.
- **Diagnostics:** the log has exactly 3 lines: the comparison line and PROTECTED_CHANGE for `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md`.

## Full serial suite

Each stage ran once at code head 389a9fa (HEAD 389a9fa), through `dbtest_lock.sh --managed implementor`, one at a time. The commands are the same as in H4-fullrun.

| Stage | Run id | Command | Result | Duration |
| --- | --- | --- | --- | --- |
| python | implementor-20261129160121-69269 | `uv run --locked python <scratch>/h4_python_stage.py 829634ddf9f133b77cea809ab2fc6b8ea54e8172`: the `tools.check.pytest_command` (`-p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov --cov-report=xml:<tmp>`) from the worktree root, with `SMI_CHECK_BASE`, and `MYPY_CACHE_DIR` and `COVERAGE_FILE` in a temporary directory | 4991 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected; exit 0 | pytest 2999.09 s (0:49:59); wrapper wall time 3002 s |
| node | implementor-20261129165142-72398 | `node --test` with the 5 sorted `tests/client/*.test.mjs` files | 68 tests, 68 pass, 0 fail, 0 cancelled, 0 skipped; exit 0 | 113.66 ms |

4991 = 4,791 (S10-final) + 200 (H4).

After each stage, no `.hypothesis/` directory existed in the worktree, and `git status --porcelain` was empty. No timing test failed, so there was no rerun.

## Lessons applied

- **IMPLEM-001.** The round 1 reproductions still pass at the new head: all 185 round 1 H4 tests are in the 200 that pass.
- **IMPLEM-003.** The full run used the python-stage command and the variables of `tools/check.py`.
- **IMPLEM-007.** The documented reproduction step ran for real in a probe before the docs stated it.
- **IMPLEM-014.** Each docs sentence that states the corrected behaviour changed in the same commit as its test fix. `tools/check_docs.py` ran, and `git status` was clean afterwards.
- **IMPLEM-017.** Each corrected row names its test.
