# H3 round 4: summary of changes since 33a3ff2

Range `33a3ff2..c662119` (code head `b8abb75`; evidence commits `7fceafb` and `c662119`; recorded head `c662119`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Findings H3-R3-C3, C1, C2 and C4.

Files changed outside `.scratch/`: `tests/h3_registry_scan.py`, `tests/test_h3_registries.py`, `docs/development.md`.

## Behaviour

- `tests/h3_registry_scan.py`, H3-R3-C3: no code change.
- `tests/h3_registry_scan.py`, H3-R3-C1:
  - The new `_ungroup` removes the parentheses that only group a token range.
  - `_client_leaves` applies it to each range and to each operand of a top-level `+` chain. A chain with an operand that is one `string` or `template-expression` token after the strip yields `(line, None)` once.
- `tests/h3_registry_scan.py`, H3-R3-C2, in `_client_leaves`:
  - A range with a top-level `=>` before any top-level `?` yields nothing.
  - A range without a top-level `?:`, `||`, `&&` or `??` yields nothing when it has a top-level `==`, `===`, `!=`, `!==`, `<`, `>`, `<=`, `>=`, `in` or `instanceof`.
  - Runs of `<<` and `>>`/`>>>` are not comparisons.
  - An arrow after the first top-level `?` stays inside its `?:` branch.
- `tests/h3_registry_scan.py`, H3-R3-C4:
  - The new `_js_template` reads a backtick template with an explicit stack.
  - In a `${…}` substitution, braces nest. Quoted strings and templates are skipped as whole units, with escapes, and line ends are counted.
  - The template ends at a backtick of its own text. A template with a substitution is one `template-expression` token with value `None`. A plain template is a `string` token decoded by `js_unescape`.
  - `js_tokens` uses `_js_template` for backticks. The `'`/`"` branch is otherwise unchanged.
- Real tree:
  - For the 6 client files, `js_tokens` and `client_error_slots` give the same results as at `33a3ff2`.
  - `clause_a()`, `client_literals()` and the problems list of `documented()` are empty.

## Documentation

- `docs/development.md`:
  - The client lexer paragraph: where a template ends (C4).
  - The slot-expression paragraph: the concatenation sentence (C1), and the arrow-function and comparison sentences (C2).

## Tests

- `tests/test_h3_registries.py`:
  - `test_h3r3_c3_nullish_operands_are_slot_leaves` (5 rows, R154)
  - `test_h3r3_c1_grouped_concatenation_operands_build_a_code` (9 rows)
  - `test_h3r3_c2_comparisons_and_arrow_functions_are_not_slot_leaves` (8 rows)
  - `test_h3r3_c2_arrow_and_comparison_follow_javascript_precedence` (10 rows)
  - `test_h3r3_c4_nested_templates_are_one_run_time_built_leaf` (6 rows)
  - `test_h3r3_c4_nested_template_lexes_as_one_token`
  - `test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion`
  - `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded`
  - `test_h3r3_c4_template_lines_continue_through_substitutions`

  Count 204 → 246.
- `tests/test_h3_docs_freshness.py` 342, `tests/test_h3_registries_db.py` 16 and `tests/test_h3_registry_golden.py` 31 are unchanged. The H3 total is 593 → 635.
- No test file, helper or fixture that exists at the ticket base was changed.

## Checks

- All four H3 test files, managed run `implementor-20261123192523-2006` at `7fceafb` (code head `b8abb75` plus evidence logs): 635 passed.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0.
- Guard against `fb3552c`: exit 1 with 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (the approved helper lines), the same list as before.
- Check record `H3-r4` at `c662119`, run `implementor-20261123192635-4399`.
  - Result: exit 1, `CHECK_FAILED`, `valid: true`, test stages not run.
  - Diagnostics: the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines.
  - Record: `.scratch/pilot-roadmap/harness/check-records/c662119434e5-1795429597550235000-9ff2b12c7cb74cfb902e70835af85722.json` (control checkout).
- Full managed pytest run `implementor-20261123192657-5068` at `c662119`: exit 0, 3972 passed, 0 failed.
