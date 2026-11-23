# H3 round-2 corrections (ticket H3-fix3)

Scope: H3-R2-C1, C2, C3 and C4 of `reviews/H3-r2/accepted.md`. Constraints 45 and 46 and rows R150–R153 are unchanged. Their tests pass at the new head. Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Start head `2cc39e7`. Code head `8a07cbe`. Recorded and fully tested head `2be28b8` (the code head plus the pre-recorder evidence logs).

The logs are in `.scratch/pilot-roadmap/implementor/H3-fix3-evidence/`.

## Per finding

### H3-R2-C1: marked-list entries are the AC2(a) code spans

- Test commit `0512ddf`. Fix commit `ce84adf`.
- Test: `tests/test_h3_registries.py::test_h3r2_c1_marked_list_entries_are_ac2_code_spans`, with the six bodies of the finding: `multiline-unknown`, `multiline-known`, `escaped-backticks`, `unequal-closing`, `only-unequal` and `control`.
- Before (`C1-before.log`): 5 failed, 1 passed (the control). The results were:
  - multiline-unknown: `[]` (the line-4 finding was missing).
  - multiline-known: `list misses ['provider_pending']`.
  - escaped-backticks: `'gone_wait\\' is not a code`.
  - unequal-closing: `'gone_wait' is not a code`.
  - only-unequal: `[]` (the "list misses" finding was missing).
- After (`C1-after.log`): 6 passed. The R60, R96, R144, C11 and C12 tests and the documented-list tests pass (28 passed in that selection).
- Fix: `documented_lists` keeps the opening marker's name and line. At the closing marker, the region's entries are `(span.line, span.text.strip())` for each AC2(a) span from `freshness().parse_markdown(text)` with opening line < `span.line` < closing line. The per-line regex collection is removed. Marker detection, `inside_spans`, the marker findings and the messages in `documented` are unchanged.
- Real tree (IMPLEM-008): all 92 checked documents give the same regions and findings as before (`C1-real-tree-regions.log`). There are four regions with 5, 7, 6 and 2 entries, and `documented(ROOT)[1] == []`.
- Docs: `docs/development.md` "Documented lists" says that the entries are the freshness check's inline code spans that open between the markers.

### H3-R2-C2: a `project` that is not a table declares no script

- Test commit `e912304`. Fix commit `e1e52d7`.
- Test: `tests/test_h3_docs_freshness.py::test_h3r2_c2_non_table_project_is_an_undeclared_script`. It has the finding's texts (`project = 1`, `[]`, `"bad"` and the control `[project]\nscripts = 1`). It also has `project = true`, `project = 2024-01-01`, `[project]\nscripts = []`, `project = { scripts = "pkg.cli:main" }` and `[[project]]` (catalog C3 row 5, IMPLEM-002).
- Before (`C2-before.log`): 6 failed, 3 passed. Each failure was an uncaught `AttributeError` (`'int'`, `'list'`, `'str'`, `'bool'` or `'datetime.date'` `object has no attribute 'get'`). The `[[project]]` row also failed, because its value is a list. The rows where `project` is a table already passed.
- After (`C2-after.log`): 41 passed, the C3/R150 and R111 rows included.
- Fix: `Corpus.console_script` decodes the document, and then reads `project` only when it is a dict and `scripts` only when it is a dict. Otherwise the script is not declared and the function returns `None`. The span gives `Missing command … "smi-ingest"` with exit 1. The constraint 45 target rule is unchanged.
- Docs: no change. `docs/development.md` already says that a console script exists when `[project.scripts]` of `pyproject.toml` declares it.

### H3-R2-C3: client strings are decoded as JavaScript decodes them

- Test commit `516d662`. Fix commit `2014572`.
- Tests:
  - `tests/test_h3_registries.py::test_h3r2_c3_escaped_client_strings_are_decoded`. It runs (a) over the keys `code`, `\x72etry_kind` and `\u{6e}ext_action`, plus the identity-escape control `co\de`, through `clause_a` on a copy of `api.mjs`. Each row also asserts (b), `js_literals("const q = '\x63onfiguration-required';") == [(1, 'configuration-required')]`.
  - Added: `test_h3r2_c3_escaped_client_literals_are_decoded`. It covers `\x`, `\u` and `\u{}` in single quotes, double quotes and a plain template; a line continuation with LF and with CRLF; the identity escape `\-`; and the controls `\n` and `\0`, whose decoded value is not a code.
- Before (`C3-before.log`): 9 failed, 3 passed.
  - The three escaped keys gave `[]` from `clause_a`.
  - The identity-control row passed (a) but failed (b).
  - The literal rows `x-escape`, `u-escape`, `u-brace-template`, `line-continuation` and `crlf-continuation` gave `[]`.
  - The identity and the `\n` and `\0` controls passed.
- After (`C3-after.log`): 12 passed. Both registry test files: 214 passed.
- Fix: the new `js_unescape(raw)` replaces `re.sub(r'\\(.)', r'\1', raw)` in `js_tokens`. It decodes:
  - `\xHH`, `\uHHHH` and `\u{H…}` to their code point. A `\u{…}` value above U+10FFFF keeps its text.
  - `\n \r \t \b \f \v \0` to their control character.
  - A backslash before LF, CR, CRLF, U+2028 or U+2029 to nothing.
  - Any other `\c` to `c`.

  Comment, regex-literal and substitution handling, the C10 key rule and the slot walk are unchanged.
- Real tree (IMPLEM-008): the 6,425 tokens of the 7 client files have the same values before and after (`C3-real-tree-tokens.log`). `clause_a` and `client_literals` are `[]`. The registry equality test passes.
- Docs: `docs/development.md`, in the sentence about the client lexer.
- Not changed (outside "string-value decoding"): an identifier key with a Unicode escape (`{code: …}`, a row of the finding's evidence). Also unchanged is the line counter: an escaped line terminator inside a string does not increment it, so a later token on the same logical line is reported one line early. Neither is in the binding instruction.

### H3-R2-C4: only slot leaves of a client error object are checked

- Test commit `6fc8f58`. Fix commit `8a07cbe`.
- Test: `tests/test_h3_registries.py::test_h3r2_c4_only_slot_leaves_of_client_error_objects_are_checked`.
  - It has the four non-leaf entries and the two leaf entries of the finding.
  - Added non-leaf rows (IMPLEM-005, one per form): array `['gone_code']`, object `{kind: 'gone_code'}`, member access `'gone_code'.trim()`, a comparison operand of `&&`, a call inside `||`, and a substitution template inside a call.
  - Added leaf rows: the whole value, `||`, `&&`, a nested ternary inside parentheses, double grouping, a substitution template after `||` (gives `API slot builds a code at run time`), and the concatenation `'gone_' + y` (gives `API slot builds a code at run time`, as `leaves` does for a Python `BinOp` with a string side).
- Before (`C4-before.log`): 11 failed, 8 passed. The ten non-leaf rows each gave a finding (for example `unregistered API code 'transport-label'`, or `… builds a code at run time` for the template in a call). The concatenation gave `unregistered API code 'gone_'`.
- After (`C4-after.log`): 21 passed, with the two tests added in the fix commit. The C10 test and `test_client_error_object_slots_are_read_with_conditional_leaves` (which checks the yield order) pass.
- Fix:
  - `client_error_slots` finds the end of the value with the unchanged rule and passes the token range to the new `_client_leaves(tokens, match, start, end)`.
  - The walk uses an explicit stack of ranges and a bracket-match table, `_brackets`, built once. It strips parentheses that wrap the whole range, which is O(1) for each pair.
  - Each level gets one pass over its top-level tokens. The pass finds the first ternary `?` (not part of `??` or `?.`) and its matching `:`, or else the top-level `||`/`&&`/`??` operators, or else the top-level `+` operators.
  - The ternary branches, or the logical operands, are pushed in source order. A single string token gives its value, and a template with a substitution gives `None`. A concatenation with a single string or template operand gives `None`. Anything else gives nothing.
  - `js_tokens`, `leaves` and the Python slot functions are unchanged.
- Added in the fix commit (IMPLEM-004):
  - `test_h3r2_c4_deep_client_slot_values_are_walked_without_recursion`: a ternary chain, an `||` chain, nested groups and nested branches, each 3,000 deep. Each gives every leaf and raises no `RecursionError`.
  - `test_h3r2_c4_doubling_the_slot_value_depth_keeps_time_bounded`: depth 4,000 against 8,000, with a CPU ratio of 3 or less.
  - Mutation probe, run by hand and not committed: one O(n) pass over the remaining slice for each level makes the doubling test fail with a ratio of 24.90/6.27 (`C4-doubling-mutation-probe.log`). The file was restored afterwards.
- Real tree: no file under `src/smi_review/static/client/` has a string slot value, before or after (`C4-real-tree-slots.log`). `clause_a` is `[]`.
- Docs: `docs/development.md`, in the slot-expression paragraph, for the client error object.
- Scope note: `??` is treated like `||` and `&&` (its operands are leaves). The instruction names `||` and `&&` and does not list `??` among the forms that are not yielded. ECMAScript groups `??` with the binary logical operators, and the walk before this fix yielded its string operands. No row of the contract names `??`.

## Verification

- New round-2 regression tests together: 48 passed (`regressions-final.log`).
- All four `tests/test_h3_*.py` files ran through `dbtest_lock.sh --managed implementor` (run `implementor-20261123155827-65453`, source SHA `8a07cbe`): 593 passed (`h3-all.log`).
- H3 test counts:
  - `test_h3_docs_freshness.py`: 342 (333 before)
  - `test_h3_registries.py`: 204 (165 before)
  - `test_h3_registries_db.py`: 16
  - `test_h3_registry_golden.py`: 31
  - Total 593 (545 before, 48 added).
- `uv run --locked ruff check src tests tools`: all checks passed (`ruff.log`).
- `uv run --locked python tools/check_docs.py`: exit 0, with `Documentation links, physical ERD coverage and instruction symlinks passed.` and `Documentation freshness passed.` (`check_docs.log`).
- Product recorder: run `implementor-20261123155927-67607`, `check_record.py --base fb3552c… --label H3-r3`.
  - Result: exit 1, `check_record: CHECK_FAILED`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2be28b820608-1795417169103713000-c6694eaf8a924aa3afe3a6c05da30421.json`.
  - Contents: `valid: true`, `sha: 2be28b820608693d34660fbe23056d1bf503861e`, `label: H3-r3`, `exit_code: 1`, `source_unchanged: true`, stages `python: not_run` and `node: not_run`.
  - Diagnostics: only the 17 `PROTECTED_CHANGE` lines and the 2 approved `TEST_CHANGE` helper lines. This is the same result as the H3-r1 and H3-r2 records.
- Full managed pytest run at `2be28b8`: run `implementor-20261123155946-68160` (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`, source SHA `2be28b8`): exit 0, `3930 passed in 2681.20s`, with 0 failed, 0 errors and 0 skipped (`full-suite.log`).

## Guard diagnostics

`tools/check_test_integrity.py --base fb3552c` gives exit 1 with 19 diagnostics (`guard.log`). The list is identical to the fix2 list (`diff` gives no difference):

- 17 `PROTECTED_CHANGE`: ten owner `AGENTS.md` files, `tools/AGENTS.md`, `tools/check_docs.py`, `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/generate_client_registry.py`, `tools/h1/git_inputs.py` and `tools/registry_literal_exceptions.toml`.
- 2 `TEST_CHANGE`: `tests/client/http-integration.mjs:10` and `tests/client/task-coverage.mjs:10` (the approved helper lines).

The only protected path this ticket touched is `tools/docs_freshness.py` (C2), which was already listed. There is no new diagnostic, and no approval was written or requested. No test file, helper or fixture that exists at the base was edited.

## Lessons applied

- IMPLEM-001: the round-1, fix1 and fix2 regressions and their controls are in the H3 files, and all 593 pass at the new head. R150–R153 pass.
- IMPLEM-002:
  - C1: the former and new region entries are the same on all 92 real documents.
  - C2: rows for each TOML value type of `project` and `scripts`.
  - C3: identity escapes, which the former code accepted, stay rows (`co\de`, `\-`).
  - C4: the leaf forms that the former walk reported (the whole value, `||`, `?:` branches, templates) stay rows. The new rejected forms each have a row.
- IMPLEM-003: the recorder and the full suite ran through the managed wrapper and the shared entry points.
- IMPLEM-004: C4 adds an iterative walk, a 3,000-deep test and a doubling test, and a mutation probe shows that the doubling test detects a quadratic walk.
- IMPLEM-005: one C4 row for each non-leaf mechanism and each leaf mechanism.
- IMPLEM-006: C3 covers each escape form in each string kind (single, double, template), and line continuation with LF and with CRLF.
- IMPLEM-007: `tools/check_docs.py`, the recorder and pytest ran for real.
- IMPLEM-008: real-tree comparisons for C1, C3 and C4, listed above.
- IMPLEM-014: `docs/development.md` sentences changed in the C1, C3 and C4 fix commits. C2 needed no change. No `AGENTS.md` states these rules.
- IMPLEM-017: the table below.
- Not applicable: IMPLEM-009, 010, 012, 013, 015 and 016. No new launched tool, refusal path, shared database state, path containment, stored JSON or second version was involved. IMPLEM-011: `client_error_slots` received its second correction (C10 in round 1 for keys, C4 now for values), so the C4 fix replaces the value boundary as a whole with the closed leaf grammar, and the C4 rows form the reproduction table.

## Catalog classes

- C3 hostile-input:
  - Row 1 (deep nesting): the C4 3,000-deep and doubling tests.
  - Row 5 (wrong type): the C2 rows.
- C4 doc-drift: the three `docs/development.md` sentences.
- C5 registry-drift: C3 and C4 keep the client emitter slots and the AC12 literals bound to the API registry.
- C6 behaviour-change, row 1: the real-tree before/after comparisons. `clause_a`, `client_literals` and `documented` give the same results on the real tree.
- C7 real-entry: the real `check_docs`, recorder and full-suite runs.
- C1 text-unicode: C3 decodes Unicode escapes (`\u`, `\u{}`) to code points. No text normalization changed.
- C2: not applicable. No cap or filter changed.

## Finding-to-test table (IMPLEM-017)

| Finding | Regression test | Added tests and controls |
| --- | --- | --- |
| R2-C1 | `test_h3r2_c1_marked_list_entries_are_ac2_code_spans` | control row; R60, R96, R144, C11, C12 tests; `test_marked_documented_lists_equal_their_registries` |
| R2-C2 | `test_h3r2_c2_non_table_project_is_an_undeclared_script` | control row; `test_c3_*` (R150); `test_r111_r113_console_scripts` |
| R2-C3 | `test_h3r2_c3_escaped_client_strings_are_decoded` | `test_h3r2_c3_escaped_client_literals_are_decoded`; `test_c10_*`; `test_client_registry_values_equal_the_python_registry` |
| R2-C4 | `test_h3r2_c4_only_slot_leaves_of_client_error_objects_are_checked` | `test_h3r2_c4_deep_client_slot_values_are_walked_without_recursion`, `test_h3r2_c4_doubling_the_slot_value_depth_keeps_time_bounded`, `test_client_error_object_slots_are_read_with_conditional_leaves`, `test_c10_*` |
