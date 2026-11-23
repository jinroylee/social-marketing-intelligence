# H3 round 6: summary of changes since ad742d8

Range `ad742d8..e1995b0`: code head `2d4c999`, evidence commit `e1995b0`, recorded head `e1995b0`. Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Items H3-R5-C1, H3-R5-C2 and rows R155–R159; constraints 48 and 49.

Files changed outside `.scratch/`:
- `tests/h3_js_scan.mjs` (new)
- `tests/h3_registry_scan.py`
- `tests/test_h3_registries.py`
- `docs/development.md`

## Behaviour

- **`tests/h3_js_scan.mjs`:**
  - It reads `{"files": [{name, source}]}` on stdin and prints one JSON object.
  - Parser: Acorn from `<tools>/node_modules/acorn`, version `8.15.0` only, run with `ecmaVersion: 2022, sourceType: 'module'` in a worker thread with a 512 MB stack. One plugin makes a keyword token after `?.` not allow an expression, as after `.`.
  - Output per file: `strings` (string literals and templates without a substitution), `properties` (key kind, key, flags, value index) and `nodes` (flat expression trees of property values).
  - Errors: `{"error": {"kind": "acorn"}}` for a missing or other-version package, and `{"error": {"kind": "syntax", "name": ...}}` for the first rejected source.
- **`tests/h3_registry_scan.py`:**
  - Removed: `js_tokens`, `_js_template`, `_js_regex_end`, `JS_REGEX_PREFIXES`, `_ends_operand`, `JS_PREFIX_WORDS`, `_member_name`, `_top_level`, `_TopLevel`, `_operands`, `_ungroup`, `_brackets`, `_is`, `LOGICAL_PAIRS`, `js_unescape`, `_js_escape`, `JS_ESCAPE`, `JS_SINGLE_ESCAPES` and `JS_LINE_TERMINATORS`.
  - Added: `JS_SCRIPT`, `JS_TOOLS`, `JS_INSTALL`, `SLOT_KEYS`, `NOT_INIT`, `JavaScriptReadError`, `JsFacts`, `js_facts`, `_literals` and `_error_slots`.
  - `js_facts` runs `node tests/h3_js_scan.mjs <ROOT>/tools` once per batch of sources. It raises `JavaScriptReadError` when `node` is not on PATH, when the package is missing or has another version (the message names `npm ci --prefix tools --ignore-scripts`), when a source is rejected (the message names the file), and when the script fails.
  - `js_literals` and `client_error_slots` take an optional `name`. `client_literals` and `unused_exceptions` read their client files in one batch. `clause_a` passes the api.mjs path.
  - `_client_leaves` and `_concatenation_line` walk the parsed expression tree. The leaves are conditional branches, logical operands, strings, templates and `+` chains with a string or template operand. Every other expression gives no leaf.
- **Results** that differ from `ad742d8`:
  - R157 rows, C1 rows, R158 rows (also with `?.return`, `?.typeof`, `?.in`) and R159.
  - A string and an object property inside a template substitution count.
  - `code: x + +'gone_'` gives []. `code: x = c ? 'gone_code' : y` gives []. An escaped identifier key `code` is a slot key. A block label `code:` is not a slot.
- **Real tree:** the string facts and error slots of the 7 client files are equal to those of `ad742d8`. `clause_a()`, `client_literals()` and `unused_exceptions()` are `[]`.

## Documentation

- `docs/development.md`, "Agreement test":
  - The reader sentences state the Acorn 8.15.0 parser, `tests/h3_js_scan.mjs`, the install command, the plugin, the read-error rule and R159.
  - The client slot sentences state the parsed-expression rules.

## Tests

- `tests/test_h3_registries.py` (302 → 372):
  - New tests and their row counts:
    - `test_h3r5_c1_numeric_literals_and_update_operators_bound_operands` (22)
    - `test_h3r5_r157_operand_ends_for_every_client_slot_key` (27)
    - `test_h3r5_c2_member_return_before_division_does_not_hide_later_code` (5)
    - `test_h3r5_c2_member_return_division_keeps_later_strings` (2)
    - `test_h3r5_r156_client_file_that_is_not_module_text_raises_naming_the_file`
    - `test_h3r5_r156_any_scanned_client_file_that_is_not_module_text_raises`
    - `test_h3r5_r156_missing_node_raises_naming_the_program`
    - `test_h3r5_r156_missing_locked_acorn_raises_with_the_install_command` (2)
    - `test_h3r5_r155_client_javascript_is_read_by_the_locked_acorn_parser`
    - `test_h3r5_c2_optional_member_keyword_before_division_is_a_division` (6)
    - `test_h3r5_c2_plain_acorn_still_rejects_an_optional_member_keyword_division`
    - `test_h3r5_r159_strings_and_properties_inside_substitutions_count`
    - `test_h3r4_c4_private_member_name_ends_an_operand`
  - Changed:
    - The `this.#in` row was removed from `R4_C4_MEMBER_OPERAND_ROWS`.
    - `test_h3r3_c4_nested_template_lexes_as_one_token`, `test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion`, `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` (now `time.perf_counter`), `test_h3r3_c4_template_lines_continue_through_substitutions` and `test_h3r4_c2_comment_in_substitution_lexes_as_one_template` assert on `scan.js_facts` string facts.
    - New helper `_string_facts`.
- `tests/test_h3_docs_freshness.py` (342), `tests/test_h3_registries_db.py` (16) and `tests/test_h3_registry_golden.py` (31) are unchanged. The H3 total is 691 → 761.
- No test file, helper or fixture that exists at the ticket base was changed.

## Checks

- All four H3 test files: 761 passed (managed run `implementor-20261124075042-69997`).
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0.
- Guard against `fb3552c`: exit 1, with 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (the approved helper lines).
- Check record `H3-r6` at `e1995b0`, run `implementor-20261124075246-73237`:
  - Result: exit 1, `CHECK_FAILED`, `valid: true`, test stages not run.
  - Diagnostics: the 17 `PROTECTED_CHANGE` and 2 approved `TEST_CHANGE` lines.
  - Record: `.scratch/pilot-roadmap/harness/check-records/e1995b0a6780-1795474367959468000-06c260f5acac44939d0bfb6d3fd410a7.json` (control checkout).
- Full managed pytest run: managed run `implementor-20261124075302-73755` at `e1995b0`: exit 0, 4098 passed, 0 failed, 0 errors, 0 skipped (2352 s; `full-suite.log`).
