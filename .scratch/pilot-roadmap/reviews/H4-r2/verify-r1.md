# H4 round 2: verification of the round 1 corrections

Verifier: independent, fresh. Review head `cecdeafc2e7e3a861c76311a7e3079a1fe6f8a7c`. Code head `389a9fa2d4a23346611ec6a91d71a5c410ad4720`. Round 1 head `144bc91`. Base `829634d`.
`git diff cecdeaf 389a9fa -- src tests tools docs pyproject.toml uv.lock` is empty, so the file:line references below are the same at the review head and at the code head.
Probe files and logs: `OUT/work-verify/` (`OUT` = `/Users/makinarocks/smi-h2/outputs/review/3f76ce3b72a24b7bbc031690aa64e578/dispatches/H4-r2-review`). Each python or pytest command ran through `dbtest_lock.sh --managed review --`, one at a time, through `OUT/work-verify/run.sh <label> <command>`.

Baseline at the review head (run `review-20261129170545-97750`):
`uv run --locked python -m pytest tests/test_edge_cases_library.py tests/test_edge_cases_text.py tests/test_edge_cases_composition.py tests/test_edge_cases_hostile.py tests/test_edge_cases_database.py -q` gives `200 passed in 14.00s`.

---

## C1: the `@reproduce_failure` step for `run_property` tests (MINOR in round 1)

**Verdict: FIXED**

Binding lines checked:
- The section "Reproduce a failing example" gives a step that works for a test that uses `edge_cases.run_property`.
- The blob goes on the inner `@given` function `property_test` for a short time, not on the pytest test function.
- The section keeps "Do not commit the decorator".
- The failing test comes first.

Evidence:
- `docs/development.md:220` now says: "For a test that uses `edge_cases.run_property`, the `@given` function is the inner function `property_test` in `tests/edge_cases/__init__.py`. To run only the failing example, put the blob as a decorator on `property_test` for a short time, and run only the failing node ID. Do not put the blob on the pytest test function, because Hypothesis refuses a blob on a function without `@given`. Do not commit the decorator."
- The old sentence "add the blob as a decorator on the test function" is gone. `property_test` is at `tests/edge_cases/__init__.py:49-52`.
- Test `tests/test_edge_cases_library.py:124-127` (`test_e26_reproduction_step_names_run_property`) asserts `'run_property' in text` and `'as a decorator on the test function' not in text`. It passes at head.
- Failing test first: the test was added in `aec3eb7`. At `aec3eb7`, `git show aec3eb7:docs/development.md | grep -c 'as a decorator on the test function'` gives `1`, so the test fails there. At `12c9ab3` the count is `0`.
- `test_e26_docs_section_items` is unchanged. It still requires `@reproduce_failure` (`tests/test_edge_cases_library.py:106-110`).
- All instances: no test function calls `run_property` more than once. An awk count over the four `tests/test_edge_cases_*.py` files found no function with 2 or more calls. So with the blob on the shared `property_test`, "run only the failing node ID" runs that one property only. This applies to all 51 call sites (18 composition, 16 hostile, 1 library, 16 text).

Reproduction of the documented step. The probe is `OUT/work-verify/c1/probe/test_v_c1.py`. It uses the real E6 check `single_cjk_insufficient`, the real strategy `text.single_cjk_and_particle()` and the real `run_property` from `tests/edge_cases`, with a wrong implementation:
- R1, the full-check stand-in. It collects `test_v_c1.py` and `test_v_other.py` (`OUT/work-verify/R1_full_like.stdout.log`):
  `VPROBE test_magic calls=29 last='쇷' hex=0xc1f7`, `AssertionError: 쇷`, `You can reproduce this test case by temporarily adding @reproduce_failure('6.170.15', b'AEEAQwDB9w==') as a decorator on your test function`.
- R3, the documented step. The blob is on `property_test` in a copy of `tests/edge_cases` (`OUT/work-verify/c1/lib_blob/tests/edge_cases/__init__.py`; the diff against the tree is only the import and `@reproduce_failure('6.170.15', b'AEEAQwDB9w==')` above `@given(strategy)`). The run is node ID `test_v_c1.py::test_magic` (`R3_node_blob.stdout.log`):
  `Failing test case: property_test(example='쇷')`, `VPROBE test_magic calls=1 last='쇷' hex=0xc1f7`, `E AssertionError: 쇷`, `1 failed`.
  So the step reproduces the failure exactly: 1 call, with the same falsifying example.
- R4, the step that the docs now forbid: the blob on the pytest test function (`R4_outer_blob.stdout.log`):
  `E hypothesis.errors.InvalidArgument: Using `@reproduce_example` on a test without `@given` is completely pointless.`, `1 failed`. This agrees with the "Do not put the blob on the pytest test function" sentence.

## C2: a node-ID rerun can generate examples that differ from the full check (MINOR in round 1)

**Verdict: FIXED**

Binding lines checked:
- The docs say that the same command with the same collected test files generates the same examples.
- They say that a node-ID run can generate different examples, because Hypothesis also draws values from constants of the loaded modules.
- They say to use the printed blob to get one failing example of the full check again.
- The AC7 wording changes.
- The failing test comes first.

Evidence:
- `docs/development.md:210`: "the same command with the same collected test files generates the same examples, so the recorded run is repeatable. Hypothesis also draws values from constants of the loaded modules. Thus a run that collects different test files, for example a run of one node ID, can generate different examples from the full check."
- `docs/development.md:220`: "This command repeats the examples of an earlier run of the same command. It can generate different examples from the full check, because it collects fewer test files. To get one failing example of the full check again, use the blob that the failure prints."
- The phrases `each run generates the same examples` and `runs the same examples again and gets the same failure` are gone from the section.
- The non-binding `-k` command was not added, so no unverified claim was added.
- Contract AC7 (`.scratch/pilot-roadmap/contracts/H4-contract.md:44`) has the new wording (commit `3425fdf`).
- Test `tests/test_edge_cases_library.py:130-134` (`test_e26_reproduction_names_collection_limit`) passes at head. Failing test first: at `051ee62`, the docs still have both old phrases (`grep -c` gives `2`) and do not have `same collected test files` (`0`). At `3425fdf` the counts are `0` and `1`.
- Mechanism check: in the installed Hypothesis 6.170.15, `hypothesis/internal/conjecture/providers.py:325-380` (`_get_local_constants`) collects constants from new modules in `sys.modules` that are local. Per `constants_ast.py:260-290`, "local" excludes site-packages, the standard library and test files (`test`/`tests` path parts, `test_*` stems). So "constants of the loaded modules" is accurate in effect: the test files that are collected decide which product modules are loaded. The wording is a little broad, because test files themselves are excluded. It does not misstate behaviour. This is not a finding.

Reproduction (the same probe as C1, with `OUT/work-verify/c1/pkg/probe_consts.py` = `MAGIC = 49655`, which only `test_v_other.py` imports):
- R1 and R5, the same full-like command twice: both give `VPROBE test_magic calls=29 last='쇷' hex=0xc1f7` and the blob `b'AEEAQwDB9w=='`. They also give `VPROBE test_range calls=62 last='쀀' hex=0xc000` and the blob `b'AEEAQwDAAA=='`. So the same command gives the same examples.
- R2, node ID `test_v_c1.py::test_magic` with the real library (`R2_node_plain.stdout.log`): `VPROBE test_magic calls=100 last='邾' hex=0x90be`, `1 passed`. So the node-ID run generates different examples and does not find the full-check failure. This agrees with the new docs.
- R3: the blob of the full run on `property_test` reproduces the full-check failure in the node-ID run (`calls=1`, `'쇷'`, `AssertionError`). This agrees with "use the blob that the failure prints".

## C6: generated classes narrower than the stated class (MINOR in round 1)

**Verdict: PARTIAL**

Binding lines checked:
- State the actual limit in the strategy docstring and in the `EMOJI` and `NAME_ALPHABET` comments. The coordinator updates E7 and E21.
- Give each rare input found a fixed-example test with the value that the code gives now.
- Verify any other value at head before you assert it.

Evidence (the fixed parts):
- `tests/edge_cases/text.py:18-20` (the `EMOJI` comment) and `:69-72` (the `empty_like_text` docstring) state "single code points of the Emoticons block U+1F600-U+1F64F only". They also state that other emoji, variation sequences, flags, skin-tone modifiers and ZWJ sequences are not generated.
- `tests/edge_cases/hostile.py:30-32` (the `NAME_ALPHABET` comment) and `:78-82` (the `hostile_paths` docstring) state the generated alphabet.
- Contract rows E7 and E21 are updated (`H4-contract.md:73`, `:87`). `tests/edge_cases/AGENTS.md:10` has the new rule line.
- `tests/test_edge_cases_text.py:268-272` (`test_e7_fixed_emoji_outside_generated_block`, 🌸 ❤️ 🇰🇷 👍🏽 👨‍👩‍👧) and `tests/test_edge_cases_hostile.py:185-187` (`test_e21_fixed_names_outside_generated_alphabet`, `café/x` `한국/x` `a.b/x` `.git/x` `a b/x` `~/x`) pass at head.
- I checked the literal bytes in the test files. ❤️ is `e2 9d a4 ef b8 8f` (with U+FE0F), 👍🏽 has U+1F3FD, the family has U+200D joiners, and `café` is NFC `c3 a9`. So the fixed examples are the inputs that the instruction names.
- Probe `OUT/work-verify/probe_c6_c7.py` (`P_c6_c7.stdout.log`) shows that the asserted values are the values that the code gives:
  - `EMOJI 80 0x1f600 0x1f64f True`; `NAME_ALPHABET 'abcdefghijklmnopqrstuvwxyz0123456789-_' True`.
  - `E7 🌸 ['0x1f338'] browse () () True False`, `E7 ❤️ ['0x2764', '0xfe0f'] browse () () True False`, `E7 🇰🇷 … browse () () True False`, `E7 👍🏽 … browse () () True False`, `E7 👨‍👩‍👧 … browse () () True False`. The fields are mode, logical_terms, derived_targets, generic diagnostic present, and any code point in `EMOJI`.
  - `E21 'café/x' True`, `'한국/x' True`, `'a.b/x' True`, `'.git/x' True`, `'a b/x' True`, `'~/x' True`.
- The E7 comment says "fixed examples in row E7 cover them". This is true for each class that it names: a single code point outside the block (🌸), a variation sequence (❤️), a flag (🇰🇷), a skin-tone modifier (👍🏽) and a ZWJ sequence (👨‍👩‍👧).

Gap (the PARTIAL part):
- Expected: each rare input found in round 1 has a fixed-example test (H4-R0-1). Also, the new statement of the limit must be accurate. Round 1 found that `_path` gives True for `a+b/x` and `a@b/x` too ("`_path` gives True for `é/x`, `café/x`, … `a+b/x` and `a@b/x`").
- Actual: the correction names `'+'` and `'@'` among the not-generated valid names, and says that fixed examples cover them. The comment at `tests/edge_cases/hostile.py:31-32` says: "Other valid names (non-ASCII letters, '.', a space, '~', '+', '@') are not generated, so that `valid` stays a simple rule; fixed examples in row E21 cover them." Contract row E21 (`H4-contract.md:87`) lists the same six groups. But no fixed example has `+` or `@`:
  - the parametrize list at `tests/test_edge_cases_hostile.py:185` is `['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x']`;
  - the E21 "fixed:" list in the contract has the same six paths.
  So 2 of the 6 stated groups (`'+'`, `'@'`) have no fixed example. The statement "fixed examples in row E21 cover them" is false for those 2 groups. The `hostile_paths` docstring at `:80-81` ("Other valid names are not generated (fixed examples in row E21)") has the same implication.
- Values at head, which the probe verified: `E21 'a+b/x' True False` and `E21 'a@b/x' True False` (the last field: all characters are in `NAME_ALPHABET`). The hunter's other inputs, verified but not required: `'.../x' True`, `'a./x' True`, `'a:b/x' False`.
- Reproduction: `env PYTHONPATH=<tree>/tests:<tree> uv run --locked python OUT/work-verify/probe_c6_c7.py`. Also `git grep -n "a+b\|a@b" -- tests/test_edge_cases_hostile.py .scratch/pilot-roadmap/contracts/H4-contract.md` gives no hit.
- All instances: `tests/edge_cases/hostile.py:31-32` (comment), `tests/edge_cases/hostile.py:80-81` (docstring), `tests/test_edge_cases_hostile.py:185` (parametrize list), `.scratch/pilot-roadmap/contracts/H4-contract.md:87` (row E21 fixed list). The E7 side has no gap.
- Two corrections are possible. The first: add `'a+b/x'` and `'a@b/x'` to `test_e21_fixed_names_outside_generated_alphabet` and to the row E21 fixed list (value `True`). The second: remove `'+'` and `'@'` from the groups that the comment and the row say fixed examples cover.
- Original severity: MINOR. The product result is correct; this is a test gap and doc drift in the stated limit.

## C7 (H4-R1-C7): no new strategies; rows E6 and E9 state the generated part and the fixed part

**Verdict: FIXED**

Binding lines checked:
- Keep the C2.1 and C1.6 strategies as they are.
- Rows E9 and E6 each state which part of the catalog row is generated and which part the fixed examples cover.
- No code change.

Evidence:
- Commit `f2e54bc` changes only `.scratch/pilot-roadmap/contracts/H4-contract.md` (`1 file changed, 2 insertions(+), 2 deletions(-)`).
- `git diff 144bc91 389a9fa -- tests/edge_cases/composition.py` is empty. The diff of `text.py` is limited to the C6 comment and docstring. `single_cjk_and_particle` (`tests/edge_cases/text.py:63-65`) and `explicit_with_derivable` (`tests/edge_cases/composition.py:24-26`) are unchanged.
- Row E6 (`H4-contract.md:72`):
  - "Generated part (the one-character CJK term of the catalog row): a question of one character. class: Hangul syllables U+AC00–U+D7A3 and CJK U+4E00–U+9FFF";
  - "Fixed part (the Korean particle after the term): question `Aster는 좋아`".
  This agrees with the strategy, which takes `st.integers(0xAC00, 0xD7A3)` or `st.integers(0x4E00, 0x9FFF)` mapped by `chr`, and with catalog C1 row 6 ("One-character CJK term and a Korean particle after the term").
- Row E9 (`H4-contract.md:75`):
  - "Generated part (the explicit filter of the catalog row): the text `t`";
  - "Fixed part (the derived scope): the question `Aster skincare` with `aster`, which derives `T` without the control".
  This agrees with `explicit_text()` (`composition.py:21`, 1–500 characters, no NUL, `strip() != ''`) and with catalog C2 row 1.
- The E9 fixed list now writes `' '` for the character in the test. The test literal at `tests/test_edge_cases_composition.py:46` is bytes `e2 80 a8` (U+2028), so the two agree.
- Observation, not a finding: the new E6 expected cell says "Generated questions and `가`: `selection_mode == 'insufficient'` with `'insufficient_single_character_cjk' in diagnostics`". But the generated test (`tests/test_edge_cases_text.py:207-212`) asserts only the mode. An exhaustive probe over the whole class shows that the stated value is true: `E6 class size 32164 mode+diagnostic violations 0 []`. A test cannot change under C7 ("no code change"), so this does not change the verdict.

## C8 (H4-R1-C8): E29 checks only the H4 change

**Verdict: FIXED**

Binding lines checked:
- A later ticket that mentions the library in any AGENTS.md or docs page must not fail the shared check. A comparison against `829634d` does not meet this line.
- The absence check of the H4 range runs one time and is recorded. Row E29 says so.
- The lasting test keeps only lasting checks.
- The failing test comes first, with a temporary repository that has an added owner AGENTS.md line and an added docs line.

Evidence:
- `tests/test_edge_cases_library.py:136-164`:
  - `e29_violations(root)` checks only that `docs/development.md` has `## Hypothesis strategy library` and that `tests/edge_cases/AGENTS.md` exists. It runs no `git grep` and makes no comparison with a base revision.
  - The imports of `re`, `shutil` and `subprocess` are removed.
  - The three tests (`…_exist`, `…_owner_agents_mention_is_outside_scope`, `…_missing_section_and_instructions_are_reported`) pass at head.
- `git grep -n "git.*grep\|'grep'" -- tests/test_edge_cases_*.py tools` finds no other H4 check that greps docs or AGENTS.md for the library words.
- Row E29 (`H4-contract.md:95`) states the one-time check, the lasting test, and that "A later mention of the library in another AGENTS.md or docs page is not a violation".
- Failing test first. Probe `OUT/work-verify/probe_c8.py` (`P_c8.stdout.log`) runs the test module at `ee1691e` and at `389a9fa` against temporary repositories:
  - `ee1691e owner_agents FAIL AssertionError()`
  - `ee1691e later_ticket [('AGENTS.md', 1), ('docs/development.md', 808), ('docs/later.md', 1)]`
  - `389a9fa owner_agents PASS`
  - `389a9fa later_ticket []`

  The "later_ticket" repository has a root `AGENTS.md` that mentions metamorphic tests, a new `docs/later.md` with "property-based", and a new `## Later` section at the end of `docs/development.md` with "Hypothesis". With the fix, it gives no violation. This is the binding behaviour.
- The one-time check, which I ran again: `git grep -n -i "hypothesis\|property-based\|property based\|generated input\|metamorphic" <rev> -- docs '*AGENTS.md'`.
  - At `829634d`: no hit.
  - At `389a9fa` and at HEAD: `docs/development.md` lines 179, 181, 188, 195, 201, 210, 220 (the section is lines 179–221; line 222 is `## Validated pilot configuration`) and `tests/edge_cases/AGENTS.md` lines 3, 5, 13.

  This agrees with the result in the fix summary ("no hit at `829634d`; at `389a9fa`, hits only in `docs/development.md` lines 179–221 and `tests/edge_cases/AGENTS.md`"). I did not open the implementor report, which is a skipped path.

---

## Run hygiene

- After all runs, `git status --porcelain` in the worktree is empty. The worktree root and `tests/` have no `.hypothesis/` directory.
- All probe files and copies are under `OUT/work-verify/`. The probe's temporary git repositories were removed by the probe.
- The tree files are read-only (`0444`). The library copy was made owner-writable in `OUT/work-verify/c1/lib_blob` only.
- I did not run the full suite or the check recorder. The staged log `H4-full-suite.log` shows `4991 passed in 2999.09s`. The record `H4-r1-fix-check-record.json` has `valid: true`, exit 1, and python and node `not_run`. The guard stop is expected (2 PROTECTED_CHANGE diagnostics).

FIXED=4 NOT FIXED=0 PARTIAL=1
