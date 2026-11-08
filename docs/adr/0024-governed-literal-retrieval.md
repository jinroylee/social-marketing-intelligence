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


## Correction contracts

UUID subjects remain hard restrictions and a retrieval rank bonus; explicit literal/logical interests still need a qualifying hit in literal mode. Subject-only browse, independent typed targets and lower-priority account-mode eligibility remain intact.

Optional inclusive source-publication bounds are pinned in query scope/digest and evaluated by ingestion before account/member admission. They are separate from capture/freshness. The predicate uses exact selected observed date assertions with the same last-observed assertion-ID ordering as the comparison assessor. Unknown/unselected dates fail configured windows, while no-window eligibility is unchanged. Only a source-free predicate crosses the owner boundary. Default absent controls serialize exactly as before.

Compiler v2 bounds generated output rather than rejecting previously valid human questions/briefs. It keeps the first 64 normalized supported logical runs in Unicode lexical order, omits over-256-character runs, and caps targets at 100. Explicit references are sorted; ambiguous alias groups are accumulated across catalogs and admitted atomically or omitted with diagnostics. All contexts remain pinned. Actual matched alias spans are masked without creating fragments. Pinned overflow diagnostics and `derived_scope_limited_recall` disclose limited recall. All-informative-interest removal yields insufficient mode, including briefs, never implicit broad browse. Existing explicit-control bounds and historical snapshots remain unchanged.

## Controlled reference result

The final 2026-11-08 local run at application revision 7ebc764 used PostgreSQL 16.15, Apple M3 Pro / 12 logical CPUs, macOS arm64 and one database session. Settings included 128 MB shared buffers and 4 MB work memory. Each of ten categories had five warmups and twenty fresh samples per backend, alternating order; all 400 measured requests passed output/order/work checks with zero errors. Every page inspected 1,000 metadata references plus 1,000 candidates. The installed no-explicit-terms question retrieved its old Latin support; public current comparison selected the old account despite 150 competitor posts and kept 100 accounts/members with explicit continuation.

| Category | GIN p50 / p95 / max (ms) | Posting p95 (ms) |
| --- | --- | --- |
| old_ko | 108.6 / 114.9 / 131.6 | 118.1 |
| old_ja | 116.4 / 125.5 / 126.9 | 126.3 |
| old_latin | 109.3 / 117.6 / 117.9 | 116.9 |
| common | 258.9 / 269.8 / 270.1 | 269.4 |
| exact_target | 110.5 / 116.7 / 118.5 | 116.0 |
| no_match | 101.3 / 106.4 / 108.1 | 112.0 |
| unpublished_negative | 102.5 / 110.9 / 113.5 | 103.5 |
| withdrawn_negative | 100.2 / 104.3 / 110.4 | 107.6 |
| prolific_accounts | 257.2 / 264.8 / 283.5 | 263.2 |
| unknown_dates | 259.8 / 292.0 / 373.2 | 273.4 |

Largest GIN p95: 0.292s, below the two-second controlled budget. First-observation maximum (both backends): 0.267s; this was not an OS-cache flush. Exact retry median: 0.012s, excluded from fresh-query evidence. GIN arrays plus indexes measured 431,540 bytes (indexes alone 262,144); the isolated posting table plus indexes measured 1,490,944 bytes. Array storage is the sum of PostgreSQL datum sizes, not a whole-heap allocation estimate.

At this fixture size PostgreSQL chose a sequential scan for array overlap and a bitmap B-tree posting lookup. This establishes no GIN speed advantage. A separate profiled fresh common query identified PostgreSQL execute/wait round trips in permission-checked candidate/materialization owners as the measured limiter; overlap-plan execution was only a few milliseconds. Similar timings support choosing one canonical-array stack for lifecycle/storage simplicity, not a claimed performance win. Work/latency remain local/window-bounded; there is no production-scale or semantic-quality claim. The rerunnable command, raw samples, settings, plans and inclusive phase profile are in the [verification artifact](../../.scratch/pilot-roadmap/implementor/S07-reference-final.json).
