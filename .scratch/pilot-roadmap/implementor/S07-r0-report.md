# S07 implementation report — round 0

Task: task_44f5669d775a / dispatch ctx_e615f06f66ab. Branch: integration/pilot-roadmap. Baseline: 9677c42; Phase 2 product started from 27c7161 under gate 8c91730 (4a7cea8 was coordinator scratch only). The [binding gate](../answers/S07-plan-gate.md) was read in full and recorded in the [claimed issue](../issues/07-pilot-scale-retrieval.md) before implementation.

## Implementation summary

Installed ingestion-owned bounded versioned Unicode literal term arrays/core GIN, batch exact-support features and irreversible observation index tombstones. Knowledge now compiles original human scopes, selects newest publication membership across an actual committed frontier before filters, ranks within an inspected window, accounts for metadata/candidate work and saves immutable source-free continuation state. Batch features return capture-order ordinals/window predicates, never source dates/text. Source/derivation locks survive through exact manifest commit and materialization.

Questions (including blank non-null scopes), original-brief current comparisons, graph seeds and two minimal CLI commands share this port. Account mode chooses distinct stable supported accounts before round-robin extras, at most three/account and 100 members/candidate accounts; lower-priority nonmatching accounts remain eligible. Raw retry reopening precedes catalog reads. Legacy query/answer purpose distinctions and unrecorded historical contexts are preserved. Model profiles/answers propose no retrieval terms or authority. Source withdrawal clears index arrays permanently; restoration/remapping/rebuild cannot recreate them.

## Files changed

Captured with `git diff --stat 9677c42..HEAD` at implementation/reference HEAD 5bf253f, before this verification-report commit. This includes coordinator-owned gate records committed since the supplied baseline; this worker did not edit or stage those records.

```text
 .../answers/S07-plan-gate-question.md              |    44 +
 .scratch/pilot-roadmap/answers/S07-plan-gate.md    |   118 +
 .../dispatch/ctx_e615f06f66ab-S07-implementor.md   |   104 +
 .../implementor/S07-reference-final-run.json       |    14 +
 .../implementor/S07-reference-final.json           | 25347 +++++++++++++++++++
 .../implementor/S07-reference-final.log            |    13 +
 .../issues/07-pilot-scale-retrieval.md             |   209 +
 .scratch/pilot-roadmap/orchestration-state.md      |    18 +-
 docs/README.md                                     |     2 +-
 docs/adr/0024-governed-literal-retrieval.md        |    67 +
 docs/architecture.md                               |     2 +-
 docs/campaigns.md                                  |     2 +-
 docs/data-model.md                                 |    25 +
 docs/development.md                                |     5 +
 docs/knowledge.md                                  |    24 +-
 docs/local-review.md                               |     5 +
 docs/user-guide.md                                 |     8 +-
 src/smi_assistant/AGENTS.md                        |     3 +
 src/smi_assistant/store.py                         |    27 +-
 src/smi_campaigns/AGENTS.md                        |     3 +
 src/smi_campaigns/comparison.py                    |     2 +-
 src/smi_campaigns/store.py                         |    11 +-
 src/smi_ingestion/AGENTS.md                        |     5 +-
 src/smi_ingestion/canonical.py                     |     3 +
 src/smi_ingestion/cli.py                           |    27 +-
 src/smi_ingestion/db.py                            |     5 +
 src/smi_ingestion/dependencies.py                  |    12 +-
 src/smi_ingestion/evidence.py                      |     6 +-
 src/smi_ingestion/evidence_sets/AGENTS.md          |     3 +
 src/smi_ingestion/evidence_sets/reader.py          |    16 +
 src/smi_ingestion/retrieval/AGENTS.md              |     7 +
 src/smi_ingestion/retrieval/CLAUDE.md              |     1 +
 src/smi_ingestion/retrieval/__init__.py            |     7 +
 src/smi_ingestion/retrieval/candidates.py          |   148 +
 src/smi_ingestion/retrieval/lifecycle.py           |    58 +
 src/smi_ingestion/retrieval/terms.py               |   114 +
 src/smi_ingestion/schema.sql                       |    11 +
 src/smi_ingestion/support/AGENTS.md                |     5 +-
 src/smi_ingestion/support/reader.py                |    30 +-
 src/smi_knowledge/graph/AGENTS.md                  |     3 +
 src/smi_knowledge/graph/store.py                   |    18 +-
 src/smi_knowledge/publications/AGENTS.md           |     3 +
 src/smi_knowledge/publications/store.py            |    48 +
 src/smi_knowledge/queries/AGENTS.md                |    14 +-
 src/smi_knowledge/queries/__init__.py              |     3 +-
 src/smi_knowledge/queries/scope.py                 |   167 +
 src/smi_knowledge/queries/selection.py             |   162 +
 src/smi_knowledge/queries/store.py                 |   171 +-
 src/smi_knowledge/schema.sql                       |    18 +
 src/smi_knowledge/store.py                         |    50 +-
 src/smi_review/views.py                            |     4 +-
 tests/support/retrieval.py                         |    58 +
 tests/test_assistant.py                            |    17 +-
 tests/test_assistant_enrichment.py                 |     2 +-
 tests/test_automated_interpretation.py             |    10 +-
 tests/test_current_comparisons.py                  |     7 +-
 tests/test_knowledge_queries.py                    |    11 +-
 tests/test_operational_reviews.py                  |     6 +-
 tests/test_pilot_retrieval.py                      |   444 +
 tests/test_ranked_recommendations.py               |     8 +-
 tests/test_recommendations.py                      |     4 +-
 tests/test_retrieval_terms.py                      |    84 +
 tests/test_shortlist_curation.py                   |    20 +-
 tools/benchmark_retrieval.py                       |   229 +
 64 files changed, 27862 insertions(+), 210 deletions(-)

```

Principal changes: `smi_ingestion/retrieval/`, canonical/lifecycle/migration/support ports; knowledge query scope/selection/publication/schema; assistant/comparison/graph/CLI adoption; deterministic regression fixtures and `tools/benchmark_retrieval.py`. [ADR 0024](../../../docs/adr/0024-governed-literal-retrieval.md), physical ERD, architecture, owner contracts/instructions and operator guide describe installed behavior and limitations.

## Affected components and blast radius

- Ingestion writes/backfill/duplicate recovery and ordinary/inherited/payloadless withdrawal now maintain governed arrays under source locks, on the existing caller transaction. Process/display denial alone does not tombstone retention.
- Current search/answer/comparison/graph callers now see literal human relevance and capture ordering rather than a newest-100-publication sample. Informative no-match remains empty. Explicit UUID/platform/capture controls remain hard; typed catalog interests are distinct from canonical IDs.
- Query/answer/comparison historical memberships and methods remain pinned. New indexed work requires process/retain/requested purpose; legacy queries and v1 answers retain their original purpose guard. Frozen comparison commands remain installed.
- S12 inherits exact account/evidence membership, S15 the immutable query/compiler context, S17 the shared seed selection. No provider, approval, spending, research authority, new screen or source-value client cache is added. External I/O stayed simulated; U5 browser automation was not used.

## Acceptance criteria addressed

| ID | Criteria → evidence |
| --- | --- |
| S07-A01 | `test_nfkc_casefold_script_boundaries_and_original_text`, parametrized distinct-gram/repeated-gram rules, compiler typed-ambiguity/control tests, `test_selected_fields_only_and_cjk_fields_do_not_combine_grams`, and `test_catalog_target_only_matches_chosen_successor_and_questions_pin_catalog_context`. Verified benchmark old KO/JA/Latin/exact targets each returned exactly the original permitted observation across 200 publications; the installed no-explicit-terms human question returned the old Latin member on that full fixture. No hidden field, older claim or model-generated term was used; whitespace-only controls cannot widen informative nonmatches, and pinned Unicode script extensions are covered. |
| S07-A02 | `test_account_selection_is_distinct_first_then_three_per_account`, `test_account_cap_and_per_account_bound_both_continue`, `test_more_than_100_accounts_preserves_overflow_continuation`, existing current-comparison incomplete/metric-only/known-seed and hard-date tests. Full-fixture public comparison selected the old account despite 150 prolific competitor posts; 100 accounts/members were pinned with explicit continuation and real account/work coverage. |
| S07-A03 | Parametrized `test_physical_purge_and_rebuild_remap_cannot_resurrect_observation` (revoke/retention/payloadless expiry), `test_rebuild_joins_idle_caller_transaction_and_races_with_withdrawal`, `test_inherited_deadline_reconciles_before_index_admission`, existing promotion/lifecycle tests, and legacy current-policy/query/answer guard tests, plus exact nominated-scope and compatible-share-lock proofs. SQL assertions prove empty arrays/permanent markers, caller rollback, inherited body purge and no reindex resurrection after restoration/remap/migration. |
| S07-A04 | Parametrized work budgets 1/2/3/7/5000 advance across rejected/duplicate work, count all nine metadata and candidate inspections, and finish; member/account overflow tests preserve ordered remainder. The benchmark checks exact output/order and 2,000 inspections/page with five warmups/twenty fresh requests/category/backend, all measured p95 below two seconds. |
| S07-A05 | Exact page retries, foreign actor/context/tampered cursor rejection, source-free state shape, catalog/successor retry pinning and changed raw input conflicts; `test_legacy_retry_does_not_accept_new_controls_or_recompile_context`; backdated publication and genuinely earlier-started/later-committed transaction frontier tests (including identity CACHE 1). Existing assistant interruption/concurrent retry tests remain included. |
| S07-A06 | `test_installed_cli_question_current_comparison_and_blank_question_form`, existing graph alias/normalized seed and HTTP tests, scope/feature source-free contract tests; updated ADR/architecture/ERD/owner docs. Focused real-PostgreSQL verification, controlled benchmark and full shared check run sequentially, with simulated external boundaries. |

## Test results and verification evidence

- Final boundary cohort: `uv run --locked pytest -q tests/test_retrieval_terms.py tests/test_pilot_retrieval.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_monitoring_promotion.py --maxfail=2` — **150 passed in 94.18s**, exit 0; [log](S07-boundary-verified.log).
- `uv run --locked pytest -q tests/test_retrieval_terms.py` — **14 passed in 0.09s**, exit 0 including Unicode script extensions; [log](S07-unicode-verified.log).
- `uv run --locked pytest -q tests/test_pilot_retrieval.py::test_healthy_historical_materialization_keeps_compatible_source_share_locks tests/test_pilot_retrieval.py::test_materialization_reconciles_only_owned_nominated_sources_and_validates_before_cleanup tests/test_pilot_retrieval.py::test_whitespace_question_scope_cannot_turn_informative_nonmatch_into_browse tests/test_retrieval_terms.py --maxfail=1` — **16 passed in 0.97s**, exit 0; [log](S07-lock-scope-regressions.log).
- `uv run --locked pytest -q tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1` — **145 passed in 78.50s**, exit 0; [log](S07-focused-verified.log).
- `uv run --locked pytest -q tests/test_assistant.py tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_pilot_retrieval.py --maxfail=2` — **76 passed in 57.23s**, exit 0 after the consumer/legacy correction; [log](S07-consumer-regressions.log).
- `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/implementor/S07-reference-final.json` — exit 0, all 400 measured requests passed; [exact samples/configuration/plans/profile](S07-reference-final.json), [console](S07-reference-final.log), [own exit/timing record](S07-reference-final-run.json).
- `uv run --locked python tools/check.py --static` — exit 0, correctness lint/docs/client catalogs and **49 Node tests passed**; [log](S07-static-verified.log).
- `uv run --locked python tools/check.py` — **1177 passed in 829.61s, 49 Node tests passed, lint/docs/catalogs passed, exit 0**, at exact revision `5bf253f258a6b63747b11c472df68768dd35713b`; [complete log](S07-shared-check-verified.log), [own command/revision/exit record](S07-shared-check-verified.json). Initial run at b215a48 stopped with **1 failed, 51 passed in 47.72s** (enrichment validator fixture's informative question correctly returned no-match before model dispatch); [initial log](S07-shared-check.log), [initial exit record](S07-shared-check.json). The fixture now explicitly supplies supported input, keeping all independent validator assertions. Operational span fixtures likewise explicitly select their supported original caption. No production fallback or test assertion was weakened.

### Controlled reference benchmark

PostgreSQL 16.15 in local Docker, Apple M3 Pro/12 logical CPUs/macOS arm64; one DB session, 128 MB shared buffers/4 MB work memory, recorded load/settings. Public fixtures contain 1,000 published posts/200 publications, 150 competitor posts, old KO/JA/Latin/typed targets, unknown/future captures and withdrawn/unpublished negatives. Fresh requests include selection, materialization, immutable manifest save/reopen and commit; fixture/model/provider I/O is excluded. Five warmups and twenty samples/category/backend alternate order. Ordinary tests have no stopwatch acceptance.

| Category | GIN p50 ms | GIN p95 ms | GIN max ms | Posting p95 ms |
| --- | --- | --- | --- | --- |
| old_ko | 108.6 | 114.9 | 131.6 | 118.1 |
| old_ja | 116.4 | 125.5 | 126.9 | 126.3 |
| old_latin | 109.3 | 117.6 | 117.9 | 116.9 |
| common | 258.9 | 269.8 | 270.1 | 269.4 |
| exact_target | 110.5 | 116.7 | 118.5 | 116.0 |
| no_match | 101.3 | 106.4 | 108.1 | 112.0 |
| unpublished_negative | 102.5 | 110.9 | 113.5 | 103.5 |
| withdrawn_negative | 100.2 | 104.3 | 110.4 | 107.6 |
| prolific_accounts | 257.2 | 264.8 | 283.5 | 263.2 |
| unknown_dates | 259.8 | 292.0 | 373.2 | 273.4 |

Maximum GIN p95: **0.292s ≤2s**, zero errors. First-observation maximum (both backends): 0.267s; these were not OS-cache flushes. Exact retry median 0.012s is separate from fresh-query evidence. Every measured page charged 1,000 metadata plus 1,000 candidate inspections, returned expected support, and agreed on exact GIN/posting order.

The isolated B-tree posting alternative has equivalent terms, exact restrictions, policy guards, logical verification, ordering/bounds and materialization. It is benchmark-only, with no second production stack. PostgreSQL chose a sequential scan for GIN overlap at this size and a bitmap B-tree posting lookup; no GIN speed advantage is claimed. Retained array datum bytes plus GIN indexes measured 431,540 (array datums 169,396, indexes 262,144); posting table/index bytes measured 1,490,944. These explicit size measures are not a whole-heap compression claim.

Separate profiled common-query inclusive phases: KnowledgePublications.eligibility_window: 0.011s/1 calls; KnowledgeStore.retrieval_candidates: 0.160s/1 calls; KnowledgePublications.read_members: 0.148s/38 calls; KnowledgeQueries.read: 0.071s/1 calls. Its saved cProfile identifies PostgreSQL execute/wait round trips as the measured limiter; overlap-plan execution is only a few milliseconds. Similar backend timings support canonical-array ownership/lifecycle simplicity, not a performance-superiority or production-scale claim.

## Remaining limitations or concerns

- Ranking is within the inspected frozen-frontier window. Unvisited windows require continuation; current comparisons pin one bounded page without a campaign paging loop. Neither empty results nor returned account order establish market completeness, campaign fitness or semantic entailment.
- Index generation is bounded (1,024 scalar values/65,536 characters/4,096 terms per row; tokens over 256 characters omitted with limitation coverage). One-character CJK without an exact configured alias/identity stays insufficient. Literal/CJK gram relevance is not language understanding; original interpretation spans remain unchanged/provisional.
- SQL planner/index I/O is not bounded by returned application rows. The measured local fixture and settings do not establish performance for a larger deployment. GIN speedup was not demonstrated. Continuation versions can become unusable after incompatible indexing changes and then fail explicitly.
- New indexed selection excludes non-retained support and permanent observation tombstones cannot recover through restored permissions; genuinely new eligible observations are separate. Cleanup/backfill remains synchronous public-owner work, not a new scheduler/service.
- CLI/benchmark questions without model configuration visibly stop at the existing unavailable-model outcome after correct retrieval. External provider acceptance, marketer usefulness, Japanese-original validation and browser/human acceptance are not established by software fixtures.

## Commit SHAs

- `b215a48` — governed index/compiler/query/continuation/caller/CLI/docs/tests and reference harness.
- `b677363` — preserve legacy answer purpose guards; explicitly supported enrichment/span validator fixtures and regression proof.
- `0e81295` — distinguish non-retained index admission from valid source-only publication; deterministic cursor privacy proof.
- `7ebc764` — blank-scope modes, typed short aliases, complete Unicode script classification and nominated source reconciliation with compatible historical locks; source-recency fixtures.
- `5bf253f` — final reference benchmark, raw samples/plans/profile and durable measured decision.
- This report, verification logs/exit records and resolved issue completion are saved in the final evidence-only commit. No push.

## Implementor notes (private)

Applied /poteto-mode with read-only owner/caller/frontier grounding; only this worker changed application code. Reviewer suggestions caught inherited expiry reconciliation, exact-boundary indexing disclosure, legacy added-control acceptance, selective sibling-claim materialization and account-overflow continuation before verification. Temporary early logs retain those failures/corrections; two mistyped focused-file invocations ran zero tests and were corrected. The installed informative no-match behavior required supported terms in tests whose purpose is model validation, while new negative tests preserve no-match/no-model behavior. [Full inventory](S07-suite-inventory.log) at 0e81295 completed with 5 failed/1167 passed in 827.06s ([exit record](S07-suite-inventory.json)): all five were deterministic/model/curation fixtures assuming publication order despite equal source captures. Their assertions remain unchanged; distinct source times now make their intended inputs/order explicit. The [second bounded shared run](S07-shared-check-final.log), with its [own exit record](S07-shared-check-final.json), stopped with 1 failed/100 passed in 79.86s on the non-retained source-only case; it now separately proves empty new indexed selection and permitted exact publication reading. A temporary uncommitted unconditional source-update-lock approach blocked a nested frozen comparison reader; that [run](S07-final-boundary-regressions.log) was interrupted at 94 passed/550.05s (exit 2). The [PostgreSQL blocking record](S07-lock-diagnostic.json) identified the two connections, and the fix keeps healthy historical share locks, taking only needed lifecycle update locks beforehand. A dedicated compatible-share regression has a finite database lock timeout. No failure was masked or assertion weakened. The final required shared command subsequently passed all 1177 Python and 49 Node tests with exit 0; no application work remains for this ticket.
