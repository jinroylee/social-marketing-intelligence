# H4 round 2 — hunt L3 (composition and regression)

Source: managed worktree at cecdeaf (code head 389a9fa). Correction range 144bc91..389a9fa, then full range 829634d..389a9fa
(`-- src tests tools docs pyproject.toml uv.lock`; `.scratch` ignored). Probe files are under `OUT/work-L3/`.

## H4-R2-L3-1 — the `NAME_ALPHABET` comment says that row E21's fixed examples cover `+` and `@`, but no fixed example has them

- Class tag: doc-drift (stale or false prose about test coverage), with a test gap of the H4-R0-1 kind.
- Severity: MINOR. The product result is correct (`True`). Only the comment's claim of coverage is false, and the
  fixed example that H4-R0-1 asks for is missing.
- Input: REAL. Path names such as `a+b/x` and `a@b/x` (for example npm `@scope` folders or `c++` folders) can come from
  the documented caller of `_path`, which is the approval manifest of repository paths. No tracked file has these names now.
- Present at base 829634d: no. `tests/edge_cases/` does not exist there (`git show 829634d:tests/edge_cases/hostile.py`
  gives `fatal: path ... exists on disk, but not in '829634d...'`). The round 1 head 144bc91 does not have the false
  claim either: its comment says only "Valid names use lowercase ASCII, digits, '-' and '_' only, so case, Unicode-form
  and backslash aliases are excluded (known limit KL11)". The round 1 correction (C6) added the claim.
- file:line: `tests/edge_cases/hostile.py:30-32` (comment). Related: `tests/edge_cases/hostile.py:80-81` (docstring
  "Other valid names are not generated (fixed examples in row E21)") and `tests/test_edge_cases_hostile.py:185-187`
  (`test_e21_fixed_names_outside_generated_alphabet`).
- Expected:
  - The comment itself says "Other valid names (non-ASCII letters, '.', a space, '~', '+', '@') are not generated ...;
    fixed examples in row E21 cover them."
  - `tests/edge_cases/AGENTS.md:10` (changed in this correction) says "Name each input that is not generated ... and
    cover rare inputs with fixed examples in the contract row."
  - H4-R0-1 says "give each rare character found one fixed-example test with the value the code gives now".
  - Contract row E21 lists `+` and `@` among the valid names that are not generated, and its expected value is
    "fixed: `True` for each name outside the generated alphabet".
  - The round 1 C6 evidence (`H4-r1-accepted.md:65`) says that `a+b/x` and `a@b/x` were found (`_path` gives True).
- Actual: the fixed test is parametrized only over `café/x`, `한국/x`, `a.b/x`, `.git/x`, `a b/x` and `~/x`. No H4 test
  or fixed example uses `+` or `@` in a path. `NAME_ALPHABET` does not have them either, so no test, generated or fixed,
  covers these two characters.
- Reproduction:
  - `git grep -n "a+b\|a@b\|'+'\|'@'" 389a9fa -- tests/test_edge_cases_hostile.py tests/edge_cases/hostile.py`:
    ```
    389a9fa:tests/edge_cases/hostile.py:32:# '+', '@') are not generated, so that `valid` stays a simple rule; fixed examples in row E21 cover them.
    389a9fa:tests/edge_cases/hostile.py:113:        document = json.dumps({key: ('@' if key == field else value) for key, value in base.items()})
    ```
    (Line 113 is the E24 tamper document, not a path.)
  - `OUT/work-L3/probe_paths.py`, run through the managed wrapper (`uv run --locked python OUT/work-L3/probe_paths.py <tree>`).
    Output (`OUT/work-L3/probe_paths.log`):
    ```
    'a+b/x' True
    'a@b/x' True
    'caf\xe9/x' True
    '한국/x' True
    'a.b/x' True
    '.git/x' True
    'a b/x' True
    '~/x' True
    'a:b/x' False
    'a./x' True
    '.../x' True
    alphabet has + or @: False False
    ```
- All instances of the class: I checked every "fixed examples in row ... cover" or "not generated" claim in
  `tests/edge_cases/` (`git grep -n -i "fixed example\|not generated\|excluded" 389a9fa -- tests/edge_cases`).
  - `text.py:18-20` and `text.py:69-72` (E7): other emoji, a variation sequence, a flag, a skin-tone modifier and a ZWJ
    sequence each have a fixed example in `test_e7_fixed_emoji_outside_generated_block`. This claim is true. I also
    probed `derive_scope` on 16 more emoji (`OUT/work-L3/probe_emoji.log`); each gives `browse ()` with the generic
    diagnostic, except `0️⃣`, which gives `literal ('0',)`. `0️⃣` is in the same keycap class as KL6's `1️⃣`.
  - `hostile.py:30-32` and `hostile.py:80-81` (E21): `+` and `@` have no fixed example (this finding).
  - The KL exclusions in `composition.py:40` and `composition.py:58`, and in `hostile.py:71`, name known limits and
    claim no fixed coverage, so they are not instances.
- New evidence compared with the decided list: none of the decided items is about this. Round 1 C6 listed `a+b/x` and
  `a@b/x` as found, but its binding fixed-example list left them out. The new comment, which says that they are covered,
  is new in 389a9fa.

## Probes with no finding

- (a) Docs reproduction step, end to end, with a copy of `tests/edge_cases` at 389a9fa outside the tree (`OUT/work-L3/repro/`):
  - Run A collected two files, `t/test_probe.py` and `t/test_other.py`. `test_other.py` imports product modules, so the
    constants are different. The run printed `AssertionError: '00\x80'` and
    `@reproduce_failure('6.170.15', b'AIQwMMKA')`, with `VPROBE calls=35`.
  - I then put the blob on `property_test` in the copied `__init__.py` and ran only the node ID
    (`t/test_probe.py::test_probe`). Result: `AssertionError: '00\x80'`, `example='00\x80'`, `VPROBE calls=1`. The
    documented step works.
  - `tests/test_edge_cases_composition.py::test_e9_explicit_text_is_kept` with `--hypothesis-verbosity=verbose`, run
    twice by node ID: 100 test cases each, identical examples (`SAME_EXAMPLES`). This agrees with "This command repeats the
    examples of an earlier run of the same command".
  - In the Hypothesis 6.170.15 source (`internal/conjecture/providers.py:325-380`, `:773-812`), local constants come
    from the modules in `sys.modules` and are kept in a `SortedSet`. The selection is therefore deterministic in one
    serial process, and the docs sentence "Hypothesis also draws values from constants of the loaded modules" is
    accurate. The constants cache (`storage_directory("constants")`) goes to the temporary home directory.
  - `tools/check.py --parallel` (xdist `-n`) could make the examples depend on worker scheduling. I could not run this,
    because `-n` is forbidden. The recorder runs serially (`tools/h1/recording.py` has no parallel option), so the
    recorded run is not affected. This is not a finding.
- (b) New fixed examples: `test_e7_fixed_emoji_outside_generated_block` (row E7 lists the 5 emoji) and
  `test_e21_fixed_names_outside_generated_alphabet` (row E21 lists the 6 paths) assert the values that the code gives
  (200 passed). Each is in the row that it names.
- (c) E29: `e29_violations` checks only that the section heading exists and that `tests/edge_cases/AGENTS.md` exists, so
  a later mention of the library cannot make it fail. Its two temporary-repository tests match row E29. I ran the
  one-time `git grep` myself: no hit at 829634d. At 389a9fa and at cecdeaf, the hits are only in `docs/development.md`
  lines 179–220 (in the section) and `tests/edge_cases/AGENTS.md` lines 3, 5 and 13.
- (d) Rows AC7, E6, E7, E9, E21 and E29 compared with the tests:
  - E6: the generated class (U+AC00–U+D7A3, U+4E00–U+9FFF) and the `Aster는 좋아` and `가` values match.
  - E9: the class "1–500 characters, no NUL, `t.strip() != ''`" matches `explicit_text`, and the fixed list includes
    U+2028. I checked whether `st.characters()` without a codec leaves out surrogates. It does not leave them out
    (Hypothesis `core.py:827-830` removes `Cs` only for `codec='utf-8'`), and the product keeps `'\ud800'`
    (`OUT/work-L3/probe_surrogate.log`).
  - AC7: the strings that the E26 tests require are in the section.
- (e) Regressions:
  - H4 files through the wrapper: 200 passed.
  - Collect-only of copies of the tests at 829634d and at 389a9fa (`OUT/work-L3/collect-*.log`): 4723 at base and 4923
    at the H4 head, both with the same 2 copy-only docs errors. The difference is 200, which is the number of H4 tests,
    and agrees with the staged log (4991 passed).
  - No `edge_cases` or strategy-module name collides with a module at base.
  - No dev-dependency list in docs is now stale.
  - No stale "H4" future-tense prose (`git grep "\bH4\b"` outside `.scratch` finds only H4's own file docstrings).
- After all runs, `git status --porcelain` in the worktree was empty, and no `.hypothesis/` or `tests/.hypothesis/` exists.
