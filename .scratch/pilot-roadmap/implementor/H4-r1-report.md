# H4 round 1 report: Hypothesis strategy library and metamorphic helpers

Goal: give every later ticket one shared Hypothesis strategy library for catalog classes C1, C2 and C3, plus metamorphic helpers, so that contract rows can use generated input as well as fixed examples. No product change.

Result: implemented. 185 new tests pass: 171 pure and 14 on real PostgreSQL. `src/` has 0 changed lines. The guard reports only the two expected PROTECTED_CHANGE paths. The recorder ran once. It stopped at the guard stage with exit 1, as expected, so the full Python suite did not run in this round (see "Recorder").

## Contract re-check (step 1)

- `git diff --stat 829634ddf9f133b77cea809ab2fc6b8ea54e8172 f4fd4b5 -- . ':!.scratch'` is empty. The code at f4fd4b5 is the code that the contract measured.
- I checked all 40 rows and 9 ACs against the functions they name at f4fd4b5: `derive_scope`, `QueryScope`, `KnowledgeQueries.search` and `select_page` (`selection.py`), `terms.normalize`, `contains`, `index_terms`, `readable_policy`, `_policy_json`, `PilotConfig.load` and `from_document`, `strict_json`, `_path` and `tools/check_test_integrity.py`. Every name and every behaviour that a row names is present. Each expected value is now asserted by a test that passes.
- No row needed a change. The reference notes below are wording choices made at implementation, not contract changes:
  - **AC7 command form.** The docs show `uv run --locked pytest <node_id>`. The contract text is `uv run --locked python -m pytest <node id>`. The docs freshness check reports `python -m pytest` as "Missing command", because it resolves `-m` modules in the repository. It also splits `<node id>` at the space. The two forms run the same pytest.
  - **E19 working directory.** Every guard launch runs in a synthetic repository (`h1_support.Repo`, in `tmp_path`) with the argv of the row. The control `--base HEAD --head HEAD` therefore exits 0 independently of the state of the real worktree.
  - **E29 pathspec.** The test uses `-- docs '*AGENTS.md'`, so that the hit in `tests/edge_cases/AGENTS.md`, which the row names, is in the searched set. The row text has `-- docs AGENTS.md`.
  - **E9 KL7 fixed values.** The fourth fixed value of the row is U+2028, as KL7 states. `'   '` is the control.

## Commits

| SHA | Message |
| --- | --- |
| 15f72f6 | build(H4): pin hypothesis==6.170.15 as a locked development dependency |
| a7774d8 | test(H4): Hypothesis strategy library for catalog classes C1-C3 and metamorphic helpers |
| 83118ee | docs(H4): Hypothesis strategy library section in development verification |
| 144bc91 | test(H4): type the profile values of the edge-case library |

The code head is `144bc91`. This report and the summary are in one later chore(scratch) commit. Nothing is pushed.

## Files

- `pyproject.toml`: one line, `"hypothesis==6.170.15"` in `[dependency-groups].dev`. `[tool.pytest]` and `[tool.ruff]` are unchanged.
- `uv.lock`: adds `hypothesis 6.170.15`. Its one dependency, `sortedcontainers`, was already locked.
- `tests/edge_cases/__init__.py`: `CATALOG_ROWS`, `NotApplicable`, `run_property`.
- `tests/edge_cases/profile.py`: the `smi-check` profile and the temporary storage directory.
- `tests/edge_cases/text.py` (C1), `composition.py` (C2), `hostile.py` (C3), `metamorphic.py`.
- `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md`, a relative symlink to `AGENTS.md`.
- `tests/test_edge_cases_text.py`, `tests/test_edge_cases_composition.py`, `tests/test_edge_cases_hostile.py`, `tests/test_edge_cases_library.py` and `tests/test_edge_cases_database.py` (PostgreSQL: E11, E24).
- `docs/development.md`: new section "Hypothesis strategy library", before "Validated pilot configuration".

No existing test, helper, fixture, `conftest.py`, `tools/check.py`, CI file or `.gitignore` changed. The new tests import `tests/h1_support.py`, `tests/support/retrieval.py`, `test_publications.HUMAN`/`WORKER` and `test_s07_r1_fixes.dated`, and change none of them.

## Hypothesis version and audit (AC1)

- **Choice date:** 2026-11-29 (UTC 05:05). The cutoff for "at least two weeks old" is 2026-11-15.
- **Release dates (PyPI JSON, first upload per version):**
  - 6.170.15: 2026-11-06T09:52Z, the newest at or before the cutoff;
  - 6.170.16: 2026-11-19, after the cutoff;
  - 6.170.24: 2026-11-29, the newest overall.
- **Audit:** it ran once, on 2026-11-29T05:05:12Z, with the commands of docs/development.md.

```
uv export --locked --no-emit-project --format requirements-txt --output-file locked-requirements.txt
uv run --locked pip-audit --disable-pip --require-hashes --requirement locked-requirements.txt
```

- **Audit output:** `No known vulnerabilities found`, exit 0. The exported requirements contain `hypothesis==6.170.15`.
- **Not in the check:** the audit is not part of `tools/check.py` or of the recorded check.
- **Sync and offline run:**
  - `uv sync --locked` reports "Audited 53 packages".
  - `uv run --locked --offline python -m pytest <H4 files>` passes 185 tests. That was the run with the foreign virtual environment (E33).

## Static checks at the code head

| Check | Command | Result |
| --- | --- | --- |
| guard | `uv run --locked python tools/check_test_integrity.py --base 829634d…` | exit 1; only `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md` PROTECTED_CHANGE |
| lint | `uv run --locked python -m ruff check src tests tools` | All checks passed |
| types | `tools.check.types_command(base)` | mypy 2.4.1: 0 changed Python files (the stage checks `src/` and `tools/` only); exit 0 |
| types, extra | `uv run --locked python -m mypy tests/edge_cases` | no issues in 6 files |
| imports | `tools.check.imports_command()` | 11 kept, 0 broken |
| docs | `uv run --locked python tools/check_docs.py` | links, ERD coverage, symlinks and freshness passed |

## Test runs

All database commands ran through `dbtest_lock.sh --managed implementor`, one at a time.

| Purpose | Run id | Result |
| --- | --- | --- |
| AC3 run 1, all H4 files | implementor-20261129141729-86199 | 185 passed in 14.26 s |
| AC3 run 2, all H4 files | implementor-20261129141746-86416 | 185 passed in 11.73 s; the 185 per-test outcomes are identical |
| E33, E34, AC1: foreign `VIRTUAL_ENV` and its `bin` first on PATH, `SMI_CHECK_BASE` and `COVERAGE_FILE` set, `--offline`, the python-stage options of `tools/check.py` (`-p xdist -p pytest_cov -p worker_databases … --cov`) | implementor-20261129141840-87001 | 185 passed in 20.84 s. uv ignored the foreign environment, with a warning |
| E24 PostgreSQL measurement | implementor-20261129141417-84559 | 14 passed; depth 10,000 raised `RecursionError` |
| E37: `git clone` of 144bc91 into a scratch copy, then `uv sync --locked --offline --python 3.12` | (no database) | 171 non-database H4 tests passed in 11.01 s. `git status --porcelain` empty; no `.hypothesis/` |
| AC7 command | `uv run --locked pytest tests/test_edge_cases_text.py::test_e4_full_width_normalizes_to_ascii` | 1 passed |

After each run, `git status --porcelain` was empty and no `.hypothesis/` directory existed in the worktree (AC3, E31).

The slowest H4 tests:

| Test | Time |
| --- | --- |
| `test_e10_near_miss_cap_then_filter` | 3.54 s |
| `test_e17_near_miss_first_half` | 1.02 s |
| `test_e19_abbreviated_flags_are_refused` (20 guard launches) | 0.99 s |

The H4 files add about 12–21 s to a serial run.

## Recorder

- **Command:** `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 829634ddf9f133b77cea809ab2fc6b8ea54e8172 --label H4-r1`. It ran once, from the clean head 144bc91.
- **Run id:** implementor-20261129141952-87638. The wrapper exited 1 after 5 s wall time. The recorder `duration_s` is 1.76.
- **Record:** `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/144bc9191a0e-1795929595529273000-092cb5158f9c496496bb69b7e1ed51b7.json`.
- **Record values:**
  - status `CHECK_FAILED`;
  - `exit_code` 1, `valid` true, `label` H4-r1;
  - `sha` 144bc9191a0e59710cea700d8feaeebcbdfc977a, `base_sha` 829634d…;
  - `source_unchanged` true;
  - `stages` python `not_run` and node `not_run`, so all counts are null.
- **Diagnostics:** the full record log is these three lines.

```
comparison base=829634ddf9f133b77cea809ab2fc6b8ea54e8172 head=working-tree-and-index
"tests/edge_cases/AGENTS.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
"tests/edge_cases/CLAUDE.md":1: PROTECTED_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.
```

The guard is the first stage of `tools/check.py`, and the check stops at the first failing stage. Thus this record does not run the full serial Python suite or the Node stage. The rows that need a full check (E30, E36, the check part of AC3 and E33) get their evidence from the green record after the owner's sign-off. The expected Python count of that record is the 4,791 tests of the S10-final record plus the 185 H4 tests: 4,976. That is a calculation, not a measurement. I did not run an extra full suite, because the request names the recorder as the single full run of the ticket.

## PROTECTED_CHANGE paths

- `tests/edge_cases/AGENTS.md` (new file, mode 100644)
- `tests/edge_cases/CLAUDE.md` (new symlink, mode 120000, target `AGENTS.md`)

There are no other guard diagnostics. There is no TEST_CHANGE, ASSERTION_CHANGE, PARAMETER_CHANGE, EXCEPTION_GUARD_CHANGE, SUPPRESSION_ADDED or BROAD_EXCEPT_ADDED (AC8). The library has no `noqa`, `type: ignore`, skip or xfail marker.

## Per-AC evidence

| AC | Evidence |
| --- | --- |
| AC1 | `pyproject.toml` pin and `uv.lock` entry; audit above; `uv sync --locked`; offline run implementor-20261129141840-87001 |
| AC2 | `test_ac2_profile_is_loaded` (`settings.default` and `get_profile('smi-check')` have the six values in a library test); `test_ac2_storage_is_a_temporary_directory_outside_the_repository`; `.gitignore` unchanged |
| AC3 | Two identical runs (185/185); clean `git status` and no `.hypothesis/` after each run; `test_e31_import_creates_no_repository_directory`. The check/recorder python-stage part is pending the green record (see "Recorder") |
| AC4 | `test_ac4_catalog_rows_key_set` (25 keys), `test_ac4_catalog_row_values` (only C3.8 is `NotApplicable`, reason of 11 words, other values are callables from `edge_cases.*`) |
| AC5 | `test_ac5_never_adds_names_extra_items`, `test_ac5_cap_after_filter_names_missing_and_extra_items`; product use in E10, E11, E12 |
| AC6 | One product property and one near-miss (`pytest.raises(AssertionError)`) per strategy and helper (table below); one fixed-example test per "fixed:" input; excluded inputs are not generated (KL2 in `huge_integers`, KL8 in `literal_extension`, KL9 in `added_exclusion`, KL10: no `manifest` in `partial_sections`, KL11 in `hostile_paths`) |
| AC7 | `docs/development.md` section; `test_e26_docs_section_items`, `test_e27_docs_profile_values_equal_the_profile`; `tools/check_docs.py` passes. The review checks STE100 wording and the reproduction text |
| AC8 | `git diff --stat 829634d -- src/` empty; guard has no test-weakening rule; the library and tests contain no tokenizer or source walker (review check). The only text reads are of `docs/development.md` for E26, E27 and E29 (`str.index` of the section heading and `in` checks) and `git grep` output for E29 |
| AC9 | `test_ac9_instructions_symlink`; guard PROTECTED_CHANGE set is exactly the two paths |

## Per-row tests

"Near miss" names the wrong implementation in the test file.

| Row | Strategy or helper | Tests |
| --- | --- | --- |
| E1 C1.1 | `text.cjk_attached_latin` | `test_e1_cjk_attached_latin_keeps_target`; near miss `test_e1_near_miss_space_split` (`space_split_targets`); `test_e1_fixed_attached_questions`; `test_e1_fixed_compatibility_characters_kl5` |
| E2 C1.2 | `text.embedded_latin_term` | `test_e2_embedded_latin_term_has_no_target`; `test_e2_near_miss_substring` (`substring_targets`); `test_e2_fixed_both_directions` |
| E3 C1.3 | `text.composed_decomposed` | `test_e3_composed_and_decomposed_normalize_equal`; `test_e3_near_miss_casefold_only`; `test_e3_fixed_accents` |
| E4 C1.4 | `text.width_forms` | `test_e4_full_width_normalizes_to_ascii`; `test_e4_near_miss_nfc` (`nfc_casefold`); `test_e4_fixed_width_forms`; `test_e4_fixed_rare_width_characters` |
| E5 C1.5 | `text.casefold_specials` | `test_e5_casefold_specials`; `test_e5_near_miss_lower` (`nfkc_lower`); `test_e5_fixed_casefold_values`; `test_e5_fixed_contains` |
| E6 C1.6 | `text.single_cjk_and_particle` | `test_e6_single_cjk_character_is_insufficient`; `test_e6_near_miss_without_guard` (`no_cjk_guard_mode`); `test_e6_fixed_single_character_and_particle` |
| E7 C1.7 | `text.empty_like_text` | `test_e7_empty_like_questions_browse`; `test_e7_near_miss_space_split` (`space_split_scope`); `test_e7_fixed_empty_and_explicit_controls`; `test_e7_fixed_compatibility_emoji_kl6`; `test_e7_fixed_single_cjk_emoji_kl6`; `test_e7_fixed_format_characters` |
| E8 C1.8 | `text.negated_term` | `test_e8_brief_exclusion_removes_target`; `test_e8_near_miss_ignores_exclusions`; `test_e8_fixed_exclusion_values`. Question forms: KL1, no assertion |
| E9 C2.1 | `composition.explicit_with_derivable` | `test_e9_explicit_text_is_kept`; `test_e9_near_miss_dropped_text` (`drops_explicit_text`); `test_e9_fixed_whitespace_controls_kl7` |
| E10 C2.2 | `composition.capped_filtered_terms`, `metamorphic.assert_cap_after_filter` | `test_e10_word_filter_precedes_term_cap`; `test_e10_near_miss_cap_then_filter` (`cap_then_filter_terms`); `test_e10_fixed_instance_both_orders` |
| E11 C2.2 | `metamorphic.assert_cap_after_filter` | `test_e11_publication_window_precedes_member_cap` (PostgreSQL): 2 members from p2–p4, nonmatching 2, matched 2, `result_limit_reached` True, cap-then-filter `[]` |
| E12 C2.3 | `metamorphic.assert_never_adds`, `composition.added_exclusion`, `composition.literal_extension` | `test_e12a_brief_exclusion_never_adds`; `test_e12a_near_miss_exclusion_adds` (`exclusion_adds_value`); `test_e12b_longer_literal_never_adds`; `test_e12b_near_miss_bidirectional` (`bidirectional_contains`); `test_e12_fixed_combining_suffixes_kl8`; `test_e12_fixed_multi_word_alias_kl9` |
| E13 C2.4 | `composition.around_bound` | `test_e13_limit_around_bound`; `test_e13_near_miss_clamped_limit` (`clamps_limit`); `test_e13_fixed_limits`; `test_e13_fixed_text_bound` |
| E14 C2.5 | `composition.partial_sections` | `test_e14_partial_section_keeps_defaults`; `test_e14_near_miss_widened` (`widens_absent`); `test_e14_fixed_zero_bound`; `test_e14_fixed_manifest_defaults_kl10` |
| E15 C2.6 | `composition.seed_controls` | `test_e15_seed_controls_stay_literal`; `test_e15_near_miss_derives_over_seeds`; `test_e15_fixed_seeds`; `test_e15_fixed_control_derives` |
| E16 C2.7 | `composition.around_bound` | `test_e16_explicit_limit_is_read`; `test_e16_near_miss_clamped_limit`; `test_e16_fixed_limits_below_and_at_setting`; `test_e16_fixed_limit_above_setting_fails_before_derivation` |
| E17 C2.8 | `composition.cap_overflow` | `test_e17_target_behind_value_cap`; `test_e17_near_miss_first_half` (`first_half_only`); `test_e17_fixed_cap_boundary`; `test_e17_fixed_none_values_and_overlong_run` |
| E18 C3.1 | `hostile.deep_json` | `test_e18_depth_limit`; `test_e18_near_miss_plain_json`; `test_e18_fixed_depths` |
| E19 C3.2 | `hostile.abbreviations` | `test_e19_abbreviated_flags_are_refused` (20 prefixes of 4 flags, real guard CLI); `test_e19_near_miss_abbreviating_parser`; `test_e19_fixed_prefixes`; `test_e19_fixed_control_complete_flags` |
| E20 C3.3 | `hostile.huge_integers` | `test_e20_integer_digit_bound`; `test_e20_near_miss_float_integers` (`decode_ints_as_float`); `test_e20_fixed_strict_json_numbers` (incl. KL2); `test_e20_fixed_policy_numbers` |
| E21 C3.4 | `hostile.hostile_paths` | `test_e21_hostile_paths`; `test_e21_near_miss_without_dot_dot`; `test_e21_fixed_refused` (incl. `''` as falsy); `test_e21_fixed_accepted`; `test_e21_fixed_aliases_kl11` |
| E22 C3.5 | `hostile.malformed_documents` | `test_e22_duplicate_keys_refused`; `test_e22_near_miss_plain_json`; `test_e22_fixed_json_documents`; `test_e22_fixed_toml_documents` |
| E23 C3.6 | `hostile.oversized_input` | `test_e23_size_limits`; `test_e23_near_miss_refuses_at_limit`; `test_e23_fixed_limits` |
| E24 C3.7 | `hostile.stored_json_tamper` | `test_e24_tampered_policy_is_unreadable` (78 field × value cases); `test_e24_near_miss_coerced_flags`; `test_e24_fixed_every_field_and_value`; `test_e24_postgresql_tamper_values[13 values]` (PostgreSQL; depth 10,000 recorded as `RecursionError` with `record_property`) |
| E25 C3.9 | `hostile.near_miss_paths` | `test_e25_near_miss_paths_refused`; `test_e25_near_miss_normalized` (`normalizing_path`); `test_e25_fixed_near_misses` |
| E26 C4.1 | docs section | `test_e26_docs_section_items`; `tools/check_docs.py` |
| E27 C4.2 | profile values | `test_e27_docs_profile_values_equal_the_profile`, `test_ac2_profile_is_loaded` |
| E28 C4.3 | touched docs | No second version or mode added (review) |
| E29 C4.4 | absence phrases | `test_e29_absence_phrases_only_in_new_section_and_library_instructions` |
| E30 C6.1 | full suite | Pending the green record after sign-off (expected 4,791 + 185) |
| E31 C6.2 | read/startup paths | `test_e31_import_creates_no_repository_directory`; `test_ac2_storage_is_a_temporary_directory_outside_the_repository`; clean `git status` after every run |
| E32 C6.3 | refusals | No command or refusal path added |
| E33 C7.1 | foreign environment | Run implementor-20261129141840-87001 (H4 files, python-stage options); `tools/check.py` python stage pending the green record |
| E34 C7.2 | exported variables | Same run: `SMI_CHECK_BASE`, `COVERAGE_FILE`, `--cov`; outcomes equal the direct runs (185 passed) |
| E35 C7.3, C7.5 | real guard launch | `test_e19_*` launch `sys.executable tools/check_test_integrity.py`, no stub |
| E36 C7.4 | plugin header lines | Pending the green record (python stage not run in H4-r1) |
| E37 C7.6 | tree copy | Scratch clone of 144bc91: 171 non-database H4 tests passed; no untracked file needed |
| E38 C8.1 | fixture producers | Policy text from `_policy_json(SourcePolicy('c', True, True, True))` (`hostile.stored_json_tamper`, `POLICY`); TOML files in TOML version 1 format; JSON bytes as `strict_json` reads them; E11 posts through `RetrievalFixture` and `test_s07_r1_fixes.dated` (`published_at` through `CanonicalWriter.apply`) |
| E39 C8.2 | expected values | Literals of the contract, or rules that the strategy states: full width = ASCII + 0xFEE0, CaseFolding table, depth 64, 4,300 digits, 1,024 values, 1–100 limit, RunLimits defaults, file limits. Metamorphic rows compare two outputs of the function under test |
| E40 C8.3 | non-empty sets and near misses | `assert_never_adds` and `assert_cap_after_filter` assert a non-empty base; `target_behind_cap` asserts non-empty terms; every near miss uses `pytest.raises(AssertionError)`; no health check is turned off |

## Known limits

KL1–KL11 are unchanged from the contract. Each has a fixed-example test that asserts the value the code gives now, except KL1 (no assertion, as the row states), KL3 and KL4. The backlog lines H4-KL1 to H4-KL11 are in `H4-plan-notes.md`.

New at implementation:

- **KL12 (offline sync per interpreter).** Hypothesis 6.170.15 ships wheels per Python version. In a fresh copy without `--python`, uv chose Python 3.13. `uv sync --locked --offline` then failed, because the 3.13 wheel was not in the uv cache. With `--python 3.12` the offline sync and the run passed. The managed environment uses 3.12. Offline operation therefore needs one online sync for each interpreter version.
  - Backlog line: H4-KL12: `uv sync --locked --offline` needs a cached wheel of each locked package for the selected interpreter. Hypothesis 6.170.15 has per-version wheels, so a fresh environment on another Python minor version needs one online sync. The repository has no `.python-version` that pins the interpreter (requirement 1, AC1).

The generated tests found no new product defect.

## Lessons applied

- **IMPLEM-003.** The H4 tests ran through the managed wrapper with the python-stage options and the variables that `tools/check.py` exports (E34), and through the recorder.
- **IMPLEM-007.** E19 launches the real guard CLI 24 times (20 generated prefixes, 3 fixed prefixes, 1 control). E11 and E24 use real PostgreSQL. The documented reproduction command ran once for real.
- **IMPLEM-009.** E37 ran the tests in a clean copy of the tree. The Hypothesis storage is outside the tree.
- **IMPLEM-014.** The docs section and `tests/edge_cases/AGENTS.md` are in the same commit set as the code. `tools/check_docs.py` and the documented command ran, and `git status` was clean afterwards.
- **IMPLEM-015.** Each C3 boundary has its own row and test: JSON bytes, TOML file, stored policy text, argv, paths and PostgreSQL jsonb.
- **IMPLEM-017.** The per-row table above names the test that proves each count, state or error.
- **IMPLEM-020.** E11 has 3 matches for a cap of 2. E17 has the target behind the 1,024-value cap.

## Full serial suite

Dispatch H4-fullrun, run on 2026-11-29 at head 42e7d3d. The code is the same as at the code head 144bc91. Each stage ran once through `dbtest_lock.sh --managed implementor`, one command at a time. The recorder was not run, and nothing in code, tests, docs or tools changed.

| Stage | Run id | Command | Result | Duration |
| --- | --- | --- | --- | --- |
| python | implementor-20261129142349-92311 | `uv run --locked python <scratch>/h4_python_stage.py 829634ddf9f133b77cea809ab2fc6b8ea54e8172` | 4976 passed, 0 failed, 0 errors, 0 skipped, 0 xfailed, 0 xpassed, 0 deselected; exit 0 | pytest 3076.57 s (0:51:16); wrapper wall time 3079 s |
| node | implementor-20261129151537-5801 | `node --test <the 5 sorted tests/client/*.test.mjs files>`; Node v25.2.1 | 68 tests, 68 pass, 0 fail, 0 cancelled, 0 skipped, 0 todo; exit 0 | 112 ms; wrapper wall time 1 s |

**Python stage command.** The scratch script runs the python stage of `tools/check.py` exactly:

- the command from `tools.check.pytest_command(root, <temporary>/coverage.xml)`:

  ```
  <project python> -m pytest -p xdist -p pytest_cov -p worker_databases -q --tb=short --maxfail=0 --continue-on-collection-errors --cov --cov-report=xml:<temporary>/coverage.xml
  ```

- the working directory is the worktree root;
- the stage environment that `tools/check.py` sets: `SMI_CHECK_BASE` = the base, plus `MYPY_CACHE_DIR` and `COVERAGE_FILE` in a new `smi-check-` temporary directory.

**Node stage command.** It is the node stage of `tools/check.py`: `node --test` with the sorted absolute paths of `tests/client/*.test.mjs`.

**Count.** 4976 = 4,791 (the S10-final record at cfebee1) + 185 (H4). So E30 holds: every existing test still passes, and the collected count is the base count plus the new H4 tests.

**Plugin.** A separate collection with `-p xdist -p pytest_cov --trace-config` shows `PLUGIN registered: <module '_hypothesis_pytestplugin' …>`. That run used no database and the worktree `.venv`.

**`.hypothesis` check.** After the python run, after the node run and after the plugin check:

- `find . -name .hypothesis -not -path './.venv/*'` printed nothing;
- `git status --porcelain` was empty.

No timing test failed, so no rerun was needed.

Lessons applied:

- **IMPLEM-003:** the suite ran through the python-stage command and the variables of the shared check, not through direct pytest.
- **IMPLEM-007:** the documented stage commands ran for real on the ticket's own head.
