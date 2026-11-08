# Current knowledge queries

Own bounded literal knowledge retrieval and immutable actual-support result manifests through `KnowledgeQueries` and `QueryScope`. Read committed publications through `KnowledgePublications`; source observations and interpretation values stay with their existing owners. Store exact observation/derivation/assertion/metric/interpretation IDs and transformation/publication versions, never a second source-value cache.

New indexed search computation requires process, retention and the requested output-purpose permission; historical reads preserve their separate purpose contract. Hold the publication readers' source/derivation locks through result commit. Reopening uses the saved membership with its requested current read permission; it does not rerun filters, require a fresh enrichment approval or substitute later support. Preserve original coverage, order, method and actual producer while reporting current unavailable/superseded support separately.

Keep capture-age freshness independent of policy and derivation health. An omitted threshold means not assessed; ingestion and publication times do not refresh a capture. Report publication-scan and result bounds explicitly, including incomplete-market coverage. Unknown profile attributes and absent interpretations remain unknown.

Workspace/request identity pins the query, purpose, synthetic mode, method and producer. Changed retries conflict; identical retries reopen the original result. Synthetic inputs require explicit development visibility on search and reopen. Semantic/vector retrieval, campaign fitness, acquisition authority and graph traversal stay outside this owner. This owner supplies deterministic window-local literal retrieval ranking.

When changing query filters, persistence, policy or bounds, update the [knowledge contract](../../../docs/knowledge.md), architecture, physical ERD and local search surface together. Verify behavior through public operations and HTTP with real PostgreSQL and simulated source inputs.

Search/read accept caller transactions so dependent comparison writes retain source and publication-frontier locks through commit. `account_support` projects stable account subjects and observed author identities from an exact permitted result, including missing-state profile assertions and metric-only support; handles/URLs confer no identity. `statuses` exposes content-free pinned source-policy/derivation health without locking interpretation copies, preventing nested dependent reads from blocking on their own interpretation locks. Keep source-backed account grouping here and campaign eligibility/fitness decisions with campaigns.

Alert investigation composes search/read/statuses with public alert readers on one caller transaction. Keep its frozen-topic relevance and explanation decisions with monitoring context; query results preserve exact membership independently of later publications.

New selection takes the newest current permitted publication for each observation/derivation before scope filters. A zero-claim or nonmatching successor suppresses older claims. Keep one publication's exact membership rather than unioning catalogs or falling back; saved manifests reopen unchanged.


`scope.py` owns pure versioned human-input compilation and immutable explicit controls; it performs no I/O. Consumers lock/reopen raw requests before consulting catalogs. UUID subjects remain hard filters; typed catalog interests are separate and match selected supported current claims. Non-null blank question scopes derive automatically. Do not feed generated profiles or model answers into compilation. Legacy missing context stays unrecorded.

`selection.py` charges metadata plus candidate inspections, including rejects, against `scan_bound` (1–10,000, default 5,000). Rank only the inspected window by target/subject, distinct logical runs, valid capture recency, stable IDs. Hold the committed publication frontier; successor choice precedes relevance across that frontier. Persist immutable context-bound opaque cursor state with owner reference IDs/keyset only, never source values/dates/scores. Tiny budgets and rejected trailing candidates must progress. Preserve ordered remainders and account overflow; do not consume state before commit. Account mode admits distinct accounts before up to three bundles/account and applies 100-account/member caps. Query retries reopen before recompiling or reselection. Verify both actual work and public end-to-end latency; SQL LIMIT alone proves neither.


`QueryScope` resolves omitted `auto` mode to literal when explicit interests exist and browse otherwise. Explicit modes remain explicit. Construct a fresh scope, or reset mode to `auto`, when changing interests; continuation-only replacement preserves the pinned mode. Scope compilation removes whitespace-only controls from compiled text while the caller retains the original raw retry digest. Punctuation-only explicit literals remain literals, not browse or insufficient CJK. Typed targets qualify independently only after all hard constraints.


Canonical UUID subjects are hard restrictions and a rank bonus. They do not satisfy a separate explicit literal/logical interest. Subject-only browse, independent typed target hits and lower-priority account-mode admission remain distinct.

Optional `publication_from`/`publication_to` constrain observed source publication dates with inclusive endpoints, independently of capture/freshness. Ingestion returns `within_publication_window` for exact selected observed date assertions; apply it before account/member admission. Both absent controls stay out of the serialized scope to preserve existing request/context digests.

Compiler v2 limits generated terms to the first 64 distinct normalized runs in Unicode lexical order and omits runs longer than 256 characters. It bounds targets to 100, retaining explicit references deterministically and admitting each matched normalized-alias target group atomically across catalogs. Omit an overflowing alias group rather than invent a single target equivalence. Mask actual original alias spans even when their target group is omitted. Pin diagnostics, all catalog contexts and limited-recall disclosure; if limits remove every informative interest, use insufficient mode, including briefs. Explicit control validation retains its bounds.
