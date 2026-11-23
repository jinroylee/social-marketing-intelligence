# H3 round 3: summary of changes since 2cc39e7

Range `2cc39e7..2be28b8` (code head `8a07cbe`; recorded head `2be28b8`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Findings H3-R2-C1, C2, C3 and C4.

Files changed outside `.scratch/`: `tests/h3_registry_scan.py`, `tests/test_h3_registries.py`, `tests/test_h3_docs_freshness.py`, `tools/docs_freshness.py`, `docs/development.md`.

## Behaviour

- `tests/h3_registry_scan.py` `documented_lists`: a marked region's entries are the AC2(a) spans of `parse_markdown` whose opening line is between the opening and closing markers, each with its opening line and stripped text. The per-line backtick regex is removed. Marker handling and finding messages are unchanged. (C1)
- `tools/docs_freshness.py` `Corpus.console_script`: when `project` or `scripts` in `pyproject.toml` is not a table, the script is not declared. The span gives `Missing command … "<span>"` and exit 1, with no traceback. (C2)
- `tests/h3_registry_scan.py` `js_tokens`: string and plain-template values are decoded by the new `js_unescape`. It decodes `\xHH`, `\uHHHH`, `\u{H…}`, `\n \r \t \b \f \v \0` and line continuations, and `\c` gives `c`. This applies to the client slot keys and values and to the AC12 client literals. (C3)
- `tests/h3_registry_scan.py` `client_error_slots`: values are read by the new `_client_leaves`. The leaves are the whole value, the `?:` branches and the `||`/`&&`/`??` operands, through grouping parentheses. A template with a substitution, or a concatenation with a string operand, gives a run-time-built finding. Strings in calls, subscripts, array and object literals, member accesses and ternary conditions are not checked. The walk is iterative and uses the new `_brackets` table. (C4)
- Real-tree results: `documented`, `clause_a` and `client_literals` give no findings. The 92 documents' regions, the client token values and the client slots are the same as before.

## Documentation

- `docs/development.md`: the "Documented lists" paragraph (C1), the client lexer sentence (C3), and the slot-expression paragraph for client error objects (C4).

## Tests

- `tests/test_h3_registries.py`:
  - `test_h3r2_c1_marked_list_entries_are_ac2_code_spans` (6 rows)
  - `test_h3r2_c3_escaped_client_strings_are_decoded` (4 rows)
  - `test_h3r2_c3_escaped_client_literals_are_decoded` (8 rows)
  - `test_h3r2_c4_only_slot_leaves_of_client_error_objects_are_checked` (19 rows)
  - `test_h3r2_c4_deep_client_slot_values_are_walked_without_recursion`
  - `test_h3r2_c4_doubling_the_slot_value_depth_keeps_time_bounded`

  Count 165 → 204.
- `tests/test_h3_docs_freshness.py`: `test_h3r2_c2_non_table_project_is_an_undeclared_script` (9 rows). Count 333 → 342.
- `tests/test_h3_registries_db.py` 16 and `tests/test_h3_registry_golden.py` 31 are unchanged. The H3 total is 545 → 593.
- No test file, helper or fixture that exists at the ticket base was changed.

## Checks

- All four H3 test files, managed run `implementor-20261123155827-65453` at `8a07cbe`: 593 passed.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0.
- Guard against `fb3552c`: exit 1 with 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (the approved helper lines), the same list as before.
- Check record `H3-r3` at `2be28b8`, run `implementor-20261123155927-67607`.
  - Result: exit 1, `CHECK_FAILED`, `valid: true`, test stages not run.
  - Diagnostics: the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines.
  - Record: `.scratch/pilot-roadmap/harness/check-records/2be28b820608-1795417169103713000-c6694eaf8a924aa3afe3a6c05da30421.json` (control checkout).
- Full managed pytest run at `2be28b8`: run `implementor-20261123155946-68160` (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`, source SHA `2be28b8`): exit 0, `3930 passed in 2681.20s`, with 0 failed, 0 errors and 0 skipped.
