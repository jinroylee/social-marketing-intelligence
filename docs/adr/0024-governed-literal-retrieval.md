# Governed literal retrieval and pinned query scopes

Status: accepted for the local pilot.

## Decision

Ingestion owns versioned deduplicated `text[]` term arrays on canonical field and metric rows, with PostgreSQL core GIN overlap indexes. Knowledge supplies exact published assertion/metric restrictions on the caller transaction. It owns eligibility, publication successors, typed interpretation targets, bounded windows, ranking, immutable query manifests and opaque continuation state. There is no external index service or semantic/model query planner.

Index normalization is NFKC followed by Unicode casefold, pinned to the runtime Unicode database version. Tokenization uses Unicode letter/number runs, splitting CJK from other scripts. Han/Kana/Hangul characters form adjacent bigrams within CJK runs. No stemming, transliteration, morphology, inferred geography or model expansion is used. Original values and interpretation spans stay unchanged.

A non-alias CJK run longer than two characters needs two distinct matching grams in one selected field. A two-character run needs its exact gram; a longer run having only one distinct gram needs the whole normalized run. One-character CJK requires a typed registered alias or explicit canonical identity. Logical runs count once across repetitions, fields and grams. Native identity and observed caption/handle values have equal weight. Explicit text remains a normalized literal substring. Typed interests match only supported selected interpretations in the chosen publication; an alias in a human question is no source association.

Generation visits at most 1,024 scalar values and 65,536 characters, stores at most 4,096 deduplicated terms per row, and excludes tokens longer than 256 characters. Limited/outdated indexing is explicit coverage, never a complete-recall claim. Metric-only support indexes native identity, not metric values. Unpublished fields and other unselected fields of the same observation cannot establish relevance.

## Scope and retry

`derive_scope(question|human_brief, catalog_contexts, controls)` is pure and requires exactly one original human input. Questions pin registered workspace catalogs; briefs pin their exact catalog. UUID subjects are hard source filters; separate `(catalog_id, kind, reference_id)` interests preserve ambiguous human aliases. A small versioned multilingual function-word list permits diagnosed generic browsing. Informative nonmatches remain empty; insufficient short CJK cannot become browse. Direct empty KB/graph scopes explicitly resolve to browse within bounds. Whitespace-only controls are removed during compilation without changing raw-request retry identity; punctuation-only deliberate literals remain literal.

The immutable query scope pins logical runs, targets, compiler/normalization/index/ranking/function-word versions, catalog IDs/digests, diagnostics, controls and selection mode. Answers/comparisons reference that query and record its digest/method/context. Raw-request retry comparison and locking precede current catalog reads. New query/answer claims commit before model I/O. Legacy scopes and absent contexts remain unchanged/unrecorded, with retry compatibility limited to their original controls.

## Windows, ordering and continuation

Default metadata-plus-candidate application inspections are 5,000 per page, configurable from 1 to 10,000; members are 1–100, answers at most 20. A metadata unit is one publication-support reference, including duplicates. A candidate unit is one inspected bundle, including rejected/denied/superseded/nonmatching bundles. Materializations, publications, accounts and limited indexing are separately reported. These bounds do not bound planner/index I/O or latency.

The committed frontier uses a monotonic identity position, allocated with sequence CACHE 1 only after acquiring the workspace publication lock and held through commit. The first page captures the maximum committed position under that lock. Later commits, including transactions with older publication timestamps, cannot enter or suppress this frontier. Metadata traverses frontier descending/member position ascending. Successor choice remains publication timestamp descending/UUID descending across the entire frozen frontier, before relevance filters; a zero-claim/nonmatching successor suppresses older membership.

Within the inspected window, rank exact typed target/canonical subject hit descending, distinct logical hits descending, valid source capture time descending, then observation/derivation/publication UUID ascending. Unknown/future captures follow valid captures, with stable UUID ties. Publication, reinterpretation and reindex clocks never renew source freshness. Ranking is window-local retrieval, not global recall, semantic entailment or campaign fitness.

Each continuation token is a random UUID referring to immutable knowledge-owned state: bound scope digest, workspace/actor/purpose/synthetic/method, committed frontier, metadata keyset and ordered pending exact references. No source text, capture time or scores are encoded in the token or copied into state. Tiny budgets can issue metadata-only pages; uninspected work and ranked remainders advance on later new request identities. Exact retries reopen the same page. Foreign, malformed, incompatible or missing state fails explicitly. Current policy may withhold pinned support; it cannot substitute later publications. State/query/next cursor commit atomically.

Account mode admits the best bundle for each supported stable platform/namespace/native account before round-robin extras, at most three per account per page, 100 candidate accounts and 100 total members. Brand/term relevance prioritizes support without excluding every lower-priority account. Inspected associations and admitted/selected accounts are distinct counts; overflow references remain in continuation. Campaign rules, known seeds and incomplete/metric-only eligibility retain their separate contracts. There is no campaign paging loop or Creator inference.

## Governed lifecycle

New indexed display selection needs process/display/retain; process selection needs process/retain. Source locks precede index/copy locks and remain through manifest commit; materialization and dependent dispatch/finalization recheck permissions. Existing saved purpose-aware reads retain their separate authority. Non-retained source-only support can still have a publication but cannot enter new indexed selection.

Canonical writes/remaps, duplicate recovery, migration/backfill, selected-source reconciliation and purge use ingestion-owned operations and the existing caller transaction. Retention loss, revoke or expiry permanently marks the observation `retrieval_purged` and clears every derivation's term arrays, including payloadless and inherited captures. Restoration/remap/rebuild cannot recreate them; a new eligible observation is independent evidence. Process/display restriction alone does not create a retention tombstone. Selective materialization validates ownership and reconciles only nominated sources; unrelated workspace lifecycle work is not hidden inside a page. Healthy historical readers retain compatible share locks, with needed lifecycle update locks taken beforehand. Cleanup is synchronous at these owner operations, not a background worker.

## Alternatives and reference evidence

PostgreSQL full-text search lacks the required configured Korean/Japanese analysis. `pg_trgm` would add an extension and different candidate semantics. A normalized term-posting table can implement equivalent overlap semantics with a B-tree; it is the isolated benchmark alternative, not a second production stack. Core GIN keeps writes/purge alongside existing canonical rows and avoids an additional retained row store.

`tools/benchmark_retrieval.py` creates a disposable PostgreSQL schema through public ingestion/publication operations. It compares equivalent exact-reference overlap under alternating GIN/posting backends, five warmups and twenty fresh samples per category, checking identical order, policy negatives and actual work. It records first observations separately from warm timings, retry-cache timings separately, database configuration, hardware/load, plans and index sizes. The local reference budget is p95 ≤2 seconds for complete public selection/materialization/manifest commit, excluding fixture build and provider/model I/O. Measured evidence is recorded with the implementation verification; this decision does not assert a universal SLA or semantic/language quality.

S12 consumes the exact account/evidence manifest; S15 consumes the immutable query reference and compiler context; S17 uses the same governed seed selection before graph projection. Embeddings, broader research and human usefulness/language acceptance remain separate obligations.


## Controlled reference result

The verified 2026-11-08 local run used PostgreSQL 16.15, Apple M3 Pro / 12 logical CPUs, macOS arm64 and one database session. Default settings included 128 MB shared buffers and 4 MB work memory. Each of ten categories had five warmups and twenty fresh samples per backend, alternating order; all 400 measured requests passed output/order/work checks with zero errors. Every page inspected 1,000 metadata references plus 1,000 candidates. The installed no-explicit-terms human question retrieved its old Latin support; public current comparison selected the old account despite 150 competitor posts and kept 100 accounts/members with explicit continuation.

| Category | GIN p50 / p95 / max (ms) | Posting p95 (ms) |
| --- | --- | --- |
| old_ko | 110.4 / 123.2 / 125.2 | 113.8 |
| old_ja | 116.3 / 123.6 / 133.7 | 125.0 |
| old_latin | 107.0 / 116.3 / 124.7 | 115.1 |
| common | 281.9 / 290.0 / 290.7 | 290.5 |
| exact_target | 110.9 / 117.8 / 118.5 | 112.8 |
| no_match | 104.2 / 111.6 / 112.5 | 109.1 |
| unpublished_negative | 101.1 / 107.6 / 109.0 | 102.5 |
| withdrawn_negative | 99.4 / 105.4 / 113.2 | 115.8 |
| prolific_accounts | 251.4 / 261.3 / 262.0 | 271.3 |
| unknown_dates | 262.5 / 277.1 / 279.7 | 269.1 |

The largest GIN p95 was 0.290 seconds, below the two-second controlled budget. The first-observation maximum was 0.279 seconds; this was not an OS-cache flush. Exact retry median was 0.012 seconds and is excluded from fresh-request evidence. GIN arrays plus indexes occupied 505,268 bytes (indexes alone 335,872); the isolated posting table plus indexes occupied 1,499,136 bytes.

At this fixture size PostgreSQL chose a sequential scan for the array-overlap branch and a bitmap B-tree posting lookup for the alternative. This establishes no GIN speed advantage. The separate profiled fresh common query identified PostgreSQL execute/wait round trips in permission-checked candidate/materialization owners as the measured limiter; overlap-plan execution was only a few milliseconds. Similar timings support choosing one canonical-array stack for lifecycle/storage simplicity, not a claimed performance win. Work/latency remain local/window-bounded; there is no production-scale or semantic-quality claim. The rerunnable command and exact raw samples, settings, plans and inclusive phase profile are retained in the implementation verification artifact.
