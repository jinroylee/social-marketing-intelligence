# S07 correction round 1 report

Goal: correct accepted findings F1-F4 so explicit interests remain meaningful, inspected publication-ineligible support cannot crowd out eligible accounts, valid human inputs compile within disclosed bounds, and alias removal cannot invent terms. Only accepted findings are changed; F5 is rejected and unchanged. Task task_a956fa71e576 / dispatch ctx_8462407382fa. Branch integration/pilot-roadmap. Initial HEAD fd9ec01 contained coordinator scratch only beyond d410245; the product diff at task entry was empty.

## Findings addressed

| Finding | Root correction | Observable proof |
| --- | --- | --- |
| S07-R1-F1 | Removed canonical-subject-only relevance admission from literal matching. UUID/platform/capture/publication filters remain hard; subject rank bonus and subject-only browse remain. Typed target hits stay independent after hard constraints; account mode preserves lower-priority nonmatching eligibility. | `test_subject_restriction_combines_with_explicit_literal_interests`: same UUID + matching text/terms selects one; same UUID + either nonmatch selects zero and increments nonmatching coverage; wrong UUID + matching text remains excluded. Subject-only browse and account-mode behavior also asserted. |
| S07-R1-F2 | Added optional inclusive publication_from/to controls to immutable scope/digest and caller-transaction ingestion features. Ingestion evaluates exact selected observed source dates; knowledge gates this predicate before account/member caps. Existing comparison last-observed date ordering is preserved. Capture/freshness remain distinct. Default absent controls serialize exactly as before; historical scope values are not reconstructed. | `test_publication_window_precedes_account_caps_and_pins_exact_retries` publicly prepares the old June-2026 account despite 120 newer-captured/2020-published competitors. Exactly 121 metadata + 121 candidate inspections, 120 nonmatches and one admitted/selected account are asserted. Parametrized endpoint/unknown/unselected/naive/malformed tests, equal endpoints, unchanged no-window campaign eligibility, date-scoped ask retries and existing default request-digest proof also pass. |
| S07-R1-F3 | Compiler v2 bounds generated output rather than rejecting valid human input. First 64 supported normalized runs in Unicode lexical order; over-256-character runs omitted; target cap 100 with explicit sorted references and atomic normalized-alias groups across catalogs. All contexts and diagnostics stay pinned. Empty informative output after limits yields insufficient mode, including briefs. Query exposes derived_scope_limited_recall. Explicit-control validation is unchanged. | Pure 64/65-term, 256/257-character and 100/101-target tests verify output/diagnostics/digest determinism and atomic ambiguity handling. Cross-catalog alias groups and 101 direct references are covered. `test_installed_callers_pin_70_word_bounded_compilation_and_exact_retries` uses the exact 479-byte/70-word question and saved brief objective through public ask/current comparison, then reopens the same compilation after new catalog/publication state. |
| S07-R1-F4 | Detect boundary-aware alias spans once, aggregate targets, and mask original matched spans with longest-overlap handling. Omitted aliases cannot return as literal fallback. One-character CJK exact-run behavior is preserved without erasing parts of another run. | `test_alias_removal_does_not_invent_a_fragment_term` expects Aster asterisk to retain logical asterisk and its typed target. The public isk negative excludes that caption while admitting actual asterisk and selected supported Aster-claim paths. CJK and overlapping-longest alias regression also passes. |

No F5 rank boost, seed classification, extra source scan or campaign pagination was added. Owner instructions, knowledge/campaign contracts, ADR 0024 and ERD scope/feature notes describe the changes.

## Files changed

`git diff --stat d410245..HEAD -- . ':!.scratch'`, captured at product/reference HEAD 325c200 before the report-only commit.

```text
 docs/adr/0024-governed-literal-retrieval.md |  38 +++--
 docs/campaigns.md                           |   3 +
 docs/data-model.md                          |   3 +
 docs/knowledge.md                           |  11 ++
 src/smi_campaigns/store.py                  |   3 +-
 src/smi_ingestion/retrieval/AGENTS.md       |   3 +
 src/smi_ingestion/retrieval/candidates.py   |  27 +++-
 src/smi_knowledge/queries/AGENTS.md         |   7 +
 src/smi_knowledge/queries/scope.py          |  65 ++++++--
 src/smi_knowledge/queries/selection.py      |   4 +-
 src/smi_knowledge/queries/store.py          |   4 +-
 src/smi_knowledge/store.py                  |   3 +-
 tests/test_assistant.py                     |   4 +-
 tests/test_pilot_retrieval.py               |   2 +-
 tests/test_s07_r1_fixes.py                  | 243 ++++++++++++++++++++++++++++
 15 files changed, 382 insertions(+), 38 deletions(-)
```

## Commands and exact results

All database tests and benchmarks ran sequentially with real PostgreSQL and simulated/local external boundaries. There was no browser automation, provider execution or push.

- `uv run --locked pytest -q tests/test_s07_r1_fixes.py --tb=short` before fixes: **12 failed, 5 passed in 15.93s**, exit 1. [Before log](S07-r1-before.log). The failures reproduce all four accepted findings at their public/compiler surfaces.
- The same 17-node command after the root corrections: **17 passed in 13.37s**, exit 0. [After log](S07-r1-after.log).
- `uv run --locked pytest -q tests/test_s07_r1_fixes.py tests/test_retrieval_terms.py --tb=short`: **35 passed in 14.39s**, exit 0. [Expanded regressions](S07-r1-regressions.log).
- `uv run --locked pytest -q tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1`: **174 passed in 99.79s**, exit 0. [Focused verification](S07-r1-focused-verified.log).
- `uv run --locked pytest -q tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_automated_interpretation.py --maxfail=1`: **153 passed in 123.09s**, exit 0. [Consumer verification](S07-r1-consumers.log).
- `uv run --locked ruff check src tests tools`, `uv run --locked python tools/check_docs.py`, and `git diff --check`: exit 0. Final shared check below repeats the required lint/docs checks.
- `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/implementor/S07-r1-benchmark.json`: exit 0, all **400 measured requests** passed. [Console](S07-r1-benchmark.log), [own revision/command/exit record](S07-r1-benchmark-run.json), [raw samples/plans/configuration/profile](S07-r1-benchmark.json).
- `uv run --locked python tools/check.py`: exit **0** at `325c20062fff96694964b6829e72c22cce7753d2`. **1200 passed in 856.14s, 49 Node tests passed**, plus lint, documentation/ERD/symlink and catalog checks. [Full shared log](S07-r1-shared-check.log), [own revision/command/exit record](S07-r1-shared-check.json). The recorded command took 856.95s including the wrapper. This was the only full shared run for this correction. Product code stayed unchanged throughout it.

An initial broader focused run stopped with **1 failed, 86 passed in 44.57s**. [Log](S07-r1-focused.log). Its existing assistant fixture randomly chose a marker claim then assumed product/brand/script value keys, producing text=None. The fixture now uses the selected claim's guaranteed original span plus canonical subject, a positive combined restriction required by F1. All basis/date/metric/model assertions remain intact. No production fallback or assertion was weakened.

## Reference benchmark

The unchanged reference harness was rerun because selection/compiler paths changed. PostgreSQL 16.15, Apple M3 Pro/12 logical CPUs/macOS arm64; one DB session; 128 MB shared buffers and 4 MB work memory. The fixture publicly ingests/publishes 1,000 posts across 200 publications, including old KO/JA/Latin/typed targets, common/no-match cases, 150 prolific competitor posts, unknown/future captures, withdrawn and unpublished negatives. Each category/backend has five warmups and twenty fresh samples, alternating GIN/posting order. Timings include complete public selection, materialization, manifest save/reopen and commit, excluding fixture/model/provider work. Exact retries are measured separately.

| Category | GIN p50 ms | GIN p95 ms | GIN max ms | Posting p95 ms |
| --- | --- | --- | --- | --- |
| old_ko | 107.9 | 121.6 | 122.0 | 116.7 |
| old_ja | 115.3 | 130.3 | 133.0 | 120.2 |
| old_latin | 109.7 | 118.3 | 118.7 | 114.9 |
| common | 252.5 | 259.6 | 266.4 | 266.4 |
| exact_target | 109.7 | 116.4 | 118.5 | 117.6 |
| no_match | 102.2 | 107.2 | 111.7 | 109.8 |
| unpublished_negative | 98.5 | 106.8 | 111.4 | 110.6 |
| withdrawn_negative | 100.5 | 108.4 | 108.7 | 106.6 |
| prolific_accounts | 258.3 | 278.5 | 280.2 | 275.1 |
| unknown_dates | 254.5 | 272.3 | 301.6 | 263.5 |

Maximum GIN p95 **0.279s ≤2s**, zero errors and identical GIN/posting support order. Each measured page charged 1,000 metadata plus 1,000 candidate inspections. First-observation maximum across both backends was 0.289s without an OS-cache flush. Exact retry median was 0.012s and is excluded from fresh performance evidence.

GIN array datums plus indexes measured 423,348 bytes; the isolated posting table/indexes measured 1,490,944. These are explicit datum/index measures, not a whole-heap comparison. The saved plans again use a sequential array scan and bitmap B-tree posting lookup. No GIN speedup is claimed. SQL execute/wait round trips remain the profiled limiter. This establishes the controlled local reference budget, not a production SLA; the new publication-window cases have functional public-operation evidence rather than a separate performance claim.

## Commits

- `9415498`: failing accepted regression cases and correction claim/plan.
- `a8e013c`: F1-F4 implementation, expanded regression coverage and owner contracts.
- `325c200`: current controlled benchmark artifact and measured ADR update.
- The commit containing this report saves the final logs and issue Completion after the shared check passed. It changes no product files. No push.

## Remaining concerns

No accepted finding remains unresolved after the final shared check passed. Generated caps intentionally limit recall with explicit diagnostics. Overflowing ambiguous aliases are omitted as whole groups; independent retained interests can still qualify. Ranking and continuation remain bounded to inspected windows. Source publication controls preserve the existing last-observed selected assertion decision rather than inventing an any/all-date rule. Known-account seed overflow, F5, is unchanged by instruction. Semantic quality, human language/usefulness acceptance and live provider readiness remain outside this correction.

## Implementor notes

Fix Root Causes moved the date decision before caps and repaired alias production rather than catching downstream symptoms. Test Behavior, Not Implementation kept public support IDs, rejection/admission counts and exact retry assertions as the proof. Prove It Works required own before/after real-PostgreSQL runs, fresh benchmark requests and the complete shared command. Explain the Number kept fresh samples separate from retries, recorded SQL execute/wait as the measured limiter, and avoided a speedup claim. The sole application writer remained this worker; one fresh read-only helper reviewed owner/compatibility pitfalls without files or database processes. The configured Grok family was unavailable in this harness, so an available parent-family read-only model was used. Product architecture alternatives and remote PR opening were skipped because the validator prescribed the correction shape and the dispatch authorizes local commits only.
