# S07 round 1 validation

## Verdict

ACCEPTED FINDINGS: S07-R1-F1, S07-R1-F2, S07-R1-F3, S07-R1-F4

**Counts: ACCEPT 4 / PARTIALLY ACCEPT 0 / REJECT 1.** The three major findings and alias-fragment defect require correction. The known-account overflow finding does not establish an additional defect under the specified bounded selection contract.

Independent validation on `integration/pilot-roadmap`, HEAD `7706714`; `git diff d410245..HEAD -- . ':!.scratch'` is empty. I read the specification, neutral handoff, reviewer report and relevant product diff/callers/tests/docs. I reproduced the five reported behaviors using my own probes and real PostgreSQL, reran the 151-test focused suite, and independently exercised the installed question/comparison paths on 1,000 posts across 200 publications. No provider calls, secret reads, product edits or prohibited scratch-directory reads were made.

## Per-finding judgments

### S07-R1-F1 — ACCEPT

**Severity: MAJOR.** Explicit UUID subjects bypass explicit literal interests.

`src/smi_knowledge/queries/selection.py:28` returns true on `scope.subject_ids` before checking literal/logical hits. `_hard_matches` already enforces the subject restriction. Matching that restriction cannot also replace a separate explicit text predicate. The pre-S07 `_matches` at `9677c42` checked subject/platform/capture restrictions and then required the supplied text to match; `docs/knowledge.md` continues to describe combined member-level filters. This violates A06's explicit-term contract.

Independent public-query probe: publish one `alpha caption` member, obtain its canonical caption subject, and search with that UUID. Matching `text='alpha'`, nonmatching `text='zzzunrelated'`, and nonmatching `logical_terms=('zzzunrelated',)` each returned **one member**, with `nonmatching_members=0`. The latter two should return zero in literal mode. The reviewer correctly identifies a regression, rather than a discretionary ranking change.

### S07-R1-F2 — ACCEPT

**Severity: MAJOR.** Source-publication dates are filtered after account/member admission.

`src/smi_campaigns/store.py:366-367` passes platform/freshness controls into derivation but no brief publication window. `QueryScope` has capture-window controls only; the ingestion feature port likewise computes only `within_capture_window`. `_accounts` therefore spends its 100-account/member allowance on accounts whose observations will later fail `src/smi_campaigns/comparison.py:44-57`.

My confirming fixture used one account captured in July 2026 with an observed source publication date of June 2026, plus 120 accounts captured in October 2026 whose source publication dates were in 2020. All captions matched the same brief interest; the brief requested January–December 2026. Public `prepare_current_comparison` selected **100 accounts / 100 members**, consumed **242 inspections**, reported truncation, and produced **zero candidates**. A separate bounded public query confirmed the old account's permitted published support exists.

This is more than ordinary bounded recall: the A02 refinement admits lower-priority support *subject to explicit date/campaign rules*. These out-of-window observations should not consume candidate-account admission ahead of an inspected eligible observation. The old eligible observation was inside the inspected window, so neither the inspection bound nor a missing page explains its loss. The caller intentionally pins one page; adding a campaign paging loop is not the correction.

### S07-R1-F3 — ACCEPT

**Severity: MAJOR.** Automatic compilation rejects previously valid human input at comparison/question execution time.

`src/smi_knowledge/queries/scope.py:156-157` raises `derived_scope_too_large` for more than 64 terms, any term over 256 characters, or more than 100 targets. The brief contract has no corresponding prose limit; `KnowledgeAssistant.ask` accepts questions up to 4,000 UTF-8 bytes. Automatic adoption therefore introduces a narrower, undisclosed input restriction into existing callers.

Independent probes confirmed all three compiler boundaries: 70 distinct words, one 257-character token, and 101 targets sharing one alias each raise that error. A **479-byte** question containing those 70 distinct words also fails through public `KnowledgeAssistant.ask`; saving the same prose as a brief objective succeeds, but public `prepare_current_comparison` then raises. These probes used no configured model or transport, so failure occurs entirely in retrieval preparation.

The requested bounded/disclosed behavior should preserve caller compatibility. Deterministically limiting generated interests with pinned diagnostics is appropriate. Merely documenting the exception, reducing the accepted question size, or adding a late UI catch would leave the default comparison unable to process an otherwise valid saved brief.

### S07-R1-F4 — ACCEPT

**Severity: MINOR.** Alias stripping invents a new retrieval term from another word.

Alias detection uses ASCII boundary guards in `scope.py:145-148`, but stripping uses unguarded `str.replace` at lines 149–150. Independently, `derive_scope(question='Aster asterisk', catalog_contexts=(aster_catalog,))` produced target `aster` and logical term **`isk`**, rather than `asterisk`. This is observable retrieval behavior: publishing a separate caption containing only `isk` caused that unrelated member to be returned by the compiled scope.

This is worth fixing for the local MVP: it can turn an informative nonmatch into selected evidence, and the correction is confined to existing alias removal. It is not a request for semantic tokenization or a broader matching redesign.

### S07-R1-F5 — REJECT

**Severity assessed: no required fix.** Overflow behavior is real, but the proposed guarantee is not part of this contract.

On the same 121-account fixture without a date window, I nominated the old supported account in `known_accounts`. The public comparison returned 100 newer accounts, preserved the nomination in `coverage.discovery_seeds`, and reported `result_limit_reached=True`. A separate public query returned its support. This reproduces the reviewer’s observation.

However, the product-owner constraints explicitly cap selection at 100 accounts/members and define order by typed target/subject hit, logical hits, capture recency and stable keys. They preserve known-account **seeds**; they do not guarantee every supported nominated account admission or prescribe a known-account rank boost. The seed is preserved, so this obligation holds. `discovery_seeds` has no KB-wide `unsupported` status flag: here it records a requested identity absent from the bounded supported candidate manifest, with truncation separately visible. The same seed construction already exists at `9677c42`.

Prioritizing known accounts would introduce another ranking rule; labelling this particular seed `supported_not_selected` would require additional bounded support classification and a new coverage contract. Neither is justified by the supplied acceptance constraints for this local MVP. The repro does not invalidate A02 once all 121 accounts are eligible and the 100-account limit is disclosed. No implementor change is requested for F5.

### Acceptance spot-checks

| Criterion | Independent evidence and limits |
| --- | --- |
| **A01** | My extra public-operation fixture created exactly 1,000 posts / 200 publications. A question with no explicit interests, supplied with a blank non-null scope, returned the old-only `oldlatinrare` observation and pinned `logical_terms=['oldlatinrare']` plus compiler metadata. Coverage reported 200 publications and 2,000 combined inspections. The focused suite also passed Unicode/CJK rules, ambiguous targets, exact selected-field negatives and successor isolation. F4 remains a compiler defect. |
| **A02** | On that 1,000-post fixture, public current comparison included the old supported account despite 150 newer posts belonging to one prolific competitor, and kept 100 accounts. Distinct-first/three-per-account/overflow tests passed. The separate date-window probe establishes F2; capped all-eligible overflow alone establishes no F5 defect. |
| **A03** | Focused tests passed permanent physical purge, revoke/retention/expiry, payload-less observations, remap/rebuild/migration non-resurrection, inherited deadline reconciliation, withdrawal races and exact historical reopening. Code inspection confirmed process/retain/purpose eligibility in `LiteralCandidates.inspect` and lifecycle ownership through canonical writes, migration and source policy operations. This is targeted technical verification, not new live-provider evidence. |
| **A04** | The focused suite passed progressing continuations for budgets 1, 2, 3, 7 and 5,000, member/account limits, duplicate/rejected counting, and source-free candidate/cursor state. My 1,000-post query consumed 1,000 metadata + 1,000 candidate inspections. I independently recomputed the existing review benchmark JSON's p95 and checked all 400 raw samples across ten categories: 20 fresh samples/backend/category, five warmups, no errors, all work within 5,000, maximum recorded GIN p95 **0.282295125 s**. This is validation of the supplied recorded measurement, not a fresh latency benchmark or a general SLA claim. ADR 0024 records mechanism, alternative, plans/storage and limiter caveats. |
| **A05** | Focused exact-retry, legacy-context/control-conflict, opaque-token/context/actor validation, backdated-publication and late-commit frontier tests passed. My 1,000-post question retry reopened exactly the same manifest. Source-free stored page state and coherent scope/query pinning were also checked in code/tests. |
| **A06** | Focused installed CLI/question-form/comparison tests and graph/assistant suites passed; code wires derivation before selection and pins scope references/digests/contexts. ADR, owner docs and ERD cover the installed mechanism and bounds. F1 and F3 still violate explicit-interest/caller compatibility; F4 corrupts derived interests. No independent browser automation or human-language acceptance is claimed. |

The 151-test run plus targeted failure probes are sufficient for this read-only validation. I did not rerun the complete shared check, consumer regression suite, static check, or reference benchmark. Existing positive evidence does not negate the independently reproduced failures.

## Implementor instructions

1. **F1 — preserve combined literal restrictions in `src/smi_knowledge/queries/selection.py`.** Keep `_hard_matches` as the canonical UUID/platform/capture gate. Remove the unconditional relevance admission solely because `subject_ids` is nonempty. For literal scopes with explicit text/logical interests, require a qualifying literal/logical/typed-target hit according to the existing OR-interest semantics. Preserve subject-only browse, independent typed-target hits, the canonical-subject rank bonus, permission checks, and account mode's deliberately lower-priority nonmatching eligibility. Add public `KnowledgeQueries.search` cases for matching and nonmatching text/terms combined with the same UUID; assert the two nonmatches select zero and increment nonmatching coverage, while a wrong UUID stays excluded even with matching text.

2. **F2 — enforce the brief source-publication window during bounded eligibility, before account/member caps.** Carry optional validated date controls from `CampaignStore.prepare_current_comparison` through the pinned scope/digest to the public ingestion candidate inspection interface. Have that owner evaluate a source-free date-window predicate over the exact selected observed source-publication assertion(s); apply it in the knowledge hard gate before `_accounts`. Use source publication dates and preserve capture/freshness controls as separate clocks. Keep the brief's existing inclusive endpoints and exclusion of unknown dates when a window is configured. Count every inspected rejection; keep successor choice, permissions, scan/member/account limits, source-free cursor state and exact retries intact. Preserve legacy/default-control retry compatibility when extending the scope shape. Add the reproduced >100-out-of-window-competitor test: the inspected June-2026 account must appear, out-of-window support must not consume admitted accounts, and actual inspection/rejection counts must be disclosed. Cover endpoints, unknown/unselected dates, retries and unchanged no-window eligibility. Update the query/candidate owner contracts and relevant docs for the added control. No campaign paging loop or new campaign source-table access.

3. **F3 — make automatic compiler overflow bounded and usable in `src/smi_knowledge/queries/scope.py`.** Deterministically cap generated logical terms, omit unsupported overlong runs, and define bounded handling of target overflow with explicit pinned diagnostics and limited-recall disclosure. Avoid silently choosing one target from an ambiguous alias as if it were unambiguous. Keep all retained catalog contexts and version the documented compiler behavior as needed. If limiting removes every informative interest, retain an explicit limited/insufficient outcome rather than silently browsing unrelated evidence. Existing explicit-control validation can retain its own bounds; this fix concerns valid human input automatically compiled by installed callers. Add pure tests at 64/65 terms, 256/257-character runs and 100/101 targets, checking deterministic output/digest/diagnostics and ambiguity handling. Add public `ask` and `prepare_current_comparison` tests using the 479-byte/70-word input: both must persist/reopen a truthful bounded result without `derived_scope_too_large`, and exact retries must preserve their original compilation. Document the generated-interest limits and diagnostics.

4. **F4 — make alias removal use the same boundary semantics as detection in `scope.py`.** Reuse the boundary-aware match pattern (or its actual matched spans) rather than plain substring replacement. Preserve longest-first handling, target deduplication and CJK alias rules. Add the `Aster asterisk` pure regression expecting `logical_terms=('asterisk',)` and the same typed target. Add a public-query negative proving a caption containing only `isk` cannot qualify; a real `asterisk` term or selected supported `aster` claim can still qualify through the appropriate existing interest.

Run the focused retrieval/compiler/caller regressions sequentially after changes. Any interface/documentation changes should satisfy the repository checks, including the implementor's required shared-check evidence; this validator did not modify or repair product code.

## Commands run

All test processes ran sequentially with disposable PostgreSQL schemas and simulated/local I/O. Probes and logs were written under `/tmp`, outside the repository.

- `orca skills get orchestration`; prescribed orchestration checks and heartbeats.
- `git status --short`, `git branch --show-current`, `git diff --stat 9677c42..d410245 -- . ':!.scratch'`, targeted product diffs in that range, `git diff d410245..HEAD -- . ':!.scratch'`, and tracked-path `git grep`/reads of relevant sources, tests, owner instructions, glossary and docs. `git show 9677c42:src/smi_knowledge/queries/store.py` and `git show 9677c42:src/smi_campaigns/comparison.py` verified installed pre-S07 semantics.
- `PYTHONPATH=tests uv run --locked pytest -q -s /tmp/test_s07_validation_probes.py -p no:cacheprovider --maxfail=1` — **4 passed in 4.91 s**. These observational probes assert the reproduced defective/current outcomes, not the desired fixed behavior. Log: `/tmp/S07-validation-probes.log`. They exercised F1, F2/F5 together, all three F3 compiler limits plus both public callers, and F4 including a real false-positive retrieval.
- `uv run --locked pytest -q tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 -p no:cacheprovider` — **151 passed in 86.50 s**. Log: `/tmp/S07-validation-focused.log`.
- `PYTHONPATH=tests uv run --locked pytest -q -s /tmp/test_s07_validation_probes.py -k thousand -p no:cacheprovider --maxfail=1` — **1 passed, 4 deselected in 17.41 s**. Log: `/tmp/S07-validation-thousand.log`. The added test uses only public ingestion/canonical/publication/assistant/comparison operations for its 1,000-post / 200-publication fixture.
- `PYTHONPATH=tests uv run --locked pytest -q -s /tmp/test_s07_validation_probes.py -k 'not thousand' -p no:cacheprovider --maxfail=1` — **4 passed, 1 deselected in 4.98 s**. This confirmation changed the F2/F5 old account capture to July 2026, after its June source-publication date and before its competitors' October captures; all reproduced outcomes remained identical. Log: `/tmp/S07-validation-probes-plausible-dates.log`.
- Read-only Python inspection of `.scratch/pilot-roadmap/reviews/S07-r1-benchmark.json`: recomputed each raw-sample p95 using nearest rank, compared it with the stored summary, verified 400 samples and zero errors, warmup counts and per-sample work bounds. No benchmark artifact was changed.
- Final status verification compares with `/tmp/S07-validator-status-before.txt`. The tracked product tree remains clean; the only new repository file from this validation is this report. Pre-existing untracked scratch logs are retained untouched, so repository-wide status was already nonempty at task entry.
