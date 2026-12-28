# S29-i2 integration report: the S24 sign-off head in the S29 branch

## Identity

- Role: Implementor. Ticket: S29-i2 (S29-D8). Branch: `integration/pilot-roadmap`. No push.
- S29 head before the merge: `ccdf242224024eb3b9c167ec32a3a2a31cf149ed` (code head `e4d5d658`).
- Merged S24 sign-off head: `c9907d36323108068d39dfd58f07e2c929d9ffd3`. It has 10 commits after the common base `60598d0d`.
- Merge commit and code head: `2e964aa09122` (`git merge --no-ff`). This report comes after it.
- The guard base of S29 is now `c9907d36`. The record at `e4d5d658` (base `60598d0d`) is superseded.

## Conflict: `tests/test_s22_docs.py`

This was the only conflict. It had two parts.

| Part | Resolution |
|---|---|
| The constants | Both sides stay: `S24_ADR_0021_AMENDMENT` (T23), then `S29_DEVELOPMENT_CHANGES` and `S29_PORTS_PARAGRAPH` (T29) |
| `test_ac16_each_document_names_m2_and_the_pinned_files_stay` | The strict `git diff` list holds ADR 0022 and `src/smi_monitoring/recent/AGENTS.md`. ADR 0021 is compared with the S22 base without the S24 amendment (T23). `alerts/AGENTS.md` is compared without the S29 paragraph (T29). `semantic/AGENTS.md` is compared without the S24 and the S29 paragraph (S24-D6, T29) |

ADR 0021 left the strict list because of T23, and `alerts/AGENTS.md` because of T29. Each has an exact compare and an occurrence count of 1. All the assertions that each side added are in the merged file.

## Silent conflicts

No pin was wrong, so no pin changed. The checks were:

- Files that only one side changed are equal to that side.
- Seven files have changes of both sides: `src/smi_monitoring/semantic/shift/store.py`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `tests/test_s22_docs.py`, `tests/test_s24_app.py`, `tests/test_s24_docs.py` and `tests/test_s24_reads.py`. In each one the number of added and removed lines of each side is the same before and after the merge.
- The counts come from the merged code: 114 tables, 55 `M1_REASONS`, 17 `M2_REASONS`. The pins have these values.
- AC22 (E235): the 15 functions have equal source text at `c9907d36` and at the merge commit (exit code 0).

`tests/test_s29_docs.py:26` still has the base `60598d0d` as its history reference. It passes. I did not change it, because it is not a count or a pin of merged content.

## Checks at the merge commit

| Python files | Result |
|---|---|
| `test_s22_docs`, `test_s24_docs`, `test_s29_docs`, `test_h5_static_tools`, `test_task_reads_http`, `test_client_foundation` | 234 passed |
| `test_s24_app`, `test_s24_reads` | 126 passed |
| The other 11 `test_s24_*` files | 549 passed |
| `test_s29_notifications`, `test_s29_owner_events` | 274 passed |
| `test_s29_reads`, `test_s29_commands` | 91 passed |
| `test_s29_delivery`, `test_s29_transport`, `test_s29_configuration`, `test_s29_runtime` | 437 passed |
| `test_s29_parity`, `test_s29_screen`, `test_s29_client_values`, `test_s29_client_display` | 38 passed |
| Total | 1,749 passed, 0 failed |

- Node: 1,099 tests in 48 files, 1,099 pass, 0 fail, 0 skipped. 46 files with four workers: 905 tests, 203 s. `graph-state.test.mjs` alone: 74 tests, 290 s. `schedule-form.test.mjs`: 120 tests, 2,595 s.
- ruff, mypy (29 changed files), import contracts (12 kept, 0 broken), `tools/check_docs.py` and the client catalogs (5,025 keys) pass.
- There was no full pytest run. The sign-off ticket runs it.

## Record

`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/2e964aa09122-1798436085696937000-306cd354b3bd4ebd8ff284bdc6827a10.json`, base `c9907d36`, exit code 1 (`CHECK_FAILED` at the guard, as expected).

It has 13 `PROTECTED_CHANGE`, 55 `TEST_CHANGE` and 75 `ASSERTION_CHANGE` lines. Each one names a file that S29 or the merge resolution changed. The guard gives no line for `pyproject.toml` and `tests/test_client_foundation.py`, which S29 also changes.

## Existing files that S29 changes, against `c9907d36`

This table replaces the table of the S29-r1 report. Only the lines of `tests/test_s22_docs.py` are different.

| File | Lines |
|---|---|
| `pyproject.toml` | 32, 240, 288, 324-331 |
| `tests/client/discovery-display.test.mjs` | 34 |
| `tests/client/discovery.test.mjs` | 299 |
| `tests/test_assistant_enrichment.py` | 103, 105, 236-239 |
| `tests/test_campaign_regeneration.py` | 110-113, 269-272 |
| `tests/test_client_foundation.py` | 105-111 |
| `tests/test_completion_inbox.py` | 40, 55-66, 79-85 |
| `tests/test_conversation_docs.py` | 41 |
| `tests/test_decisions_commands.py` | 427-429, 439-440 |
| `tests/test_decisions_retirement.py` | 100-102, 116-119, 124 |
| `tests/test_graph_pages.py` | 1268, 1836 |
| `tests/test_graph_screen.py` | 480 |
| `tests/test_h5_static_tools.py` | 492, 494, 497 |
| `tests/test_quantitative_alerts.py` | 167-173, 182-183, 186-187 |
| `tests/test_runtime_acceptance.py` | 76-77 |
| `tests/test_runtime_docs.py` | 142 |
| `tests/test_runtime_health.py` | 197 |
| `tests/test_runtime_tick.py` | 515-517, 535, 604-605, 610 |
| `tests/test_s19_live_volume.py` | 504-512 |
| `tests/test_s20_docs.py` | 141 |
| `tests/test_s20_retirement.py` | 88-96, 180-182, 197-202 |
| `tests/test_s21_docs.py` | 96 |
| `tests/test_s22_docs.py` | 103, 252-267, 295, 301-305, 307-308, 310, 312 |
| `tests/test_s22_retirement.py` | 141-143, 145 |
| `tests/test_s23_app_routes.py` | 291-293, 311-319, 332-339, 359-366, 385-387 |
| `tests/test_s23_engagement_docs.py` | 16-17, 124, 127-129, 135-136 |
| `tests/test_s24_app.py` | 93-94, 96-97, 101-117, 334-339, 341, 353, 360, 385-390, 428, 454, 505-506 |
| `tests/test_s24_configuration.py` | 253 |
| `tests/test_s24_coverage.py` | 203-223, 228, 232-238 |
| `tests/test_s24_docs.py` | 275, 277 |
| `tests/test_s24_reads.py` | 195 |
| `tests/test_s24_runtime.py` | 18 |
| `tests/test_s26_client_display.py` | 195, 197-198 |
| `tests/test_s27_docs.py` | 102 |
| `tests/test_s27_signoff_checks.py` | 126-128 |
| `tests/test_semantic_alerts.py` | 324-328, 333-335 |
| `tests/test_source_capabilities_api.py` | 229 |
| `tests/test_task_reads_http.py` | 485, 489-490 |
| `tools/registry_literal_exceptions.toml` | 44-48 |
