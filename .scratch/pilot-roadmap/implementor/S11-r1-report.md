# S11 implementation report (round 1 handoff)

Ticket base: `8ca1200f9ac2098316669ce05de2df552e58cfb8`. Contract: `.scratch/pilot-roadmap/contracts/S11-contract.md`, 13 ACs and 89 rows, as amended by step 0 (S11-Q5b). Constraints: `.scratch/pilot-roadmap/reviews/S11-constraints.md`, 28 lines including S11-Q5b.

## Step 0: contract amendment (`44ef230`)

S11-Q5b makes `[sources].capability_registry` optional. These parts changed:

- **AC6:** the key is optional. A file without it loads with no version check. Only another value gives `capability_registry_mismatch`.
- **R26:** a successful load with no version check, and an unchanged digest.
- **R45:** `capability_registry_required` is removed.
- **Risk flag "Operator configuration":** no effect on existing files.
- **Existing-test edit list:** now empty.
- **Dependent parts, also changed:**
  - the Definitions "Expected registry key" entry (optional);
  - AC12 bullet 3 and R56: D gives the literal pre-S11 output including the digest, and D′ differs only in the digest;
  - the R28 input: an invalid port plus a mismatching registry value;
  - R27: adds the boolean value;
  - the Status line (adds S11-Q5b);
  - the protected-file risk flag ("no existing-test edit").

The control-checkout `S11-constraints.md` was copied over the tree's copy.

## Commits (8ca1200..HEAD)

Each behaviour has a failing-test commit followed by its code commit.

- `f3b6b05` test, then `1ad2338` feat: the registry and `SourceCapabilities`.
- `9688a4b` test, then `7203d01` feat: the selection policy, the optional registry key and the scope pins.
- `e61973d` test, then `406ad9b` feat: ordering in the collectors, omissions, pins, the dispatch recheck, tolerant reads and the selection read.
- `cc19aa6` test, then `6a6bcca` feat: the `/api/v1/source-capabilities` reads and the readiness facets.
- More tests: `9bf5a01` and `3dc3e84` (live), `b0a9cb7` (history and legacy), `b825f08` (receipts), `86056d7` (namespaces), `7bfed1b` (docs rows) and the R55 campaign commit (the commit before this report).
- `ab298bb` docs, and `705948b` the instruction files.
- `f98a577`: the changed files made mypy-clean and ruff-clean.

## Files

- **New product modules:**
  - `src/smi_ingestion/adapters/capabilities.py`
  - `src/smi_ingestion/adapters/selection.py`
  - `src/smi_ingestion/stored_json.py`
  - `src/smi_tasks/discovery/selection.py`
  - `src/smi_review/configuration/sources.py`
- **Changed product modules:**
  - `adapters/keyword_fixture.py` and `adapters/tiktok_keyword/__init__.py`
  - `support/reader.py` (`run_selection`, `rank_inputs`) and `evidence.py` (tolerant `run`)
  - `smi_tasks/contracts.py`, `store.py`, `worker.py`, `execution.py` (selects `outcome` only), `discovery/history.py`, `discovery/__init__.py` and `lineage/__init__.py`
  - `smi_review/api/router.py` (`Route.no_query`), `workspace.py` and `app.py` (an annotation only)
  - `configuration/settings.py` and `composition.py`
- **Docs:** `docs/source-integrations.md`, `docs/tasks.md`, `docs/local-review.md`, `docs/development.md`, `docs/data-model.md`, `docs/architecture.md` and `docs/implementation-spec.md`.
- **New tests:**
  - `tests/test_source_capabilities.py`
  - `tests/test_selection_policy.py`
  - `tests/test_source_selection_tasks.py`, `tests/test_source_selection_live.py`, `tests/test_source_selection_history.py` and `tests/test_source_selection_campaign.py`
  - `tests/test_source_capabilities_api.py`
  - `tests/test_source_capability_receipts.py`
  - `tests/test_source_namespaces.py`
  - `tests/test_source_capability_docs.py`

  Together they hold 145 test functions; with parametrization the S11 files collect 302 tests.
- **Product diff (src and docs):** 36 files, 1,094 insertions and 52 deletions.

## Existing-test edits and protected paths

- **Existing-test edits:** none. The guard reports no TEST_CHANGE and no ASSERTION_CHANGE.
- **Protected paths changed:** the 8 in the contract list:
  - `src/smi_ingestion/AGENTS.md`
  - `src/smi_ingestion/adapters/AGENTS.md`
  - `src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md`
  - `src/smi_tasks/AGENTS.md`
  - `src/smi_tasks/discovery/AGENTS.md`
  - `src/smi_tasks/schedules/AGENTS.md`
  - `src/smi_review/api/AGENTS.md`
  - `src/smi_review/configuration/AGENTS.md`
- The sibling `CLAUDE.md` symlinks are unchanged.

## Per-AC evidence (test names)

- **AC1:**
  - `test_ac1_entries_are_the_eleven_installed_routes_in_order`
  - `test_ac1_entry_has_exact_keys_and_contract_values` (11 parametrized routes, literal table)
  - `test_ac1_only_the_two_keyword_routes_discover`
  - `test_entry_digest_is_canonical_json_of_material_keys`
  - `test_baseline_digests_equal_the_installed_version_one_entries`
  - `test_r48_installed_constants_agree_with_registry`
- **AC2:** `tests/test_source_capability_receipts.py`. One test per route compares fields, metrics, unavailable fields, namespaces, the `captured_at` rule and the limit keys. Plus `test_r61_…` and the near-miss `test_c8_4_near_miss_a_wrong_namespace_entry_fails_the_comparison`.
- **AC3:**
  - `test_ac3_read_returns_entry_plus_readiness_with_one_reader_call`
  - `test_ac3_read_all_calls_reader_once_and_keeps_order`
  - `test_r38_unknown_route_is_refused_before_readiness`
  - `test_ac3_foreign_workspace_is_denied_before_any_read`
  - `test_ac3_registry_module_opens_no_file_network_or_database`
  - `test_ac3_app_without_composition_reports_configuration_required`
- **AC4:**
  - `test_r57_*`
  - `test_ac4_not_configurable_routes`
  - `test_r58_facets_follow_each_readiness_call_not_composition_time`
  - `test_r70_r71_facets_are_independent_of_each_other`
  - `test_ac4_simulated_routes_are_not_applicable_and_never_verified`
- **AC5:**
  - `test_r23_*`
  - `test_r16_r19_hostile_route_ids_are_invalid_requests`
  - `test_r19_ten_thousand_character_route_id_is_refused`
  - `test_r20_query_keys_are_refused`
  - `test_r21_*` and `test_r22_*`
  - `test_ac5_response_holds_no_secret_handle_path_or_owner_count`
  - `test_ac5_existing_routes_keep_accepting_an_empty_query_marker`
- **AC6:** `test_selection_policy.py`: `test_r5_r24_*`, `test_r6_*`, `test_r24_4301_digit_bucket_in_a_toml_file_keeps_the_installed_reader_error`, `test_r25_*`, `test_r26_*`, `test_r27_*` and `test_r28_*`.
- **AC7:**
  - `test_r2_r62_order_is_computed_first_then_the_cap_applies`
  - `test_r1_r3_*`, `test_r10_r11_*` and `test_r12`–`test_r15_*`
  - `test_r29_*`, `test_r30_*`, `test_r85_*`, `test_r86_*` and `test_r89_*`
  - `test_r2_order_restart_and_resume_are_deterministic`
  - the property `test_c2_3_property_ranking_is_a_permutation_with_known_first`, with its near miss
  - the live tests `test_r9_*`, `test_r87_*` and `test_r88_*`
- **AC8:**
  - `test_ac8_ranked_observation_coverage_and_checkpoint_hold_exact_keys`
  - `test_r63_policy_digest_literal`
  - `test_r72_*` (offline and live)
  - `test_r46_*` and `test_r54_*`
  - `test_ac8_rank_inputs_are_unavailable_when_display_is_withdrawn_and_reject_synthetic_without_flag`
  - `test_r32_*`, `test_r33_*`, `test_r34_*` and `test_r35_*` (13 catalog tamper values each)
- **AC9:** `test_r7_*`, `test_r55_*` (schedule and campaign), `test_r76_*`, `test_r77_*`, `test_r52_*`, `test_r53_*`, `test_r73_*`–`test_r75_*` and `test_r78_*`/`test_r79_*`.
- **AC10:**
  - `test_r68_r59_changed_capability_before_first_dispatch_fails_without_effects`
  - `test_r68_each_material_field_change_is_refused`
  - `test_r50_label_only_change_is_not_material` (also unit-level)
  - `test_r83_*`, `test_r84_*`, `test_r69_*`, `test_r80_*`, `test_r81_*`, `test_r82_*` and `test_r49_*`
- **AC11:**
  - `test_r36_non_task_manifests_keep_unsupported_task_route`
  - `test_r37_windowed_fixture_json_proposal_is_refused_and_windowless_is_saved`
  - `test_r67_*`
  - `test_r66_external_identities_keep_one_row_per_namespace`
  - `test_r66_account_support_keeps_one_subject_per_namespace`
  - `test_r66_graph_keeps_separate_entities_with_no_edge_between_namespaces`
  - `test_oembed_receipt_writes_no_entity`
- **AC12:**
  - `test_r47_r51_offline_route_capability_values_unchanged_and_read_from_registry`
  - `test_ac12_capability_consumers_import_no_adapter_module`, with its near miss
  - `test_r56_*` (the literal pre-S11 projection, printed by the base commit)
  - the existing suites for `OfflineRoute.capability()` callers, which are unchanged and pass
- **AC13:** `tests/test_source_capability_docs.py`: `test_r39_*`–`test_r44_*` and the instruction symlinks.

## Commands run for real (IMPLEM-007, C4.5)

- `uv run --locked smi-ingest --config <docs example>.toml readiness`: exit 0, with JSON keys `configuration_digest`, `routes` and `runtime`. `git status` stayed clean.
- `smi-review --config <docs example + port 8799>`, then `curl /api/v1/source-capabilities` and `curl /api/v1/source-capabilities/tiktok-oembed`: both 200 with the AC5 envelope. Then the server was stopped.
- `uv run --locked python tools/check.py --static`: stops at the guard with only the 8 PROTECTED_CHANGE lines.
- The later static stages, run one by one, all pass:
  - ruff: `All checks passed!`
  - mypy: 21 changed files, no issues
  - import-linter: 11 contracts kept, 0 broken
  - `tools/check_docs.py`: links, ERD coverage, symlinks and freshness passed
  - `tools/check_client.mjs`: 117 keys and 121 references

## Record

- Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/51484c845131-1795999671216531000-c4cace40f71f47b6a2f42e0fdc5ef958.json`.
- Run id `implementor-20261130094748-80842`. Exit 1, CHECK_FAILED.
- `valid: true`, `source_unchanged: true`. The python and node stages are `not_run`.
- Diagnostics: only the 8 PROTECTED_CHANGE lines above.

## Full suite and Node

- Focused run of the S11 files and the related existing suites (`implementor-20261130093621-77808`): 1,353 passed.
- Full managed run at code head `51484c8` (`implementor-20261130094810-81340`): 5,292 passed and 1 failed in 3,036.66 s (0:50:36). The wrapper exited 1.
  - Failed: `tests/test_runtime_health.py::test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`.
  - At `tests/test_runtime_health.py:250-260` the test pins `lineage.TASK_FAILURE_CODES` as a literal set of 27 codes. It reports the extra item `source_capability_changed`, which S11 adds to the registry (contract R45; the H3 registry rule in the request).
  - The contract's existing-test edit list is empty, so the test is not changed. This is returned as QUESTION.
  - No `.hypothesis/` directory appeared, and `git status` stayed clean.
- Node (`node --test` with the sorted absolute paths of `tests/client/*.test.mjs`): 68 tests, 68 pass, 0 fail, 0 cancelled.

## Known limits

- **Derived omission reasons.**
  - `not_collected_run_limit` and `not_collected_run_failed` are derived at read time from durable ingestion facts: the run checkpoint's `ranked` list and position, and the run's issue codes. They are computed only after the task is terminal. The checkpoint itself keeps the `outside_query_scope` omissions.
  - A run that stops at the runner's own byte budget (`byte_limit_reached` before a collect call) is classed as `not_collected_run_failed`, the same as the collector's oversized-record `byte_limit_reached` (R86). Only `record_limit_reached` and `request_limit_reached` are run limits.
- **R70 through composition.** In pilot composition `brightdata_keyword.enabled` is also the live switch. So the combination "prerequisites satisfied with the live switch off" is reachable only through `source_facets` with an explicit switch, which is what the test uses. Through composition, a disabled route reports `configuration: disabled`.
- **R24 through a TOML file.** A 4,301-digit `recency_bucket_days` written in a TOML file keeps the installed reader error `configuration_unreadable`. The document path (`PilotConfig.from_document`) gives `invalid_selection_policy`.
- **R44.** The documentation states the configuration commands. It has no `curl` command, so the curl check was run once by hand (above). The test runs the documented readiness through the same `smi_ingestion.cli.main` entry point.
- **R65 (near-miss controls).** Controls exist for the order literal (R62), the AC2 comparator, the import check, the agreement check, the property, the registry digest (R50) and the docs table. Not every literal of R1–R64 has its own separate control test.
- **Pre-existing typing debts fixed in touched files.** `execution.py`, `history.py`, `contracts.py`, `settings.py` and `composition.py` were annotated so that every changed file is mypy-clean. No `type: ignore` was added. One guard behaviour changed slightly: `OfflineXRoute` is built only when `x.fixture` is set.

## Lessons applied

- IMPLEM-003: tests ran through the managed wrapper and the recorder.
- IMPLEM-007: the documented commands ran for real.
- IMPLEM-010: configuration errors come before owner construction.
- IMPLEM-015: tamper and hostile literals for each boundary (stored JSONB, HTTP path, config).
- IMPLEM-017: the AC-to-test map above.
- IMPLEM-020: rows R10/R11 test behind the cap.
- Catalog C4.5 and C8.4: documented commands run; near-miss controls.
- The edge-case library: `run_property` and `assert_never_adds` are used for the C2.3 ordering property.

## Answer to the QUESTION (S11-implement-q1, option a)

- **Contract amendment.** The "Existing-test edit list" has one entry: `tests/test_runtime_health.py`, `test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason`. Its literal `task_codes` set gains `'source_capability_changed'` (AC10, R45).
- **The edit**, in its own test commit (`3c288a3`): at `tests/test_runtime_health.py:259` the last line of the set literal now ends `'knowledge_preparation_request_conflict',`. The new line 260 is `                  'source_capability_changed'}`. No other line or existing test changed.
- **Focused rerun:** `tests/test_runtime_health.py` through the wrapper (`implementor-20261130104118-87329`), 24 passed. The full suite was not rerun: in run `implementor-20261130094810-81340` this test was the only failure.
- **Static check.** `uv run --locked python tools/check.py --static` without `SMI_CHECK_BASE` compares with its default base `42c87522b4e1`. It stops at the guard with `"tests/test_runtime_health.py":250: TEST_CHANGE`.
- **Record.**
  - Path: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/3c288a38cff5-1796002924365878000-c2f9dd8a744947ab9d37a66a2a0dd794.json`.
  - Run `implementor-20261130104201-87946`, at code head `3c288a3`. Exit 1, CHECK_FAILED, `valid: true`, `source_unchanged: true`. The python and node stages are `not_run`.
  - Diagnostics (9):
    - 8 PROTECTED_CHANGE, one for each of the 8 `AGENTS.md` paths in the protected-change list;
    - `"tests/test_runtime_health.py":250: TEST_CHANGE`.
  - There is no ASSERTION_CHANGE.
