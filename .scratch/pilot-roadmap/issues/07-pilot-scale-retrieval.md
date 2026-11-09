# S07. Pilot-scale governed retrieval

Status: resolved
Assignee: Implementor (Agent 1), `term_6dcfd528-36b5-453d-9965-44c3ae910b2b`
Task: `task_44f5669d775a`
Dispatch: `ctx_e615f06f66ab`
Branch: `integration/pilot-roadmap`
Baseline and initial observed HEAD: `9677c42`; product state equals `27c7161`.

## Contract and blockers

Implement [S07](../../../implementation-roadmap/specs/07-pilot-scale-retrieval.md) so questions, campaign comparisons and graph seeds can select relevant permitted support beyond the newest 100 publications. Preserve immutable historical membership, explicit bounds and current source governance.

Follow [accepted requirements](../../../docs/functional-requirements.md), [interface contract](../../../docs/implementation-spec.md), [traceability](../../../implementation-roadmap/traceability.md), [shared contract](../../../implementation-roadmap/architecture-target.md#shared-contract), [knowledge](../../../docs/knowledge.md), [campaigns](../../../docs/campaigns.md), [domain rules](../../../docs/agents/domain.md) and [ADR 0017](../../../docs/adr/0017-exact-supported-answers.md). S12 comparison, S15 turns and S17 graph seeds inherit the selection contract; their later UIs/workflows are not added here.

The direct blocker [S01](01-stable-verification-clock.md) is resolved. The latest completed prerequisite product check is S06's `27c7161`, with 1,137 Python tests and 49 Node tests passing. These are prior verified results, not S07 verification. Phase 1 performs no application edits, tests or benchmarks.

## Gap analysis

- `KnowledgeQueries.search` reads the 100 newest publications and materializes their members before Python literal filtering. `QueryScope` has `text`, UUID-only canonical `subject_ids`, platform/date/freshness filters and a 1–100 result limit. It has no derived terms, ranked candidates, work bound or continuation.
- S06 already selects the newest current publication per observation/derivation before filters. S07 must retain that rule, including zero-claim successors, exact assertion/metric/interpretation selection and no fallback to older matching values.
- Ingestion owns canonical assertions and current source/derivation policy. No normalized retrieval index is installed. `CanonicalWriter.apply` can update an index atomically on its caller connection; duplicate mapping returns early, so existing data also needs an explicit idempotent backfill/rebuild.
- Lifecycle paths differ. `SourceDependencies._purge` clears inherited canonical values, but `EvidenceStore.revoke` removes payload/policy availability without clearing ordinary canonical values. `expire` currently visits payload-bearing rows. Index cleanup must cover ordinary withdrawal, retention loss and expiry, including payload-less inputs, rather than relying on one existing purge hook.
- An ingestion index hit is not publication authority. The query must use only the newest exact committed publication's selected assertion/metric/claim membership. Matches on unpublished observations or unselected fields cannot establish relevance for a published member.
- Catalog Brand/Product IDs are strings, whereas `QueryScope.subject_ids` currently requires canonical UUIDs. Alias-to-subject derivation needs an explicit typed contract rather than relabeling a brand ID as a canonical account/content ID.
- `KnowledgeAssistant.ask` defaults to an empty 20-member scope and hashes it before retry lookup. New derivation must not recompute catalog context on exact retries. The legacy question form always supplies `QueryScope(text=...)`, including blank text, so testing only `scope is None` misses the installed path.
- `prepare_current_comparison` searches only platforms/freshness, then groups account support. It does not derive retrieval from the brief or prevent one prolific account's posts from filling the member window. Selected generated criteria must not silently become model-proposed retrieval terms.
- Graph search selects support without passing its text filter to the query, then filters projected nodes. Its seed selection must use the shared retrieval port while saved graph/query manifests remain pinned.
- The installed CLI exposes `search-knowledge` and frozen `prepare-comparison`; I found no question or current-KB comparison command. The legacy HTTP application has question and current-comparison routes. S07-A06 needs an explicit CLI scope decision.

## Acceptance criteria (refined by the binding gate)

1. **S07-A01.** On at least 1,000 publicly ingested/published posts in 200 publications, the installed no-explicit-terms question retrieves a brand confined to old publications. Pin the exact query scope, compiler/normalization/Unicode/ranking versions, catalog digests, typed targets, logical terms, mode and diagnostics. Cover NFKC/full-width/decomposed/emoji/mixed scripts, CJK two-gram/whole-run/one-character rules, alias ambiguity and repeated/common-fragment negatives. Current exact published membership alone establishes relevance; unselected or unpublished fields and old successor claims cannot contribute. No model-generated retrieval terms.
2. **S07-A02.** Public current comparison includes the old eligible account despite a >100-post competitor. Use one best bundle per distinct supported account before round-robin evidence up to three each, with total members <=100 and accounts <=100. Keep strict explicit UUID/platform/date constraints, known/incomplete/metric-only eligibility and lower-priority nonmatching accounts; brand interests prioritize rather than impose a new admission rule. Report actual account, unresolved, materialization and inspection bounds. Retrieval rank remains separate from campaign fitness.
3. **S07-A03.** Indexed selection requires process+retain+requested-purpose permission. Prove physical index purge and permanent observation tombstones after ordinary/inherited revoke, expiry or retention loss, including payload-less inputs, remaps, rebuilds, migration and races. Process/display denial alone filters without tombstoning. Restored permissions/retry/remap/rebuild cannot resurrect purged content. Historical records retain original membership and purpose-aware reads, with governed tombstones and no substituted source support.
4. **S07-A04.** Default per-page metadata+candidate inspection budget is 5,000 within configurable 1..10,000; selected members 1..100 and answers <=20. Count rejected/duplicate/unpublished/superseded/nonmatching/unselected-field/denied work and report both components, publication/member/materialization/account counts. Reached work or result bounds give `result_limit_reached` and progressing continuation, never completeness. Rank only within the inspected eligibility window. The controlled public-query reference benchmark must meet p95 <=2s, using >=1,000 posts/200 publications, five warmups, >=20 fresh requests per category, cold/p50/p95/max/error/work/output evidence and one equivalent correctly configured alternative in alternating runs. Record plans/index size/environment/limiter; exclude fixture creation and provider/model I/O, not query/materialization/manifest work.
5. **S07-A05.** Exact actor/workspace/request retries reopen original compiled context/order/support without derivation or redispatch, after new catalogs/publications/rebuild/interruption; changed raw input/controls conflict. Pages have distinct request IDs. Validate opaque cursor context, privacy, tampering, purpose/mode/version and full progressing position. Freeze an actual committed publication frontier that excludes later commits even with older timestamps. Tokens contain no source timestamps/text/derived values. Current policy can withhold pinned support but cannot replace historical members. Legacy records retain old scopes and unrecorded derivation context.
6. **S07-A06.** Wire pure `derive_scope(question|original_human_brief, catalogs, controls)` into blank/non-null default question and current-comparison forms, new minimal `ask-knowledge` / `prepare-current-comparison` CLI commands, and graph seeds. Explicit terms retain literal intent; generic termless browse is diagnosed, informative nonmatches stay empty, insufficient one-character CJK does not silently browse. Exclude generated criteria/answers, exclusion-only positive interests and inferred audience/geography from derivation. Query scope is authoritative; answer configuration/comparison coverage pin digest/method/context/query reference. Document the measured mechanism, exact matching/rank/nil/tie rules, bounds/cursors/policies and S12/S15/S17 contract in ADR, owner docs/instructions, architecture and ERD. Run focused, benchmark and complete shared checks sequentially with simulated I/O and preserve all genuine failures.

## Plan-gate questions

The recommendations below are proposals. No latency or index performance has been measured in Phase 1.

1. **Index mechanism and owner boundary.** Options are an ingestion-owned normalized term table/columns, `pg_trgm`, or `tsvector`. I recommend versioned deduplicated `text[]` terms on canonical assertion rows with core GIN array operators, retaining the original value as the only full source-value store. This makes literal/CJK rules and purge coupling explicit and avoids an extension. A child posting table offers explicit per-term rows but more write/purge work; `pg_trgm` is a benchmark alternative with an extension and different short-term behavior; `tsvector` still needs our explicit KO/JA token rules. Approve this starting mechanism and a same-fixture comparison against a correctly configured alternative before recording the final choice? The public ingestion port should accept exact published-support restrictions and return source-free matched assertion IDs, subjects, scores/work counts and a cursor on a caller connection. Knowledge keeps publication SQL and must reject hits outside exact newest-publication membership. Do you prefer a bounded source-free publication eligibility window passed into ingestion (my starting recommendation, with its own reported scan count), or ingestion-first candidate pages followed by publication intersection (more global recall, but unpublished hits can consume the work budget)? Neither permits cross-owner SQL or whole-observation matching on unselected fields.

2. **NFKC, literals and CJK grams.** Recommend one versioned Python normalization function for both index and scope: NFKC, Unicode casefold, stable deduplication/order, Unicode letter/number tokens and adjacent CJK bigrams over Han/Kana/Hangul runs. No transliteration, morphology, stemming or semantic expansion. Alternatives are whole-run literals with grams only as an accelerator (higher precision, lower free-form CJK recall), or grams as literal retrieval terms (higher recall, more common-fragment noise). I recommend the latter with at least two distinct gram hits for longer non-alias CJK runs, one exact gram for a two-character query, and exact alias/subject matches admitted independently. One-character CJK should require an exact registered alias/explicit identity or yield insufficient-term coverage. Approve those rules, or prefer strict whole-run verification? Source fields stay separate; no cross-field concatenation or matching of missing-state placeholders.

3. **Catalog alias and subject types.** Existing canonical `subject_ids` are UUID hard filters; catalog reference IDs are strings. Recommend retaining that explicit canonical filter and adding typed derived targets such as `(catalog_id, kind=brand|product, reference_id)`, matched only through selected supported published claims, rather than overloading UUID identity. Questions use all registered workspace catalogs, briefs their pinned catalog; every matched catalog ID/digest is pinned and ambiguous aliases retain all attributable matches. Is that the intended alias-to-`subject_ids` contract, or should the public subject field become a typed union? Alias targets are human configuration, not Creator identity or proof of source association.

4. **Exact `derive_scope` contract and persistence.** Recommend `derive_scope(question|human_brief, catalog_contexts, controls) -> versioned canonical scope + digest + diagnostics`, with mutually exclusive question/brief input, deterministic normalization and no source/model I/O in compilation. Controls retain explicit platform/date/freshness/member/scan constraints. Derive from the original human brief's brand/products, positive literal human criteria and original prose, excluding generated profile additions, exclusion-only criteria as positive terms, unsupported audience/geography inference and model answers. Pin the full compiled scope once in `knowledge_query_results.query_scope`; answer configuration and comparison execution coverage retain its digest/method/catalog context and the query reference. S15 turns can inherit that immutable reference. Is this sufficient pinning, or must the answer/comparison store another full scope snapshot? Exact retry lookup should validate raw input/controls and reopen the first compiled context before consulting current catalogs, so new registrations cannot alter an equal retry. Legacy records retain their original scopes and explicitly unrecorded derivation context; reopening/retrying them must not fabricate new historical terms.

5. **Automatic derivation, overrides and empty scopes.** Derive whenever no explicit text/derived terms/subject target is supplied, even when legacy code passes a non-null blank `QueryScope`. Explicit terms remain deliberate literal input with current constraints; they do not receive hidden model expansion. A direct empty KB/graph browse remains an explicitly bounded recency browse. For generic questions with no meaningful terms, recommend a versioned, diagnosed browse fallback; informative nonmatching terms should return no matches rather than silently browse. Short/unusable CJK gets explicit insufficient-term coverage. Approve the fallback and a small versioned function-word rule, or require empty results for every termless question? This choice affects existing generic-question behavior and fixtures, not only new UI.

6. **Deterministic ranking and matching.** Recommend a versioned ordering of exact derived subject/reference hit first, number of distinct logical derived-term hits second, source capture recency third, then stable observation/derivation/publication keys. Repeated aliases/grams must not inflate the same logical match. Unknown/future capture times rank after known valid captures; publication/reinterpretation time never refreshes source age. Platform/date and explicitly supplied canonical-ID filters stay hard; derived terms/targets use a stated OR predicate and rank possible relevance. Caption text, observed handles and native IDs initially share literal-match weight; alternatives are field weighting or strict AND matching. Approve this rule and tie-break? It is retrieval relevance, not semantic entailment or campaign fitness ranking.

7. **Bounds and continuation.** Propose defaults of 5,000 candidate/metadata-member inspections (configurable to at most 10,000), 1–100 selected members, existing answer cap 20, explicit publication/member counts, and separately reported metadata versus candidate work. Count rejected, duplicate, unpublished, unselected-field and policy-denied candidates rather than hiding them behind `LIMIT`. Require reached bounds to yield `result_limit_reached` and continuation, even when fewer usable results remain. Recommend a source-free validated keyset cursor bound to the original scope digest, workspace/actor, purpose/synthetic mode, ranking/index method, publication-frontier anchor and full last ordering tuple. A new page uses a new request; a retry reopens that page. Later publications cannot enter the pinned frontier; current policy still applies, with stale/incompatible cursors explicitly rejected rather than broadened. Approve these defaults/counting semantics? SQL planner/page I/O is recorded through plans and latency, not falsely claimed to equal a returned-row limit.

8. **Account-centric comparison.** Recommend prioritizing distinct source-backed accounts within the bounded ranked support, then adding bounded evidence per account, so one prolific account cannot fill all 100 source-member slots. A first pass admits one best support bundle per account; remaining slots can add up to three bundles per account. Preserve total member and candidate-account caps, stable platform/namespace/native identities, known-account support and incomplete/metric-only eligibility. Brand/product terms are retrieval interests, not a new requirement that an eligible creator must previously mention the campaign brand; unsupported profile attributes remain unknown. Approve this grouping/round-robin evidence rule, or prefer campaign-owned iterative paging? S12 inherits the selected account/evidence manifest, not a newly invented recommendation score.

9. **Policy, purge and rebuild.** Recommend process plus retention plus the requested output-purpose permission for new indexed selection (display permission for display queries; process-only calls retain their purpose distinction). The spec's process/display/retention wording could instead mean all three for every purpose; which is intended? Existing literal queries can admit non-retained source-only support, so the new rule needs explicit confirmation. Index writes, remaps and purge join ingestion's existing caller transaction. Ordinary revoke/expiry, inherited-source purge and read/rebuild reconciliation must all clear governed terms, including payload-less sources. Recommend permanent index-purge state for withdrawal/retention loss/expiry, with no rebuild resurrection of that observation after a metadata grant is restored; a new eligible observation is new evidence. Approve that tombstone/backfill behavior and ingestion-owned lifecycle fields, without a second caption cache or new acquisition authority?

10. **Reference benchmark and latency budget.** Propose a controlled local PostgreSQL 16 reference budget of p95 at most 2 seconds for end-to-end public query selection/materialization/manifest commit on 1,000 posts across 200 publications, excluding fixture construction and model/provider I/O. This is a proposed budget, not a result. Build a rerunnable harness with five warmups and at least 20 fresh-request measurements per query category, separate cold results, p50/p95/max and failures/work/output counts. Include rare old-brand KO/JA aliases, common high-hit terms, exact subjects, no matches, prolific accounts, unknown capture time and withdrawn/unpublished negatives. Compare alternatives with equivalent semantics/configuration and alternating runs; record machine/load, DB version, index size, plans and the actual limiter. Query-result retry cache hits are measured separately. Enforce deterministic work bounds in ordinary tests; use the controlled reference run for the latency acceptance rather than a flaky shared-host CI stopwatch. Approve the budget/method? A missed budget is reported and fixed or returned for decision, never silently raised.

11. **Installed CLI adoption.** The HTTP question and current-comparison routes exist, but the CLI currently offers only literal search and frozen `prepare-comparison`. Recommend adding minimal `ask-knowledge` and `prepare-current-comparison` commands using the existing trusted composition, actor, model/admission and public-owner rules, while preserving frozen comparison commands. Both default to deterministic derivation and expose the pinned scope/bounds; no provider is enabled by adding a command. Is that the intended S07-A06 CLI obligation, or should the scope be narrower? The legacy forms must adopt derivation without requiring an extra text field.

## Planned approach

After approval, settle the tokenizer, typed scope, ranking and work/cursor contract first; implement the ingestion-owned governed index and idempotent lifecycle migration behind a bounded caller-transaction port. Keep source values with ingestion and exact newest-publication selection/manifests with knowledge. Add the pure scope compiler and ranked selection, then wire automatic question, human-brief comparison and graph seed scope through their installed forms and approved CLI paths. Preserve existing claim-before-model I/O, source/cost guards, immutable history and request conflicts. Build the public-operation 1,000-post fixture and rerunnable benchmark early enough to validate the mechanism and budget, then complete negative policy/cursor/rebuild/retry tests, docs/ADR/ERD updates, sequential focused checks and the full shared check before committing evidence.

## Throughput checkpoint

- Blocking first steps. Wait for the coordinator's plan-gate decisions and any quota hold before application changes, tests or benchmarks.
- Independent workstreams. A narrow read-only ingestion inspection supplied lifecycle facts; this implementor remains the sole application writer. The coordinator owns independent review/validation.
- Shared mutable state. Keep index changes on existing ingestion/task connections, isolate immutable query pages/manifests and run PostgreSQL test commands sequentially.
- Smallest safe decomposition. Verify index/lifecycle, query/scope, then callers/benchmark in coherent units. Avoid a general search service, semantic ranker, graph database or new runtime subsystem.

## Technical references and evidence limits

The reference environment uses `postgres:16` in `compose.yaml`. PostgreSQL 16 documents core GIN array containment/overlap operators in [built-in GIN operator classes](https://www.postgresql.org/docs/16/gin-builtin-opclasses.html). Its [pg_trgm documentation](https://www.postgresql.org/docs/16/pgtrgm.html) describes trigram indexing and its word-character handling. Its [parser documentation](https://www.postgresql.org/docs/16/textsearch-parsers.html) describes the one built-in default parser; these pages do not establish fixture performance or KO/JA retrieval quality. The spec itself requires explicit KO/JA normalization/gram decisions.

`Benchmark Checklist` shaped the plan to verify useful outputs, actual timed work, comparable configurations and variation before choosing from measured results. No benchmark number or performance verdict exists yet. Read-only source findings are observations; the recommended design choices remain subject to approval.

## Decisions

The coordinator gave explicit GO for Phase 2 after the quota reset. Rechecked HEAD `8c91730`; tracked product state equals `27c7161` and only older untracked logs plus this issue were present. The binding decision supersedes the open questions above and has no escalated item. Refined acceptance criteria above incorporate all constraints.

### Binding S07 plan-gate decisions

Reviewed the [questions](S07-plan-gate-question.md), [S07 spec](../../../implementation-roadmap/specs/07-pilot-scale-retrieval.md), issue, ingestion/support/query/assistant/comparison/graph paths, knowledge/ERD/interface requirements and cited traceability. Earlier gates and ADRs 0001/0002/0017 remain binding, including S06 successor selection before filters.
These are implementation decisions for the local pilot, inherited by S12/S15/S17. No index performance, retrieval quality, or benchmark result is asserted by this review.

#### 1. Index mechanism and ownership

DECISION: approve with constraints; start with ingestion-owned, versioned deduplicated `text[]` terms and core GIN array indexing, using a bounded knowledge-owned publication eligibility window.
This keeps exact published membership with knowledge and governed source/index writes with ingestion, without requiring a new service or extension.

- Knowledge supplies exact newest-current-publication assertion restrictions through a public caller-transaction port. Ingestion returns source-free matched IDs/subjects/logical scores/work metadata; it reads no knowledge SQL. Unpublished or unselected fields cannot establish relevance, including another field on the same observation.
- The eligibility window must extend beyond the old 100-publication slice, report its own work/anchor, and continue beyond its boundary. Rank within the inspected window explicitly; do not claim global ranking or complete recall over unvisited windows. Preserve bounded metric/native-identity support paths where no text assertion exists.
- Compare one correctly configured alternative on the same fixture and semantics before finalizing the ADR. Keep alternatives as isolated benchmark implementations, not two production stacks. Bound term generation/storage and disclose unsupported/limited indexing instead of silently dropping searchable content while reporting completeness.

#### 2. Normalization and CJK matching

DECISION: approve with constraints; use versioned NFKC followed by Unicode casefold, letter/number tokenization, and adjacent Han/Kana/Hangul bigrams as literal candidate-retrieval terms.
Gram overlap indicates possible relevance, never a verified full phrase, entity association, or semantic answer.

- Pin Unicode/script segmentation and normalization versions; use the same pure function for index and scope. Deduplicate terms without joining fields or including missing-state placeholders. Preserve original source text and Unicode interpretation spans unchanged.
- A longer non-alias CJK run requires two distinct matching grams in one selected source field. A two-character run needs its exact gram; a longer run with only one distinct gram must pass exact normalized whole-run verification instead. One-character CJK needs an exact registered alias/explicit identity, otherwise report insufficient terms.
- Exact typed alias/subject matches qualify independently. Count a qualifying logical run once, not once per gram/occurrence/field. No transliteration, stemming, morphology, or model expansion. Include full-width/decomposed/emoji, repeated-gram, mixed-script, and common-fragment negatives.

#### 3. Catalog references and canonical subjects

DECISION: approve; keep canonical UUID `subject_ids` as explicit hard filters and add separate typed `derived_targets=(catalog_id, kind, reference_id)` interests.
Catalog reference IDs are attributable human configuration and cannot masquerade as canonical source identities.

- Questions use pinned registered workspace catalog contexts; briefs use their exact catalog. Pin all matching catalog IDs/digests and preserve ambiguous alias targets rather than choosing an invented equivalence.
- A typed target matches only a selected currently supported published interpretation from the chosen successor. An alias in the question alone is not source association, and an older publication's claim cannot be borrowed. Empty/missing catalog context remains explicit.

#### 4. Scope derivation, persistence, and exact retry

DECISION: approve with constraints; `derive_scope(question|human_brief, catalog_contexts, controls)` is a pure deterministic compiler with exactly one human input variant.
One immutable full scope in the query record, referenced by answers/comparisons, is sufficient; duplicating the entire scope is unnecessary.

- Preserve explicit platform/date/freshness/member/work controls. Use original human brand/product references, positive literal criteria and prose; exclude generated profile terms, exclusion-only criteria as positive interests, prior model answers, and inferred audience/geography. Assessment still applies its selected criteria independently.
- Pin compiler/normalization/ranking versions, typed targets, logical terms, diagnostics, catalog contexts, digest, and selection mode in `query_scope`; answer configuration/comparison coverage retain digest/method/context and the exact query reference. S15 inherits that reference.
- Lock/reopen the request before consulting current catalogs. Compare original raw input and explicit controls, then reuse the original compiled context/order/support, including after interruption. Commit the scope/query/answer or comparison claim coherently before model I/O. Legacy records keep original scopes and explicitly unrecorded derivation context.

#### 5. Automatic derivation, explicit terms, and empty inputs

DECISION: approve with constraints; derive in question/brief paths whenever no explicit terms/targets exist, including a non-null blank `QueryScope`.
A diagnosed generic-question browse fallback preserves bounded existing behavior without turning an informative failed search into unrelated results.

- Pin a small multilingual function-word rule/version without discarding exact registered alias targets. Genuinely termless generic questions may use explicit `browse` mode with a reason and the same hard constraints/bounds. Informative nonmatches return no matches; insufficient short CJK returns insufficient-term coverage, not automatic browse.
- Explicit terms remain deliberate literal input with the shared normalization and no hidden expansion. Direct empty KB/graph browsing remains bounded recency browse. Prose or browse fallback cannot override exclusions, filters, approval, spending, or source scope.

#### 6. Matching and deterministic retrieval order

DECISION: approve with constraints; order by exact typed reference/subject hit, distinct logical-term hit count, valid source capture recency, then stable observation/derivation/publication keys.
This is retrieval ordering, separate from campaign fitness, source verification, or semantic entailment.

- Use the stated OR of derived interests, with explicit canonical UUID/platform/date filters remaining hard. Synonymous aliases of one target and repeated grams/occurrences cannot inflate a logical hit. Selected observed captions/handles/native IDs start with equal literal weight; no implicit field-weight tuning.
- Rank unknown/future capture times after known valid captures and retain their uncertainty. Publication/reinterpretation/index rebuild time never renews source age. Document exact sort directions, nil handling, match predicate, and stable tie-break versions; apply S06 successor choice before all relevance filters.

#### 7. Work/member bounds and continuation

DECISION: approve with constraints; default total per-page application inspection budget is 5,000, configurable within `1..10,000`, with selected members `1..100` and answer cap 20.
Separately report metadata and candidate inspections, whose sum consumes that budget; selected-member and materialization limits do not excuse rejected work.

- Count duplicate, denied, unpublished, superseded, nonmatching and unselected-field candidates actually inspected. Report publication/member/materialization/account counts and stop at the bounds; a reached bound yields `result_limit_reached` and a progressing continuation even if fewer usable members were found. SQL planner/index I/O is not falsely bounded by returned rows; inspect plans/latency separately.
- Bind a validated opaque cursor to the compiled scope/digest, workspace/actor, purpose/synthetic mode, selection/ranking/index versions, actual committed publication frontier, and complete window/keyset position. Later publications, including late commits with older timestamps, must not enter that frontier; a timestamp/UUID cutoff alone is insufficient without proof.
- Put no source timestamp, excerpt, or derived source value in a purportedly source-free token. Resolve ordering through permitted owner-side page references/validated state; encoding raw values does not remove their lifecycle obligations. No generic cursor service is needed.
- A new page has a new request identity; equal retries reopen that page. Count rejected trailing hits so continuation advances. Reject tampered, foreign, incompatible or unusable cursors explicitly; current policy can withhold support but cannot substitute new historical members or silently broaden a page.

#### 8. Account-centric comparison selection

DECISION: approve with constraints; admit one best supported bundle per distinct account before adding round-robin evidence up to three bundles per account.
The total member cap and a candidate-account cap of 100 still apply; a prolific account must not crowd out a relevant old account.

- Group only by supported platform/namespace/native identity using public account-support projections. Preserve known-account seeds and incomplete/metric-only eligibility; no caption, fee, profile completeness, or prior brand mention becomes a new admission requirement.
- In comparison selection, brand/term matches prioritize support rather than hard-excluding every nonmatching account. Permit bounded lower-priority eligible support after matches, subject to explicit platform/date and actual campaign rules; keep informative question/graph matching behavior distinct and pin this account-selection mode.
- Report distinct accounts considered/selected, per-account evidence limits, unresolved associations and truncation. S12 receives the exact account/evidence manifest; it does not inherit a fabricated recommendation score. Keep grouping in query/account-support composition, not a new campaign paging loop.

#### 9. Purpose permissions, purge, and rebuild

DECISION: approve with constraints; new indexed selection requires process plus retention plus the requested output-purpose permission, rather than display permission for every process-only operation.
The index is a retained derived copy, while existing purpose-aware historical reads retain their separate authority and must not be silently reinterpreted.

- Display searches require process/display/retention; process-only searches require process/retention. Recheck indexed eligibility at materialization/manifest commit and dependent dispatch/finalization, alongside consumer full-input guards. Non-retained source-only support cannot enter the new index; document this stricter contract without erasing valid legacy pinned-read distinctions.
- Write/remap/backfill/reconcile/purge through ingestion-owned public operations on the existing caller transaction and locks. Cover ordinary and inherited revoke/expiry/retention loss, including payload-less observations. Index terms and lifecycle metadata are governed copies, not a second caption store.
- Withdrawal/retention loss/expiry permanently tombstones that observation's index content. Restoration, remapping, retry, or rebuild cannot repopulate it; a genuinely new eligible observation is separate evidence. Process/display restriction alone filters use according to purpose, without inventing broader retention loss. Backfill only eligible untombstoned support and test concurrent lifecycle changes.

#### 10. Reference benchmark and latency budget

DECISION: approve with constraints; adopt p95 at most 2 seconds for the proposed controlled local PostgreSQL 16 reference query, not as an already measured result or universal SLA.
The benchmark must establish useful correct retrieval and bounded actual work, rather than cached retry speed.

- Use at least 1,000 publicly ingested/published posts across 200 publications, five warmups and at least 20 fresh-request samples per category. Time the complete public selection/materialization/manifest commit; exclude fixture construction and model/provider I/O. Report cold observations, p50/p95/max, errors, work counts and output checks separately.
- Include old KO/JA/Latin targets, common terms, exact targets, no matches, prolific accounts, unknown dates, and withdrawn/unpublished negatives. Compare one alternative with equivalent semantics/bounds and alternating runs; record hardware/load, DB/version/configuration, plans, index size, and the measured limiter. Separate retry-cache measurements and do not hide failures from acceptance.
- Ordinary tests enforce deterministic bounds/correctness; the controlled reference run supplies latency evidence. A miss needs a fix or an explicit returned decision, never a silently raised budget or a flaky CI stopwatch. No database tests or benchmarks are run by this plan review.

#### 11. Installed CLI and caller adoption

DECISION: approve with constraints; add minimal `ask-knowledge` and `prepare-current-comparison` commands over the existing trusted composition and public owners.
These satisfy the specified CLI paths without replacing frozen comparison operations or introducing research authority.

- Both use explicit request identities, automatic deterministic derivation by default, and readable pinned scope/bounds. Preserve human/automation attribution, model/cost guards, synthetic opt-in, saved brief identity and frozen commands. Missing configuration stays unavailable; adding commands enables no provider, approval, or acquisition.
- Adopt derivation in existing question/current-comparison forms without requiring an extra text field, and route graph seeds through the same selection port. Keep S04 envelope/translation/coverage contracts and document S12/S15/S17 integration; no new screen or consumer reducer is needed.

#### Acceptance coverage and completion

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


## Completion

Resolved S07-A01 through S07-A06 under the binding plan gate. Implementation commits: `b215a48` (index/compiler/window/cursor/callers/docs), `b677363` (legacy purpose guard and validator fixtures), `0e81295` (source-only publication/index distinction), `7ebc764` (scope/Unicode/nominated-read boundaries and source-recency fixtures), and `5bf253f` (final controlled benchmark evidence).

Final required verification at `5bf253f258a6b63747b11c472df68768dd35713b`: `uv run --locked python tools/check.py` exited 0 — **1177 passed in 829.61s, 49 Node tests passed**, plus correctness lint, documentation/ERD/symlink and catalog checks. The final benchmark ran sequentially before this check: 1,000 published posts / 200 publications, five warmups and twenty fresh samples per ten categories per backend, all 400 measured requests passed, maximum GIN p95 **0.292s ≤2s**; source capture ordering, exact support, policy negatives and total 2,000 inspections/page checked. No GIN speed advantage is claimed; SQL execute/wait round trips were the measured limiter.

[Full report and criteria→tests map](../implementor/S07-r0-report.md), [full shared log](../implementor/S07-shared-check-verified.log), [own exit record](../implementor/S07-shared-check-verified.json), [final benchmark samples/plans/profile](../implementor/S07-reference-final.json). Focused boundary cohort: 150 passed; Unicode subset: 14 passed; consumer/legacy correction cohort: 76 passed. Earlier failed/blocked test attempts and exact corrections remain in the report; no test assertion or production guard was weakened. App/source code stayed frozen throughout the final shared run. Local commits only; no push or external provider execution. Human language/usefulness acceptance and global/production-scale recall remain outside this ticket.


Correction round 1 resolved accepted findings S07-R1-F1 through F4. Commits `9415498`, `a8e013c` and `325c200` reproduce and correct combined subject/literal matching, source-publication windows before account admission, bounded compiler output and boundary-aware alias removal. F5 remains unchanged by instruction.

Own final `uv run --locked python tools/check.py` at `325c20062fff96694964b6829e72c22cce7753d2` exited 0. **1200 Python tests passed in 856.14s and all 49 Node tests passed**, with lint, documentation/ERD/symlink and catalog checks. Focused verification passed 174 tests in 99.79s and consumer verification passed 153 tests in 123.09s. All database checks ran sequentially. The unchanged benchmark rerun passed all 400 measured requests, with maximum GIN p95 **0.279s ≤2s** on the controlled local reference. No speedup or production SLA is claimed.

[Correction report and finding-to-test map](../implementor/S07-r1-fix-report.md), [shared log](../implementor/S07-r1-shared-check.log), [own exit record](../implementor/S07-r1-shared-check.json), [benchmark samples/plans/profile](../implementor/S07-r1-benchmark.json). Product files remained unchanged throughout the full shared run. Final report/logs/Completion are committed separately. No push or provider execution. Review round 2 remains the coordinator's next step.

### Correction round 2 verification

Resolved the explicit automatic-matching amendment (b), accepted S07-R2-F2/F3/D1 and modified D2. Commits `28a7844` (regressions), `4bb5cd3` (implementation/owner contracts) and `cb28253` (reference benchmark/ADR) preserve explicit broad matching and old pinned retries, version new automatic projection, correct original human exclusion spans and typed references, retain graph seed compiler pins with final literal entity filtering, and align bound copy. No index terms/version/schema/migration or production rebuild change.

Own final `uv run --locked python tools/check.py` at `cb28253b43ed24cb0753a986fc31e31533ffd4f0` exited 0. **1230 Python tests passed in 1007.39s, with 49 Node tests and static/documentation checks passing**. Focused verification passed 204 tests in 125.45s; the final correction cohort passed 30 in 7.78s; consumer/alert checks passed 182 in 173.99s. Every database process ran sequentially. The unchanged reference harness passed all 400 measured requests and exact support/order/work checks, with maximum GIN p95 **0.362s ≤2s**. No causal speedup or production SLA is claimed.

[Correction report and item-to-test map](../implementor/S07-r2-fix-report.md), [shared log](../implementor/S07-r2-shared-check.log), [own exit record](../implementor/S07-r2-shared-check.json), [benchmark samples/plans/profile](../implementor/S07-r2-benchmark.json). Product files stayed frozen during the full check; the final report/logs/Completion commit is evidence only. No push, provider execution or browser automation. Human usefulness/language validation remains separate. Final review round 3 is the coordinator's next step.

### Correction round 3 verification

Resolved narrowed S07-R3-F1 and V1 in the human-authorized extra round. `d4070d5` records failing ordinary regressions; `f018289` changes the shared alias span guard and current compiler contracts to v4; `af7fadf` preserves focused evidence. Non-CJK Unicode alphanumeric edges reject adjacent non-CJK alphanumerics while allowing CJK transitions. Multi-character CJK aliases, one-character safeguards, whole-span literal exclusions and old pinned query/answer/cursor retries remain intact. No index/ranking/profile/function-word version, schema or rebuild change.

Own before/after regression command returned **15 failed, 3 passed in 1.96s**, then **18 passed in 2.06s**. Focused verification passed **222 tests in 133.18s**. The only full `uv run --locked python tools/check.py`, at `af7fadf886c1544758d719e11443ecefea1ddb78`, exited 0 with **1248 Python tests passed in 1027.85s and 49 Node tests passed**, plus static/documentation checks. All database runs were sequential; product files stayed frozen during the shared check. The dispatch waived a benchmark for this scope-only change; none was rerun.

[Correction report and finding-to-proof map](../implementor/S07-r3-fix-report.md), [before](../implementor/S07-r3-before.log), [after](../implementor/S07-r3-after.log), [focused](../implementor/S07-r3-focused.log), [shared log](../implementor/S07-r3-shared-check.log), [own exit record](../implementor/S07-r3-shared-check.json). Final report/logs/Completion are evidence only. No push or external provider/browser execution. Human language/usefulness remains separate; the coordinator owns the next disposition.

## Correction round 1

Accepted findings F1-F4 only, per `../reviews/S07-r1-validation.md`. F5 is rejected and unchanged. Product state remains d410245/5bf253f; fd9ec01 adds coordinator scratch only.

Plan: reproduce public subject/interests, publication-window crowding, bounded compiler overflow and alias-fragment behavior; fix each owner boundary; verify the same public surfaces, consumer regressions, reference benchmark and full shared check sequentially; commit and update Completion. The approved interface adds optional inclusive publication date controls to QueryScope and a source-free publication-window predicate to ingestion features. Default absent controls serialize exactly as before. Compiler v2 bounds generated interests with pinned diagnostics and retains ambiguous alias groups atomically. No architecture alternatives, provider execution, remote PR or F5 change is authorized.


## Correction round 2

Task `task_ba0767f6471a`, dispatch `ctx_14186b6986df`, implementor terminal `term_caecc7d0-9f7e-42cf-a43b-84032433ecea`. Read the binding round-2 validation and product-owner automatic matching clarification. HEAD `6e34ad5`; product diff since `325c200` is empty and tracked tree is clean. PostgreSQL 16.15 is reachable through the configured local port 6543 after reboot.

Plan and throughput checkpoint: land failing public/compiler regressions, then one focused implementation unit for the ingestion-owned automatic matching profile, compiler exclusion spans, graph seed pins and bound copy. Preserve broad explicit/profile-less matching and default scope serialization, old request reopening and profile-bound cursor context. No index version, terms, migration or rebuild change. Use the exact human catalog to resolve excluded typed targets before positive alias extraction; retain account-mode lower-priority eligibility and the final graph literal entity predicate. Run focused and consumer checks sequentially, then the existing reference benchmark, then one full shared check to completion. Save command/log/result evidence, commit locally and resolve Completion after verification. The sole application writer is this worker; the helper is read-only. Prescribed corrections make competing architecture prototypes unnecessary, and remote PR/push is outside this dispatch.


## Correction round 3

Task `task_479dfafe3c65`, dispatch `ctx_02220b158b4c`. Human-authorized extra round, scoped to narrowed S07-R3-F1 and V1. HEAD `2ca59ea`; product state remains `cb28253`. Coordinator-owned orchestration-state.md is modified and remains unstaged. Plan: commit ordinary failing alias/exclusion/public-retrieval regressions, replace ASCII/Unicode-word guards with independent non-CJK Unicode alphanumeric edge checks, bump new compiler derivations to v4 and update three existing contracts. Preserve literal exclusions, CJK aliases, old contexts/retries/cursors and every index/profile/ranking version. Run focused tests sequentially and one full shared check; no benchmark rerun. The explicit minimal scope and critical shared quota rule out additional agents or architecture work.
