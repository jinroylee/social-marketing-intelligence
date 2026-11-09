# S07 correction round 2 report

Goal: keep structural source metadata from establishing automatic relevance, preserve deliberate literal search compatibility, and correct original-brief exclusion spans and graph seed context. This implements the explicit round-2 product amendment (F1), accepted F2/F3/D1, and modified D2. Earlier gates and round-1 corrections remain binding. Task `task_ba0767f6471a`, dispatch `ctx_14186b6986df`, terminal `term_caecc7d0-9f7e-42cf-a43b-84032433ecea`. Branch `integration/pilot-roadmap`. Entry HEAD `6e34ad5` contained coordinator scratch only since product base `325c200`; the tracked tree was clean.

## Findings addressed

| Item | Change | Public/pure regression proof |
| --- | --- | --- |
| S07-R2-F1, product amendment (b) | Compiler v3 pins automatic profile `observed-human-fields-native-id-v1`. Ingestion verifies only selected allowlisted scalar prose, selected entity native IDs and validated typed-key native IDs before logical counts/matched IDs. Explicit text/deliberate profile-less interests retain broad selected-value behavior. No index changes. | Five installed absent-brand questions supply no facts and make no model call. Seven scalar-field OR positives, typed/metric identity positives, nested/unknown/non-scalar/unselected negatives, explicit platform/URL/date compatibility, source-free exact logical/matched-ID features, account eligibility, KR/JP claims, old answers/queries, both cursor profile directions and tombstone non-resurrection. Tests in `test_s07_r2_fixes.py`. |
| S07-R2-F2 | Corrected search/question/graph forms, alert-investigation docstring and monitoring contract to default 5,000 combined metadata/candidate inspections, window-local ranking and actual coverage. Preserved 20-member answer/alert caps, configured 100-member search/graph caps and separate 100-fact projection cap. | Existing real HTTP rendered-page journeys in `test_knowledge_queries.py`, `test_assistant.py`, `test_graph.py` assert corrected budget/limits and reject the stale 100-publication wording. No screen or automatic paging added. |
| S07-R2-F3 | Mask complete normalized original literal spans rather than substrings inside runs. Share small pure span/mask helpers with existing alias handling. | All three named women/skincare/smart-partnership cases, standalone exclusion, punctuation and multi-run controls pass without invented fragments; CJK safeguards remain. |
| D1 | Resolve excluded brand/product/topic IDs, names and aliases against the exact brief catalog/kind, mask full spans before positive aliases, and remove excluded direct targets. Function words v2 adds only but/not/exclude/excluded/excluding. | Real beauty catalog keeps direct TIRTIR and independent cushion interests, excludes Hero Cushion and connective terms. Opaque ID/name/alias controls preserve the same-ID brand and remove an overlapping topic confined to the excluded span. Public saved comparison ranks independent skincare support above product-only claims that previously received the excluded product bonus, while both accounts remain eligible. Exact comparison retries retain their query. |
| D2, modified | Removed only the alias-dependent fallback that discarded compiled graph seeds. Nonempty graph text keeps complete compiler/context/profile pins; the final full literal entity filter and traversal are unchanged. | No catalog, registered catalog with no alias, and alias cases inspect the referenced scope. Multiword support is derived while literal projected entities stay separate. Unsupported alias occurrence does not establish a target; informative nonmatches/short CJK stay empty, empty browse is bounded, and graph retries keep the query after new catalog registration. |

## Environment and commands

All database processes ran sequentially against real local PostgreSQL with simulated/local external boundaries. No provider/browser automation or push.

- `git status --short --untracked-files=no`, `git branch --show-current`, `git log -5 --oneline` confirmed the clean entry state and integration branch. Older untracked scratch logs were retained untouched.
- `uv run --locked python` with psycopg against the configured `SMI_TEST_DATABASE_URL` or documented default, connect_timeout=3 and `SELECT inet_server_addr()::text,inet_server_port(),version()`: exit 0. Port 127.0.0.1:6543 reached PostgreSQL **16.15**, container server port 5432.
- `uv run --locked pytest -q tests/test_s07_r2_fixes.py --tb=short` before implementation: **10 failed, 2 passed in 2.50s**, pytest exit 1. [Before log](S07-r2-before.log). Nine failures reproduced the matching/exclusion/graph behavior; D1 was a fixture error using nonexistent `Catalog.catalog_id`. Pure Zzzbrand and a punctuation exclusion already passed. The earlier exploratory run included nested-brand metadata, so the retained structural probe removes that confounder.
- After the first implementation the same cohort returned **1 failed, 11 passed in 2.11s**, pytest exit 1, solely that D1 setup error. [Initial after log](S07-r2-after.log). Corrected it to `catalog.document['catalog_id']`.
- `uv run --locked python .scratch/pilot-roadmap/implementor/S07-r2-D1-before.py`: exit 1 on the expected excluded-product assertion. The [probe](S07-r2-D1-before.py) executes the real compiler loaded with `git show 325c200:src/smi_knowledge/queries/scope.py` against the corrected beauty fixture; [output](S07-r2-D1-before.log) records the old positive product target and `('but','not')`. Current pure/public D1 regressions pass below.
- Expanded interim cohort: **1 failed, 27 passed in 7.78s** because the public brief fixture supplied invalid empty original_input; corrected to None. [Log](S07-r2-regressions.log). A later interim **1 failed, 29 passed in 7.83s** exposed an incorrect broad-positive fixture expecting namespace video instead of the actual selected typed-key platform tiktok; corrected that control. [Log](S07-r2-regressions-verified.log). Assertions and production boundaries were preserved.
- `uv run --locked pytest -q tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 --tb=short`: **204 passed in 125.45s**, exit 0. [Focused log](S07-r2-focused-verified.log). Initial [attempt](S07-r2-focused.log) stopped at **1 failed, 70 passed in 35.38s** on a stale installed-page v2 compiler marker; now expects v3.
- `uv run --locked pytest -q tests/test_s07_r2_fixes.py --tb=short`: **30 passed in 7.78s**, exit 0, after the final malformed typed-value guard/control. [Final correction cohort](S07-r2-projection-final.log).
- `uv run --locked ruff check src tests tools`, `uv run --locked python tools/check_docs.py`, `git diff --check`: exit 0.
- `uv run --locked pytest -q tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_automated_interpretation.py tests/test_alert_investigations.py --maxfail=1 --tb=short`: **182 passed in 173.99s**, exit 0 at `4bb5cd3`. [Consumer log](S07-r2-consumers.log), [own command/revision/exit record](S07-r2-consumers.json).
- `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/implementor/S07-r2-benchmark.json`: exit 0 at `4bb5cd3`, 127.19s command elapsed. [Console](S07-r2-benchmark.log), [own revision/command/exit](S07-r2-benchmark-run.json), [raw samples/plans/settings/profile](S07-r2-benchmark.json).
- `uv run --locked python tools/check.py`: exit **0** at `cb28253b43ed24cb0753a986fc31e31533ffd4f0`. **1230 passed in 1007.39s, 49 Node tests passed**, plus lint, documentation/ERD/symlink and catalog checks. [Full log](S07-r2-shared-check.log), [own command/revision/exit record](S07-r2-shared-check.json). Command elapsed was 1008.56s. This was the only full shared run for this correction. Application code and tests stayed frozen throughout it.

## Benchmark claim and limits

Decision before the run: the unchanged controlled reference must retain correct outputs, bounded actual work, zero errors and GIN p95 at most two seconds. A miss needs a correction or returned decision. No new index choice, bakeoff design or speedup claim is proposed. The existing harness alternates its existing GIN/posting backends with five warmups and twenty fresh requests/category/backend. Most categories use new automatically derived scopes, with three deliberate explicit/account/date categories retained. It times complete public selection/materialization/manifest save/reopen/commit, excluding fixture/model/provider work. Its profile and retry cache are separate. Pre-run load is recorded in the artifact; there are twelve logical CPUs and no concurrent database test/benchmark process. The harness is unchanged.

The controlled reference passed with **400 measured requests**, zero errors and identical exact support/order across every GIN/posting sample. Each page inspected 1,000 metadata plus 1,000 candidates, for 2,000 combined inspections. Maximum GIN p95 **0.362s ≤2s**. Compiler v3 and the new profile are confirmed in the installed caller artifact. No index speedup is claimed.

| Category | GIN min / p50 / p95 / max ms | Posting p95 ms |
| --- | --- | --- |
| old_ko | 142.3 / 148.2 / 156.7 / 158.2 | 153.9 |
| old_ja | 153.0 / 159.3 / 171.9 / 235.8 | 172.4 |
| old_latin | 142.4 / 148.9 / 167.8 / 170.3 | 161.8 |
| common | 320.2 / 331.4 / 362.2 / 390.5 | 362.1 |
| exact_target | 144.6 / 149.7 / 160.3 / 163.6 | 159.9 |
| no_match | 129.7 / 133.5 / 143.2 / 143.2 | 140.0 |
| unpublished_negative | 127.4 / 131.4 / 138.2 / 140.1 | 140.1 |
| withdrawn_negative | 125.1 / 130.0 / 138.2 / 138.4 | 138.0 |
| prolific_accounts | 316.8 / 323.3 / 340.6 / 340.9 | 333.6 |
| unknown_dates | 313.7 / 324.5 / 337.2 / 342.9 | 343.2 |

First-observation maximum across both backends was 0.347s without an OS/database cache flush. Exact retry median was 0.017s and is excluded from fresh-query evidence. SQL execute/wait round trips remain the separately profiled limiter, mapped to candidate inspection and permitted materialization. The saved plans use a sequential array scan and bitmap B-tree posting lookup. Both sides share the same owner transaction/bounds and differ only in their existing overlap lookup. GIN array datums plus indexes measured 423,348 bytes; isolated posting table/indexes measured 1,499,136. This is not a whole-heap comparison or a production SLA.

PostgreSQL 16.15, Apple M3 Pro, twelve logical CPUs, macOS arm64, one database session, 128 MB shared buffers and 4 MB work memory. Artifact load averages were [5.0947265625, 4.05615234375, 3.7412109375]. Desktop applications contributed background load as recorded in [environment evidence](S07-r2-environment.log); alternating backends share that noise. No provider or model timing is included.


## Files changed

`git diff --stat 325c200..HEAD -- . ':!.scratch'`, captured at reference commit `cb28253`. Later reference/report commits do not change application code.

```text
 docs/adr/0024-governed-literal-retrieval.md |  42 ++--
 docs/data-model.md                          |   2 +
 docs/knowledge.md                           |  10 +
 docs/monitoring.md                          |   2 +-
 src/smi_ingestion/retrieval/AGENTS.md       |   2 +
 src/smi_ingestion/retrieval/__init__.py     |   4 +-
 src/smi_ingestion/retrieval/candidates.py   |  22 +-
 src/smi_knowledge/graph/AGENTS.md           |   2 +
 src/smi_knowledge/graph/store.py            |   3 -
 src/smi_knowledge/queries/AGENTS.md         |   6 +-
 src/smi_knowledge/queries/scope.py          |  75 +++++--
 src/smi_knowledge/store.py                  |   2 +-
 src/smi_monitoring/context/store.py         |   2 +-
 src/smi_review/answer_views.py              |   2 +-
 src/smi_review/graph_views.py               |   2 +-
 src/smi_review/query_views.py               |   2 +-
 tests/test_assistant.py                     |   3 +
 tests/test_graph.py                         |   3 +
 tests/test_knowledge_queries.py             |   3 +
 tests/test_pilot_retrieval.py               |   2 +-
 tests/test_s07_r1_fixes.py                  |   2 +-
 tests/test_s07_r2_fixes.py                  | 302 ++++++++++++++++++++++++++++
 22 files changed, 446 insertions(+), 49 deletions(-)
```

## Commits and scope

- `28a7844` adds initial failing regressions and correction claim/plan.
- `4bb5cd3` implements field-aware automatic verification, scope/compiler/exclusion/graph corrections, coverage copy, owner docs and expanded tests.
- `cb28253` records the unchanged reference harness result, environment and measured ADR update.
- The commit containing this report saves final logs and issue Completion after the successful shared exit. It changes no product files. No push.

No INDEX_VERSION, term generation, migration/schema, production rebuild, index alternative, graph question field, traversal, campaign assessment/admission or known-account boost change. Query JSON records the optional profile without backfilling historical scopes; omitted profiles preserve old digest/context shape. Existing governance, source-free cursor state and bounded work remain.

## Remaining concerns

No requested correction remains unresolved after the final shared check passed. The matching amendment is automatic field-aware literal relevance, not semantic entailment or mandatory-brand matching. Allowed OR interests, bounded window-local recall, ambiguous aliases, explicit broad literal compatibility and historical pinned behavior remain deliberate limits. A new request alone selects new compilation/context. Permanent policy tombstones and current permissions still govern use. Human language/usefulness acceptance and live provider readiness remain outside this correction. The coordinator owns final review round 3.

## Implementor notes

Fix Root Causes moves exclusion masking before positive alias extraction and automatic projection before relevance counts. Test Behavior, Not Implementation proves exact public manifests, zero actual model inputs/calls, supported claims, rank order and retry identities. Prove It Works requires own real-PostgreSQL results and exact command exits. Explain the Number separates fresh samples/profile/retries, preserves the benchmark error/work/output checks and reports its measured limiter rather than a speedup guess. The sole application writer is this worker; one read-only helper checked default serialization and retry/cursor composition without edits or database tests. Prescribed owner boundaries and correction shape made architecture alternatives unnecessary; local-only Git instructions exclude a remote PR.
