# H4 round 1 correction summary (neutral)

Ticket H4. Base `829634ddf9f133b77cea809ab2fc6b8ea54e8172`. Code head `389a9fa2d4a23346611ec6a91d71a5c410ad4720`. Findings corrected: H4-R1-C1, C2, C6, C7 and C8. Unchanged: C3, C4 and C5.

## Files

- `docs/development.md`, section "Hypothesis strategy library":
  - the profile paragraph and the reproduction subsection (C1, C2).
- `tests/edge_cases/text.py`:
  - the `EMOJI` comment and the `empty_like_text` docstring (C6).
- `tests/edge_cases/hostile.py`:
  - the `NAME_ALPHABET` comment and the `hostile_paths` docstring (C6).
- `tests/edge_cases/AGENTS.md`:
  - one rule line about the stated generated class (C6).
- `tests/test_edge_cases_text.py`:
  - new `test_e7_fixed_emoji_outside_generated_block` (C6).
- `tests/test_edge_cases_hostile.py`:
  - new `test_e21_fixed_names_outside_generated_alphabet` (C6).
- `tests/test_edge_cases_library.py`:
  - new `test_e26_reproduction_step_names_run_property` (C1);
  - new `test_e26_reproduction_names_collection_limit` (C2);
  - `e29_violations` and its three tests (C8).
- `.scratch/pilot-roadmap/contracts/H4-contract.md`:
  - AC7 (C1, C2), E6 and E9 (C7), E7 and E21 (C6), E29 (C8).
- `.scratch/pilot-roadmap/reviews/H4-constraints.md`:
  - adds the H4-R1-C7 and H4-R1-C8 lines.
- `.scratch/pilot-roadmap/reviews/H4-r1/accepted.md`:
  - copy of the accepted findings.
- `src/`: no change.

## Behaviour

- The docs say:
  - the same command with the same collected test files generates the same examples;
  - a run that collects different test files can generate different examples from the full check;
  - the printed `@reproduce_failure` blob goes, for a short time, on the inner `@given` function `property_test` of `edge_cases.run_property`, not on the pytest test function.
- `empty_like_text` generates emoji of U+1F600–U+1F64F only, as before. The docstring and comment now state this.
- `hostile_paths` generates valid names of `a`–`z`, `0`–`9`, `-` and `_` only, as before. The docstring and comment now state this.
- `e29_violations(root)` returns the missing lasting items:
  - the `docs/development.md` section `## Hypothesis strategy library`;
  - the file `tests/edge_cases/AGENTS.md`.
- The H4 range `git grep` check ran once. Its output is in `implementor/H4-r1-fix-report.md`:
  - no hit at `829634d`;
  - at `389a9fa`, hits only in `docs/development.md` lines 179–221 and `tests/edge_cases/AGENTS.md`.

## Tests

- 15 new H4 tests; the round 1 E29 test was replaced:
  - `test_e7_fixed_emoji_outside_generated_block`: 🌸, ❤️, 🇰🇷, 👍🏽, 👨‍👩‍👧 give `browse` and `()`.
  - `test_e21_fixed_names_outside_generated_alphabet`: `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x`, `~/x` give `True`.
  - The two `test_e26_reproduction_*` tests.
  - `test_e29_library_section_and_instructions_exist`, `test_e29_owner_agents_mention_is_outside_scope` and `test_e29_missing_section_and_instructions_are_reported`.
- H4 test files through the managed wrapper: 200 passed.
- Recorder `--label H4-r1-fix`:
  - record `389a9fa2d4a2-1795935667517118000-2af636ec6e494271b114e21de721faaa.json`;
  - exit 1, `valid` true, python and node `not_run`;
  - diagnostics: PROTECTED_CHANGE for `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md` only.
- Full serial python stage:
  - 4991 passed, 0 failed, 0 errors, 0 skipped, in 2999.09 s.
- Node stage:
  - 68 pass, 0 fail.
- After each run: no `.hypothesis/` directory, and `git status --porcelain` empty.
