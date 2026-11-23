# H3 fix6 report: client JavaScript read with Acorn (R155–R159, constraints 48 and 49)

## Context

- Ticket: `H3-fix6`. Start head `ad742d8`; ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.
- Inputs: `reviews/H3-r5/accepted.md` (H3-R5-C1, H3-R5-C2); constraints 48 and 49; rows R155–R159. The coordinator answers are in `answers/H3-fix6-decisions.md` (Q1–Q4, each option A).
- Lessons applied:
  - IMPLEM-001: the round-3 and round-4 reproductions were rerun.
  - IMPLEM-002: the old reader and the AST reader were compared over every existing row and the real tree.
  - IMPLEM-003: the evidence runs use the managed wrapper.
  - IMPLEM-004: depth-doubling timing, now in wall time including the node child.
  - IMPLEM-007: real `node`, `npm ci` and Acorn, no stubs.
  - IMPLEM-008: the real tree.
  - IMPLEM-011: one total boundary instead of a third lexer correction.
  - IMPLEM-014 and IMPLEM-016: docs/development.md is in the replacement commit.
  - IMPLEM-017: the row-to-test table below.
- Edge-case catalog classes:
  - C3: an invalid file, depth 3,000/16,000, and a missing program or package.
  - C4: docs.
  - C6: every existing caller is unchanged.
  - C7: real node and npm.

## Commits

| Item | Test commit | Replacement commit |
|---|---|---|
| H3-R5-C1 (+ R157 rows) | `19b08cb` test(H3): failing regression for R5-C1 | `2d4c999` |
| H3-R5-C2 / R158 (+ lexer row) | `ab0fc03` test(H3): failing regression for R5-C2 | `2d4c999` |
| R156 | `e5c1ec0` test(H3): failing regression for R5-R156 | `2d4c999` |
| R155 | `f952c66` test(H3): failing regression for R5-R155 | `2d4c999` |
| Q1–Q4 / R159 / constraint 49 | in the replacement commit (decided after the question) | `2d4c999` |

- `2d4c999` is `refactor(H3): read client JavaScript with Acorn (R155–R158)`, the one replacement commit. It holds the script, the scan rewrite, the adapted rows, the new rows and docs/development.md.
- `e1995b0` holds the evidence logs and is the recorded head. The report and summary are a later commit.

## Failing, then passing

Logs are in `.scratch/pilot-roadmap/implementor/H3-fix6-evidence/`.

- C1 (`C1-before.log`, run implementor-20261124074143-61868): 37 failed and 12 passed. The failures were the 11 finding rows and 5 `[]` rows of C1 and 21 R157 rows. A finding row failed as `assert [] == [Finding(... builds a code at run time)]`; a `[]` row failed as `assert [Finding(...)] == []`. The controls passed.
- C2 (`C2-before.log`, run implementor-20261124074208-62182): 6 failed and 1 passed.
  - Prefixes 0–3: `assert [] == [Finding(... 'gone_code')]`.
  - Prefix 4 (top-level `obj.return / 2`): the finding was on a shifted line.
  - The lexer row: `assert [] == [(1, 'x')]`.
  - The keyword `return /}`/` control passed.
- R156 (`R156-before.log`, run implementor-20261124074243-62513): 5 failed with `DID NOT RAISE RuntimeError`.
- R155 (`R155-before.log`, run implementor-20261124074257-62741): 1 failed, `assert ['js_tokens', ..., '_top_level', ...] == []`.
- The work-in-progress state at the question is in `question-replacement-wip.log` (run implementor-20261124074629-65846): 726 passed and 11 failed. The 11 failures were Q1–Q3 and the not-yet-tracked script.
- After the replacement (`regressions-after.log`, run implementor-20261124075032-69699): the round-5 tests, 70 passed.
- All H3 files (`h3-all.log`, run implementor-20261124075042-69997): 761 passed.

## What changed

- **New `tests/h3_js_scan.mjs`.**
  - It reads `{"files": [{name, source}]}` from stdin.
  - It loads Acorn from `TOOLS/node_modules/acorn` after it checks that the version is `8.15.0`. TOOLS is argv[2]; the scan passes `ROOT/tools`.
  - It parses each source with `ecmaVersion: 2022, sourceType: 'module'` in a worker thread with a 512 MB stack, because Acorn is recursive.
  - It prints flat JSON facts: `strings`, `properties` and `nodes` (the expression trees of property values, with child indexes).
  - For a missing or other-version package, or for the first rejected source, it prints an `error` object.
  - Its walks use explicit stacks.
  - Constraint 49 plugin `optionalMemberKeywords`: a keyword token after `?.` does not allow an expression, as Acorn does after `.`.
- **`tests/h3_registry_scan.py`.**
  - New: `JS_SCRIPT`, `JS_TOOLS`, `JS_INSTALL`, `SLOT_KEYS`, `JavaScriptReadError(RuntimeError)`, `JsFacts`, `js_facts(sources)` (one `node` call per batch), `_literals` and `_error_slots`.
  - Rewritten over facts: `js_literals(source, values, name=...)`, `client_literals` (one batch of all client files), `_client_leaves`, `_concatenation_line`, `client_error_slots(source, name=...)` and `unused_exceptions` (one batch).
  - `clause_a` passes the api.mjs path as the name.
  - The public names and finding texts are unchanged.
- **docs/development.md, "Agreement test":**
  - The lexer and escape sentences are replaced by the parser, the Node script, the install command, the plugin and the read-error rule. R159 is stated.
  - The client slot sentences are restated over the parsed expression: precedence, left-associative `+`/`-`, numeric/regex/postfix operands and member names.
  - tools/AGENTS.md does not describe the old reader and is unchanged.

Deleted Python lexer code (all from `tests/h3_registry_scan.py`):
- `js_tokens`
- `_js_template`, `_js_regex_end`
- `JS_REGEX_PREFIXES`
- `_ends_operand`, `JS_PREFIX_WORDS`, `_member_name`
- `_top_level`, `_TopLevel`, `_operands`, `_ungroup`, `_brackets`, `_is`, `LOGICAL_PAIRS`
- `js_unescape`, `_js_escape`, `JS_ESCAPE`, `JS_SINGLE_ESCAPES`, `JS_LINE_TERMINATORS`

The test `test_h3r5_r155_client_javascript_is_read_by_the_locked_acorn_parser` asserts that each of these names is absent.

## Coordinator decisions applied

- Q1 (A): the plugin is added.
  - New rows `test_h3r5_c2_optional_member_keyword_before_division_is_a_division` cover `?.return`, `?.typeof` and `?.in`, each in a template and at top level (6 rows).
  - `test_h3r5_c2_plain_acorn_still_rejects_an_optional_member_keyword_division`: plain Acorn 8.15.0 gives `Unterminated regular expression` for all three, and `node --check` accepts the text.
- Q2 (A): the `this.#in` row moved from `R4_C4_MEMBER_OPERAND_ROWS` to `test_h3r4_c4_private_member_name_ends_an_operand`. The fixture is `class K { #in = 1; m() { return {error: {code: 'gone_' + this.#in}}; } }`, with the same finding.
- Q3: the eight `js_tokens` rows assert on `scan.js_facts` string facts, with the same sources and depths. The doubling row times with `time.perf_counter`, ratio `<= 3`.
  - nested-template: `[(1, 'x')]`.
  - The four R4-C2 lexer rows: `[(k, 'x')]`.
- Q4 (A, R159): `test_h3r5_r159_strings_and_properties_inside_substitutions_count`. The adapted rows list the inner strings: deep-nested `[(1, '`'), (1, 'x')]`, lines-continue `[(2, 'c'), (5, 'x')]`.

## Old reader against Acorn reader

- **Real tree** (`real-tree-compare-ad742d8.log`): for each of the 7 client files (registry.mjs included), the (line, value) string facts and the error slots equal the old `js_tokens`/`client_error_slots` output at `ad742d8`. `clause_a()`, `client_literals()` and `unused_exceptions()` are `[]`.
- **Existing rows:** every row except those of Q1–Q4 keeps its result.
- **Behaviour changes that no row covers** (accepted by the coordinator; they follow JavaScript and the Python `leaves` grammar), from `question-old-vs-acorn-reader.log`:
  - `code: x + +'gone_'`: old None, now [].
  - `code: x = c ? 'gone_code' : y`: old 'gone_code', now [] (an assignment).
  - The identifier key spelled with an escape, `code: 'gone_code'`: old not a slot, now a slot.
  - The block label `if (y) { code: 'gone_code' }`: old a slot, now not.
  - Strings and properties in substitutions count (R159).
- **IMPLEM-001:** the round-3 and round-4 reproduction scripts give output byte-identical to the fix5 logs (`repro-r3.log`, `repro-r4.log`).

## Contract rows and tests (IMPLEM-017)

| Row / constraint | Test |
|---|---|
| R155, constraint 48 | `test_h3r5_r155_client_javascript_is_read_by_the_locked_acorn_parser`; every earlier client row in `test_h3_registries.py`; real-tree tests |
| R156 | `test_h3r5_r156_client_file_that_is_not_module_text_raises_naming_the_file`, `..._any_scanned_client_file_that_is_not_module_text_raises`, `..._missing_node_raises_naming_the_program`, `..._missing_locked_acorn_raises_with_the_install_command[package-missing, other-version]` |
| R157 | `test_h3r5_r157_operand_ends_for_every_client_slot_key` (27), `test_h3r5_c1_numeric_literals_and_update_operators_bound_operands` (22) |
| R158 | `test_h3r5_c2_member_return_before_division_does_not_hide_later_code` (5), `test_h3r5_c2_member_return_division_keeps_later_strings` (2), `test_h3r5_c2_optional_member_keyword_before_division_is_a_division` (6) |
| R159, constraint 49 | `test_h3r5_r159_strings_and_properties_inside_substitutions_count`, `test_h3r5_c2_plain_acorn_still_rejects_an_optional_member_keyword_division`, adapted rows deep-nested / lines-continue |
| IMPLEM-004 | `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded` (wall time, node included); the existing chain and slot-value doubling rows |

## Counts and checks

- H3 tests (`h3-counts.log`):

  | File | Tests |
  |---|---|
  | test_h3_docs_freshness.py | 342 |
  | test_h3_registries.py | 372 (was 302: 70 new round-5 tests; one row moved to its own test) |
  | test_h3_registries_db.py | 16 |
  | test_h3_registry_golden.py | 31 |
  | Total | 761 (was 691) |

  All passed in managed run implementor-20261124075042-69997.
- `ruff check src tests tools`: passed. `tools/check_docs.py`: exit 0. `npm ci --prefix tools --ignore-scripts`: exit 0 (`npm-ci.log`).
- Guard against `fb3552c` (`guard.log`): exit 1 with 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines (`tests/client/http-integration.mjs:10`, `tests/client/task-coverage.mjs:10`). This is the same list as in fix5, with no new diagnostic. tools/docs_freshness.py is unchanged and uses no JavaScript parser (AC9). I approved nothing.
- Recorder `H3-r6`: managed run implementor-20261124075246-73237, exit 1, `CHECK_FAILED`.
  - Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/e1995b0a6780-1795474367959468000-06c260f5acac44939d0bfb6d3fd410a7.json`.
  - Contents: `valid: true`, sha `e1995b0`, `source_unchanged: true`, stages python/node `not_run`.
  - Diagnostics: only the 17 `PROTECTED_CHANGE` and 2 approved `TEST_CHANGE` lines (`recorder.log`).
- Full suite: managed run `implementor-20261124075302-73755` at `e1995b0`: exit 0, 4098 passed, 0 failed, 0 errors, 0 skipped (2352 s; `full-suite.log`).
