# H3 fix4 report: round-3 corrections

Ticket: H3-fix4. Start head `33a3ff2`. Code head `b8abb75`. Recorded and fully tested head `c662119` (code head plus evidence logs `7fceafb`, `c662119`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.

Input: `.scratch/pilot-roadmap/reviews/H3-r3/accepted.md` (H3-R3-C3, C1, C2, C4, in that order). I opened nothing else under `reviews/H3-r3/`. Constraint 47 and row R154 are read from `reviews/H3-constraints.md` and `contracts/H3-contract.md`. Constraints 45 and 46 and rows R150–R153 are unchanged: `tools/docs_freshness.py` was not edited in this ticket, and the 342 tests of `tests/test_h3_docs_freshness.py` pass.

Lessons applied: IMPLEM-001 (round-3 reproductions rerun at the new head), IMPLEM-002 (old accept/reject sets kept as rows: the existing `C4_NOT_LEAVES`/`C4_LEAVES` rows and the controls), IMPLEM-003 (all test runs through the managed wrapper and the recorder), IMPLEM-004 (depth and doubling tests for the new template scan), IMPLEM-008 (real-tree comparison), IMPLEM-011 (step-back note below; `_client_leaves` had its second and third correction), IMPLEM-014 (docs sentences in the same fix commit), IMPLEM-017 (row-to-test map below). Edge-case catalog: C3 row 1 (deep nesting: 3,000 nested templates), C4 row 1 (docs sentences), C5 (API slot codes), C6 row 1 (real-tree results unchanged).

## Per finding

### H3-R3-C3 — `??` operands are slot leaves (guard only)

- Test commit `072d37c` `test(H3): R3-C3 guard for ?? operands`. There is no fix commit, as the finding says.
- `test_h3r3_c3_nullish_operands_are_slot_leaves`, the five R154 entries. It passes at the head, as the ticket expects: `C3-guard-at-head.log`, run `implementor-20261123191809-92772`, `5 passed`.
- `LOGICAL_PAIRS`, the `_client_leaves` docstring and the `??` words of `docs/development.md` are unchanged.

### H3-R3-C1 — grouped concatenation operands

- Test commit `a9fab32`. Before: `C1-before.log`, run `implementor-20261123191830-93082`, `9 failed`. Each failure is `assert [] == [Finding(... 'API slot builds a code at run time')]`, the cause the finding names (a grouped operand is more than one token).
- Fix commit `45fcf14`:
  - A new helper, `_ungroup(tokens, match, start, end)`, removes the parentheses that only group a range, with the `match` table.
  - The whole-range strip and the strip of each `+` operand both use `_ungroup`. An operand counts as a string when, after the strip, it is one `string` or `template-expression` token.
  - `docs/development.md`: the concatenation sentence of the slot-expression paragraph now says "also inside parentheses that only group".
- After: `C1-after.log`, run `implementor-20261123191856-93410`, the H3 files without the DB file: `591 passed`.

### H3-R3-C2 — comparisons and arrow functions

- Test commit `0899c58`. Before: `C2-before.log`, run `implementor-20261123191959-95435`, `6 failed, 2 passed`. The six fail with `assert [Finding(...)] == []` (three run-time-built findings for comparisons, three `unregistered API code 'transport-label'` for arrow bodies). The two control rows pass.
- Fix commit `e9cb389`, in `_client_leaves` only:
  - The top-level pass records an arrow (`=` then `>`) and comparisons: `==`/`===` (an `=` before `=`), `!=`/`!==` (`!` before `=`), `<`, `>`, `<=`, `>=`, and the identifiers `in` and `instanceof`.
  - A run of `<<` or `>>`/`>>>` is skipped and is not a comparison.
  - An arrow seen before any `?` ends the pass, and the range yields nothing. This check comes before the `?:` and logical splits.
  - A comparison makes the range yield nothing, but only when the range has no top-level `?:` or logical operator.
  - The docstring and `docs/development.md` (two sentences after "is outside the slot") state this.
- Decision inside the instruction: an arrow that comes *after* the first top-level `?` is in a `?:` branch. JavaScript precedence puts it there, and `leaves` treats a Python `lambda` in an `IfExp` branch the same way. So the arrow hides only that branch, and the other branch is still checked.
  - The fix commit adds `test_h3r3_c2_arrow_and_comparison_follow_javascript_precedence` (10 rows) to fix this decision and the neighbouring forms: an arrow in either branch, `?:`/logical before a comparison, a grouped comparison or a shift as a `+` operand, `=`, `in`, `instanceof` and `>=`.
- After: `C2-after.log`, run `implementor-20261123192114-96006`: `609 passed`.

### H3-R3-C4 — nested substituted templates

- Test commit `9863af4`. Before: `C4-before.log`, run `implementor-20261123192228-98220`, `7 failed`.
  - The six slot rows fail with `assert [] == [Finding(...)]`.
  - The lexer row fails with `At index 1 diff: ('string', '}', 1) != ('string', 'x', 1)`. That is the spurious `'}'` string the finding names.
  - I wrote the lexer row as "the string and template tokens are exactly `[('template-expression', None, 1), ('string', 'x', 1)]`, and the token after the template is `;`". The looser form ("one template token, and `'x'` somewhere after it") passes at head. It would not fail for the named reason.
- Fix commit `b8abb75`:
  - A new helper, `_js_template(source, i, line)`, reads a template with an explicit stack (`` ` `` template text, `$` substitution, `{` brace).
  - In a substitution, `{`/`}` nest. Quoted strings (with escapes) and templates (with their own substitutions) are whole units, and every line end counts.
  - The outer template ends only at a backtick of its own text. It gives one token, `template-expression`/`None` at its start line, or a plain `string` decoded by `js_unescape` as before.
  - The `'`/`"` branch of `js_tokens` is unchanged, except that it no longer handles a backtick.
  - Comments, regex literals, identifiers, `js_unescape`, `_client_leaves`, `client_error_slots` and `js_literals` are unchanged.
  - `docs/development.md`: the client lexer paragraph says where a template ends.
  - The same commit adds three tests:
    - `test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion`: depth 3,000, one token.
    - `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded`: 8,000 against 16,000, ratio ≤ 3 (IMPLEM-004).
    - `test_h3r3_c4_template_lines_continue_through_substitutions`.
- After: `C4-after.log`, run `implementor-20261123192344-99027`: `619 passed`.

## Reproductions and real tree (IMPLEM-001, IMPLEM-008)

- `r3-reproductions-after.log`: every evidence row of the three findings, run at the code head through `client_error_slots` and `clause_a` on a copied tree.
  - All C1 rows and the C4 rows give `slots=[(<key>, None)]` and `1:API slot builds a code at run time`.
  - All C2 rows give `slots=[]` and `clause_a=[]`.
  - The controls `ctl-concat`, `ctl-group-whole` and `ctl-template` are unchanged.
  - Every row gives `node --check` exit 0.
- `real-tree-compare.log`: the scan at `33a3ff2` against the code head, over the 6 client files. `js_tokens` gives the same tokens and `client_error_slots` the same slots in all 6. `clause_a()`, `client_literals()` and the problems list of `documented()` are empty.
- The earlier rounds' regressions (H3-R1, H3-R2) are in the 635 H3 tests and pass.

## Step-back note (IMPLEM-011)

`_client_leaves` has now been corrected in R2-C4, R3-C1 and R3-C2, so I listed the whole class. The class is "JavaScript expression forms in a slot value against the `leaves` grammar". The table goes from the lowest JS precedence level to the highest, with the client result at `c662119` and the Python `leaves` result for the matching form.

| Level | Client | Python `leaves` | Source |
|---|---|---|---|
| comma | ends the value at top level; inside a group, `(x, 'a')` gives nothing | tuple gives nothing | end-of-value rule |
| arrow, assignment (`=>`, `=`, `+=`) | nothing; an arrow in a `?:` branch hides only that branch | `lambda`, `:=` give nothing | R3-C2 |
| `?:` | both branches are leaves, the condition is not | `IfExp` | R2-C4 |
| `??`, `\|\|`, `&&` | operands are leaves | `BoolOp` | R2-C4, constraint 47 |
| bitwise `\|`, `^`, `&` | without `+`: nothing; with a top-level `+`: `None` | `BinOp` other than `Add`/`Mod` gives nothing | residual 1 |
| equality, relational, `in`, `instanceof` | nothing | `Compare` gives nothing | R3-C2 |
| shift `<<`, `>>`, `>>>` | without `+`: nothing; with a top-level `+`: `None` | nothing | residual 1 |
| additive `+` | `None` when an operand, after the group strip, is a string or a template | `None` only when a direct side of the top `Add` is a string | R2-C4, R3-C1 |
| multiplicative, `**`, unary, `new`, call, member, subscript, tagged template | nothing | nothing | R2-C4 |
| primary: string, template | value; `None` with a substitution, also when nested | `Constant`, `JoinedStr` | R2-C3, R3-C4 |
| grouping | stripped at every leaf and at every `+` operand | transparent in the AST | R2-C4, R3-C1 |

Residuals that I found and did not change (`residual-probe.log`; outside the binding operator lists of this ticket, and the code was final before the recorder):

1. A top-level shift or bitwise operator next to a `+`, such as `'gone_' + x >> 1` or `'gone_' + x | 0`, gives `None` ("builds a code at run time") in the client. The value is a number, and Python gives nothing for the same form. This is a false failure (the strict direction), not a silent pass. The fix would add `<<`, `>>`, `>>>`, `&`, `|` and `^` to the operators that make a range without `?:`/logical yield nothing.
2. Python `leaves` gives nothing for `'gone_' + x + y`, because the left side of the top `Add` is a `BinOp`, not a string. The client gives `None`. So a three-operand concatenation in a Python slot passes silently. `leaves` is outside the scope of this ticket.

## Row-to-test map (IMPLEM-017)

| Row or finding | Test |
|---|---|
| R154, constraint 47 | `test_h3r3_c3_nullish_operands_are_slot_leaves` (5 rows) |
| H3-R3-C1 | `test_h3r3_c1_grouped_concatenation_operands_build_a_code` (9 rows) |
| H3-R3-C2 | `test_h3r3_c2_comparisons_and_arrow_functions_are_not_slot_leaves` (6 rows, 2 controls); `test_h3r3_c2_arrow_and_comparison_follow_javascript_precedence` (10 rows) |
| H3-R3-C4 | `test_h3r3_c4_nested_templates_are_one_run_time_built_leaf` (6 rows); `test_h3r3_c4_nested_template_lexes_as_one_token`; `test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion`; `test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded`; `test_h3r3_c4_template_lines_continue_through_substitutions` |
| R150–R153, constraints 45/46 | unchanged tests in `tests/test_h3_docs_freshness.py` (pass) |

## Counts of the H3 tests

| File | fix3 | fix4 |
|---|---|---|
| `tests/test_h3_docs_freshness.py` | 342 | 342 |
| `tests/test_h3_registries.py` | 204 | 246 |
| `tests/test_h3_registries_db.py` | 16 | 16 |
| `tests/test_h3_registry_golden.py` | 31 | 31 |
| Total | 593 | 635 |

- The new round-3 tests alone: `regressions-final.log`, run `implementor-20261123192520-1881`, `42 passed`.
- All four H3 files: `h3-all.log`, run `implementor-20261123192523-2006` at `7fceafb` (code head plus evidence logs), `635 passed`.

## Other checks

- `ruff check src tests tools`: exit 0 (`ruff.log`).
- `tools/check_docs.py`: exit 0 (`check_docs.log`).
- Guard `tools/check_test_integrity.py --base fb3552c`: exit 1 with 19 diagnostics (`guard.log`): 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (`tests/client/http-integration.mjs:10`, `tests/client/task-coverage.mjs:10`, the approved helper lines). The list is identical to the fix3 list (`diff` gives no difference). This ticket touched no protected path. I approved nothing. No test file, helper or fixture that exists at the base was edited.

## Record

Log: `recorder.log`.

- Run `implementor-20261123192635-4399`: `check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-r4`, exit 1, `CHECK_FAILED`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/c662119434e5-1795429597550235000-9ff2b12c7cb74cfb902e70835af85722.json`.
- Contents: `valid: true`, `sha c662119`, `source_unchanged: true`, stages python and node `not_run`. The only diagnostics are the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines. This matches the expected record.

## Full suite

Managed run `implementor-20261123192657-5068` (`uv run --locked pytest -q --tb=short`) at `c662119`: exit 0, 3972 passed, 0 failed, 0 errors, 0 skipped (2316 s). Log: `full-suite.log`.
