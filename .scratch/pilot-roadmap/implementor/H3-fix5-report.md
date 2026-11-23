# H3 fix5 report: round-4 corrections

Ticket: H3-fix5. Start head `b6742de`. Code head `f31fd86`. Recorded and fully tested head `28faac7` (code head plus evidence logs `74dca01`, `28faac7`). Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`.

Input: `.scratch/pilot-roadmap/reviews/H3-r4/accepted.md` (H3-R4-C1, C3, C4, C2, in that order). I opened nothing else under `reviews/H3-r4/`. Constraints 45, 46 and 47 and rows R150–R154 are unchanged:
- `tools/docs_freshness.py` was not edited.
- The 342 tests of `tests/test_h3_docs_freshness.py` and the R154 test `test_h3r3_c3_nullish_operands_are_slot_leaves` pass.

Lessons applied:
- IMPLEM-001: the round-3 and round-4 reproductions were rerun at the new head.
- IMPLEM-002: the accept/reject change of the new Python predicate was listed on all tracked files.
- IMPLEM-003: all runs went through the managed wrapper.
- IMPLEM-004: depth and doubling tests for the two chain walks.
- IMPLEM-008: real-tree comparisons.
- IMPLEM-011: step-back table below.
- IMPLEM-014: docs sentences in the same fix commit.
- IMPLEM-017: row-to-test map below.

Edge-case catalog rows applied: C3 row 1 (depth 3,000), C4 row 1, C5 and C6 row 1.

## Per finding

### H3-R4-C1 — concatenation chains

- Test commit `8454385`. Before: `C1-before.log`, run `implementor-20261123205525-91484`, `11 failed, 2 passed`.
  - The 7 Python rows and the 4 client rows fail with `assert [] == [Finding(... builds a code at run time)]`.
  - The 2 Python controls pass: `p + s + 'gone_'` gives the finding, and `'gone_' + x - y` gives `[]`.
- Fix commit `cc542d0`:
  - Python: `leaves` uses the new `_concatenates_text`. It flattens the nested `Add`/`Mod` `BinOp` chain with an explicit stack, through both children. A `BinOp` with another op is one operand. The chain builds a code when one operand is a `str` `Constant` or a `JoinedStr`.
  - Client: the top-level scan moved, unchanged, into `_top_level`, which returns a frozen `_TopLevel` record. The new `_concatenation_line` judges the `+` operands with an explicit stack. An operand is a string operand when, after `_ungroup`, it is one string or template token, or a `+` chain with no top-level `?:`, logical operator, arrow or comparison that has a string operand.
  - `docs/development.md`, slot-expression paragraph: a new Python chain sentence, and the reworded client concatenation sentence.
  - The same commit adds `test_h3r4_c1_deep_concatenation_chains_are_walked_without_recursion` (depth 3,000, Python and client) and `test_h3r4_c1_doubling_the_chain_depth_keeps_time_bounded` (4,000 against 8,000, ratio ≤ 3).
- After: `C1-after.log`, run `implementor-20261123205819-94476`: `634 passed`.
- Predicate change on the tracked files (`C1-real-tree-compare.log`, all `+`/`%` nodes of all tracked `.py` files):
  - 124 nodes gain `None`. These are chains of three or more operands.
  - 35 nodes lose `None`. All 35 are `bytes` concatenations (`b'…' + x`): the old test accepted any non-number `Constant`, and the instruction names `str`.
  - None of these nodes is in a slot: `clause_a()` on the real tree is `[]` before and after.

### H3-R4-C3 — numeric outer operators

- Test commit `9982bd5`. Before: `C3-before.log`, run `implementor-20261123205914-96367`, `11 failed, 3 passed`. The 11 rows fail with `assert [Finding(...)] == []`, and the 3 controls pass.
- Fix commit `ec78c74`, in `_top_level` and the `+` step:
  - A shift run or a single `|`, `&`, `^` sets `numeric`. The `||`, `&&` and `??` pairs are read first, as before.
  - A `-` is binary when `_ends_operand` says that the previous token ends an operand: a string or template, an identifier that is not a prefix word (`JS_PREFIX_WORDS`), `)`, `]`, `}` or a digit.
  - When the last top-level additive operator is a binary `-`, `numeric` is set. Otherwise `plus` keeps only the `+` positions after the last binary `-`.
  - A range with `numeric` yields nothing, at the same step as `compare`, and `_concatenation_line` does not enter a numeric operand.
  - `docs/development.md`: the sentence "A shift, a bitwise operator or a subtraction has no leaf …", next to the comparison sentence.
- Decision inside the instruction: the operand right after the last binary `-` belongs to the subtraction, because `+` and `-` group to the left. So only the operands after the first `+` that follows it are concatenation operands.
  - This gives `a - 'gone_' + c` → `[]` and `a + 'gone_' - c + d` → `[]`, as Python `leaves` does for the same text. The `x - y + 'gone_'` control keeps its finding.
  - The fix commit adds `test_h3r4_c3_subtraction_follows_left_associativity` (7 rows, including `x-- + 'gone_'`, `1 - x + 'gone_'`, `'gone_' + (x - 1)` and `typeof - x + 'gone_'`).
- After: `C3-after.log`, run `implementor-20261123210112-98831`: `655 passed`.

### H3-R4-C4 — member names `in` and `instanceof`

- Test commit `6ebf860`. Before: `C4-before.log`, run `implementor-20261123210203-1251`, `5 failed, 1 passed`. The 5 rows fail with `assert [] == [Finding(...)]`, and the `in table` control passes.
- Fix commit `f76a454`:
  - The new `_member_name(tokens, index)` is true after the punct `.` (this covers `?.`) or `#` (the optional `this.#in` case).
  - The identifier branch sets `compare` only for an `in`/`instanceof` that is not a member name.
  - `_ends_operand` also treats a member name as the end of an operand. Same cause: `value.in` was read as an operator word, so in `'gone_' + value.in - x` the `-` was seen as unary.
  - The commit adds `test_h3r4_c4_member_names_end_an_operand` (4 rows). Node gives `typeof` number for `'gone_' + value.in - x`, and string for `value.instanceof - x + 'gone_'` and `'gone_' + value.typeof`.
  - No docs change, as the instruction says.
- After: `C4-after.log`, run `implementor-20261123210230-1547`: `665 passed`.

### H3-R4-C2 — comments and regex literals in substitutions

- Test commit `e808563`. Before: `C2-before.log`, run `implementor-20261123210404-4058`, `9 failed, 1 passed`.
  - The 6 fixture rows fail with `assert [] == [Finding(... 'gone_code')]`.
  - The lexer row as the instruction gives it (`` `a${/* } */ b}` ``) passes at head. The `}` in the comment closes the substitution early, and the template still ends at the right backtick by chance, so the string tokens are already `[template, 'x']`.
  - So the lexer test is parametrized over that row and three more: `/* { */`, `/{/.test(b)` and `// {` + newline. These three fail at head for the named reason (`[('template-expression', None, 1)] == [..., ('string', 'x', 1)]`: the rest of the source becomes part of the template).
- Fix commit `f31fd86`:
  - `JS_REGEX_PREFIXES` is the shared constant; the top-level `js_tokens` regex test uses it, with the same values.
  - The new `_js_regex_end` skips a regex body with escapes and classes and its flags. It stops at the line end and does not consume it.
  - The substitution branch of `_js_template` now tracks the previous significant token (`''` after `${`, `identifier`/`return`, `string`, `regex` or the punct). It skips `//` comments to the line end (the `\n` is then counted), `/*` comments to `*/` (counting newlines; an unclosed one runs to the end), and regex literals in regex position. Braces, quotes and backticks inside them have no effect.
  - The top-level comment, regex and string branches of `js_tokens`, `js_unescape`, `_client_leaves` and `client_error_slots` are unchanged.
  - `docs/development.md`, client lexer paragraph: comments and regex literals in a substitution do not end the template.
- After: `C2-after.log`, run `implementor-20261123210450-4443`: `675 passed`.

## Reproductions and real tree (IMPLEM-001, IMPLEM-008)

- `r4-reproductions-after.log`, every evidence row of the four findings at the code head:
  - C1: the Python chains give `[(1, None)]`, and `clause_a` gives the cost finding for `'gone_' + s + t`. The grouped client chains give `(1, 'code', None)`.
  - C3: every numeric row gives `slots=[]`. The controls `'gone_' + x * y` and `'gone_' + (x >> 1)` give `None`.
  - C4: the member rows give `None`.
  - C2: every prefix gives `slots=[(k, 'code', 'gone_code')]` and the `csrf_required` literal at `k + 1`. The two slot-itself rows give `None`.
  - `node --check` exit 0 for all.
- `r3-reproductions-rerun.log` is identical to the fix4 `r3-reproductions-after.log` (`diff` is empty).
- `fix4-residual-probe-rerun.log`: the two residuals I reported in fix4 are now closed. Shift and bitwise operators give `[]`, and `'gone_' + x + y` gives `[None]` in Python and in the client.
- `real-tree-compare-b6742de.log` and `real-tree-compare-33a3ff2.log`: in the 6 client files, the tokens and slots are the same as at `b6742de` and at `33a3ff2`. `clause_a()`, `client_literals()` and the problems list of `documented()` are empty.

## Step-back note (IMPLEM-011)

This round changes the fix4 table as follows. The other levels are unchanged.

| Level | Client at `f31fd86` | Python `leaves` | Source |
|---|---|---|---|
| bitwise `\|`, `^`, `&` | nothing, also with a `+` | nothing | R4-C3 |
| shift `<<`, `>>`, `>>>` | nothing, also with a `+` | nothing | R4-C3 |
| additive `+`, binary `-` | left-associative; outer `-` gives nothing; `None` when an operand, at any depth of the grouped `+` chain, is a string or a template | flattened `Add`/`Mod` chain with a `str` or f-string operand gives `None`; `Sub` is one operand | R4-C1, R4-C3 |
| `in`, `instanceof` | operator only when not a member name | `Compare` | R4-C4 |
| lexer: template substitution | comments, regex literals, strings, templates and braces are units | n/a | R4-C2 |

Remaining differences that I know of. Neither is in an instruction, and I changed neither:
- The client accepts a unary `+` after a binary `+` as a concatenation split. So `x + +'a'` gives `None`, but its value is `x + NaN`.
- `js_tokens` at top level consumes the `\n` that ends an unclosed regex, so that line is not counted. The new substitution regex scan does not consume it. The top-level branch is outside the C2 scope.

## Row-to-test map (IMPLEM-017)

| Finding | Tests |
|---|---|
| H3-R4-C1 | `test_h3r4_c1_concatenation_chains_build_a_code` (9 rows); `test_h3r4_c1_grouped_nested_client_concatenation_builds_a_code` (4); `test_h3r4_c1_deep_concatenation_chains_are_walked_without_recursion`; `test_h3r4_c1_doubling_the_chain_depth_keeps_time_bounded` |
| H3-R4-C3 | `test_h3r4_c3_numeric_outer_operators_are_not_slot_leaves` (14 rows); `test_h3r4_c3_subtraction_follows_left_associativity` (7) |
| H3-R4-C4 | `test_h3r4_c4_member_names_in_and_instanceof_are_not_comparisons` (6); `test_h3r4_c4_member_names_end_an_operand` (4) |
| H3-R4-C2 | `test_h3r4_c2_comments_and_regex_in_substitutions_do_not_hide_later_code` (6); `test_h3r4_c2_comment_in_substitution_lexes_as_one_template` (4) |
| R150–R154, constraints 45–47 | unchanged tests (pass) |

## Counts of the H3 tests

| File | fix4 | fix5 |
|---|---|---|
| `tests/test_h3_docs_freshness.py` | 342 | 342 |
| `tests/test_h3_registries.py` | 246 | 302 |
| `tests/test_h3_registries_db.py` | 16 | 16 |
| `tests/test_h3_registry_golden.py` | 31 | 31 |
| Total | 635 | 691 |

- The new round-4 tests alone: `regressions-final.log`, run `implementor-20261123210631-7050`, `56 passed`.
- All four H3 files: `h3-all.log`, run `implementor-20261123210634-7207` at `74dca01` (code head plus evidence logs), `691 passed`.

## Other checks

- `ruff check src tests tools`: exit 0 (`ruff.log`).
- `tools/check_docs.py`: exit 0 (`check_docs.log`).
- Guard `tools/check_test_integrity.py --base fb3552c`: exit 1 with 19 diagnostics (`guard.log`): 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` (`tests/client/http-integration.mjs:10`, `tests/client/task-coverage.mjs:10`, the approved helper lines).
  - The list is identical to the fix4 list.
  - This ticket touched no protected path. I approved nothing.
  - No test file, helper or fixture that exists at the base was edited.

## Record

Log: `recorder.log`.

- Run `implementor-20261123210734-9437`: `check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-r5`, exit 1, `CHECK_FAILED`.
- Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/28faac747d08-1795435656922515000-e5b8f8e79c614db6b7aef7d53e59f760.json`.
- Contents: `valid: true`, `sha 28faac7`, `source_unchanged: true`, stages python and node `not_run`.
- The only diagnostics are the 17 `PROTECTED_CHANGE` and the 2 approved `TEST_CHANGE` lines, the same list as the H3-r4 record. This matches the expected record.

## Full suite

Managed run `implementor-20261123210752-10067` (`uv run --locked pytest -q --tb=short`) at `28faac7`: exit 0, 4028 passed, 0 failed, 0 errors, 0 skipped (2328 s). Log: `full-suite.log`.
