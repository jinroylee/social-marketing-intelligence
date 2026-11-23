# H3 round-1 corrections, PART 1 (ticket H3-fix1)

Scope: the PART 1 findings of `reviews/H3-r1/accepted.md`, which are H3-R1-C1, C2, C4, C5, C6, C9, C10, C11, C12 and G1. PART 2 (C3, C7 and C8) was not started. Ticket base `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Start head `526e1f8`.

For each finding, one commit adds a failing regression test and the next commit makes the fix. The regression tests failed at the head before their fix, for the reason the finding names. The logs are in `.scratch/pilot-roadmap/implementor/H3-fix1-evidence/` (`<id>-before.log`, `<id>-after.log`).

## Per finding

### H3-R1-C1: parser facts of any listed entry file

- Test commit `ec890f2`. Fix commit `4ad14b7`.
- Test: `tests/test_h3_docs_freshness.py::test_c1_entry_parser_is_read_for_any_listed_script`. It has the rows from the ticket (`examples/build.py`, `tests/support/build.py`, `tools/build-tool.py`, `scripts/build.py`). It also has the two other evidence rows (`src/pkg/my-cli.py`, `tests/test_cli.py`) and the `tools/build.py` control.
- Before: 6 failed, 1 passed (the control). For example, `assert ([], 0) == (['Missing command in docs/x.md:1: "python examples/build.py gone"', 'Missing option in docs/x.md:3: "--foreign"'], 1)`. For `scripts/build.py`, the result was `['Missing option in docs/x.md:5: "--enabled"']` because the entry facts were not read.
- After: 7 passed.
- Fix: `parser_facts` reads each entry path through the new `Corpus._entry_parser`. A path that already has corpus facts uses them. Any other listed entry is parsed lazily under the corpus read rules (the shared `Corpus._visit`). It adds no classes, functions or bindings. Imports still resolve only through `module_files` (under `src/` and `tools/`) and through sibling files that have corpus facts. `_program_entries` did not need a change.
- Added control rows in the fix commit: `test_c1_unreadable_entry_outside_the_modules_gives_no_facts` (unparsable and not UTF-8 give no facts and no line) and `test_c1_imports_of_an_outside_entry_resolve_only_to_src_and_tools` (an `examples/` sibling import adds nothing, and `import tools.more` adds its subcommand).
- Docs: `docs/development.md` Classes item 1.

### H3-R1-C2: exact here-document delimiter line

- Test commit `757a586`. Fix commit `e462a62`.
- Test: `test_c2_here_document_ends_only_at_an_exact_delimiter_line`, with the rows leading-space, trailing-space, leading-tab, dash-leading-space and quoted-spaces.
- Before: 5 failed. For example, `Left contains one more item: 'Missing command in docs/x.md:4: "python tools/gone.py"'`. R109 and the `<<-` tab case passed.
- After: 7 passed, R109 included.
- Fix: the comparison is `(body.lstrip('\t') if tabs else body) == delimiter`, with no `.strip()`.
- Docs: `docs/development.md` examined-text bullet for shell commands.

### H3-R1-C4: only `schema.sql` defines tables

- Test commit `6b8d45b`. Fix commit `4d4aeb3`.
- Test: `test_c4_only_files_named_schema_sql_define_tables`, over `src/pkg/old_schema.sql`, `src/pkg/legacy-schema.sql` and the `src/pkg/schema.sql` control.
- Before: 2 failed. The output was `'Missing table in docs/data-model.md:10: "phantom_table.gone_col"'` and not the expected line-3 table failure and line-10 symbol failure.
- After: the C4 rows pass, and so do the ERD, R103 and R147 tests (7 passed in the selection).
- Fix: `Corpus.tables` and `Corpus.created_tables` use one predicate, `_is_schema_file(path)`, which is `path == 'schema.sql' or path.endswith('/schema.sql')`. The installed `check_docs` ERD check is unchanged.
- Docs: `docs/development.md` ERD bullet and Symbol item 6.

### H3-R1-C5: iterative base-class walk

- Test commit `e86f97f`. Fix commit `b78fa12`.
- Test: `test_c5_deep_inheritance_resolves_without_traceback`, with a chain of 1,100 classes and a dataclass chain, through `Tree.run()`.
- Before: `RecursionError: maximum recursion depth exceeded` (1 failed).
- After: 1 passed, and `Tree.run()` returns `[missing symbol C1099.absent_member, missing parameter C1099(rejected=)]` with exit 1.
- Fix: `_members` and `_class_parameters` use an explicit stack and a visited set by class identity. The stack marks a class when it pops it and pushes the bases in reverse order, which keeps the depth-first order of the recursive walk. `_class_parameters` is split into an ordinary walk and `_dataclass_parameters`. `_base_infos` gives the base classes in base order and then definition order. The signatures lose the `seen` argument. The only caller, `keyword_failures`, was updated.
- Added in the fix commit (IMPLEM-002, IMPLEM-004):
  - `test_c5_iterative_base_walk_equals_the_recursive_walk`, with 12 seeds. Random class graphs (cycles, diamonds, duplicate class names, dataclass and `__init__` mixes, `**kwargs`) are checked through `Tree.run()` against a copy of the former recursive walk in the test.
  - Mutation check (run by hand and not committed): pushing bases without `reversed` failed 8 of 12 seeds. Treating a dataclass base `__init__` as fields failed 5 of 12.
  - `test_c5_doubling_the_base_chain_depth_keeps_time_bounded`: depth 2,000 against 4,000, with a CPU ratio of 3 or less.

### H3-R1-C6: option tokens per corpus context

- Test commit `b741152`. Fix commit `4c55526`.
- Test: `test_c6_option_resolves_in_the_test_document_corpus`.
- Before: 1 failed. The two extra lines were `Missing option in tests/AGENTS.md:3` and `Missing option in tests/AGENTS.md:5`.
- After: the C6 test passes, and so do R149, R33, R35 and R112 (24 passed in the selection).
- Fix: `Corpus.option_tokens(include_tests)` keeps a cache per context, as `tokens` does. `Resolver.option(option, include_tests)` takes the context, and both callers (the Option span and the fallback in `Resolver.command` for a program without `add_argument`) pass it. `all_options` is unchanged, and the allowlist exclusion is unchanged.
- Docs: `docs/development.md` already gives the test-document corpus for the source text, so no text changed.

### H3-R1-C9: `EvidenceError` subclasses are slots

- Test commit `c0181a9`. Fix commit `9326dad`.
- Test: `tests/test_h3_registries.py::test_c9_evidence_error_subclass_positional_code_fails_clause_a`. It covers 3 owners and 5 forms: direct local subclass, transitive subclass, attribute base, subclass with the `code=` keyword, and direct `EvidenceError`. Each row expects exactly one finding.
- Before: 9 failed. These were the three subclass forms for each owner, for example `assert [] == [Finding(path='src/smi_costs/probe.py', line=9, text="unregistered cost code 'cost_new_code'")]`. The `code=` keyword and direct rows passed.
- After: 16 passed, `test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies` included.
- Fix: `error_classes(root)` builds a fixed point over the `ClassDef` bases (Name id or Attribute attr) of all Python files under `src/`, starting at `EvidenceError`. The hardcoded `ERROR_CALLS` is removed. `code_slots(..., errors=...)` takes the set. `clause_a` computes it once per root, and the default is the set of the real tree. The `code=` keyword stays a single slot for each recognized class.
- Real tree (IMPLEM-008): the derived set is `['EvidenceError', 'InterpretationFailure', 'XCollectionError']`, the same as the former list.
- Docs: `docs/development.md` recognized-slot list (cost, recent X and polling).

### H3-R1-C10: quoted error-object keys

- Test commit `6c08c2f`. Fix commit `6cb7b83`.
- Test: `test_c10_quoted_error_object_keys_are_clause_a_slots`, with single-quoted, double-quoted and unquoted-control rows.
- Before: 2 failed (`assert [] == [...]`, 3 findings missing). The control passed.
- After: 11 passed in the client selection, and all 159 tests of the file passed.
- Fix: `client_error_slots` accepts a `string` token key with exactly the value `code`, `retry_kind` or `next_action`, with the same neighbour test. `js_literals` is unchanged.
- Docs: `docs/development.md` API slot sentence.

### H3-R1-C11: same checked documents as the freshness check

- Test commit `3172503`. Fix commit `e068024`.
- Test: `test_c11_marked_list_in_any_agents_document_is_checked`. The synthetic Git root tracks `examples/demo/AGENTS.md` and its `CLAUDE.md` symlink, `.github/AGENTS.md`, `.scratch/notes/AGENTS.md` and `docs/x.md`.
- Before: 1 failed. Only `docs/x.md` was found.
- After: 9 passed in the selection. The findings are for `.github/AGENTS.md`, `docs/x.md` and `examples/demo/AGENTS.md`. Nothing is found for `.scratch/`.
- Fix: `checked_documents(root)` calls `read_listing` and `checked_documents` of `tools/docs_freshness.py`, which is loaded from its file location by the new `freshness()` helper, as the tests load it. It keeps only regular files of the working tree. This is the non-binding Git-listing option.
- Real tree (IMPLEM-008): the former and new sets both hold the same 92 documents (no path added, no path removed), and `documented()` gives no findings.
- Docs: `docs/development.md` Documented lists.

### H3-R1-C12: multi-line code spans hide marker text

- Test commit `96c7267`. Fix commit `b167612`.
- Test: `test_c12_marker_text_inside_a_multiline_code_span_is_not_a_marker`, with 3 rows.
- Before: 3 failed, with `unknown registry marker 'no_such_registry'`, `registry marker is not closed` and `registry marker closes without an opening marker` at line 2.
- After: 17 passed in the marker and documented selection, R96 and R144 included.
- Fix: `documented_lists` reads the AC2(a) spans from `parse_markdown` in `tools/docs_freshness.py`. A line after the opening line of a span, up to its closing line, is not tested as a marker.
- Added control in the fix commit: `test_c12_marker_after_a_closed_multiline_span_is_a_marker`.
- Docs: `docs/development.md` Documented lists.
- Scope notes:
  1. To reuse the span parser without a second one, `Span` in `tools/docs_freshness.py` has a new field, `end_line` (the line of the closing backticks). The freshness output does not change. The full freshness file passes, and the real-tree check passes.
  2. `documented_lists` now splits lines with the AC2 `LINE_END` (LF, CRLF, CR) and not with `str.splitlines()`, so that its line numbers agree with the span lines. The two splits differ only for documents that contain other Unicode line separators. The real tree gives the same result (no findings).

### H3-R1-G1: configuration `AGENTS.md` names the registry modules

- Test commit `c3dd523`. Fix commit `e8bb267`.
- Test: `test_g1_configuration_agents_file_names_each_consumed_registry_module`.
- Before: 1 failed (`Left contains 3 more items, first extra item: 'smi_costs.codes'`).
- After: 8 passed, together with `test_owner_agents_files_name_the_registry`.
- Change: the `REASONS`/`STATUSES` paragraph now names `smi_costs.codes` (18 codes of `COST_CODES`), `smi_monitoring.recent.codes` (18 codes of `RECENT_X_CODES`) and `smi_monitoring.polling.codes` (33 codes of `POLLING_CODES` and all 10 `POLLING_STATUSES`). These counts are measured from the installed `REASONS`, and the sum is 69. This is a protected path, so `PROTECTED_CHANGE` is expected.

## Verification at the handoff head

- New regression tests together: 57 passed (`regressions-final.log`).
- All four `tests/test_h3_*.py` files ran through `dbtest_lock.sh --managed implementor` (run `implementor-20261123102933-25554`, source SHA `e8bb267`): 514 passed, 1 warning. The warning is `PytestConfigWarning: Unknown config option: cache_dir`, and it comes from the `-p no:cacheprovider` flag that I passed (`h3-all.log`).
- H3 test counts: `test_h3_docs_freshness.py` 302 (269 before), `test_h3_registries.py` 165 (141 before), `test_h3_registries_db.py` 16 (unchanged), `test_h3_registry_golden.py` 31 (unchanged). The total is 514 (457 before, 57 added).
- `uv run --locked ruff check src tests tools` (the lint scope of `tools/check.py`): all checks passed. Repository-wide `ruff check .` also reports two F401 findings in `.scratch/pilot-roadmap/tools/playbook_merge.py` and `.scratch/pilot-roadmap/tools/preflight.py`. Those files are outside the lint scope, and this range did not change them (`ruff.log`).
- `uv run --locked python tools/check_docs.py`: exit 0. Output: `Documentation links, physical ERD coverage and instruction symlinks passed.` and `Documentation freshness passed.` (`check_docs.log`). It touches no database.
- Not run, as the ticket orders: the product recorder and the full suite. Both run after PART 2.

## Guard diagnostics

`tools/check_test_integrity.py --base fb3552c` gives exit 1 with 19 diagnostics (`guard.log`). These are the same 19 that the round-1 report lists:

- 17 `PROTECTED_CHANGE`: ten owner `AGENTS.md` files, `tools/AGENTS.md`, `tools/check_docs.py`, `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/generate_client_registry.py`, `tools/h1/git_inputs.py` and `tools/registry_literal_exceptions.toml`.
- 2 `TEST_CHANGE`: `tests/client/http-integration.mjs:10` and `tests/client/task-coverage.mjs:10`. These are the two approved helper lines.

This ticket touched only these protected paths: `tools/docs_freshness.py` (C1, C2, C4, C5, C6, C12) and `src/smi_review/configuration/AGENTS.md` (G1). Both were already in the list. There is no new diagnostic. No approval was written or requested.

Against `526e1f8` (`guard-ticket-range.log`), the guard also lists `TEST_CHANGE` lines for `tests/h3_registry_scan.py`. That file is new relative to the ticket base `fb3552c`, so the ticket permits the edits, and the guard against the base does not report it.

## Lessons applied

- IMPLEM-001: this is the first H3 review round, so no earlier H3 reproductions exist. I ran the finding controls as tests: `tools/build.py` (C1), R109 and the `<<-` tab case (C2), `schema.sql` (C4), the unquoted key (C10), the single-line span and R144 (C12), and the real-tree clause (a) (C9).
- IMPLEM-002: C5 compares the new walk with the recursive walk, and a mutation check proves that the comparison detects changes. C1 has accepted-input and rejected-input control rows. C9 and C11 compare the former and new sets on the real tree.
- IMPLEM-003: partly applied. The H3 tests ran through the managed wrapper. The shared `tools/check.py` entry point and the recorder are deferred to after PART 2, as the ticket orders.
- IMPLEM-004: the doubling test for the base walk.
- IMPLEM-007: `tools/docs_freshness.py` and `tools/check_docs.py` ran for real on the worktree.
- IMPLEM-008: real-tree results for the derived error classes (C9) and the document set (C11).
- IMPLEM-014: `docs/development.md` sentences changed in the same fix commits (C1, C2, C4, C9, C10, C11, C12).
- IMPLEM-017: the table below.
- Not applicable to this ticket: IMPLEM-005, 006, 009, 010, 011, 012, 013, 015 and 016. No shadowing contract, no new API overload, no new launched tool, no refusal path, no database state, no path containment, no stored JSON and no second version were involved. IMPLEM-011 does not apply because no function received a second correction for the same class in this ticket.

## Catalog classes

- C3 hostile-input, row 1 (deep nesting): the 1,100-deep and 4,000-deep base chains (C5).
- C4 doc-drift: the `docs/development.md` sentences above and the G1 `AGENTS.md` paragraph.
- C5 registry-drift: C9, C10 and G1 keep each emitter and consumer list derived from or named by its registry.
- C6 behaviour-change: C5 equivalence. C9 and C11 have identical real-tree sets. The C1 entries that have module names keep their corpus facts.
- C7 real-entry: the real `check_docs` and freshness runs. The managed-wrapper run of the H3 tests.
- C1 text-unicode and C2 composition-order: not applicable. No text matching or cap was changed.

## Finding-to-test table (IMPLEM-017)

| Finding | Regression test | Control or extra tests |
| --- | --- | --- |
| C1 | `test_c1_entry_parser_is_read_for_any_listed_script` | `test_c1_unreadable_entry_outside_the_modules_gives_no_facts`, `test_c1_imports_of_an_outside_entry_resolve_only_to_src_and_tools` |
| C2 | `test_c2_here_document_ends_only_at_an_exact_delimiter_line` | `test_r109_*` |
| C4 | `test_c4_only_files_named_schema_sql_define_tables` | `test_erd_entities_must_be_created_tables`, `test_r147_call_shaped_tokens` |
| C5 | `test_c5_deep_inheritance_resolves_without_traceback` | `test_c5_iterative_base_walk_equals_the_recursive_walk`, `test_c5_doubling_the_base_chain_depth_keeps_time_bounded` |
| C6 | `test_c6_option_resolves_in_the_test_document_corpus` | `test_r149_*` |
| C9 | `test_c9_evidence_error_subclass_positional_code_fails_clause_a` | `test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies` |
| C10 | `test_c10_quoted_error_object_keys_are_clause_a_slots` | unquoted-control row, `test_client_error_object_slots_are_read_with_conditional_leaves` |
| C11 | `test_c11_marked_list_in_any_agents_document_is_checked` | `test_marked_documented_lists_equal_their_registries` |
| C12 | `test_c12_marker_text_inside_a_multiline_code_span_is_not_a_marker` | `test_c12_marker_after_a_closed_multiline_span_is_a_marker`, R96, R144 |
| G1 | `test_g1_configuration_agents_file_names_each_consumed_registry_module` | `test_owner_agents_files_name_the_registry` |
