# H3 round-1 corrections, PART 2 (ticket H3-fix2)

Scope: the PART 2 findings of `reviews/H3-r1/accepted.md`, which are H3-R1-C3 and the class H3-R1-C7/C8. The product-owner decisions are constraints 45 and 46 and contract rows R150–R153. Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Start head `793499a`. Code head `2d32095`. Recorded and fully tested head `4cfebd5` (`2d32095` plus pre-recorder evidence logs).

The logs are in `.scratch/pilot-roadmap/implementor/H3-fix2-evidence/`.

## Per finding

### H3-R1-C3: a console-script target must be a defined function (R150, constraint 45)

- Test commit `7cbe54a`. Fix commit `892b308`.
- Tests:
  - `tests/test_h3_docs_freshness.py::test_c3_console_script_target_must_be_a_defined_function`, with 18 `src/pkg/cli.py` texts and the span `` `smi-ingest` ``.
    - Rows that resolve: `def main`, `async def main`, and a `def main` inside a module-level `if`, a `try` body, an `except` handler, or a `with` block.
    - Rows that give `Missing command … "smi-ingest"`: `main = 5`, `main = [1, 2]`, `main: int = 5`, `import os as main`, `from os.path import join as main`, `main = print`, `class main`, `for main in (1, 2)`, an empty module, `def main` inside a class, `def main` inside a function, and only `def other`.
  - `test_c3_real_console_script_targets_resolve`: on the real tree, `smi-ingest` and `smi-review` resolve.
- Before (`C3-before.log`): 8 failed, 11 passed. Rows 6–13 failed: the eight assignment, import, re-export, alias, class and `for` texts, which the old binding rule accepted. One of them gave `assert [] == ['Missing command in docs/x.md:1: "smi-ingest"']`. The resolving rows, the last four rows and the real-tree test passed.
- After (`C3-after.log`): 19 passed.
- Fix (`tools/docs_freshness.py`):
  - New `_module_statements(tree)` gives the module-level statements. It walks the same blocks as the former `_module_bindings` loop: `if`, `try` (body, handlers, `else`, `finally`), `with` and `for`.
  - `_module_bindings` now uses it, with the same binding rules. On every tracked `.py` file (302), it returns the same set as before (checked by hand against the former code; 0 differences).
  - New `_module_functions(tree)` gives the names of the `def` and `async def` statements among them. The new `Corpus.module_functions` gives them per module, as the sixth item of `_parse()`.
  - `Corpus.console_script` checks the target name against `module_functions`, not `bindings`. The Module rule (`Resolver.module`) still uses `bindings`.
- Docs: `docs/development.md` Classes item 1 now says when a console script exists.

### H3-R1-C7/C8: parser choices and subparsers are per parser (R151, R152, R153, constraint 46)

- Test commit `1b6e713`. Fix commit `2d32095`.
- Tests:
  - `test_c7_choices_survive_an_imported_subparser_program` (R152), with the variants `imported-subparser-program` (`tools/main.py` imports `tools.other`) and `one-file-two-parsers`. Each expects exactly `Missing command … "python tools/main.py wrong-command"` at line 3.
  - `test_c8_parsers_in_different_functions_are_separate` (R153). It has R153 text 1 (`first-has-choices`; the second function's parser has `add_subparsers` and `add_parser('parser-command')`) and R153 text 2 (`second-has-choices`). It also has two scope rows (IMPLEM-005):
    - `module-and-function`: a module-level `parser` with subparsers and a function-level `parser` with choices are two parsers.
    - `one-function`: inside one function, one spelling is one parser, so its subparsers still drop its choices.
  - `test_c7_sub_parser_choices_need_their_command_path` (R151, named by the ticket), on a copy of the real parser shape. The spans are `smi-ingest inspect account` (resolves) and `smi-ingest account` (`Missing command`, line 3). There is one row for each way to make a sub-parser: assignment, annotated assignment, chained call, named expression and a `for` loop.
  - `test_c7_real_sub_parser_choices_need_their_command_path` (R151 on the real tree): `smi-ingest inspect account` and `smi-ingest inspect content` resolve, and `smi-ingest account` and `smi-ingest content` give `Missing command`.
- Before (`C7-C8-before.log`): 5 failed, 7 passed.
  - R152: both variants also gave `Missing command in docs/x.md:1: "python tools/main.py choice-command"`. This was the program-wide `has_add_parser` flag.
  - R153 text 1: `Missing command … "choice-command"`. Text 2: `[]`, so the stale `wrong-command` was missed. `module-and-function` also gave `Missing command … "choice-command"`. This was the visitor keying parsers by spelling for the whole file.
  - The R151 rows and `one-function` passed at this head. R151's own text says that the baseline gives these results. They guard the decision against the literal reading. With only the resolver line changed (`facts.subcommands | facts.choices`, visitor unchanged), all five synthetic R151 rows fail and the real-tree R151 row passes (`C7-R151-resolver-only-probe.log`). The real `inspect` parser has the earlier positionals `platform` and `namespace`, so its `kind` choices were never a first positional.
- After (`C7-C8-after.log`): 12 passed.
- Fix (`tools/docs_freshness.py`):
  - `_FileVisitor` keys each parser by (scope, `ast.unparse` of the receiver). The scope is the nearest enclosing `def`/`async def` node, or the module. `visit_FunctionDef` pushes and pops the scope. The receivers with `add_subparsers` and the first positional of each parser are recorded by this key.
  - A parser is "made by `add_parser`" when an assignment, an annotated assignment or a named expression binds its spelling in that scope to an `add_parser` call, or when its receiver is an `add_parser` call (a chained call). New helper `_made_by_add_parser`. New handlers `visit_Assign`, `visit_AnnAssign` and `visit_NamedExpr`. The new set is `sub_parsers`.
  - `finish()` adds the literal first positional choices of each parser that has no `add_subparsers` call and that `add_parser` did not make.
  - `Resolver.command`: `subcommands = facts.subcommands | facts.choices`. The `ParserInfo.has_add_parser` field and its union in `parser_facts` are removed (no remaining reader).
  - Not changed: option collection, option arity, placeholders, the imports walk, and the check of only the first subcommand word. The words after a sub-parser's command path are still not checked, as before, so the choices of a sub-parser are accepted there.
  - Not implemented: the non-binding `self.parser` keying by enclosing class. Constraint 46 identifies a parser by its enclosing function or the module.
- Real tree (IMPLEM-008, catalog C6 row 1): for each of the 19 listed `.py` entry files that have start-of-command words, the set of words accepted at the start of the command is the same before and after (`C7-C8-real-tree-start-words.log`: `changed: 0`).
- R36, R111, R113, R114 and R115 keep their results (`test_r33_r34_r36_r37_r38_*`, `test_r35_r36_r37_r38_*`, `test_r111_r113_console_scripts`, `test_r113_*`, `test_r114_*`, `test_r115_*` pass).
- Docs: `docs/development.md` Classes item 1, the subcommand sentence. The first version of the new sentence quoted `smi-ingest account` as an example span, and the freshness check reported it as a missing command. The final text describes that form without quoting it.

## Verification

- New regression tests together: 31 passed (`regressions-final.log`).
- All four `tests/test_h3_*.py` files ran through `dbtest_lock.sh --managed implementor` (run `implementor-20261123141112-41707`, source SHA `2d32095`): 545 passed (`h3-all.log`).
- H3 test counts: `test_h3_docs_freshness.py` 333 (302 before), `test_h3_registries.py` 165, `test_h3_registries_db.py` 16, `test_h3_registry_golden.py` 31. Total 545 (514 before, 31 added).
- `uv run --locked ruff check src tests tools`: all checks passed (`ruff.log`).
- `uv run --locked python tools/check_docs.py`: exit 0, with `Documentation links, physical ERD coverage and instruction symlinks passed.` and `Documentation freshness passed.` (`check_docs.log`).
- Product recorder: `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-r2`, run `implementor-20261123141225-44201`. Exit 1, `check_record: CHECK_FAILED`. The script wrote the record `.scratch/pilot-roadmap/harness/check-records/4cfebd5d02a1-1795410747987292000-8c501144df7448909d2a153ba20fb5d8.json` in the control checkout. It has `valid: true`, `sha: 4cfebd5d02a1abaab44051e38865fbe8be73cdf1`, `label: H3-r2`, `exit_code: 1`, `source_unchanged: true`, and stages `python: not_run`, `node: not_run`. Its only diagnostics are the 17 `PROTECTED_CHANGE` lines and the two approved `TEST_CHANGE` helper lines. This is the same result as the round-1 records.
- Full managed pytest run at `4cfebd5`: run `implementor-20261123141251-44942` (`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short`, source SHA `4cfebd5`): exit 0, `3882 passed in 2400.46s`, with 0 failed, 0 errors and 0 skipped (`full-suite.log`).

## Guard diagnostics

`tools/check_test_integrity.py --base fb3552c` gives exit 1 with 19 diagnostics (`guard.log`). The list is identical to the fix1 list (`diff` gives no difference):

- 17 `PROTECTED_CHANGE`: ten owner `AGENTS.md` files, `tools/AGENTS.md`, `tools/check_docs.py`, `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/generate_client_registry.py`, `tools/h1/git_inputs.py` and `tools/registry_literal_exceptions.toml`.
- 2 `TEST_CHANGE`: `tests/client/http-integration.mjs:10` and `tests/client/task-coverage.mjs:10` (the approved helper lines).

This ticket touched one protected path, `tools/docs_freshness.py`, which was already in the list. There is no new diagnostic. No approval was written or requested.

## Lessons applied

- IMPLEM-001: the PART 1 regressions and their controls are in the H3 test files. All 545 pass at the new head, and so does the full suite. The accepted C3, C7 and C8 probes are rows of the new tests.
- IMPLEM-002:
  - C3 has one row for each input that the old binding rule accepted (def, async def, class, assignment, annotated assignment, container, import, from-import, alias, `for` target, defs in `if`/`try`/`except`/`with`) and for each input it rejected (absent, nested in a class or a function, a different name).
  - C7/C8 compares the start-of-command words of each real entry file before and after the change. The rows of R36 and R111–R115 are unchanged.
- IMPLEM-003: the recorder and the full suite ran through the managed wrapper and the shared entry points.
- IMPLEM-004: not triggered. No recursive helper was added. `_module_statements` is an explicit-stack loop. The visitor's existing recursion has the same depth, with one scope push per `def`.
- IMPLEM-005: one row for each way to make a sub-parser (5) and for each scope pair (two functions, module and function, one function). One row for each C3 binding mechanism and each block form.
- IMPLEM-007: `tools/check_docs.py`, the recorder and pytest ran for real.
- IMPLEM-008: real-tree results for `_module_bindings` (302 files, 0 differences), for the console-script targets, and for the start-of-command words (19 entries, 0 changed).
- IMPLEM-014: the `docs/development.md` sentences changed in the fix commits. No `AGENTS.md` sentence states the changed rules.
- IMPLEM-017: the table below.
- Not applicable: IMPLEM-006, 009, 010, 012, 013, 015 and 016. No new API overload or import spelling, no new launched tool, no refusal path, no shared database state, no path containment, no stored JSON and no second version were involved. IMPLEM-011 does not apply because no function received a second correction for the same class.

## Catalog classes

- C3 hostile-input, row 5 (missing key, wrong type): the C3 rows with an empty module, a wrong binding kind and a different name.
- C4 doc-drift: the two `docs/development.md` sentences.
- C6 behaviour-change, row 1: the real-tree comparisons above. The existing callers of `_module_bindings` (`Resolver.module`, `Corpus.bindings`) get the same sets.
- C7 real-entry: the real `check_docs`, recorder and full-suite runs.
- C1, C2 and C5: not applicable. No text matching, cap or registry code changed.

## Contract-row-to-test table (IMPLEM-017)

| Row | Test |
| --- | --- |
| R150 | `test_c3_console_script_target_must_be_a_defined_function` (all eight R150 texts and more), `test_c3_real_console_script_targets_resolve` |
| R151 | `test_c7_sub_parser_choices_need_their_command_path`, `test_c7_real_sub_parser_choices_need_their_command_path` |
| R152 | `test_c7_choices_survive_an_imported_subparser_program` (variants i and ii) |
| R153 | `test_c8_parsers_in_different_functions_are_separate` (texts 1 and 2, and two scope rows) |
| R36, R111, R113, R114, R115 | the existing `test_r33_r34_r36_*`, `test_r35_r36_*`, `test_r111_r113_console_scripts`, `test_r113_static_parser_forms_of_the_real_tree`, `test_r114_imported_parsers_and_positional_choices`, `test_r115_words_after_double_dash_and_option_placement` |
