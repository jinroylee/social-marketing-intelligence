# H5 round 2: summary of changes since 9629726

Range `9629726..` the H5-fix1 report commit. Ticket base `4a8935e`. Findings H5-R1-C1 to H5-R1-C8.

## Files

- `tools/check.py`
- `pyproject.toml` (`[tool.importlinter]` I5)
- `docs/development.md`, `docs/user-guide.md`, `tools/AGENTS.md`
- `tests/test_h5_static_tools.py`, `tests/test_h5_check_speed.py`
- `tests/test_h3_registries.py` (lines 1036–1051 of the converted template-depth test)
- Scratch: `implementor/H5-fix1-report.md`, `implementor/H5-fix1-evidence/`

## Behaviour

- **`tools/check.py`:**
  - In the types stage child, a stderr line matching `^[^\n]+: \[mypy\]: ` makes the stage exit 2; mypy's own nonzero code still wins.
  - `--static` and `--parallel` are in one mutually exclusive argparse group: together they exit 2 with the `INPUT_INVALID` line before the guard.
- **`pyproject.toml`:** the I5 `ignore_imports` adds `smi_monitoring -> smi_campaigns.responses` and `smi_monitoring -> smi_campaigns.responses.**`.
- **`docs/development.md`:**
  - The synopsis is `[--base REV] [--static] [--parallel]`.
  - The `--static` sentence comes before the `--parallel` sentence, and the refusal of the pair is stated.
  - The printed python-stage command starts with `COVERAGE_FILE="$(mktemp -d)/.coverage"`.
- **`docs/user-guide.md`:** the shared-check list is the ten stages, and the dev-tool sentence names the static tools.
- **`tools/AGENTS.md`:** states the `--static`/`--parallel` refusal.

## Tests

- **`tests/test_h5_static_tools.py`:**
  - `copy_sources` (copies without modes, then owner-writable) and `test_source_copy_is_writable_from_a_read_only_tree`.
  - `controlled_main` and 7 tests for the early-exit paths of `tools/check.py`.
  - `test_r10_an_invalid_mypy_option_value_fails_the_types_stage` (2 cases).
  - `test_r38_…` with a module parameter (4 cases).
  - `test_r19_docs_state_the_current_check_and_options`.
  - `test_static_with_parallel_is_refused_as_invalid_input` and `…_in_process_before_the_guard`.
  - `test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree`.
- **`tests/test_h5_check_speed.py`:** `test_r41_the_template_count_fails_on_a_reader_error_reply`; R35 checks the reader reply and a positive count.
- **`tests/test_h3_registries.py`:** the converted test checks the reader reply and `cost(8000) − base > 0`.
- **Counts:**
  - touched-module tests: 1075 passed;
  - changed-line coverage against `4a8935e`: 100.0 % (68 lines);
  - guard: 7 PROTECTED_CHANGE plus the approved test lines.
