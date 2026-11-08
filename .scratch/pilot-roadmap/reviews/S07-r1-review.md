# S07 review, round 1: pilot-scale retrieval

Reviewer: independent worker, specification-focused and adversarial. Repository: `integration/pilot-roadmap`. The product tree at HEAD `d680e99` is identical to `d410245` outside `.scratch/` (`git diff d410245..HEAD -- . ':!.scratch'` is empty). Reviewed range: `9677c42..d410245`, product paths only.

Isolation and secrets rules were followed. I did not open the orchestration state, implementor, answers, issues or dispatch folders, or earlier review or validation reports. I read no `.env` or secret file and made no provider calls. The only repository file written is this report, plus the permitted `.scratch/pilot-roadmap/reviews/S07-r1-benchmark.json`. My probe scripts live in the session scratchpad outside the repository.

## Verdict

**FAIL. S07 does not yet fully satisfy the specification.**

| Severity | Count | Findings |
| --- | --- | --- |
| BLOCKER | 0 | none |
| MAJOR | 3 | S07-R1-F1, S07-R1-F2, S07-R1-F3 (all VERIFIED FAILURE) |
| MINOR | 2 | S07-R1-F4 (VERIFIED FAILURE), S07-R1-F5 (POTENTIAL RISK) |

The core mechanism holds up on the reference fixture and in the existing suites:
- GIN term index, ranking, frontier-frozen continuation, tombstone lifecycle and bounded work all behave as specified.
- The benchmark reproduced inside budget with zero errors.
- Documentation matches the implementation.

The three MAJOR findings are verified by running probes. Each is a concrete wrong result or hard failure in an acceptance-relevant path:
- **F1:** an explicit hard `subject_ids` filter silently discards explicit `text` and `logical_terms`.
- **F2:** a brief's publication window is applied only after the 100-account cap, so an eligible in-window account is dropped.
- **F3:** a long human question or brief makes the compiler raise instead of disclosing a bound. Brief preparation, which worked before S07, now fails.

## Per-criterion verification

Refined criteria are taken from the handoff. "Tests" means the suites listed under Commands run, which I executed myself.

| AC | Verdict | Evidence |
| --- | --- | --- |
| **S07-A01** (old brand retrieved on ≥1,000 posts / 200 publications, scope pinned, normalization coverage) | **VERIFIED** | Benchmark rerun on the 1,000-post / 200-publication fixture. The old Korean, Japanese, Latin and exact-brand targets each return exactly the old observation, and `assistant.ask` with no explicit terms returns the old Latin support. The pinned scope carries compiler, normalization/Unicode, index and ranking versions, catalog digests, typed targets, logical terms, mode and diagnostics (`scope.py:26-48`). NFKC, full-width, decomposed, emoji, mixed-script, CJK-gram and negative cases are covered by `tests/test_retrieval_terms.py` (14 passed). I also ran derivation probes: full-width `ｎｉｋｅ`, emoji-only, a single CJK character giving `insufficient`, and an ambiguous alias keeping both typed targets. Minor defect F4 aside, behaviour matches the refined rules. **Related defects:** F1 (explicit-term semantics) and F3 (derivation failure on long input). |
| **S07-A02** (old eligible account included despite a competitor with >100 posts; bounds in coverage) | **FAILED (partially)** | Verified: the stated scenario passes. The benchmark has 150 competitor posts and the old account is included, with 100 accounts and 100 members selected, and coverage reports account, unresolved, materialization and inspection bounds (`selection.py:74-76`; benchmark `inherited_callers`). Failed: the refinement "explicit … date constraints stay strict, subject to explicit platform/date and campaign rules". A brief's publication window is not applied during selection, so out-of-window accounts consume the 100-account cap (**F2**). A human-supplied known account can likewise be crowded out and reported as an unsupported discovery seed (**F5**). |
| **S07-A03** (process + retain + purpose; physical purge and permanent tombstone; no resurrection; historical reopen) | **VERIFIED** | Code reading plus tests. `inspect` requires `{'process','retain',purpose}` (`candidates.py:73-75`) and purges on retention loss (`candidates.py:63-66`). Every policy-mutating SQL site reaches `purge`: `EvidenceStore.revoke`/`expire`, `SourceDependencies.update_policy`/`withdraw`/`shorten`/`_purge`, and the `IngestedEvidence.read` reconcile. `rebuild` skips tombstoned rows. `canonical.apply` and `Database.migrate` call `rebuild`. Process-only or display-only denial yields `eligible=False` without a tombstone. Parametrized purge/resurrection tests (`revoke`, `retention`, `expiry`), the race and inherited-deadline tests, and the historical-read lock tests pass. I wrote no independent concurrency probe beyond these tests. |
| **S07-A04** (5,000 default budget, 1..10,000; members 1..100, answers ≤20; counted rejects; `result_limit_reached` plus progressing continuation; p95 ≤ 2 s benchmark) | **VERIFIED** | `QueryScope` bounds (`scope.py:55-56`), the `ask` limit ≤ 20, and the metadata/candidate split and sum charged against `scan_bound` (`selection.py:109-119,149`). Budgets 1, 2, 3, 7 and 5000 progress to completion in the parametrized test. Benchmark rerun at HEAD: PostgreSQL 16.15, ten categories, 5 warmups and 20 alternating samples per backend, cold values recorded, zero errors, exit 0. Maximum GIN p95 is **0.282 s** (`unknown_dates`), maximum alternative p95 is 0.273 s, and maximum cold is 0.275 s. Every page reports 2,000 inspections (1,000 metadata + 1,000 candidates). Plans, index sizes, settings, hardware/load and the profiled limiter are in the JSON and ADR 0024. SQL planner I/O is not bounded by application rows; the implementor discloses this. |
| **S07-A05** (exact retries; cursors; frozen frontier; source-free tokens; legacy compatibility) | **VERIFIED** | Code reading plus tests. `ask`, `prepare_current_comparison` and `KnowledgeGraph.search` reopen by locked request identity before consulting catalogs. The digest covers raw question, scope controls, synthetic flag and actor; legacy digests are accepted only when added controls are default. `select_page` validates workspace, context digest, actor, purpose, synthetic flag and method for continuation (`selection.py:84-89`). The frontier is `max(frontier_position)` read under the exclusive `knowledge-current` advisory lock; `publish` takes the same lock, assigns the identity position inside it, and holds it to commit. The late-commit and backdated-publication tests pass. Page state contains only owner IDs and integer keyset positions (asserted by the test). |
| **S07-A06** (pure `derive_scope` wired into the question form, default comparison form, two CLI commands and graph seeds; explicit-term semantics; scope pinned; documentation) | **FAILED** | Verified wiring and pinning: the question path (`smi_assistant/store.py:82-90`, including a blank non-null scope), the comparison path (`smi_campaigns/store.py:363-367` and coverage pins), the CLI test `test_installed_cli_question_current_comparison_and_blank_question_form`, the graph seed path, and the ADR/AGENTS/ERD docs (`docs/data-model.md` lists the new tables and columns). Failed behaviours: "Explicit terms keep literal intent" is violated when `subject_ids` is also supplied (**F1**). The compiler raises on long human input instead of disclosing a bound (**F3**), which breaks the default current-comparison form for ordinary long briefs. |

## Findings

### S07-R1-F1: explicit `subject_ids` overrides explicit `text` and `logical_terms`

- **Severity:** MAJOR. **Label:** VERIFIED FAILURE.
- **Requirement:**
  - A06, "Explicit terms keep literal intent".
  - The constraint "Canonical UUID `subject_ids` remain explicit hard filters", and "Retrieval never broadens authority or source scope".
  - The installed contract at `docs/knowledge.md:145` ("Filters combine at observation-member scope"). The 9677c42 `_matches` required subject AND platform AND capture window AND text.
- **Location:** `src/smi_knowledge/queries/selection.py:28`, plus the rank key at `selection.py:39`.
- **Evidence:** the line `if scope.subject_ids or feature['target_hit']: return True` returns before any explicit text or logical-term test. Probe (real PostgreSQL, one published post by `acct-a` with caption "alpha brand caption", `subject` = the post's canonical entity UUID):
  - `QueryScope(subject_ids=(subject,), text='alpha')` returns 1 member.
  - `QueryScope(subject_ids=(subject,), text='zzzunrelated')` returns **1** member.
  - `QueryScope(subject_ids=(subject,), logical_terms=('zzzunrelated',))` returns **1** member, with `nonmatching_members=0`.
- **Expected:** both non-matching queries return no members, as before S07. A UUID filter narrows; it does not replace explicit literal intent.
- **Actual:** the subject filter alone admits the member, and the explicit text or terms are ignored.
- **Why tests miss it:** the only existing subject-plus-text calls (`tests/test_knowledge_queries.py:54`, `tests/test_assistant.py:342`) use text that does match.
- **Suggested correction:** keep subject as a hard filter, but still require a hit when explicit `text`, `logical_terms` or `derived_targets` are present: `if feature['target_hit'] or not (scope.text or scope.logical_terms or scope.derived_targets): return True`, then fall through to the literal checks. Keep the target/subject rank bonus, and add a regression test for subject plus non-matching text and terms.

### S07-R1-F2: a brief's publication window is applied after the 100-account cap, so eligible in-window accounts are lost

- **Severity:** MAJOR. **Label:** VERIFIED FAILURE.
- **Requirement:**
  - A02 refinement "Explicit UUID, platform and date constraints stay strict … nonmatching accounts remain eligible at lower priority".
  - The constraint "Bounded lower-priority eligible support is permitted … subject to explicit platform/date and campaign rules".
  - The stated A02 purpose, that an eligible creator whose only support is old is included.
- **Location:**
  - `src/smi_campaigns/store.py:366-367`: the retrieval scope carries only `platforms` and `max_age_seconds`, not `publication_from`/`publication_to`.
  - `src/smi_campaigns/comparison.py:44-57`: the window is applied only after retrieval has selected at most 100 members and 100 accounts.
- **Evidence:** probe with a catalog, a brief with `publication_from=2026-01-01` / `publication_to=2026-12-31`, one old-capture account `in-window-old` with `published_at=2026-06-01`, and 120 newer-capture accounts with `published_at=2020-01-01`:
  - Retrieval coverage: `matched_members=100`, `distinct_accounts_selected=100`, `account_limit_reached=True`, `result_limit_reached=True`.
  - All 100 selected accounts are out of window.
  - The comparison therefore has **0 candidates**, and `in-window-old` is absent.
  - The comparison pins one page and has no continuation loop, so the lost account is unrecoverable from that comparison.
- **Expected:** the old in-window account is selected and included.
- **Actual:** an empty comparison, reported only as a limit being reached.
- **Suggested correction:** make the brief window part of the selection predicate. For example, have the ingestion candidate port return a source-free feature for the selected observed `published_at`, and have knowledge apply it as a hard filter, counted as `nonmatching`/`out_of_window` work. Alternatively, apply the window inside account-mode admission before the cap. Add a test with more than 100 out-of-window competitors.

### S07-R1-F3: the scope compiler raises `derived_scope_too_large` on ordinary long input; this is undisclosed and breaks brief preparation

- **Severity:** MAJOR. **Label:** VERIFIED FAILURE.
- **Requirement:**
  - A06, "Derivation is adopted in the existing question and current-comparison forms without a new required field".
  - The constraint "Term generation and storage are bounded. Unsupported or limited indexing is disclosed, not silently dropped while completeness is reported".
  - Backward compatibility of the installed current-comparison form.
- **Location:** `src/smi_knowledge/queries/scope.py:156-157` (`len(terms) > 64 … or len(targets) > 100` raises). Callers: `src/smi_campaigns/store.py:366` and `src/smi_assistant/store.py:83-86`. `Brief.validate` imposes no length bound, and a question may be up to 4,000 bytes.
- **Evidence:**
  - `derive_scope(question=<70 distinct words>)` raises `derived_scope_too_large`.
  - End to end: `current_campaign(stack, objective=<70 distinct words>)` followed by `CampaignStore.prepare_current_comparison(...)` raises `EvidenceError('derived_scope_too_large')`. At 9677c42 the same request succeeded.
  - A realistic 77-word English brief paragraph already yields 59 terms, so slightly longer ordinary briefs cross the limit.
  - No test references this error (`git grep derived_scope_too_large -- tests` is empty).
- **Expected:** a deterministic, pinned truncation, for example the first 64 terms in a documented order, with a `derived_terms_truncated` diagnostic and limited-recall coverage. Alternatively a handled, user-visible validation error at brief save time, never a late failure inside "Compare current knowledge".
- **Actual:** an uncaught domain error that blocks the default comparison and the question for that input.
- **Suggested correction:** truncate deterministically with a diagnostic and pin it in the query scope, then add tests for 65 or more terms and 101 or more targets on both question and brief paths.

### S07-R1-F4: alias removal leaves spurious fragment terms

- **Severity:** MINOR. **Label:** VERIFIED FAILURE.
- **Requirement:** A01/A06 "A qualifying logical run counts once"; no invented terms.
- **Location:** `src/smi_knowledge/queries/scope.py:149-150`.
- **Evidence:** targets are detected with word-boundary regexes, but the matched alias is then removed with a plain `prose.replace(alias, ' ')`. With alias `Aster`, `derive_scope(question='Aster asterisk')` yields logical term **`isk`** (and target `aster`), and `isk` becomes an OR interest.
- **Expected:** terms `('asterisk',)`.
- **Suggested correction:** remove only the spans matched by the same boundary-aware pattern, using `re.sub(pattern, ' ', prose)` per alias.

### S07-R1-F5: a human-supplied known account crowded out by the 100-account cap is reported as an unsupported discovery seed

- **Severity:** MINOR. **Label:** POTENTIAL RISK. The probe behaviour is verified; whether it violates the requirement is a judgement call.
- **Requirement:** "Known-account seeds … are preserved"; "Unsupported references remain discovery gaps".
- **Location:** `src/smi_campaigns/comparison.py:130` (`discovery_seeds` is every known account not in the selected tokens); `src/smi_knowledge/queries/scope.py:121-132` (known accounts are not derived targets); `selection.py:37-40` (no priority for known accounts).
- **Evidence:** probe with 121 equally relevant accounts, where the known account `in-window-old` has only the oldest support. Retrieval selected 100 other accounts and the comparison had 100 candidates without it. `coverage.discovery_seeds == ['in-window-old']`, although that account has permitted published support.
- **Expected:** the human-nominated account with support is either prioritized or not described as lacking KB support (for example, labelled "supported but beyond the account bound").
- **Suggested correction:** prefer known accounts in the account-mode rank, or relabel such seeds in coverage as `supported_not_selected`.

## Other observations (not findings)

- The handoff reports 145 passed for the focused command. I got 151 passed for the same command.
- Documentation and ERD updates match the code. The ADR links to a `.scratch` verification artifact; `check_docs` accepts it.
- The product-owner tests, the 1,000-post benchmark and the static checks give no sign of problems on the happy path.
- A product claim backed by a catalog brand reaches a brand-level typed hit through `product_mention.brand_id`. That is consistent with the catalog's deterministic mapping, so I did not raise it.

## Commands run

All commands ran sequentially from `/Users/makinarocks/workspace/personal/social-marketing-intelligence`, with no provider calls or secrets.

1. `git diff --stat` and `git diff 9677c42..d410245 -- . ':!.scratch'` for the product files, followed by reading the changed sources. `git diff d410245..HEAD -- . ':!.scratch'` is empty.
2. Focused suite: `uv run --locked pytest -q tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 -p no:cacheprovider`: **151 passed in 87.11 s**.
3. Consumer regressions: `uv run --locked pytest -q tests/test_retrieval_terms.py tests/test_pilot_retrieval.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_automated_interpretation.py --maxfail=3 -p no:cacheprovider`: **193 passed in 141.95 s**.
4. `uv run --locked python tools/check.py --static`: lint, docs and 49 Node tests passed. I did not rerun the full 14-minute shared check; I relied on the focused and consumer suites above.
5. `uv run --locked python tools/benchmark_retrieval.py --output .scratch/pilot-roadmap/reviews/S07-r1-benchmark.json`: exit 0, `passed=true`, zero errors, maximum GIN p95 0.282 s.
6. Probes outside the repository, in `…/scratchpad/probe/`, each run with `uv run --locked` against the real PostgreSQL test schemas:
   - `test_probe_subject_text.py`: F1, assertion failed as described.
   - `test_probe_window.py`: F2, 0 candidates.
   - `test_probe_known.py`: F5.
   - `test_probe_long_brief.py`: F3, `derived_scope_too_large` raised from `prepare_current_comparison`.
   - `derive_probe.py`, `derive_probe2.py`, `long_probe.py`: pure `derive_scope` checks, including F3 at compiler level and F4.
7. Read-only `git grep` of policy-mutating SQL sites and stale-claim searches in docs, which confirmed the A03 lifecycle coverage.
