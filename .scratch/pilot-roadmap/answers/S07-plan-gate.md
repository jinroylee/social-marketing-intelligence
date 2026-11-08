# S07 plan-gate and inherited retrieval contracts

Reviewed the [questions](S07-plan-gate-question.md), [S07 spec](../../../implementation-roadmap/specs/07-pilot-scale-retrieval.md), issue, ingestion/support/query/assistant/comparison/graph paths, knowledge/ERD/interface requirements and cited traceability. Earlier gates and ADRs 0001/0002/0017 remain binding, including S06 successor selection before filters.
These are implementation decisions for the local pilot, inherited by S12/S15/S17. No index performance, retrieval quality, or benchmark result is asserted by this review.

## 1. Index mechanism and ownership

DECISION: approve with constraints; start with ingestion-owned, versioned deduplicated `text[]` terms and core GIN array indexing, using a bounded knowledge-owned publication eligibility window.
This keeps exact published membership with knowledge and governed source/index writes with ingestion, without requiring a new service or extension.

- Knowledge supplies exact newest-current-publication assertion restrictions through a public caller-transaction port. Ingestion returns source-free matched IDs/subjects/logical scores/work metadata; it reads no knowledge SQL. Unpublished or unselected fields cannot establish relevance, including another field on the same observation.
- The eligibility window must extend beyond the old 100-publication slice, report its own work/anchor, and continue beyond its boundary. Rank within the inspected window explicitly; do not claim global ranking or complete recall over unvisited windows. Preserve bounded metric/native-identity support paths where no text assertion exists.
- Compare one correctly configured alternative on the same fixture and semantics before finalizing the ADR. Keep alternatives as isolated benchmark implementations, not two production stacks. Bound term generation/storage and disclose unsupported/limited indexing instead of silently dropping searchable content while reporting completeness.

## 2. Normalization and CJK matching

DECISION: approve with constraints; use versioned NFKC followed by Unicode casefold, letter/number tokenization, and adjacent Han/Kana/Hangul bigrams as literal candidate-retrieval terms.
Gram overlap indicates possible relevance, never a verified full phrase, entity association, or semantic answer.

- Pin Unicode/script segmentation and normalization versions; use the same pure function for index and scope. Deduplicate terms without joining fields or including missing-state placeholders. Preserve original source text and Unicode interpretation spans unchanged.
- A longer non-alias CJK run requires two distinct matching grams in one selected source field. A two-character run needs its exact gram; a longer run with only one distinct gram must pass exact normalized whole-run verification instead. One-character CJK needs an exact registered alias/explicit identity, otherwise report insufficient terms.
- Exact typed alias/subject matches qualify independently. Count a qualifying logical run once, not once per gram/occurrence/field. No transliteration, stemming, morphology, or model expansion. Include full-width/decomposed/emoji, repeated-gram, mixed-script, and common-fragment negatives.

## 3. Catalog references and canonical subjects

DECISION: approve; keep canonical UUID `subject_ids` as explicit hard filters and add separate typed `derived_targets=(catalog_id, kind, reference_id)` interests.
Catalog reference IDs are attributable human configuration and cannot masquerade as canonical source identities.

- Questions use pinned registered workspace catalog contexts; briefs use their exact catalog. Pin all matching catalog IDs/digests and preserve ambiguous alias targets rather than choosing an invented equivalence.
- A typed target matches only a selected currently supported published interpretation from the chosen successor. An alias in the question alone is not source association, and an older publication's claim cannot be borrowed. Empty/missing catalog context remains explicit.

## 4. Scope derivation, persistence, and exact retry

DECISION: approve with constraints; `derive_scope(question|human_brief, catalog_contexts, controls)` is a pure deterministic compiler with exactly one human input variant.
One immutable full scope in the query record, referenced by answers/comparisons, is sufficient; duplicating the entire scope is unnecessary.

- Preserve explicit platform/date/freshness/member/work controls. Use original human brand/product references, positive literal criteria and prose; exclude generated profile terms, exclusion-only criteria as positive interests, prior model answers, and inferred audience/geography. Assessment still applies its selected criteria independently.
- Pin compiler/normalization/ranking versions, typed targets, logical terms, diagnostics, catalog contexts, digest, and selection mode in `query_scope`; answer configuration/comparison coverage retain digest/method/context and the exact query reference. S15 inherits that reference.
- Lock/reopen the request before consulting current catalogs. Compare original raw input and explicit controls, then reuse the original compiled context/order/support, including after interruption. Commit the scope/query/answer or comparison claim coherently before model I/O. Legacy records keep original scopes and explicitly unrecorded derivation context.

## 5. Automatic derivation, explicit terms, and empty inputs

DECISION: approve with constraints; derive in question/brief paths whenever no explicit terms/targets exist, including a non-null blank `QueryScope`.
A diagnosed generic-question browse fallback preserves bounded existing behavior without turning an informative failed search into unrelated results.

- Pin a small multilingual function-word rule/version without discarding exact registered alias targets. Genuinely termless generic questions may use explicit `browse` mode with a reason and the same hard constraints/bounds. Informative nonmatches return no matches; insufficient short CJK returns insufficient-term coverage, not automatic browse.
- Explicit terms remain deliberate literal input with the shared normalization and no hidden expansion. Direct empty KB/graph browsing remains bounded recency browse. Prose or browse fallback cannot override exclusions, filters, approval, spending, or source scope.

## 6. Matching and deterministic retrieval order

DECISION: approve with constraints; order by exact typed reference/subject hit, distinct logical-term hit count, valid source capture recency, then stable observation/derivation/publication keys.
This is retrieval ordering, separate from campaign fitness, source verification, or semantic entailment.

- Use the stated OR of derived interests, with explicit canonical UUID/platform/date filters remaining hard. Synonymous aliases of one target and repeated grams/occurrences cannot inflate a logical hit. Selected observed captions/handles/native IDs start with equal literal weight; no implicit field-weight tuning.
- Rank unknown/future capture times after known valid captures and retain their uncertainty. Publication/reinterpretation/index rebuild time never renews source age. Document exact sort directions, nil handling, match predicate, and stable tie-break versions; apply S06 successor choice before all relevance filters.

## 7. Work/member bounds and continuation

DECISION: approve with constraints; default total per-page application inspection budget is 5,000, configurable within `1..10,000`, with selected members `1..100` and answer cap 20.
Separately report metadata and candidate inspections, whose sum consumes that budget; selected-member and materialization limits do not excuse rejected work.

- Count duplicate, denied, unpublished, superseded, nonmatching and unselected-field candidates actually inspected. Report publication/member/materialization/account counts and stop at the bounds; a reached bound yields `result_limit_reached` and a progressing continuation even if fewer usable members were found. SQL planner/index I/O is not falsely bounded by returned rows; inspect plans/latency separately.
- Bind a validated opaque cursor to the compiled scope/digest, workspace/actor, purpose/synthetic mode, selection/ranking/index versions, actual committed publication frontier, and complete window/keyset position. Later publications, including late commits with older timestamps, must not enter that frontier; a timestamp/UUID cutoff alone is insufficient without proof.
- Put no source timestamp, excerpt, or derived source value in a purportedly source-free token. Resolve ordering through permitted owner-side page references/validated state; encoding raw values does not remove their lifecycle obligations. No generic cursor service is needed.
- A new page has a new request identity; equal retries reopen that page. Count rejected trailing hits so continuation advances. Reject tampered, foreign, incompatible or unusable cursors explicitly; current policy can withhold support but cannot substitute new historical members or silently broaden a page.

## 8. Account-centric comparison selection

DECISION: approve with constraints; admit one best supported bundle per distinct account before adding round-robin evidence up to three bundles per account.
The total member cap and a candidate-account cap of 100 still apply; a prolific account must not crowd out a relevant old account.

- Group only by supported platform/namespace/native identity using public account-support projections. Preserve known-account seeds and incomplete/metric-only eligibility; no caption, fee, profile completeness, or prior brand mention becomes a new admission requirement.
- In comparison selection, brand/term matches prioritize support rather than hard-excluding every nonmatching account. Permit bounded lower-priority eligible support after matches, subject to explicit platform/date and actual campaign rules; keep informative question/graph matching behavior distinct and pin this account-selection mode.
- Report distinct accounts considered/selected, per-account evidence limits, unresolved associations and truncation. S12 receives the exact account/evidence manifest; it does not inherit a fabricated recommendation score. Keep grouping in query/account-support composition, not a new campaign paging loop.

## 9. Purpose permissions, purge, and rebuild

DECISION: approve with constraints; new indexed selection requires process plus retention plus the requested output-purpose permission, rather than display permission for every process-only operation.
The index is a retained derived copy, while existing purpose-aware historical reads retain their separate authority and must not be silently reinterpreted.

- Display searches require process/display/retention; process-only searches require process/retention. Recheck indexed eligibility at materialization/manifest commit and dependent dispatch/finalization, alongside consumer full-input guards. Non-retained source-only support cannot enter the new index; document this stricter contract without erasing valid legacy pinned-read distinctions.
- Write/remap/backfill/reconcile/purge through ingestion-owned public operations on the existing caller transaction and locks. Cover ordinary and inherited revoke/expiry/retention loss, including payload-less observations. Index terms and lifecycle metadata are governed copies, not a second caption store.
- Withdrawal/retention loss/expiry permanently tombstones that observation's index content. Restoration, remapping, retry, or rebuild cannot repopulate it; a genuinely new eligible observation is separate evidence. Process/display restriction alone filters use according to purpose, without inventing broader retention loss. Backfill only eligible untombstoned support and test concurrent lifecycle changes.

## 10. Reference benchmark and latency budget

DECISION: approve with constraints; adopt p95 at most 2 seconds for the proposed controlled local PostgreSQL 16 reference query, not as an already measured result or universal SLA.
The benchmark must establish useful correct retrieval and bounded actual work, rather than cached retry speed.

- Use at least 1,000 publicly ingested/published posts across 200 publications, five warmups and at least 20 fresh-request samples per category. Time the complete public selection/materialization/manifest commit; exclude fixture construction and model/provider I/O. Report cold observations, p50/p95/max, errors, work counts and output checks separately.
- Include old KO/JA/Latin targets, common terms, exact targets, no matches, prolific accounts, unknown dates, and withdrawn/unpublished negatives. Compare one alternative with equivalent semantics/bounds and alternating runs; record hardware/load, DB/version/configuration, plans, index size, and the measured limiter. Separate retry-cache measurements and do not hide failures from acceptance.
- Ordinary tests enforce deterministic bounds/correctness; the controlled reference run supplies latency evidence. A miss needs a fix or an explicit returned decision, never a silently raised budget or a flaky CI stopwatch. No database tests or benchmarks are run by this plan review.

## 11. Installed CLI and caller adoption

DECISION: approve with constraints; add minimal `ask-knowledge` and `prepare-current-comparison` commands over the existing trusted composition and public owners.
These satisfy the specified CLI paths without replacing frozen comparison operations or introducing research authority.

- Both use explicit request identities, automatic deterministic derivation by default, and readable pinned scope/bounds. Preserve human/automation attribution, model/cost guards, synthetic opt-in, saved brief identity and frozen commands. Missing configuration stays unavailable; adding commands enables no provider, approval, or acquisition.
- Adopt derivation in existing question/current-comparison forms without requiring an extra text field, and route graph seeds through the same selection port. Keep S04 envelope/translation/coverage contracts and document S12/S15/S17 integration; no new screen or consumer reducer is needed.

## Acceptance coverage and completion

All six proposed criteria cover S07-A01 through A06 without weakening them, incorporating the decisions above.

| ID | Required evidence |
| --- | --- |
| A01 | The installed no-explicit-terms question retrieves exact old permitted support beyond the former cutoff on the 1,000-post/200-publication fixture; prove normalized/CJK/alias behavior, pinned context, exact assertions/claims, and no model-generated terms. |
| A02 | Public comparison selects the old eligible account despite a >100-post competitor, with strict hard constraints, incomplete/metric-only cases, and actual member/account/work coverage. Retrieval relevance never becomes campaign endorsement or a hidden brand-mention requirement. |
| A03 | Exercise ordinary/inherited/payload-less policy changes, remaps, migration/rebuild and races. Prove physical index purge, no resurrection, and unchanged historical memberships under current purpose policy. |
| A04 | Prove bounded rejected/materialized work, progressing continuation across windows/pages, and the correct reference benchmark against the stated budget; report partial coverage rather than corpus completeness. |
| A05 | Retry after catalog/publication/rebuild/interruption changes without deriving or dispatching again; changed raw requests conflict. Test cursor privacy, tampering, context mismatch, and late-commit frontier exclusion. |
| A06 | Record the final mechanism, normalization/match/rank/mode/cursor/policy contract and actual benchmark in a durable ADR, owner docs/instructions, architecture and physical ERD. Verify forms, both new CLI paths and graph seeds, then focused and full real-PostgreSQL checks sequentially with simulated external I/O. |

Implement verifiable index/lifecycle, scope/query, then caller/benchmark units. Drop embeddings, semantic ranking, model query planning, specialized stores/services, broad identity merges, provider execution, and browser automation; retain their separate later obligations.
ESCALATE: none for these engineering choices. No new paid authority, credentials, human acceptance, or relaxation of an accepted evidence/approval ADR is required.

PLAN APPROVED WITH CONSTRAINTS
