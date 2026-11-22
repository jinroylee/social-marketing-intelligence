# H3 round 1: summary of changes

Baseline `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`. Recorded heads `ec4ccb7` and `49ce4fa`. Final head `49ce4fa` (before the commit of the report and this summary).

## Documentation freshness check

- New `tools/docs_freshness.py`. It reads the checked documents from the Git listing, examines code spans, `bash`/`sh`/`shell`/`zsh`/`console` fences, local link targets in nested `AGENTS.md` files and ERD entities, and resolves each item against the repository listing and the resolution corpus. Each missing item gives one line `Missing <kind> in <document>:<line>: <item>`. The kinds are `path`, `command`, `option`, `module`, `symbol`, `parameter`, `name` and `table`. The exit code is 1 when a line is printed and 0 otherwise. It runs alone as `uv run --locked python tools/docs_freshness.py`.
- `tools/check_docs.py` runs the installed checks and then the freshness check, and exits 1 when either fails. The `docs` stage of `tools/check.py` runs it; `tools/check.py` is unchanged.
- New `tools/docs_freshness_allowlist.toml` with 48 entries. Each has `document`, `kind`, `item`, `category` (`runtime_path`, `history`, `external_name`, `example`, `planned`) and `reason`. The allowlist file is not part of the resolution corpus and stays in the repository listing.
- On the real tree, 70 failures were found before the allowlist. 16 failure lines were stale mentions and were corrected in `docs/architecture.md`, `docs/local-review.md`, `docs/monitoring.md` and four `AGENTS.md` files. 50 are covered by allowlist entries. 4 named H3 files before they existed.

## Registries

- New registry modules of plain `str` constants and `frozenset` sets: `src/smi_review/api/codes.py` (API error codes, retry kinds, next actions), `src/smi_ingestion/codes.py` (wait codes and the `WaitCode` alias), `src/smi_costs/codes.py` (cost codes, refusal, paused and meter-failure reasons, text-helper field codes), `src/smi_monitoring/recent/codes.py` (recent X codes), `src/smi_monitoring/polling/codes.py` (polling codes and statuses).
- Emitting and consuming sites in `src/smi_assistant`, `src/smi_campaigns`, `src/smi_costs`, `src/smi_ingestion`, `src/smi_monitoring`, `src/smi_review` and `src/smi_tasks` import the registry constants in place of string literals. The cost `invalid_cost_<field>` codes come from a field mapping. The four recent `invalid_monitoring_topic_<field>` codes are registry constants in the site loop. The emitted code strings are byte-identical to the baseline.
- New generated client module `src/smi_review/static/client/registry.mjs`, made by `tools/generate_client_registry.py` (no argument, writes to stdout). `api.mjs` and `i18n.mjs` import the API codes from it. `src/smi_review/http.py` serves `/static/client/registry.mjs`.
- New `tools/registry_literal_exceptions.toml` with 2 entries (`provider_operation_ambiguous` in `bright_data.py`, `unavailable` in `freshness.mjs`).
- `tools/h1/git_inputs.py` `protected()` adds `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and `tools/generate_client_registry.py`.

## Documentation

- `docs/development.md`: step 3 of the check list, a new "Documentation freshness" section, a "Reason-code registries" section, and the four protected paths.
- `tools/AGENTS.md` and seven owner `AGENTS.md` files name their registry module and subsets.
- Marked code lists in `docs/local-review.md`, `docs/tasks.md` and `docs/costs.md` (which adds `cost_coverage_unavailable`).
- Contract: Appendix (registry contents, baseline sites, consumer paths, literal exceptions) filled; Answerer decisions K1 and K2 merged (AC10 block, Resolution corpus block, AC16 sentence, R146 changed, R148 and R149 added). Constraints 43 and 44 added.

## Tests

- New: `tests/test_h3_docs_freshness.py`, `tests/test_h3_registries.py`, `tests/test_h3_registry_golden.py`, `tests/test_h3_registries_db.py`, `tests/h3_registry_scan.py`, `tests/client/h3-registry.test.mjs`.
- Changed with product-owner approval: `tests/client/http-integration.mjs:11` and `tests/client/task-coverage.mjs:11` add `'registry'` to the downloaded module list.
- Rows with a named test: 146 of 149; R81 by the full suite, R89 by kept real-run outputs; R61 not applicable. ACs with tests: 17 of 17.
- Full managed pytest run at `ec4ccb7`: 3769 passed, 0 failed, 0 errors, 0 skipped (run `implementor-20261122211739-17292`). After it, R148/R149 tests and the K2 docs sentence were added; the H3 and repository-check suites at the new head: 459 passed.
- Check records `H3-r1` at `ec4ccb7` and at `49ce4fa`: each exit 1, `CHECK_FAILED`, valid; diagnostics are 17 `PROTECTED_CHANGE` and 2 `TEST_CHANGE` for the approved helper lines; test stages not run.
