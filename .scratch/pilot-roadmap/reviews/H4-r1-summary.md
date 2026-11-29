# H4 round 1 summary (neutral)

Ticket: H4, Hypothesis strategy library and metamorphic helpers. Base `829634ddf9f133b77cea809ab2fc6b8ea54e8172`. Code head `144bc9191a0e59710cea700d8feaeebcbdfc977a`.

## Files

- `pyproject.toml`: `"hypothesis==6.170.15"` in `[dependency-groups].dev`.
- `uv.lock`: package `hypothesis` 6.170.15 (dependency `sortedcontainers`).
- `tests/edge_cases/__init__.py`, `profile.py`, `text.py`, `composition.py`, `hostile.py`, `metamorphic.py` (new).
- `tests/edge_cases/AGENTS.md` (new), `tests/edge_cases/CLAUDE.md` (new relative symlink to `AGENTS.md`).
- `tests/test_edge_cases_text.py`, `tests/test_edge_cases_composition.py`, `tests/test_edge_cases_hostile.py`, `tests/test_edge_cases_library.py`, `tests/test_edge_cases_database.py` (new).
- `docs/development.md`: new section "Hypothesis strategy library".
- `src/`: no change.

## Behaviour

- Importing `edge_cases` registers and loads the Hypothesis profile `smi-check`:
  - `max_examples=100`, `deadline=None`, `derandomize=True`;
  - `database=None`, `print_blob=True`, `report_multiple_bugs=False`.
- The import also calls `set_hypothesis_home_dir` with a new `tempfile.mkdtemp` directory, which is removed at process exit.
- `edge_cases.CATALOG_ROWS` has 25 keys, C1.1–C1.8, C2.1–C2.8 and C3.1–C3.9.
  - C3.8 maps to `NotApplicable('H4 reads no other language; no reader exists to generate for.')`.
  - Each other key maps to a function in `edge_cases.text`, `edge_cases.composition`, `edge_cases.hostile` or `edge_cases.metamorphic`.
- `edge_cases.run_property(strategy, check, implementation)` applies `@given(strategy)` to `check(implementation, example)` and calls it.
- `metamorphic.assert_never_adds(without, with_constraint)` raises `AssertionError` in two cases:
  - the result without the constraint is empty;
  - the constrained result has an item that is not in the result without the constraint. The message names the items.
- `metamorphic.assert_cap_after_filter(result, items, keep, cap)` behaves as follows:
  - it raises `AssertionError` when no item is kept;
  - it raises `AssertionError` when `result` differs from the first `cap` kept items, with a message that names the missing and the extra items;
  - otherwise it returns the cap-then-filter list.
- The strategies generate the classes, the exclusions and the fixed values that contract rows E1–E25 state.

## Tests

- 185 new tests: 171 without a database and 14 on PostgreSQL (`test_e11_publication_window_precedes_member_cap` and 13 parametrized `test_e24_postgresql_tamper_values`).
- Each strategy and helper of `CATALOG_ROWS` has a property test against a product function and a near-miss test. The near-miss test applies the same property to a wrong implementation in the test file, inside `pytest.raises(AssertionError)`.
- Each "fixed:" input of the contract has a fixed-example test.
- The guard tests (E19) launch `sys.executable tools/check_test_integrity.py` in a synthetic repository.

## Runs

- Two runs of the H4 files through the managed wrapper: 185 passed each, with identical outcomes.
- One run with a foreign `VIRTUAL_ENV` and its `bin` first on PATH, `SMI_CHECK_BASE` and `COVERAGE_FILE` set, `--offline` and the python-stage options of `tools/check.py`: 185 passed.
- One run of the 171 non-database tests in a clone of 144bc91 after `uv sync --locked --offline --python 3.12`: 171 passed.
- After each run, `git status --porcelain` was empty and no `.hypothesis/` directory existed.
- Static checks:
  - ruff: passed;
  - types stage: 0 changed Python files;
  - import-linter: 11 kept, 0 broken;
  - `tools/check_docs.py`: passed.
- Dependency audit, 2026-11-29: `No known vulnerabilities found`, exit 0.
- Recorder `--label H4-r1`:
  - record `144bc9191a0e-1795929595529273000-092cb5158f9c496496bb69b7e1ed51b7.json`;
  - `CHECK_FAILED`, exit 1, `valid` true;
  - python and node stages `not_run`;
  - diagnostics: PROTECTED_CHANGE for `tests/edge_cases/AGENTS.md` and `tests/edge_cases/CLAUDE.md` only.

## Known limits

KL1–KL11 as in the contract. New: KL12. `uv sync --locked --offline` needs the cached wheel for the selected interpreter. A fresh environment on Python 3.13 needed an online sync for `hypothesis` 6.170.15.
