NO CANDIDATES

Probes run (read-only source at ee302765ca4fbb2a364d8e4d6d1681cd5a5fd781):

- Read the common brief and request in full; staged S18 spec, contract, constraints, summaries, accepted/decided findings, contract gaps and check record; the harness review, edge-case catalog and L4 brief; selected H2 routing inputs. Reviewed the full scoped product diff, with emphasis on graph routes, owner additions, catalogs/display, shared inspector registration and the corrected client modules.
- `git diff --stat 6ae04fc7d86b72dc17950848e80fb9cbfa996219 e389df915a6ad9700a0b693a21e5d03e8bdb425c -- src tests tools docs pyproject.toml implementation-roadmap` and corresponding path/diff reads: 46 files changed. Compared touched durable documentation and module instructions with GC1/GR1/PR, URL parsing/history, replay/barriers, retry kinds, lease behavior, bounds, shapes, and inspector behavior. Checked retained roadmap text against its explicit planning-snapshot qualification.
- Per-literal `git grep -n -F -e <literal> -- src tests docs implementation-roadmap`, driven by the imported `GRAPH_CODE_MAPS`, `PAGE_STATUSES`, `ERROR_CODES` and `RETRY_KINDS`: `git grep completed for 283 distinct graph/display/API literals across src, tests, docs and implementation-roadmap.` / `Page status registry agrees: true`. Read owner projection/support and mapper emitters against the display schema; checked GC1 reasons and unknown-value fallback.
- `node --test tests/client/graph-display.test.mjs tests/client/graph.test.mjs`: `tests 61`, `pass 61`, `fail 0`. Covers both locales, code maps and unknown fallback; required-code correction C8; URL-key correction C4; inspector cleanup C6; list-arrow correction C3; replay and freshness controls; the checklist outcomes.
- `node tools/check_client.mjs`: `Client catalogs passed: 2387 keys in EN/KO; 1088 references checked.`
- `PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'` with `runpy.run_path('tests/test_graph_docs.py')`, invoking every `test_*` function directly (no pytest/DB):
  - `test_e40_each_file_has_its_required_phrases_and_none_of_its_removed_phrases: PASS`
  - `test_e41_each_stale_phrase_hit_is_kept_with_a_reason_and_no_graph_hit_is_stale: PASS`
  - `test_e42_each_doc_that_states_a_client_bound_shows_the_module_value: PASS`
  - `test_e43_the_page_read_sentence_is_replaced_and_names_gc1_and_gr1: PASS`
  - `test_e44_each_s25_graph_step_names_its_expected_outcome_and_an_existing_node_test: PASS`
  - `test_e45_review_instructions_replace_the_legacy_graph_rules_and_keep_each_symlink: PASS`
- `PYTHONDONTWRITEBYTECODE=1 python3 tools/check_docs.py`: `Documentation links, physical ERD coverage and instruction symlinks passed.` / `Documentation freshness passed.`
- `git ls-files -s` plus `git show HEAD:<CLAUDE.md>` for all four touched instruction directories: all four siblings have mode `120000` and target `AGENTS.md`.
- Read the staged suite's final evidence: `7026 passed in 6611.43s (1:50:11)`. Did not rerun the full suite or run any DB command.
- `git status --short --untracked-files=no`: empty. `git diff --quiet e389df915a6ad9700a0b693a21e5d03e8bdb425c HEAD -- src tests tools docs pyproject.toml implementation-roadmap`: exit 0.
