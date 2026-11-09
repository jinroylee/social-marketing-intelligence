# S07 review handoff — round 4 (extra round authorized by the product owner)

Prepared by the orchestrator. It contains only what the specification requires, what changed and what evidence exists. Verify everything yourself.

## Scope under review

- Specification: [`implementation-roadmap/specs/07-pilot-scale-retrieval.md`](../../../implementation-roadmap/specs/07-pilot-scale-retrieval.md).
- Branch `integration/pilot-roadmap`, commit range `9677c42..074b901`. Review the **cumulative** S07 implementation, not only the latest commits.
  - Product commits: `b215a48` (feature), `b677363` (fix), `0e81295` (test), `7ebc764` (fix), `5bf253f` (ADR update plus benchmark records), `9415498` (test), `a8e013c` (fix), `325c200` (ADR update plus benchmark records), `28a7844` (test), `4bb5cd3` (fix), `cb28253` (ADR update plus benchmark records), `d4070d5` (test), `f018289` (fix).
  - `d410245`, `b30b540`, `a85c552`, `af7fadf` and `074b901` are evidence-record commits that touch `.scratch/` only. All other commits in the range are orchestrator commits that touch `.scratch/` only.
  - The product state at `9677c42` equals completed S06 (`27c7161`).
- Review the product diff with `git diff 9677c42..074b901 -- . ':!.scratch'`. Paths under `.scratch/` are tracking artifacts and out of scope, except the evidence copies listed below.

## Acceptance criteria

These are the spec's S07-A01..A06, refined before implementation. A refinement may only make a criterion stricter.

1. **S07-A01:** on at least 1,000 publicly ingested and published posts across 200 publications, the installed question path with no explicit terms retrieves a brand that appears only in old publications.
   - The exact query scope is pinned: compiler, normalization, Unicode and ranking versions; catalog digests; typed targets; logical terms; mode; diagnostics.
   - Coverage includes NFKC, full-width, decomposed, emoji and mixed-script input; the CJK two-gram, whole-run and one-character rules; alias ambiguity; and repeated-gram and common-fragment negatives.
   - Relevance is established only by the current exact published membership. Unselected or unpublished fields and older successor claims cannot contribute. No model-generated retrieval terms.
2. **S07-A02:** the public current comparison includes the old eligible account despite a competitor with more than 100 posts.
   - Selection takes one best bundle per distinct supported account, then round-robin evidence up to three per account. Total members ≤ 100 and accounts ≤ 100.
   - Explicit UUID, platform and date constraints stay strict. Known, incomplete and metric-only eligibility is kept, and nonmatching accounts remain eligible at lower priority. Brand interests prioritize; they do not add an admission rule.
   - Coverage reports actual account, unresolved, materialization and inspection bounds. Retrieval rank stays separate from campaign fitness.
3. **S07-A03:** indexed selection requires process + retain + requested-purpose permission.
   - Physical index purge and a permanent observation tombstone are proven after ordinary and inherited revoke, expiry or retention loss, including payload-less inputs, remaps, rebuilds, migration and races.
   - Process or display denial alone filters use without tombstoning.
   - Restored permissions, retries, remaps and rebuilds cannot resurrect purged content.
   - Historical records keep their original membership and purpose-aware reads, with governed tombstones and no substituted support.
4. **S07-A04:** the default per-page inspection budget (metadata + candidate) is 5,000, configurable within 1..10,000. Selected members are 1..100; answers ≤ 20.
   - Rejected, duplicate, unpublished, superseded, nonmatching, unselected-field and denied work is counted. Both components are reported, together with publication, member, materialization and account counts.
   - A reached work or result bound yields `result_limit_reached` and a progressing continuation, never completeness. Ranking applies only within the inspected eligibility window.
   - The controlled reference benchmark over public queries meets p95 ≤ 2 s, with ≥ 1,000 posts / 200 publications, five warmups, ≥ 20 fresh requests per category, cold/p50/p95/max/error/work/output evidence, and one equivalent, correctly configured alternative in alternating runs.
   - Plans, index size, environment and limiter are recorded. Fixture creation and provider/model I/O are excluded; query, materialization and manifest work are included.
5. **S07-A05:** exact actor/workspace/request retries reopen the original compiled context, order and support, without new derivation or dispatch. This holds after new catalogs, publications, rebuilds or interruption. Changed raw input or controls conflict.
   - Pages have distinct request IDs.
   - Opaque cursors are validated for context, privacy, tampering, purpose/mode/version and a full progressing position.
   - Pages are frozen to an actual committed publication frontier that excludes later commits, even those with older timestamps.
   - Tokens contain no source timestamps, text or derived values.
   - Current policy can withhold pinned support but cannot replace historical members. Legacy records keep their old scopes and unrecorded derivation context.
6. **S07-A06:** a pure `derive_scope(question | original_human_brief, catalogs, controls)` is wired into:
   - the question form, including a blank non-null scope;
   - the default current-comparison form;
   - the new minimal `ask-knowledge` and `prepare-current-comparison` CLI commands;
   - graph seeds.

   Behaviour:
   - Explicit terms keep literal intent. Generic termless browse is diagnosed, informative nonmatches stay empty, and an insufficient one-character CJK query does not silently browse.
   - Generated criteria or answers, exclusion-only positive interests and inferred audience/geography are excluded from derivation.
   - The query scope is authoritative. The answer configuration and comparison coverage pin the digest, method, context and query reference.

   Documentation: the ADR, owner docs/instructions, architecture and ERD record the measured mechanism, the exact matching/rank/nil/tie rules, bounds, cursors, policies and the S12/S15/S17 contract.

   Checks: focused, benchmark and complete shared checks run sequentially with simulated I/O, and genuine failures are preserved.

## Product-owner constraints in force

These were decided before implementation, or clarified after an earlier review round, and are binding refinements.

**Index mechanism and ownership**
- Ingestion owns versioned, deduplicated `text[]` term arrays with core GIN array indexing. Knowledge owns a bounded publication eligibility window.
- Knowledge supplies the exact newest-current-publication assertion restrictions through a public port that uses the caller's transaction. Ingestion returns source-free matched IDs, subjects, logical scores and work metadata, and reads no knowledge SQL.
- Unpublished or unselected fields cannot establish relevance, including another field on the same observation.
- The eligibility window extends beyond the old 100-publication slice, reports its own work and anchor, and continues past its boundary. Ranking is explicitly within the inspected window; there is no claim of global ranking or complete recall over unvisited windows.
- Bounded metric and native-identity support paths are preserved where no text assertion exists.
- One correctly configured alternative is compared on the same fixture and semantics, as an isolated benchmark implementation. There are not two production stacks.
- Term generation and storage are bounded. Unsupported or limited indexing is disclosed, not silently dropped while completeness is reported.

**Normalization and CJK matching**
- Versioned NFKC, then Unicode casefold, then letter/number tokenization, plus adjacent Han/Kana/Hangul bigrams, as literal candidate-retrieval terms. A gram overlap is never a verified phrase, entity association or semantic answer.
- Unicode and script-segmentation versions are pinned. The same pure function serves the index and the scope.
- Terms are deduplicated without joining fields or including missing-state placeholders. Original source text and Unicode interpretation spans are unchanged.
- CJK run rules:
  - A longer non-alias CJK run needs two distinct matching grams in one selected source field.
  - A two-character run needs its exact gram.
  - A longer run with only one distinct gram must pass exact normalized whole-run verification.
  - A one-character run needs an exact registered alias or explicit identity; otherwise insufficient terms are reported.
- Exact typed alias/subject matches qualify independently. A qualifying logical run counts once, not once per gram, occurrence or field.
- Alias text is removed from prose with the same boundary semantics used to detect it; removal never leaves a fragment of another word as a new term.
- Alias edge rule: a non-CJK Unicode alphanumeric alias edge (Latin, digit or accented Latin) is rejected only when its immediate neighbour is also a non-CJK alphanumeric character. A transition between CJK and non-CJK script is a valid edge, so `Asterの新作`, `Aster는` and `쿠션Aster` match, while `Aster` inside `asterisk` and `Café` inside `caféine` do not. Each edge is checked independently, including mixed-script aliases. Multi-character CJK alias matching (for example `アスターの新作`), the one-character CJK safeguard and the whole-span literal-exclusion rule are unchanged. Positive alias detection and catalog-resolved exclusion masking use the same spans.
- A small, pinned function-word rule covers negation/connective words such as `but`, `not` and `exclude`. Registered aliases are recognized before residual function-word removal. There is no general negated-clause parser.
- No transliteration, stemming, morphology or model expansion.

**Catalog references and canonical subjects**
- Canonical UUID `subject_ids` remain explicit hard filters. Separate typed `derived_targets = (catalog_id, kind, reference_id)` are interests.
- Questions use the pinned registered workspace catalog contexts; briefs use their exact catalog. All matching catalog IDs and digests are pinned, and ambiguous alias targets are preserved.
- A typed target matches only a selected, currently supported published interpretation from the chosen successor. An alias in the question alone is not source association, and an older publication's claim cannot be borrowed.
- Empty or missing catalog context remains explicit.

**Scope derivation, persistence and exact retry**
- `derive_scope` is a pure deterministic compiler with exactly one human input variant.
- Explicit platform/date/freshness/member/work controls are preserved.
- Generated output from valid human input is bounded deterministically (terms, run length, targets) with pinned diagnostics and limited-recall disclosure. Valid human questions and saved briefs are never rejected because their derived scope is large. If limiting removes every informative interest, the outcome is an explicit limited/insufficient result, not a silent browse. Ambiguous alias targets are never silently narrowed to one target. Explicit-control validation keeps its own bounds.
- Derivation uses the original human brand/product references, positive literal criteria and prose. It excludes generated profile terms, exclusion-only criteria as positive interests, prior model answers and inferred audience/geography.
- Brief exclusions:
  - Literal exclusion values are masked only over complete normalized runs/spans, never by substring.
  - Excluded brand/product/topic references resolve in the brief's exact pinned catalog and kind, through IDs, names and aliases. Their complete matched spans are masked before positive alias targets and residual terms are collected, so a shorter alias inside an excluded span cannot return as a positive interest.
  - Excluded targets are not reintroduced as direct targets. Positive text outside those spans survives. Campaign assessment and account-mode admission are unchanged.
- `query_scope` pins compiler, normalization and ranking versions, typed targets, logical terms, diagnostics, catalog contexts, digest and selection mode. Answer configuration and comparison coverage keep the digest, method, context and exact query reference.
- The request is locked/reopened before current catalogs are consulted. Original raw input and explicit controls are compared, and the original compiled context/order/support are reused, including after interruption.
- Scope, query and answer/comparison claim commit coherently before model I/O.
- Legacy records keep their original scopes and explicitly unrecorded derivation context.

**Automatic derivation, explicit terms and empty inputs**
- Question and brief paths derive whenever no explicit terms or targets exist, including a non-null blank `QueryScope`.
- A small, pinned multilingual function-word rule does not discard exact registered alias targets.
- Termless generic questions may use explicit `browse` mode with a reason and the same hard constraints and bounds. Informative nonmatches return no matches. Insufficient short CJK returns insufficient-term coverage, not automatic browse.
- Explicit terms are literal input with the shared normalization and no hidden expansion.
- Direct empty KB/graph browsing remains bounded recency browse. Neither prose nor browse fallback overrides exclusions, filters, approval, spending or source scope.

**Matching and deterministic order**
- Order: exact typed reference/subject hit; distinct logical-term hit count; valid source capture recency; then stable observation/derivation/publication keys.
- **Automatic matching profile.** For newly automatically compiled question, brief and graph scopes, derived logical hits are verified only against:
  - observed scalar strings in the fields `caption`, `title`, `description`, `handle`, `nickname`, `display_name` and `biography`;
  - the native ID of each selected supported entity, including metric-only identity support;
  - for an observed typed ExternalKey value such as `author_account`, only its validated `native_id`, never its `platform`, `namespace` or `kind`.
- Other objects, lists, numbers, booleans, metric values, arbitrary fields, dedicated URL/link fields (`url`, `post_url`, `profile_url`) and date/time fields (`published_at`) do not supply automatic relevance. A year or URL-looking string written inside an allowlisted prose field, or a real native ID containing such tokens, remains text. This is field-aware projection, not string-pattern censorship; platform names, years and URL tokens are not added to stop words as a substitute.
- The projection applies before derived logical hits are verified and before ranking counts and matched assertion IDs are computed, using only the chosen publication's exact selected support. Typed target matches still require selected supported claims. Account-mode eligibility and hard platform/date/identity controls are unchanged.
- The explicit `text` path and deliberately supplied literal interests without automatic compilation keep the documented broad selected-value domain. Automatic scopes are distinguished by their pinned compiler/matching profile, which is included in digest and context.
- The broad GIN terms remain a valid superset accelerator: no term-index change, `INDEX_VERSION` bump, migration or rebuild for this rule. Ingestion owns the field-aware verification port, and knowledge passes the pinned profile without foreign-owner SQL.
- Old pinned scopes, result order, manifests and exact retries are unchanged. A new deliberate request uses the new profile. Continuations keep their recorded profile or fail explicitly as incompatible. A structural index hit rejected by verification still counts as inspected work and cannot cause fallback to unrelated source facts.
- Derived interests are ORed. Explicit canonical UUID, platform and date filters stay hard.
- A canonical UUID `subject_ids` filter narrows; it does not replace explicit text or logical-term interests. With explicit literal interests present, a member must also have a qualifying literal/logical/typed-target hit. Subject-only browse and the subject rank bonus remain.
- Synonymous aliases of one target and repeated grams/occurrences cannot inflate a logical hit. Selected observed captions, handles and native IDs have equal literal weight.
- Unknown or future capture times rank after known valid captures, with their uncertainty kept. Publication, reinterpretation and index rebuild time never renew source age.
- Exact sort directions, nil handling, match predicate and stable tie-break versions are documented. S06 successor choice applies before all relevance filters.

**Work/member bounds and continuation**
- Bounds: total per-page inspection budget 5,000 by default, configurable 1..10,000; selected members 1..100; answer cap 20.
- Metadata and candidate inspections are reported separately, and their sum consumes the budget. The selected-member and materialization limits do not excuse rejected work.
- A reached bound yields `result_limit_reached` and a progressing continuation, even when fewer usable members were found. Rejected trailing hits are counted so continuation advances.
- The validated opaque cursor binds:
  - the compiled scope/digest;
  - workspace/actor;
  - purpose and synthetic mode;
  - selection/ranking/index versions;
  - the actual committed publication frontier;
  - the complete window/keyset position.
- Later publications, including late commits with older timestamps, must not enter that frontier. A timestamp/UUID cutoff alone is insufficient without proof.
- Tokens hold no source timestamp, excerpt or derived source value. No generic cursor service.
- A new page has a new request identity, and equal retries reopen that page. Tampered, foreign, incompatible or unusable cursors are rejected explicitly.
- Current policy can withhold support but cannot substitute new historical members or silently broaden a page.

**Account-centric comparison selection**
- One best supported bundle per distinct account is admitted first, then round-robin evidence up to three bundles per account. The total member cap and a candidate-account cap of 100 apply.
- Grouping uses only supported platform/namespace/native identity, through public account-support projections.
- Known-account seeds and incomplete/metric-only eligibility are preserved. No caption, fee, profile completeness or prior brand mention becomes a new admission requirement.
- A brief's source-publication date window (inclusive endpoints; unknown dates excluded when a window is set) is a hard eligibility predicate applied during bounded selection, before account and member caps. Out-of-window observations count as inspected rejections and never consume admitted accounts. Capture/freshness controls remain a separate clock. No campaign paging loop.
- Brand/term matches prioritize support in comparison selection. Bounded lower-priority eligible support is permitted after matches, subject to explicit platform/date and campaign rules. Question/graph informative matching stays distinct, and the account-selection mode is pinned.
- Coverage reports accounts considered and selected, per-account evidence limits, unresolved associations and truncation.
- S12 receives the exact account/evidence manifest, not a recommendation score. Grouping lives in query/account-support composition, not a new campaign paging loop.

**Purpose permissions, purge and rebuild**
- New indexed selection requires process + retention + the requested output-purpose permission. Display searches require process/display/retention; process-only searches require process/retention.
- Indexed eligibility is rechecked at materialization/manifest commit and at dependent dispatch/finalization.
- Non-retained source-only support cannot enter the new index. Valid legacy pinned-read distinctions are kept.
- Writes, remaps, backfills, reconciliation and purges go through ingestion-owned public operations on the existing caller transaction and locks. This covers ordinary and inherited revoke, expiry and retention loss, including payload-less observations. Index terms and lifecycle metadata are governed copies, not a second caption store.
- Withdrawal, retention loss or expiry permanently tombstones that observation's index content. Restoration, remapping, retry or rebuild cannot repopulate it; a genuinely new eligible observation is separate evidence.
- A process/display restriction alone filters by purpose without broader retention loss. Backfill covers only eligible untombstoned support. Concurrent lifecycle changes are tested.

**Reference benchmark and latency budget**
- Budget: p95 ≤ 2 s for the controlled local PostgreSQL 16 reference query. This is not a universal SLA.
- Method:
  - At least 1,000 posts across 200 publications.
  - Five warmups and at least 20 fresh-request samples per category.
  - Timing covers the complete public selection, materialization and manifest commit.
  - Fixture construction and model/provider I/O are excluded.
- Report cold observations, p50/p95/max, errors, work counts and output checks.
- Categories: old KO/JA/Latin targets, common terms, exact targets, no matches, prolific accounts, unknown dates, and withdrawn/unpublished negatives.
- Compare one alternative with equivalent semantics and bounds in alternating runs. Record hardware/load, DB version/configuration, plans, index size and the measured limiter.
- Retry-cache measurements are separate. Ordinary tests enforce deterministic bounds and correctness without a stopwatch. A budget miss needs a fix or an explicit returned decision.

**Installed CLI and caller adoption**
- Minimal `ask-knowledge` and `prepare-current-comparison` commands run over the existing trusted composition and public owners. Both:
  - use explicit request identities;
  - derive automatically by default;
  - show the pinned scope and bounds readably;
  - preserve human/automation attribution, model/cost guards, synthetic opt-in, saved brief identity and the frozen comparison commands.
- Missing configuration stays unavailable. The commands enable no provider, approval or acquisition.
- Derivation is adopted in the existing question and current-comparison forms without a new required field. Graph seeds go through the same selection port.
- For nonempty graph text, the complete `derive_scope` result is used for support selection, whether or not a catalog alias is found, with its pins and catalog contexts. The final literal entity filter on `GraphScope.text`, hard graph controls and traversal are unchanged. Empty direct graph browsing stays bounded. There is no new graph question field.
- UI and docs describe the actual bounds: the default 5,000 combined metadata and candidate inspection budget, window-local ranking and actual result/continuation coverage, with each caller's own member caps (question and alert context at most 20; direct search/graph up to 100) and the answer's separate 100-fact projection limit. They do not describe 5,000 as a publication count or advertise automatic paging.
- S04 envelope/translation/coverage contracts are kept. No new screen or consumer reducer.

**Out of scope for S07:** embeddings, semantic ranking, model query planning, specialized stores or services, broad identity merges, provider execution and browser automation.

## Implementation summary (facts)

**Ingestion**
- `src/smi_ingestion/retrieval/` (new package: `terms.py`, `candidates.py`, `lifecycle.py`, `AGENTS.md`/`CLAUDE.md`) holds term generation, the candidate selection port and index lifecycle.
- `schema.sql`, `canonical.py`, `db.py`, `dependencies.py`, `evidence.py`, `support/reader.py`, `evidence_sets/reader.py` and `cli.py` cover index columns/migration, maintenance on write/withdrawal, support features and the two CLI commands.

**Knowledge**
- `queries/scope.py` (new) holds the scope compiler.
- `queries/selection.py` (new) holds window selection, ranking and continuation.
- `queries/store.py`, `queries/__init__.py`, `publications/store.py`, `store.py`, `schema.sql` and `graph/store.py` cover query persistence, the eligibility window, the knowledge schema and graph seeds.

**Callers**
- `src/smi_assistant/store.py`, `src/smi_campaigns/store.py`, `src/smi_campaigns/comparison.py` and `src/smi_review/views.py`.

**Tests**
- New: `tests/test_pilot_retrieval.py`, `tests/test_retrieval_terms.py`, `tests/support/retrieval.py`.
- Changed existing test files: `tests/test_assistant.py`, `test_assistant_enrichment.py`, `test_automated_interpretation.py`, `test_current_comparisons.py`, `test_knowledge_queries.py`, `test_operational_reviews.py`, `test_ranked_recommendations.py`, `test_recommendations.py`, `test_shortlist_curation.py`.

- New in `9415498`/`a8e013c`: `tests/test_s07_r1_fixes.py`. New in `28a7844`/`4bb5cd3`: `tests/test_s07_r2_fixes.py`.

**Benchmark:** `tools/benchmark_retrieval.py` (new).

**Changes in `9415498`..`325c200`** (`git diff --stat 5bf253f..325c200 -- . ':!.scratch'`: 15 files, +382/−38):
- `src/smi_knowledge/queries/selection.py`: literal matching no longer admits a member solely because `subject_ids` is set.
- `src/smi_knowledge/queries/scope.py`, `queries/store.py`, `src/smi_knowledge/store.py`: compiler version 2 with bounded generated terms/targets and pinned diagnostics (query exposes `derived_scope_limited_recall`); boundary-aware alias-span removal; optional inclusive `publication_from`/`publication_to` scope controls included in the digest (absent controls serialize as before).
- `src/smi_ingestion/retrieval/candidates.py`: source-free publication-window feature over the selected observed source-publication assertion.
- `src/smi_campaigns/store.py`: passes the brief's publication window into the derived scope.
- Docs: ADR 0024, `docs/{campaigns,data-model,knowledge}.md`, `AGENTS.md` for `smi_ingestion/retrieval` and `smi_knowledge/queries`. Test fixture updates in `tests/test_assistant.py` and `tests/test_pilot_retrieval.py`.

**Docs**
- New ADR `docs/adr/0024-governed-literal-retrieval.md`.
- `docs/{README,architecture,campaigns,data-model,development,knowledge,local-review,user-guide}.md`.
- `AGENTS.md` for `smi_assistant`, `smi_campaigns`, `smi_ingestion` (and its `evidence_sets`, `support` and `retrieval` subpackages), and `smi_knowledge` (`graph`, `publications`, `queries`).

**Changes in `28a7844`..`cb28253`** (`git diff --stat 325c200..cb28253 -- . ':!.scratch'`: 22 files, +446/−49):
- `src/smi_knowledge/queries/scope.py`: compiler version 3 with the pinned automatic profile `observed-human-fields-native-id-v1`; function words v2; complete-span exclusion masking and catalog-resolved exclusion before positive alias extraction.
- `src/smi_ingestion/retrieval/candidates.py`, `retrieval/__init__.py`, `src/smi_knowledge/store.py`: field-aware automatic verification and profile plumbing.
- `src/smi_knowledge/graph/store.py`: removed the alias-dependent replacement of the compiled seed scope.
- `src/smi_review/{query_views,answer_views,graph_views}.py`, `src/smi_monitoring/context/store.py`, `docs/monitoring.md`: bound wording.
- Docs: ADR 0024, `docs/{data-model,knowledge}.md`, `AGENTS.md` for `smi_ingestion/retrieval`, `smi_knowledge/graph` and `smi_knowledge/queries`. Test expectation updates in `tests/test_assistant.py`, `test_graph.py`, `test_knowledge_queries.py`, `test_pilot_retrieval.py` and `test_s07_r1_fixes.py`.

**Changes in `d4070d5`..`f018289`** (`git diff --stat cb28253..074b901 -- . ':!.scratch'`: 8 files, +138/−13):
- `src/smi_knowledge/queries/scope.py` (`_spans`): non-CJK Unicode alphanumeric edge guard; compiler version 4 for new derivations. No index, ranking, matching-profile or function-word version change.
- Docs: ADR 0024, `docs/knowledge.md`, `src/smi_knowledge/queries/AGENTS.md`.
- Tests: new `tests/test_s07_r3_fixes.py`; compiler version marker updates in `tests/test_pilot_retrieval.py`, `test_s07_r1_fixes.py` and `test_s07_r2_fixes.py`.

`git diff --stat 9677c42..074b901 -- . ':!.scratch'` reports 65 files, 2867 insertions and 214 deletions.

**Blast radius:**
- Ingestion write, backfill, duplicate-recovery and withdrawal paths.
- The ingestion and knowledge schemas, with migration.
- Current-KB search, answer, current-comparison and graph-seed selection.
- Saved query, answer and comparison records, plus retries.
- The `smi-ingest` CLI.
- Knowledge, campaign, data-model, architecture and operator documentation.

## Verification evidence reported by the Implementor (reproduce what you need)

| Command | Reported result |
| --- | --- |
| `uv run --locked python tools/check.py` at `af7fadf` (latest; product tree equals `f018289`) | exit 0: 1248 Python tests passed in 1027.85 s, and 49 Node tests passed; lint, docs/ERD/symlinks and catalogs passed. Logs: `S07-evidence/S07-r3-shared-check.log`, `S07-evidence/S07-r3-shared-check.json` |
| `uv run --locked pytest -q tests/test_s07_r3_fixes.py tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 --tb=short` at `f018289` | 222 passed in 133.18 s. Logs: `S07-evidence/S07-r3-focused.log`, `S07-evidence/S07-r3-focused.json` |
| `uv run --locked pytest -q tests/test_s07_r3_fixes.py --tb=short` | 15 failed, 3 passed before the fix (`S07-evidence/S07-r3-before.log`); 18 passed after it (`S07-evidence/S07-r3-after.log`) |
| Reference benchmark | Not rerun for `f018289`. The change is in pure scope derivation and adds no per-candidate work. The latest recorded run is the `4bb5cd3` row below. |
| `uv run --locked python tools/check.py` at `cb28253` (earlier) | exit 0, 1008.6 s: 1230 Python tests and 49 Node tests passed; lint, docs/ERD/symlinks and catalogs passed. Logs: `S07-evidence/S07-r2-shared-check.log`, `S07-evidence/S07-r2-shared-check.json` |
| `uv run --locked pytest -q tests/test_s07_r2_fixes.py tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_graph.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1 --tb=short` | 204 passed in 125.45 s. Log: `S07-evidence/S07-r2-focused-verified.log` |
| `uv run --locked pytest -q tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_automated_interpretation.py tests/test_alert_investigations.py --maxfail=1 --tb=short` at `4bb5cd3` | 182 passed in 173.99 s. Logs: `S07-evidence/S07-r2-consumers.log`, `S07-evidence/S07-r2-consumers.json` |
| `uv run --locked pytest -q tests/test_s07_r2_fixes.py --tb=short` | 30 passed in 7.78 s. Log: `S07-evidence/S07-r2-projection-final.log` |
| `uv run --locked python tools/benchmark_retrieval.py --output <path>` at `4bb5cd3` | exit 0, 127.2 s, 400 measured requests, zero errors. Maximum GIN p95 0.362 s (category `common`); alternative maximum p95 0.362 s; every measured page reported at 2,000 inspections. Records: `S07-evidence/S07-r2-benchmark.json`, `S07-r2-benchmark.log`, `S07-r2-benchmark-run.json`, `S07-r2-environment.log`. `cb28253` changes only the ADR relative to `4bb5cd3`. |
| `uv run --locked python tools/check.py` at `325c200` (earlier) | exit 0, 856.9 s: 1200 Python tests and 49 Node tests passed; lint, docs/ERD/symlinks and catalogs passed. Logs: `S07-evidence/S07-r1-shared-check.log`, `S07-evidence/S07-r1-shared-check.json` |
| `uv run --locked pytest -q tests/test_s07_r1_fixes.py tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1` at `325c200` | 174 passed in 99.79 s. Log: `S07-evidence/S07-r1-focused-verified.log` |
| `uv run --locked pytest -q tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_automated_interpretation.py --maxfail=1` | 153 passed in 123.09 s. Log: `S07-evidence/S07-r1-consumers.log` |
| `uv run --locked pytest -q tests/test_s07_r1_fixes.py tests/test_retrieval_terms.py --tb=short` | 35 passed. Log: `S07-evidence/S07-r1-regressions.log` (and `S07-r1-after.log`, 17 passed for `tests/test_s07_r1_fixes.py` alone) |
| `uv run --locked python tools/benchmark_retrieval.py --output <path>` at `a8e013c` | exit 0, 97.7 s, 400 measured requests, zero errors. Maximum GIN p95 0.279 s (category `prolific_accounts`); alternative maximum p95 0.275 s; every measured page reported at 2,000 inspections. Records: `S07-evidence/S07-r1-benchmark.json`, `S07-r1-benchmark.log`, `S07-r1-benchmark-run.json`. `325c200` changes only the ADR relative to `a8e013c`. |
| `uv run --locked python tools/check.py` at `5bf253f` (earlier) | exit 0, 830.5 s: 1177 Python tests and 49 Node tests passed; lint, docs and catalogs passed. Logs: `S07-evidence/S07-shared-check-verified.log`, `S07-evidence/S07-shared-check-verified.json` |
| `uv run --locked pytest -q tests/test_pilot_retrieval.py tests/test_retrieval_terms.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_current_comparisons.py tests/test_graph.py tests/test_knowledge.py tests/test_publications.py tests/test_cli.py tests/test_monitoring_promotion.py --maxfail=1` | 145 passed in 78.50 s. Log: `S07-evidence/S07-focused-verified.log` |
| `uv run --locked pytest -q tests/test_retrieval_terms.py tests/test_pilot_retrieval.py tests/test_ranked_recommendations.py tests/test_recommendations.py tests/test_shortlist_curation.py tests/test_knowledge_queries.py tests/test_assistant.py tests/test_monitoring_promotion.py --maxfail=2` | 150 passed in 94.18 s. Log: `S07-evidence/S07-boundary-verified.log` |
| `uv run --locked pytest -q tests/test_assistant.py tests/test_assistant_enrichment.py tests/test_operational_reviews.py tests/test_pilot_retrieval.py --maxfail=2` | 76 passed in 57.23 s. Log: `S07-evidence/S07-consumer-regressions.log` |
| `uv run --locked pytest -q tests/test_retrieval_terms.py` | 14 passed. Log: `S07-evidence/S07-unicode-verified.log` |
| `uv run --locked pytest -q` on three named `test_pilot_retrieval.py` tests plus `tests/test_retrieval_terms.py` | 16 passed. Log: `S07-evidence/S07-lock-scope-regressions.log` |
| `uv run --locked python tools/check.py --static` | exit 0, 49 Node tests. Log: `S07-evidence/S07-static-verified.log` |
| `uv run --locked python tools/benchmark_retrieval.py --output <path>` at `7ebc764` | exit 0, 98.2 s, 400 measured requests, zero errors. Maximum GIN p95 is 0.292 s (category `unknown_dates`). The alternative (B-tree posting table) has a maximum p95 of 0.273 s. Every measured page is reported at 2,000 inspections. Records: `S07-evidence/S07-reference-final.json` (samples, configuration, plans, profile), `S07-reference-final.log`, `S07-reference-final-run.json` |

`5bf253f` changes only the ADR and `.scratch/` relative to `7ebc764`. Rows without a revision ran at an earlier commit than the row marked latest.

Earlier shared-check and full-suite runs, at `b215a48`, at `0e81295` and on an uncommitted intermediate state, failed or were interrupted. During the `a8e013c` work, an earlier broader focused run failed (1 failed, 86 passed). During the `4bb5cd3` work, interim focused and regression runs failed (1 failed/70 passed; 1 failed/27 passed; 1 failed/29 passed; 1 failed/11 passed), and those were superseded by the passing runs above. None of these is claimed as a pass. The baseline suite had 1137 Python tests.

The Implementor maps the acceptance criteria to the following tests, all in `tests/test_pilot_retrieval.py` unless noted:

| Criterion | Tests |
| --- | --- |
| A01 | `tests/test_retrieval_terms.py::test_nfkc_casefold_script_boundaries_and_original_text` and its parametrized gram-rule tests; `test_selected_fields_only_and_cjk_fields_do_not_combine_grams`; `test_catalog_target_only_matches_chosen_successor_and_questions_pin_catalog_context`; compiler typed-ambiguity/control tests; the benchmark old KO/JA/Latin/exact targets |
| A02 | `test_account_selection_is_distinct_first_then_three_per_account`, `test_account_cap_and_per_account_bound_both_continue`, `test_more_than_100_accounts_preserves_overflow_continuation`; existing current-comparison tests |
| A03 | `test_physical_purge_and_rebuild_remap_cannot_resurrect_observation` (parametrized), `test_rebuild_joins_idle_caller_transaction_and_races_with_withdrawal`, `test_inherited_deadline_reconciles_before_index_admission`, `test_healthy_historical_materialization_keeps_compatible_source_share_locks`, `test_materialization_reconciles_only_owned_nominated_sources_and_validates_before_cleanup` |
| A04 | parametrized work-budget tests (1/2/3/7/5000), member/account overflow tests; the reference benchmark |
| A05 | exact page retries, cursor rejection (foreign actor/context/tampered) and source-free state tests; `test_legacy_retry_does_not_accept_new_controls_or_recompile_context`; backdated-publication and late-commit frontier tests |
| Added in `tests/test_s07_r1_fixes.py` | `test_subject_restriction_combines_with_explicit_literal_interests`; `test_publication_window_precedes_account_caps_and_pins_exact_retries`, `test_publication_window_inclusive_endpoints_and_exact_selected_dates`, `test_equal_publication_endpoints_and_no_window_campaign_eligibility`, `test_optional_default_date_controls_preserve_existing_query_request_document`; `test_generated_term_limit_is_deterministic_and_disclosed`, `test_generated_overlong_runs_are_omitted_without_browse`, `test_ambiguous_target_overflow_keeps_whole_group_or_discloses_omission`, `test_target_groups_are_atomic_across_catalogs_and_direct_references_are_bounded`, `test_installed_callers_pin_70_word_bounded_compilation_and_exact_retries`; `test_alias_removal_does_not_invent_a_fragment_term`, `test_public_alias_fragment_negative_keeps_literal_and_typed_positive_paths`, `test_alias_masks_only_actual_cjk_run_matches_and_longest_overlaps` |
| Added in `tests/test_s07_r2_fixes.py` | `test_automatic_absent_brand_never_uses_structure_as_model_support`, `test_automatic_allowed_scalar_text_retains_or_hits`, `test_automatic_projection_is_field_and_type_aware_with_exact_selected_support`, `test_automatic_kr_jp_aliases_still_require_selected_supported_claims`, `test_automatic_account_mode_counts_only_allowed_hits_without_dropping_accounts`, `test_old_profiles_reopen_answers_queries_and_continuations_without_recompiling`, `test_automatic_profile_does_not_resurrect_index_after_withdrawal`; `test_exclusions_mask_whole_original_runs`, `test_catalog_exclusion_masks_full_alias_before_positive_aliases`, `test_resolved_excluded_target_masks_aliases_and_overlaps_without_conflating_kinds`, `test_exclusion_cjk_boundaries_function_aliases_and_generated_profile`, `test_saved_human_exclusion_cannot_supply_target_rank_bonus`; `test_graph_non_alias_seed_keeps_full_compilation_and_literal_entity_filter`, `test_graph_seed_pins_catalogs_aliases_and_retry_but_filters_entities_literally`; rendered-page wording assertions in `tests/test_knowledge_queries.py`, `test_assistant.py`, `test_graph.py` |
| Added in `tests/test_s07_r3_fixes.py` | `test_attached_latin_and_digit_aliases_keep_targets_without_residue`, `test_attached_catalog_exclusion_masks_alias_and_retains_independent_prose`, `test_accented_alias_edges_cannot_invent_targets_or_fragments`, `test_resolved_accented_exclusion_preserves_longer_independent_word`, `test_spaced_fragment_cjk_and_ambiguous_alias_controls`, `test_mixed_alias_checks_non_cjk_edges_independently`, `test_attached_question_returns_same_old_selected_kana_support_as_spaced`, `test_cafe_catalog_cannot_retrieve_ine_only_publication`, `test_v3_query_answer_and_cursor_retries_remain_pinned_after_v4` |
| A06 | `test_installed_cli_question_current_comparison_and_blank_question_form`, `test_whitespace_question_scope_cannot_turn_informative_nonmatch_into_browse`; existing graph seed and HTTP tests; ADR/architecture/ERD/owner docs |

The Implementor states these limitations:
- Ranking is within the inspected frozen-frontier window. Unvisited windows require continuation. Current comparisons pin one bounded page, with no campaign paging loop.
- Index generation bounds per row are 1,024 scalar values, 65,536 characters and 4,096 terms. Tokens over 256 characters are omitted, with limitation coverage. One-character CJK without an exact configured alias/identity is insufficient.
- SQL planner/index I/O is not bounded by returned application rows. The local fixture does not establish larger-deployment performance. No GIN speed advantage over the alternative is claimed.
- Continuation versions can become unusable after incompatible indexing changes; they then fail explicitly.
- Generated-interest caps limit recall, with explicit diagnostics. Ambiguous aliases that overflow the target cap are omitted as whole groups.
- The source-publication window uses the existing last-observed selected publication assertion.
- Multi-character CJK aliases keep their permissive in-run matching; one-character aliases keep their safeguard.
- Automatic matching is field-aware literal relevance, not semantic entailment or mandatory-brand matching. OR interests mean a genuine hit on one requested term can match when another requested term is absent. Explicit literal search keeps its broad selected-value domain.
- A human-nominated known account can fall outside the 100-account bound; the seed is preserved in coverage and truncation is reported.
- CLI and benchmark questions without model configuration stop at the existing unavailable-model outcome after retrieval.
- No live provider execution, browser automation, or human or marketer validation was performed.

## Operational notes for running checks

- PostgreSQL runs locally (compose default, `127.0.0.1:6543`). Tests use temporary schemas. Node is at `/opt/homebrew/bin/node` (v25.2.1).
- **Run test commands one at a time, never in parallel.** Application advisory-lock keys are database-scoped, so concurrent pytest processes against the same database interfere even across schemas. No other agent is running tests during your review.
- The full shared check takes about 14–17 minutes. The first focused command above takes under 2 minutes. The benchmark takes under 2 minutes; if you run it, write its output only to `.scratch/pilot-roadmap/reviews/S07-r4-benchmark.json`.
- Live external providers stay simulated. Make no live calls, and set no real provider secrets.
