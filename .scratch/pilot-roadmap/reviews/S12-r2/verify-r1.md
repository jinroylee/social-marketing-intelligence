# S12 round 2 — independent round 1 correction verification

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/19427d9bb56241558e051182e2e56bf4/tree`; HEAD `9ad03c9e63efad5312d2faa0f943820d946a6233`; branch output empty (detached). The product-path diff from code head `6cc92258862a8d694c039cad0c71bdcebaca074f` to pinned HEAD is empty. Evidence below applies to the pinned source. No source files were modified.

Plan gate: `plan-gate.md`. Correction and baseline ranges are retained as `verify-correction.diff` and `verify-baseline.diff`; verification follows the actual read/command/client paths introduced by that baseline range and the correction changes. This is verification, not a new hunt or vote.

## Verdicts

| Round 1 item | Verdict | Evidence / remaining class |
| --- | --- | --- |
| C1, BLOCKER | FIXED | `commands.py:258` checks a duplicate R4 against its pinned brief version after the owner digest check. Other commands retain their heads/target/payload in owner digests: R2 (`store.py:105`), R3 (`:189`), deterministic R5 (`:437`), ranked R5 (`:523`), R6 (`:721`, source ID at `:726`), R8 (`smi_tasks/campaigns/__init__.py:193`). R1 target/head are fixed null and its brief is digested; R7 has no recorded identity by decision. Focused exact-replay/changed-head regressions cover R2/R3/R4/R5 both methods/R6/R8, including no row/model-call changes. All selected tests pass. |
| C2, contract-only decision | FIXED binding amendment | AC2 now explicitly says R7 records no request ID and distinguishes commands that hold a saved request record. No schema/identity change was introduced. The last phrase “never ... target” conflicts with the preceding receiver list; recorded as wording gap PG1, not a reversal of the decided behavior. |
| C3, contract-only decision | FIXED | AC5 explicitly defines “writes nothing” as no new row and no assessment, preserving installed retention removal. `docs/local-review.md` repeats that definition; `_open_comparison` preserves the owner purge. No forbidden no-purge interpretation is applied. |
| C4, MINOR | FIXED | `decisions.mjs:65` rejects any invalid `DECISION_KEYS` value before opening a screen; `sameScreen` also prevents malformed interpretation-key updates from bypassing that guard. Independent 42-case test: every one of six ID keys across no view and all six views gives the localized not-found node and zero requests. Existing eight examples and decision-screen tests pass. |
| C5, MINOR | FIXED | `reads.py:798–818` checks the complete current-candidate `source_dates` list/object/captured_at shape before freshness. Missing/non-list/non-object/naive/bool/bad ISO cases give the whole candidate-body unreadable marker; frozen bodies without `source_dates` remain readable. The focused wrong-shape test passes, including valid offset extreme controls. |
| C6, MINOR | PARTIAL — retains MINOR | The five named brief/interpretation columns and R12/R15/R14-successor composition correction work (E79 regression passes). Native JSON columns in transitive support/task owners remain unsafe: 22 of 25 traced columns cause 503 after a 5,000-digit tamper. Candidate-ready details below. Tamper-only reproduction is synthetic. |
| C7, MINOR | FIXED | Shared `_EXEMPT` now includes `publication_from`, `publication_to`, `requested_publication_from`, `requested_publication_to`; all other actual date keys use the existing `*_at` exemption. R9 exact document and R13/R14 `result_statement.time_window` keep their complete date spelling, without truncation marks. R10/R11/R12/R15/R16/R17 use ISO `*_at` values or expose no publication dates. Long-date and objective-cut controls pass. The separate total-byte budget failure is C8 below. |
| C8, MAJOR | PARTIAL — retains MAJOR | R14 pages and criterion references are installed and the prescribed largest-criterion fixtures fit; client paging, criterion labels, acknowledgement reconstruction and all-page curation prefill pass. A different largest accepted-input combination still breaks both governed reads, even at limit 1. Real API reproduction below. |
| C9, MAJOR | FIXED | `faults.py:61` emits a not-found owner code only when it belongs to `NOT_FOUND_REASONS`; otherwise reason is null. All other branches either use finite constants or null. Static owner-string superset probe maps 1,865 code-like spellings, plus unknown controls, through the actual function: every reason belongs to the 71-entry closed set or is null; each not-found spelling maps to 404. Unknown catalog regression and client finite-map tests pass. |
| C10, MINOR | FIXED | `docs/local-review.md`, “Explicit discovery regeneration”, now describes event/outcome, task/source links, brief ID/heads, open-brief link, succeeded interpretations, saved method and history. It no longer claims inline executable criteria or a cost link. The focused documentation regression passes; wording uses direct present-tense statements. |

## C8 remaining defect — legal date spellings defeat every admitted governed page size

- **Class:** response-size / composition-order. **Original severity retained: MAJOR, PARTIAL of accepted C8.**
- **Expected:** AC5/AC6, S12-R1-C8 and the shared 1,048,576-byte transport require readable saved results for the largest valid input; one page must fit even at the smallest admitted bound. Text-cut rules require date preservation.
- **Actual:** a successful R1 whose literal request body is 1,046,528 bytes stores 50 legal criteria and two timezone-aware ISO dates with 410,882 fractional digits each. R5 succeeds. All six R13/R14 requests at limit 1/default/23 give HTTP 500 `response_too_large`. R9 of the same saved brief also gives 500.
- **Real or synthetic:** **real**. The entire reproduction uses documented R1/R5/GET callers and real producers for the four F12 accounts; there is no SQL mutation of campaign/input rows. SQL only reads the comparison ID. Python's supported date parser accepts the long spellings, and the request is below the transport cap. The budget measurement calls the actual executors and envelope serializer; it is not an estimated payload.
- **Head locations:** `src/smi_review/workspace.py:36` preserves the dates; `src/smi_campaigns/reads.py:1025` copies their complete saved spelling into the unpaged result statement; `src/smi_review/decisions/governed.py:130` and `:178` compose page items with all top-level data without a whole-response budget. The final refusal is `src/smi_review/api/contracts.py:237`.
- **All reproduced instances:** R13 and R14 at limit 1, default 20 and maximum 23; related exact R9. Both date fields grow together with the top-level criteria. Lowering only candidate/selection page size cannot fix this instance because limit 1 already fails.

Literal measured output (identities are in `verify-budget-intersection.json`):

| Read | HTTP | Error | Actual projected bytes | Items |
| --- | ---: | --- | ---: | ---: |
| R13 limit 1 | 500 | response_too_large | 1,075,481 | 1 |
| R13 default | 500 | response_too_large | 1,149,940 | 4 |
| R13 limit 23 | 500 | response_too_large | 1,149,940 | 4 |
| R14 limit 1 | 500 | response_too_large | 1,082,457 | 1 |
| R14 default | 500 | response_too_large | 1,167,051 | 4 |
| R14 limit 23 | 500 | response_too_large | 1,167,051 | 4 |
| R9 | 500 | response_too_large | not separately measured | — |

Rerun from the pinned source:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/repro-budget-tmp /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/verify_more.py -k test_budget_legal_dates_and_criteria
```

`verify-final.log` contains the literal failing assertion and response measurements. Initial ordinary-long-date control passed: with the small F12 brief and 400,000 fractional digits per date, R9/R13/R14 return 200 (`verify-long-dates.json`). The failure is the combination with the 50 valid criteria.

### C8 whole-response growth inventory

| Growing field / composition | Verification |
| --- | --- |
| R13 candidates and R14 selected | Prescribed 100-item, 50-criterion fixtures tested through real route at 1/default/23. R13 bytes: 263317 / 880529 / 978017. R14 bytes: 288205 / 902347 / 999319. Each returns 200. Existing full max-page traversal tests pass. |
| Top-level criteria | R13 once; R14 once as `data.criteria`, excluded from `executable_profile`. Order and exact reference keys checked. Criteria/date intersection above fails. |
| R14 selected evidence/support IDs; global statement evidence | Included in worst-page fixtures (three support IDs and three evidence items per selection), with whole response byte measurements. Statement evidence covers the entire result, independent of selected page. No general proof over arbitrarily many owner assertions is claimed. |
| `result_statement` | All ten keys persist in existing available/unavailable/empty/unreadable paths. Market/platform bounds and coverage retrieval fields are fixed projections. `time_window` remains the reproduced unbounded input. |
| `truncated_fields` | Fixed projected field names, criterion cut marks and four account-key field marks are included in whole-route output. They are not a separate budget and do not reduce the dates. |
| `data.links` | Command `disposition_read` has either zero entries or the single fixed R7 URL; it cannot grow with saved history. R14 uses action names per the decided GC4 scope. |
| Successor IDs | Curation owner requires source version == current expected version (`store.py:742`), so a source can have only one direct curation; regeneration keeps one event successor and de-duplicates IDs. No growing succession chain is copied recursively. |
| Other source-free histories | R9 newest 20 outcomes; R10/R11/R17 pages bounded. R15's succeeded interpretation list/action list remain unpaged; those are static inventory risks, not independently reproduced findings here. |
| Selected interpreted profile | An additional optional stress probe did not reach a succeeded interpretation because the existing simulated transport reported `transport_uncertain`; no outcome is inferred from that probe. |

## C6 remaining defect — native JSON loaders remain in transitive S12 reads

- **Class:** hostile stored input / driver JSON decoding. **Original severity retained: MINOR, PARTIAL of accepted C6.**
- **Expected:** AC5 general stored-value rule and request's expanded class scope: every S12 read returns 200 after an undecodable stored JSON tamper, replacing the affected value with an unreadable marker; unused values must not break the response.
- **Actual:** tracing actual R9–R17 reads after a normal F12-tiktok completion and R8 identifies 25 native JSON columns; 22 independently cause HTTP 503 `unavailable` after a 5,000-digit integer replaces that column. Each column is restored before the next. Existing text-safe campaign reads do not protect owner loaders they call.
- **Real or synthetic:** **synthetic**, because SQL tampering is required. Therefore this remains MINOR and is a known issue under the round-2 correction rule, not a request to raise its severity.
- **Head locations / boundaries:** `src/smi_campaigns/reads.py:878` enters `KnowledgeQueries.read`; `src/smi_knowledge/queries/store.py:139` and `:144` select native JSON. R15 and R14 successor lookup enter `CompletionInbox` at `src/smi_tasks/campaigns/__init__.py:140` and `src/smi_review/decisions/governed.py:142`; `src/smi_tasks/notifications/store.py:64` calls the task loader, `:68` calls publication reads; `src/smi_tasks/store.py:502` decodes attempt JSON in the driver, and `src/smi_tasks/discovery/history.py:144` selects history JSON. Additional native support loads are at `src/smi_ingestion/support/reader.py:373`, `:383`, `src/smi_knowledge/store.py:423`, and `src/smi_knowledge/publications/store.py:198`.
- **All dynamically reproduced column/path instances** follow. These are obtained from PostgreSQL result-column origin metadata, not guessed from field names. The artifact records exact route IDs and statuses. Updating all rows of one column ensures the relevant path's row is reached.

| Stored column | Reads with literal HTTP 503 `unavailable` |
| --- | --- |
| `acquisition_attempts.phases` | R14, R15 |
| `acquisition_attempts.publication_support` | R14, R15 |
| `acquisition_attempts.resumed_by` | R14, R15 |
| `acquisition_tasks.coverage` | R14, R15 |
| `acquisition_tasks.scope` | R14, R15 |
| `acquisition_tasks.supplementation` | R14, R15 |
| `discovery_history.failure` | R14, R15 |
| `discovery_history.policy` | R14, R15 |
| `discovery_history.query_scope` | R14, R15 |
| `discovery_history.retrieval_context` | R14, R15 |
| `discovery_history.support` | R14, R15 |
| `discovery_history.usable_publication_ids` | R14, R15 |
| `field_assertions.value` | R13, R14, R15 |
| `knowledge_assertions.value` | R13, R14, R15 |
| `knowledge_publications.coverage` | R13, R14, R15 |
| `knowledge_query_members.versions` | R13, R14 |
| `knowledge_query_results.coverage` | R13, R14 |
| `knowledge_query_results.query_scope` | R13, R14 |
| `knowledge_query_results.unknowns` | R13, R14 |
| `knowledge_runs.support` | R13, R14, R15 |
| `source_observations.coverage` | R13, R14, R15 |
| `source_observations.policy` | R13, R14, R15 |

The three native columns that did not fail are `acquisition_tasks.execution_actor`, `limits` and `progress`: their tampers leave these projections at HTTP 200. The task loader uses a tolerant cursor for those columns. This does not protect its attempt/history/support reads.

Rerun from the pinned source:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/repro-loaders-tmp /Users/makinarocks/smi-h2/outputs/review/19427d9bb56241558e051182e2e56bf4/dispatches/S12-r2-review/verify_more.py -k test_native_json_inventory_and_tampers
```

Literal final result: `FAILED ::test_native_json_inventory_and_tampers` (the expected `status == 200` assertion fails). Full route-by-route output: `verify-native-json-inventory.json`; captured stdout and traceback: `verify-more.log`. The narrower six-column reproduction is also retained in `verify_probes.py`, `verify-transitive-loaders.json` and `verify-probes.log`.

### C5/C6 column inventory and verified corrected boundary

| S12 read | Campaign-owned stored JSON loaded as text / safely decoded |
| --- | --- |
| R9 | `campaign_briefs.document`, `campaign_briefs.executable_profile`; exact document whitelist; history list/count |
| R10 | `campaign_briefs.document` |
| R11 | `shortlist_revisions.selection_summary` |
| R12 | interpretation `executable_profile`; brief `document` and `executable_profile` through `read_brief`. Interpretation `configuration` and `usage` are not selected. Their E79 tampers do not change R12 data. |
| R13 | `comparison_drafts.coverage`; pinned coalesced interpretation/brief `executable_profile`; brief `document`; candidate `body` and `account_key`. The transitive native owner columns are above. |
| R14 | R13 columns plus revision `selection_summary`, `coverage_assessment`; selection `acknowledged_unknowns`; ranking `configuration` and extracted `ranking_profile`. The transitive native owner columns are above. |
| R15 | No brief/profile/interpretation JSON through new `offer_context`; regeneration `body` and `outcome` via text-safe `read_regeneration`. The completion/task/support native columns above are still loaded. |
| R16 | Regeneration `body` and `outcome`, text-safe |
| R17 | `_brief_row` selects document/profile as text for existence but does not decode them; no interpretation JSON is loaded. |

The focused E79 test verifies the five named brief/interpretation columns, including wrong profile shape, unchanged unrelated fields, and R15/R14-successor invariance. Existing campaign-column tests cover unsafe numbers/depth/wrong types. The independent dynamic inventory covers native JSON in the actual current-knowledge/completed-task paths. Frozen-dataset-specific extra owner JSON paths were inspected statically but were not exhaustively tampered independently in this phase; they remain a verification limitation, not a declaration that those paths are safe.

## Client verification and evidence limits

- `verify-client-existing.log`: 25 decision-screen and retirement tests pass, covering R14 labels from top-level criteria, next/previous paging, all-page `readAllSelected`, curation seeding and acknowledgements, source withdrawal, locale changes and offer contents.
- `verify-client-matrix.mjs` / `.log`: independent cross product passes 42 malformed-ID/screen combinations, with no API call. The test name mentions active-screen transition, but this probe's 42 cases are initial mounts; the active-update branch was verified by source inspection, not a separate dynamic transition test.
- Initial broader Node run: 30 pass and one helper fails with `EACCES` while deleting a read-only copied AGENTS.md. Exact diagnostic retained in `verify-client-helper-failure.log`. No source permissions were changed. The affected catalog mutation-helper test is not counted as passed; its other five catalog/finite-map tests passed.
- Managed focused regression run: `23 passed, 210 deselected` in `verify-focused.log`. No full suite or live-provider calls were run. Staged full-suite/check records were used for full-suite context.
- First external probe collection failed because pytest inferred the external root and could not import `conftest`; rerun with `-c pyproject.toml` fixed that harness setup. Retained in `verify-collection-failure.log`.
- Additional selected-interpretation stress probe is inconclusive: R3 returned 200 `transport_uncertain`, reason `model_transport_outcome_unknown`; the expected succeeded precondition failed. Exact output is `verify-final.log`. It is not a product finding.
- Full maximum ordinary fixtures use SQL shape transformations, as the staged contract's E69/E78 fixtures do; their response-size controls are not presented as real-only defect reproductions. The C8 failing date/criteria reproduction uses no such transformation.
- Evidence describes current observations and structural checks. It does not claim an exhaustive Cartesian tamper matrix across every frozen owner branch or every generated-profile configuration.

Database permission was released to the review lead after the last managed command completed. Only OUT artifacts were intentionally written; managed wrapper run logs/cache redirects were generated by the authorized wrapper. `git status --short` is empty.
