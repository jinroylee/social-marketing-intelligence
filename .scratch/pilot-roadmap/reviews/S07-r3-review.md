# S07 review, round 3 (independent, specification-focused)

Reviewer scope: cumulative product diff `git diff 9677c42..a85c552 -- . ':!.scratch'` (product tree at `cb28253`/`a85c552` is identical apart from the ADR and `.scratch/`). Read-only review; the only file created in the repository other than this report is `.scratch/pilot-roadmap/reviews/S07-r3-benchmark.json`. No live provider calls were made and no provider secrets were set.

## Verdict

**ACTIONABLE FINDINGS — 0 BLOCKER, 1 MAJOR, 0 MINOR.**

The core of the implementation holds up under independent execution. The index, bounded eligibility window, frontier-frozen cursors, purge and tombstones, account-balanced comparison selection, caller adoption and the reference benchmark all work as specified. One verified defect remains in the pure scope compiler (`derive_scope`). A Latin-script catalog alias that is directly attached to Japanese or Korean text, which is the normal way those languages are written, is not recognized. As a result:

- the question path silently loses its typed catalog target;
- an excluded brand's alias returns as a positive literal interest in a saved brief.

This is S07-R3-F1. It affects the mixed-script facet of S07-A01 and the exclusion facet of S07-A06. Everything else was verified.

## Per-criterion verification

Legend: VERIFIED / NOT VERIFIED / FAILED. Evidence IDs refer to "Commands run".

| Criterion | Verdict | Evidence |
| --- | --- | --- |
| **S07-A01** (≥1,000 posts / 200 publications; installed question path without explicit terms retrieves a brand that exists only in old publications; pinned scope; normalization/CJK/alias coverage; relevance only from exact published membership; no model terms) | **FAILED for the mixed-script alias facet (S07-R3-F1); all other facets VERIFIED** | The benchmark (C3) builds 1,000 posts / 200 publications. Old KO, JA, Latin and exact-target questions each returned exactly the expected old observation, with unpublished and withdrawn negatives excluded and zero errors. Its `ask` through the installed assistant (compiler `human-literal-scope-v3`, `logical_terms == ['oldlatinrare']`) and the public comparison (old account included while a 150-post competitor exists) both passed. The code (`scope.py`, `selection.py`, `candidates.py`, `terms.py`, `knowledge/store.py:retrieval_candidates`) pins compiler, normalization, Unicode, index, ranking, function-word and profile versions plus catalog digests, typed targets, logical terms, mode and diagnostics. Unselected or unpublished fields cannot contribute: the candidate port restricts to exact selected assertion/metric IDs and the chosen successor's claims, and `test_selected_fields_only_and_cjk_fields_do_not_combine_grams` passes (C2). No model I/O occurs in compilation. The CJK rules (two distinct grams in one field, exact two-character gram, whole-run for a single repeated gram, one-character insufficient) and NFKC, full-width, decomposed and emoji handling are covered by `tests/test_retrieval_terms.py` (C2). The mixed-script alias case fails: see F1 (C6, C7). |
| **S07-A02** (public current comparison includes the old eligible account despite a competitor with >100 posts; best bundle per account then round-robin up to 3; members ≤100, accounts ≤100; strict explicit constraints; incomplete/metric-only eligibility; coverage reports actual bounds; retrieval rank separate from fitness) | **VERIFIED** | The benchmark's inherited comparison (C3) included `old-relevant` among 100 candidate accounts, with 1,000 metadata and 1,000 candidate inspections reported. My probe (C5) used a non-matching old account plus 120 competitor posts. The comparison returned both accounts with 4 manifest members, i.e. the competitor was held to 3. Code review of `_accounts` confirms the 1/3-per-account order, the 100-account and 100-member caps, overflow continuation and coverage keys (`distinct_accounts_considered/selected`, `account_associations_inspected`, `unresolved_account_members`, `account_limit_reached`, `per_account_evidence_limit`). The campaign publication window is a hard predicate evaluated in ingestion before the account and member caps. Ordering is labelled `pinned_query_account_support_order` with `ranking: unranked`. |
| **S07-A03** (indexed selection needs process + retain + purpose; physical purge and permanent tombstone after revoke/expiry/retention loss, payload-less inputs, remaps, rebuilds, migration, races; process/display denial alone filters without tombstoning; no resurrection; historical records keep membership) | **VERIFIED** | Focused suites pass (C2), including `test_physical_purge_and_rebuild_remap_cannot_resurrect_observation[revoke, retention, expiry]`, the rebuild/withdrawal race, inherited deadlines and the share-lock tests. My probes (C5) confirmed that `can_display=False` and `can_process=False` (display and process purposes) filter without setting `retrieval_purged` or clearing terms, and that restoration makes the same observation eligible again. Code review of every policy-mutating path (`evidence.revoke/expire`, `SourceDependencies.update_policy/withdraw/shorten/reconcile/_purge`, support-reader lazy purge, `inspect` lazy purge, `rebuild`, `Database.migrate`) shows each purges through the same `purge()` and that nothing can clear `retrieval_purged`. Materialization rechecks process, retain and purpose. The assistant and comparison dependent guards recheck retention. |
| **S07-A04** (default 5,000 combined metadata + candidate budget, 1..10,000; members 1..100, answers ≤20; all rejected/duplicate/superseded/nonmatching/denied work counted and both components reported; bound yields `result_limit_reached` + progressing continuation; benchmark p95 ≤2 s with ≥1,000 posts/200 publications, 5 warmups, ≥20 samples/category, cold/p50/p95/max/error/work/output evidence, one equivalent alternative in alternating runs; plans, index size, environment, limiter recorded) | **VERIFIED** | `QueryScope` validates 1..10,000 and 1..100; the assistant requires `limit ≤ 20`. `test_work_budget_advances_through_rejected_and_duplicate_candidates[1,2,3,7,5000]` and the member/account overflow tests pass (C2). My own benchmark run (C3) exited 0 with `passed: true`, 0 errors, 10 categories × (5 warmups + 20 samples) × 2 backends alternating, and maximum GIN p95 of 0.397 s (alternative 0.445 s) against the 2 s budget. Every page reported 1,000 metadata + 1,000 candidate inspections. The JSON records cold observations, p50/p95/max, plans, index sizes, PostgreSQL 16.15 settings, hardware/load, the phase profile (limiter) and separate retry-cache timings. Fixture creation and provider I/O are excluded, and timing covers the whole `KnowledgeQueries.search` including materialization, manifest commit and reopening. |
| **S07-A05** (exact retries reopen original compiled context/order/support; distinct request IDs per page; cursors validated for context, privacy, tampering, purpose/mode/version and progressing position; frontier frozen to actually committed publications, including late commits with older timestamps; tokens source-free; policy can withhold but not substitute; legacy scopes stay) | **VERIFIED** | `test_member_cap_preserves_ranked_remainder_and_exact_page_retry`, `test_late_committed_backdated_publication_cannot_enter_or_suppress_frozen_frontier`, `test_transaction_started_earlier_but_published_later_stays_outside_cursor`, `test_legacy_retry_does_not_accept_new_controls_or_recompile_context` and the r2 old-profile tests pass (C2, C1). My probes (C5) showed that a cursor is rejected when reused with another purpose or synthetic mode, and that an `ask` retry after a new catalog and a newer publication returns the same answer, scope and manifest, with a changed question conflicting. The frontier is `max(frontier_position)` captured under the workspace publication lock, with identity assigned under that same lock and held through commit. Tokens are random UUIDs naming knowledge-owned state that holds only owner IDs and keyset positions. |
| **S07-A06** (pure `derive_scope` wired into question form incl. blank non-null scope, default current-comparison form, new `ask-knowledge` / `prepare-current-comparison` CLI commands, graph seeds; explicit terms literal; generic browse diagnosed; informative nonmatch empty; one-character CJK not browse; generated criteria/answers, exclusion-only interests and inferred audience/geography excluded; scope authoritative and pinned in answer/comparison; docs/ADR/ERD/owner docs; sequential checks) | **FAILED for the brief-exclusion facet in mixed-script prose (S07-R3-F1); all other facets VERIFIED** | Wiring is verified in code (`smi_assistant/store.py`, `smi_campaigns/store.py`, `smi_ingestion/cli.py`, `smi_knowledge/graph/store.py`, `smi_review/app.py`), by `test_installed_cli_question_current_comparison_and_blank_question_form` (C2) and by the benchmark's installed `ask` and comparison (C3). Answer configuration and comparison coverage pin the query reference, digest, compiler and catalog contexts. Pure compiler behaviour was probed (C4): blank/whitespace scope, generic browse, one-character CJK insufficient, term/target limits and diagnostics, and derivation from the saved human brief only. ADR 0024, `docs/knowledge.md`, `docs/data-model.md` (ERD includes `knowledge_query_pages`, the retrieval columns and `frontier_position`) and the owner `AGENTS.md` files describe mechanism, rules, bounds, cursors, policies and the S12/S15/S17 contract. The full shared check is reported in C1/C8. The excluded-alias failure is F1. |

## Findings

### S07-R3-F1 — MAJOR — VERIFIED FAILURE

**Latin-script catalog aliases attached to CJK text are not detected, so typed targets are lost and excluded aliases come back as positive interests.**

- **Related requirements/ACs.**
  - S07-A01: mixed-script input and catalog alias to typed target.
  - S07-A06 and the product-owner constraints on alias boundaries and brief exclusions: *"Excluded brand/product/topic references resolve in the brief's exact pinned catalog and kind, through IDs, names and aliases. Their complete matched spans are masked before positive alias targets and residual terms are collected."*
- **Location.** `src/smi_knowledge/queries/scope.py:120-135` (`_spans`). The non-literal pattern at line 123 uses `(?<![\w])` and `(?![\w])` for ASCII-edged aliases. Callers:
  - `scope.py:190` (excluded-alias span masking);
  - `scope.py:209` (positive alias detection).
- **Evidence.**
  - Python's `\w` treats every Unicode letter as a word character, including Kana, Han and Hangul. Yet the same compiler splits runs at every Latin/CJK script boundary (`terms.runs`). The caption extractor that produces the claims being matched (`src/smi_knowledge/extraction.py:31-34`) uses ASCII-only boundaries, `(?<![A-Za-z0-9])`. The literal branch of `_spans` for exclusion values (`scope.py:129-131`) is already script-aware.
  - Pure-function probe (C4, C6). Catalog brand `aster` with aliases `Aster` and `アスター`:

    | Question | Targets | Terms |
    | --- | --- | --- |
    | `Aster 新作` (spaced) | `('c1','brand','aster')` | `('新作',)` |
    | `Asterの新作は?` | **none** | `('aster','の新作は')` |
    | `Asterが人気` | **none** | `('aster','が人気')` |
    | `Aster는 어때요` | **none** | `('aster','어때요')`, plus a spurious `insufficient_single_character_cjk` |
    | `쿠션Aster` | product `cushion` only | `('aster',)` |

    `アスターの新作` (a CJK alias) works, because CJK aliases carry no boundary.
  - Exclusion probe (C6). Brief with an `exclude` criterion `brand_mention`/`rival`, where the catalog brand `rival` has the alias `RivalCo`:

    | `original_input` | `logical_terms` |
    | --- | --- |
    | `RivalCoを除くskincare` | `('launch','rivalco','skincare','を除く')` |
    | `RivalCo を除く skincare` | `('launch','skincare','を除く')` |

    With the particle attached, the excluded brand's own alias `rivalco` is not masked and is searched as a positive interest. With a space it is masked.
  - End-to-end (C7). The same brand question retrieves the published `アスター` support when written `Aster 人気`, but returns nothing when written `Asterが人気`.
  - Scope of the defect (C9): space-delimited input has no leaks. The failure is specific to Latin or digit-edged aliases attached to CJK letters.
  - Existing tests cover only space-separated Latin aliases, CJK aliases and the `Aster asterisk` fragment case. No test attaches a Latin alias to CJK text.
- **Expected vs actual.**
  - Expected: an alias that is a complete normalized run, delimited by a script boundary, is a registered alias match. This is what the compiler's own tokenization, the claim extractor and the exclusion-literal masking assume.
  - Actual: the alias is rejected. Japanese uses no spaces between a Latin brand and a following particle, and Korean attaches particles directly (`Asterの…`, `Asterは…`, `Aster는`), so Latin catalog aliases effectively never resolve in ordinary Japanese or Korean questions.
  - For questions, the typed catalog target is lost silently. Retrieval degrades to the literal token `aster`, so support that names the brand only through another registered alias (`アスター`, `아스터`) is not retrieved. No diagnostic is emitted.
  - For briefs, an excluded brand/product/topic alias attached to a particle re-enters `logical_terms`. This is exactly the failure the exclusion constraint forbids, and it raises rank for support mentioning the excluded reference. Campaign assessment and admission are unaffected, so the impact is on retrieval priority and recall, not on admission.
- **Severity rationale.** MAJOR: a binding product-owner constraint (exclusion masking) and the headline mixed-script alias behaviour fail for the pilot's target languages, with no diagnostic. It is not a BLOCKER, because the literal fallback still retrieves same-script mentions, nothing is admitted that policy forbids, and the fix is localized.
- **Suggested correction.**
  - Make the non-literal `_spans` boundary script-aware, using the same adjacency rule as the literal branch (reject only when the neighbouring character is alphanumeric and in the same CJK/non-CJK class as the alias edge), or equivalently require the match to coincide with a `runs()` boundary.
  - Because compilation output changes, bump `COMPILER_VERSION` so existing pinned scopes, digests and cursors keep their original meaning.
  - Add regression tests:
    - `Asterの新作は`, `Asterが人気`, `Aster는`, `쿠션Aster` resolve to the typed target and leave no `aster` residue;
    - a brief exclusion with an attached particle (`RivalCoを除く`) leaves no `rivalco` term;
    - an end-to-end retrieval of a Kana-alias claim from a Latin-brand question.

## Residual observations (not findings, no severity assigned)

- Continuation pages do not take the workspace publication lock, unlike first pages. Lock-order inversion with a concurrent publish touching the same observations is theoretically possible. The PostgreSQL deadlock detector would abort one transaction with no data effect. I did not reproduce it.
- Question-derived CJK remainder terms (for example `알려주세요`, `の新作は`) match any caption sharing two distinct grams. This follows the accepted gram-overlap design (no morphology) and is disclosed as non-semantic in the docs.
- English contraction fragments become literal interests. Tokenization splits at the apostrophe and the pinned function-word list does not cover `s`, `t` or `doesn`. Probe (C4): `What's Aster's best product?` yields terms `('best','product','s')` and `Who doesn't mention Aster?` yields `('doesn','t')`. A caption containing a standalone `s` or `t` token (`it's`, `can't`) therefore counts as a literal match when no typed hit exists. This is consistent with the stated "small pinned function-word rule" and "no morphology", so it is not counted against the specification. It is a recall-quality limitation worth recording.

## Commands run

All commands are read-only with respect to repository files, except C3, which wrote `.scratch/pilot-roadmap/reviews/S07-r3-benchmark.json`.

- **C0.** `git diff --stat/-- <paths>` and `git grep` inspection of the cumulative product diff, specification, handoff and the code listed in the handoff, plus `git show 9677c42:` for legacy comparison. No tests, no network.
- **C1 / C8 (complete shared check, run alone).** `uv run --locked python tools/check.py` → **exit 0, 1230 Python tests passed in 1,019 s (16:59)**. Ruff passed, documentation links, physical ERD coverage and instruction symlinks passed, the 49 Node tests passed, and the client catalogs passed (51 keys, 54 references). It ran on the reviewed product tree. The only commit that landed during the review (`ddfa0b8`) touches `.scratch/` alone: `git diff a85c552..HEAD -- . ':!.scratch'` is empty.
- **C2 (focused).** `uv run --locked pytest -q tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=3 --tb=short` → **204 passed in 138.98 s**.
- **C3 (benchmark).** `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/reviews/S07-r3-benchmark.json` → exit 0, about 131 s, `passed: true`, 0 errors, maximum GIN p95 0.397 s, alternative maximum p95 0.445 s.
- **C4 (pure compiler probes).** Throwaway scripts in the session scratchpad calling `derive_scope` over mixed-script, function-word, term-limit and one-character-CJK inputs (no database).
- **C5 (reviewer probes against real PostgreSQL, temporary schemas).** `uv run --locked pytest <scratchpad>/probe_s07_test.py -c pyproject.toml --rootdir . -p no:cacheprovider -q -s` → **7 passed**:
  - process/display denial without tombstone and restoration (3 cases);
  - cursor bound to purpose and synthetic mode;
  - pure compiler cases;
  - old non-matching account plus a 120-post competitor in the public comparison;
  - `ask` retry stability after a new catalog and publication.
- **C6 (pure probes for F1).** Scratchpad scripts `alias_probe.py` and `excl_probe.py` run with `uv run --locked python -I`, giving the tables in F1.
- **C7 (F1 end-to-end, real PostgreSQL, temporary schema).** `uv run --locked pytest <scratchpad>/probe2_s07_test.py -c pyproject.toml --rootdir . -p no:cacheprovider -q -s` → **1 failed (the expected demonstration)**. Fixture: catalog brand `aster` with aliases `Aster` and `アスター`; the only old publication is the caption `アスター 限定`, published with its catalog claim; three unrelated newer publications.
  - `Aster 人気` compiles to the typed target `('c1','brand','aster')` and the search returns exactly the old observation.
  - `Asterが人気` compiles to `logical_terms ('aster','が人気')` with no target, and the search returns `[]` (`attached members []`).
- **C9 (pure-function fuzz and invariant checks, no database).** Throwaway scripts run with `uv run --locked python -I`:
  - about 106,000 mixed-script questions and briefs through `derive_scope`: 0 crashes, 0 invalid scopes, deterministic;
  - about 529,000 value/term pairs: every `logical_hits` result is covered by the GIN term set, so the index is a valid superset accelerator;
  - about 140,000 briefs with space-delimited prose: 0 excluded-alias leaks and 0 catalog-order dependence, so F1 is specific to alias/CJK attachment;
  - about 82,000 randomized `_accounts` selections: no lost or duplicated references, selected ≤ limit, caps respected;
  - hash-seed independence of `context_digest` (seeds 1, 2 and 3);
  - Unicode normalization idempotency over every code point.
- Working-tree state at the end: only `.scratch/pilot-roadmap/reviews/S07-r3-benchmark.json` and this report were added; the tracked product tree is untouched. `-p no:cacheprovider` kept pytest from writing a cache directory.
