# H3 round 5: summary of changes since b6742de

Range `b6742de..28faac7` (code head `f31fd86`; evidence commits `74dca01` and `28faac7`; recorded head `28faac7`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Findings H3-R4-C1, C3, C4 and C2.

Files changed outside `.scratch/`: `tests/h3_registry_scan.py`, `tests/test_h3_registries.py`, `docs/development.md`.

## Behaviour

- `tests/h3_registry_scan.py` `leaves` (C1):
  - A `BinOp` with op `Add` or `Mod` yields `(line, None)` when an operand of its flattened `Add`/`Mod` chain is a `str` constant or an f-string. The new `_concatenates_text` reads the chain with an explicit stack.
  - A `BinOp` with another op is one operand.
  - A `bytes` constant is no longer a string operand.
- `tests/h3_registry_scan.py` client slot walk (C1):
  - The top-level scan of `_client_leaves` moved into `_top_level`, which returns a `_TopLevel` record. `_operands` gives the operand ranges.
  - The new `_concatenation_line` yields `None` when a `+` operand, after `_ungroup`, is one string or template token, or is a `+` chain with such an operand at any depth.
- `tests/h3_registry_scan.py` `_top_level` (C3):
  - A top-level `<<`, `>>`, `>>>`, single `|`, `&` or `^` sets `numeric`.
  - A `-` after a token that ends an operand (new `_ends_operand`, `JS_PREFIX_WORDS`) is binary. When the last top-level additive operator is a binary `-`, `numeric` is set. Otherwise only the `+` positions after the last binary `-` split the chain.
  - A range with `numeric` and without `?:` or logical operators yields nothing.
- `tests/h3_registry_scan.py` (C4):
  - The new `_member_name` is true for an identifier after `.` or `#`.
  - Such an `in`/`instanceof` does not set `compare`.
  - A member name ends an operand.
- `tests/h3_registry_scan.py` `_js_template` (C2):
  - In a substitution, `//` and `/*` comments and regex literals in regex position are skipped as units, and their braces, quotes and backticks have no effect.
  - Regex position uses the new shared `JS_REGEX_PREFIXES`, which `js_tokens` also uses, with the same values.
  - The new `_js_regex_end` skips a regex body and its flags, and stops at the line end.
  - Line counting continues through comments and regex literals.
- Real tree:
  - The client tokens and slots of the 6 client files are the same as at `b6742de` and at `33a3ff2`.
  - `clause_a()`, `client_literals()` and the problems list of `documented()` are empty.

## Documentation

- `docs/development.md`:
  - Client lexer paragraph: comments and regex literals in a substitution (C2).
  - Slot-expression paragraph: the Python `+`/`%` chain sentence and the client concatenation sentence (C1), and the shift, bitwise and subtraction sentences (C3).

## Tests

- `tests/test_h3_registries.py`:
  - `test_h3r4_c1_concatenation_chains_build_a_code` (9 rows)
  - `test_h3r4_c1_grouped_nested_client_concatenation_builds_a_code` (4)
  - `test_h3r4_c1_deep_concatenation_chains_are_walked_without_recursion`
  - `test_h3r4_c1_doubling_the_chain_depth_keeps_time_bounded`
  - `test_h3r4_c3_numeric_outer_operators_are_not_slot_leaves` (14)
  - `test_h3r4_c3_subtraction_follows_left_associativity` (7)
  - `test_h3r4_c4_member_names_in_and_instanceof_are_not_comparisons` (6)
  - `test_h3r4_c4_member_names_end_an_operand` (4)
  - `test_h3r4_c2_comments_and_regex_in_substitutions_do_not_hide_later_code` (6)
  - `test_h3r4_c2_comment_in_substitution_lexes_as_one_template` (4)

  Count 246 → 302.
- `tests/test_h3_docs_freshness.py` 342, `tests/test_h3_registries_db.py` 16 and `tests/test_h3_registry_golden.py` 31 are unchanged. The H3 total is 635 → 691.
- No test file, helper or fixture that exists at the ticket base was changed.

## Checks

- All four H3 test files, managed run `implementor-20261123210634-7207` at `74dca01` (code head `f31fd86` plus evidence logs): 691 passed.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0.
- Guard against `fb3552c`: exit 1 with 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (the approved helper lines), the same list as before.
- Check record `H3-r5` at `28faac7`, run `implementor-20261123210734-9437`.
  - Result: exit 1, `CHECK_FAILED`, `valid: true`, test stages not run.
  - Diagnostics: the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines.
  - Record: `.scratch/pilot-roadmap/harness/check-records/28faac747d08-1795435656922515000-e5b8f8e79c614db6b7aef7d53e59f760.json` (control checkout).
- Full managed pytest run `implementor-20261123210752-10067` at `28faac7`: exit 0, 4028 passed, 0 failed.
