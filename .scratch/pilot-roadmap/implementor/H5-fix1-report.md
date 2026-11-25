# H5 round-1 corrections report (H5-fix1)

## Context

- Ticket H5-fix1, harness lane. Start head `9629726`, code head at start `1f65007`. Ticket base `4a8935e760c37ac2005bd8591c96e0d0d074f918`.
- Input: `reviews/H5-r1/accepted.md` (the whole file). Nothing else under `reviews/` was read.
- Order followed: C2, C1, C3, C4, C5, C6, C7, C8.
- C4 and C7 follow the Answerer decisions (a). For C7 that means the refusal; the file says the "reading (b)" instruction is the one to follow.
- No existing test, helper or fixture changed outside the approved lines. `tests/conftest.py`, CI and `.gitignore` are unchanged.
- I did not run the recorder, the full suite or any parallel pytest. Every database command went through the managed wrapper, and no lease remained.
- Lessons applied:
  - IMPLEM-001: the earlier H5 rows stay green; 1075 tests of the touched modules passed.
  - IMPLEM-003: the coverage figure comes from the stage's own commands.
  - IMPLEM-007: real child runs for the types stage and the refusal.
  - IMPLEM-010: the refusal happens before any work.
  - IMPLEM-011: no second variant of an earlier correction was needed.
  - IMPLEM-014: docs and AGENTS.md in the same commit set.
  - IMPLEM-017: each finding's clause maps to a test.

## Per finding

| Finding | Test commit (failing) | Fix commit | Before | After |
|---|---|---|---|---|
| C2 | `7be93f8` `test_source_copy_is_writable_from_a_read_only_tree`. The fixture copy logic is factored into `copy_sources(root, target)` with its behaviour unchanged. | `1fcd724`: copies without modes (`copy_function=shutil.copyfile`, `shutil.copyfile`), then adds `S_IWUSR` to every copied path | `assert (False)`: the copy was not writable (`c2-before.log`) | 12 passed, including the 10 `source_copy` tests (`c2-after.log`) |
| C1 | `3c1bfcb`: the failing check is the stage command on the focused XML, 89.39 %, exit 1, missing lines 79, 181, 193, 199, 203, 210 and 220 (`c1-before.log`, `measure-coverage.py`, `focused-files.txt`) | `2ece8c6`, tests only (see below) | 89.39 % | **100.0 %** after all corrections (`c1-after.log`) |
| C3 | `15ec9ae` `test_r41_the_template_count_fails_on_a_reader_error_reply` | `a58bc2e`: in the converted test (approved lines, now 1036–1051) and in R35, parse the reply, fail on `error`, require the facts `[(1, '`'), (1, 'x')]` and require `cost(8000) − base > 0` | `DID NOT RAISE` (`c3-before.log`) | 3 passed (`c3-after.log`) |
| C4 | `d853406` `test_r10_an_invalid_mypy_option_value_fails_the_types_stage[invalid choice, Not a boolean]` | `22cb116`: in the `_TYPES` child, a stderr line matching `^[^\n]+: \[mypy\]: ` gives exit 2 and mypy's own nonzero code wins | exit 0, 2 failed (`c4-before.log`) | 9 passed, including the unknown-option row (`c4-after.log`) |
| C5 | `41440f9`: `test_r38` gains a module parameter; `smi_monitoring/__init__.py` → `smi_campaigns.responses` expected `[]` | `a85def8`: I5 `ignore_imports` adds `smi_monitoring -> smi_campaigns.responses` and `… .responses.**` | `['I5'] == []` (`c5-before.log`) | 13 passed (`c5-after.log`) |
| C6 | `709a380` `test_r19_docs_state_the_current_check_and_options` | `a59b59c` (docs), see below | stale user-guide list (`c6-before.log`) | 14 docs tests passed (`c6-after.log`) |
| C7 | `348c156` `test_static_with_parallel_is_refused_as_invalid_input` and `…_in_process_before_the_guard` | `4de3f57`: an argparse mutually exclusive group on the existing `Parser`; docs/development.md and tools/AGENTS.md state the refusal | exit 0; the guard ran (`c7-before.log`) | 6 passed (`c7-after.log`) |
| C8 | `75ec710` `test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree` | `a22ed9e` (docs): the printed command starts with `COVERAGE_FILE="$(mktemp -d)/.coverage"`. `.gitignore` is unchanged. | assertion on the block (`c8-before.log`) | 2 passed (`c8-after.log`) |

### C1 tests

In `tests/test_h5_static_tools.py`; `recorded_main` is unchanged, and `controlled_main` is a new helper for the paths that `recorded_main` cannot reach:
- `test_changed_python_files_without_git_raises_oserror` (line 79)
- `test_environment_removes_a_key_that_was_absent` (line 172)
- `test_a_failing_lint_stops_every_later_stage` (line 181)
- `test_a_failing_client_catalog_stops_before_node` (line 210)
- `test_a_missing_node_stops_the_check_with_its_message` (lines 193 and 199)
- `test_missing_client_module_tests_stop_the_check` (line 203)
- `test_an_unavailable_database_stops_before_the_python_stage` (line 220: the base had `return runner.finish(1)` there, so it is a changed line)

### C6 docs

- **docs/user-guide.md:**
  - The prerequisite sentence names pytest, Ruff and the static tools of the check.
  - The shared-check list is the ten stages, in ASD-STE100 style, with a link to docs/development.md.
  - `--static` names its skipped stages.
- **docs/development.md:**
  - The synopsis is `[--base REV] [--static] [--parallel]`.
  - The `--static` sentence is followed by its own continuation, and the `--parallel` sentence comes after it.

### C7 note

The in-process regression test first read the refusal from stdout. argparse writes it to stderr, so the fix commit reads both streams; the test is new in H5.

## Changed-line coverage (C1, after all corrections)

The stage's own commands, on the focused files `tests/test_h5_static_tools.py`, `tests/test_h5_check_speed.py`, `tests/test_h1_integration.py` and `tests/test_h3_docs_freshness.py::test_r84_…`:
- the python stage command (serial, `--cov`), with `COVERAGE_FILE` in a temporary directory: 94 passed;
- then `coverage_command(xml, 4a8935e…)`.

| File | Coverage |
|---|---|
| `tools/check.py` | 100 % |
| `tools/h1/evidence.py` | 100 % |
| **Total** | **68 lines, 0 missing, 100.0 %** (exit 0) |

## Tests and checks

- **Touched modules:** `tests/test_h5_static_tools.py`, `test_h5_check_speed.py`, `test_h1_integration.py`, `test_h3_docs_freshness.py`, `test_h3_registries.py`, `test_h1_corrections.py`, `test_runtime_docs.py` and `test_h1_round6.py` gave **1075 passed** (serial, `final-tests.log`).
- **Static checks** (`static-checks.log`):
  - ruff: passed;
  - check_docs: passed;
  - types stage: 2 changed files, no issues;
  - imports stage: 11 kept, 0 broken.

## Guard (base 4a8935e, head 2b947dc)

`guard.log`: exit 1.
- **PROTECTED_CHANGE (7):**
  - `.github/workflows/checks.yml`
  - `pyproject.toml`
  - `src/smi_runtime/AGENTS.md`
  - `tools/AGENTS.md`
  - `tools/check.py`
  - `tools/h1/AGENTS.md`
  - `tools/h1/evidence.py`
- **TEST_CHANGE and ASSERTION_CHANGE:** only at the approved lines:
  - `tests/h1_support.py:87`
  - `tests/test_h1_integration.py:9, 19, 22`
  - `tests/test_h1_round6.py:237`
  - `tests/test_h3_docs_freshness.py:1160, 1164, 1174, 1468, 1478`
  - `tests/test_h3_registries.py:1036, 1046`

  The C3 change stays inside the approved function of `tests/test_h3_registries.py`, now lines 1036–1051.
- I approved nothing.

## Known limits (unchanged by this round)

- The parallel mode is off by default on this machine (Docker Desktop forwarding resets; remedy: a native test PostgreSQL).
- Load-timing tests under parallel load: the A5/A7 deadlines and `test_metadata_fifo_refused_promptly`.
- The `test_h1_round6` ready-file race.
- The ruff file-and-code baseline, gitleaks not added, pip-audit in CI only, and the `resolve_cost_attribution` statement not enforced.
- The pre-existing read-only-tree class in the H3 test helpers (`tests/test_h3_registries.py`, `tests/test_h3_docs_freshness.py`) is out of scope (C2, non-binding follow-up).
