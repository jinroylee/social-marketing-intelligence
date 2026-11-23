# H3 round 2: summary of changes since the round-1 head

Range `526e1f8..4cfebd5` (round-1 head `526e1f8`; code head `2d32095`; recorded head `4cfebd5`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Two correction tickets: H3-fix1 (PART 1: C1, C2, C4, C5, C6, C9, C10, C11, C12, G1) and H3-fix2 (PART 2: C3, C7/C8).

Files changed outside `.scratch/`: `tools/docs_freshness.py`, `tests/h3_registry_scan.py`, `tests/test_h3_docs_freshness.py`, `tests/test_h3_registries.py`, `docs/development.md`, `src/smi_review/configuration/AGENTS.md`.

## Documentation freshness check (`tools/docs_freshness.py`)

- Program entry files: the parser facts of a listed entry file are read in any directory and with any file name (`Corpus._entry_parser`, `Corpus._visit`). An entry file outside the module directories adds no classes, functions or bindings. Imports resolve under `src/` and `tools/`. (C1)
- Here documents: a body ends only at a line that is exactly the delimiter. For `<<-`, leading tabs are removed first. (C2)
- Tables: only a file whose basename is exactly `schema.sql` defines tables (`_is_schema_file`). (C4)
- Class members and parameters: the base-class walks (`_members`, `_class_parameters`) use an explicit stack. New helpers are `_base_infos` and `_dataclass_parameters`. (C5)
- Option tokens: `Corpus.option_tokens(include_tests)` is cached per corpus context. `Resolver.option` takes `include_tests`. (C6)
- `Span` has a new field, `end_line`. (C12)
- Console scripts: the target resolves only by a module-level `def` or `async def` of its name, including inside module-level `if`, `try`, `with` and `for` blocks. New `_module_statements`, `_module_functions` and `Corpus.module_functions`. `_module_bindings` uses `_module_statements` with unchanged results. (C3)
- Subcommands: `_FileVisitor` keys each parser by its enclosing function (or the module) and its spelling. The choices of a parser made by `add_parser` do not count at the start of the command. `Resolver.command` uses `facts.subcommands | facts.choices`. `ParserInfo.has_add_parser` is removed. (C7/C8)
- Real-tree results: `check_docs` passes. The start-of-command words of the 19 real entry files are unchanged. The `_module_bindings` sets of the 302 tracked `.py` files are unchanged.

## Registry scan (`tests/h3_registry_scan.py`)

- `ERROR_CALLS` is replaced by `error_classes(root)`, the `EvidenceError` subclasses defined under `src/`. On the real tree these are `EvidenceError`, `InterpretationFailure` and `XCollectionError`. `code_slots` takes `errors`. (C9)
- `client_error_slots` accepts quoted keys `code`, `retry_kind` and `next_action`. (C10)
- `checked_documents` uses the freshness check's `checked_documents(read_listing(root))`, filtered to regular files (92 documents on the real tree, as before). (C11)
- `documented_lists` does not read a marker on a line inside a multi-line code span. It splits lines with the freshness `LINE_END`. (C12)

## Documentation

- `docs/development.md`: sentences for C1, C2, C3, C4, C7/C8, C9, C10, C11 and C12.
- `src/smi_review/configuration/AGENTS.md`: the `REASONS`/`STATUSES` paragraph names `smi_costs.codes`, `smi_monitoring.recent.codes` and `smi_monitoring.polling.codes`, with the counts of the codes used from each. (G1)

## Tests

- `tests/test_h3_docs_freshness.py`: new tests `test_c1_*` (3), `test_c2_*`, `test_c3_*` (2), `test_c4_*`, `test_c5_*` (3), `test_c6_*`, `test_c7_*` (3), `test_c8_*`. Count 269 → 333.
- `tests/test_h3_registries.py`: new tests `test_c9_*`, `test_c10_*`, `test_c11_*`, `test_c12_*` (2), `test_g1_*`. Count 141 → 165.
- `tests/test_h3_registries_db.py` 16 and `tests/test_h3_registry_golden.py` 31 are unchanged. The H3 total is 457 → 545.
- No test file, helper or fixture that exists at the ticket base was changed in this range.

## Checks

- All four H3 test files, managed run `implementor-20261123141112-41707` at `2d32095`: 545 passed.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0.
- Guard against `fb3552c`: exit 1 with 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (the approved helper lines). This is the same list as round 1.
- Check record `H3-r2` at `4cfebd5`: exit 1, `CHECK_FAILED`, `valid: true`, test stages not run. Its diagnostics are the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines. Record `.scratch/pilot-roadmap/harness/check-records/4cfebd5d02a1-1795410747987292000-8c501144df7448909d2a153ba20fb5d8.json` (control checkout).
- Full managed pytest run at `4cfebd5`: run `implementor-20261123141251-44942` (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`, source SHA `4cfebd5`): exit 0, `3882 passed in 2400.46s`, with 0 failed, 0 errors and 0 skipped.
