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

The correction-round-2 run at application revision `4bb5cd3` used PostgreSQL 16.15, Apple M3 Pro, twelve logical CPUs, macOS arm64 and one database session. Settings included 128 MB shared buffers and 4 MB work memory. Ten categories each had five warmups and twenty fresh samples per backend with alternating order. All 400 measured requests passed output/order/work checks with zero errors. Pages inspected 1,000 metadata references plus 1,000 candidates. Automatic categories use compiler v3 and its matching profile; three deliberate explicit/account/date categories preserve their existing controls. The installed automatic question retrieved old Latin support, and public comparison retained the old account despite 150 competitor posts.

| Category | GIN min / p50 / p95 / max ms | Posting p95 ms |
| --- | --- | --- |
| old_ko | 142.3 / 148.2 / 156.7 / 158.2 | 153.9 |
| old_ja | 153.0 / 159.3 / 171.9 / 235.8 | 172.4 |
| old_latin | 142.4 / 148.9 / 167.8 / 170.3 | 161.8 |
| common | 320.2 / 331.4 / 362.2 / 390.5 | 362.1 |
| exact_target | 144.6 / 149.7 / 160.3 / 163.6 | 159.9 |
| no_match | 129.7 / 133.5 / 143.2 / 143.2 | 140.0 |
| unpublished_negative | 127.4 / 131.4 / 138.2 / 140.1 | 140.1 |
| withdrawn_negative | 125.1 / 130.0 / 138.2 / 138.4 | 138.0 |
| prolific_accounts | 316.8 / 323.3 / 340.6 / 340.9 | 333.6 |
| unknown_dates | 313.7 / 324.5 / 337.2 / 342.9 | 343.2 |

Maximum GIN p95 was 0.362s, below the two-second controlled budget. The first-observation maximum across both backends was 0.347s without an OS/database cache flush. Exact retry median was 0.017s and is excluded from fresh evidence. GIN array datums plus indexes measured 423,348 bytes; the isolated posting table plus indexes measured 1,499,136 bytes. This is not a whole-heap comparison.

PostgreSQL chose a sequential array scan and bitmap B-tree posting lookup. No GIN speed advantage or before/after causal performance claim is made. Desktop background load and configuration are retained in the artifact; backends alternate to share noise. The separate common-query profile identifies SQL execute/wait round trips in candidate inspection/materialization as the measured limiter. The index mechanism, terms and version remain unchanged. Raw samples, plans, settings, output/work checks and profile were retained in `.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` as private implementation evidence unavailable in reader projections. This establishes the controlled local budget, not a production SLA or semantic-quality result.

## Automatic verification and exclusion amendment

Compiler `human-literal-scope-v4` pins `observed-human-fields-native-id-v1` for newly automatically derived question, brief and nonempty graph seed scopes. The product amendment restricts automatic relevance to exact selected observed scalar strings in caption/title/description/handle/nickname/display_name/biography, selected entity native IDs, and only the native_id of a validated typed ExternalKey. Structural identity components, dedicated URL/date fields, arbitrary fields, nested objects/lists, numbers/booleans and metric values cannot supply automatic logical hits. A year or URL actually written in allowed prose/native identity remains text. Ingestion owns the verification projection before logical counts and matched IDs; typed claim targets and OR/equal-field ranking rules stay unchanged. Account-mode nonmatches remain eligible.

Explicit text, deliberately supplied literal interests and old profile-less scopes retain broad selected-value compatibility. Existing GIN arrays are a valid superset accelerator and stay unchanged, including INDEX_VERSION and lifecycle. There is no index migration or rebuild. Default scope serialization omits absent profiles; old hashes, retries and saved membership retain their original meaning. New cursor contexts include the profile and mismatches fail explicitly. Structural candidates rejected during verification still consume inspection work.

Brief exclusions use only original human criteria and the exact pinned catalog/kind. Complete literal runs and resolved ID/name/alias spans are masked before positive aliases, including shorter overlapping aliases, without deleting fragments of another run or introducing excluded direct targets. Independent positive occurrences remain. Function words v2 adds the finite but/not/exclude/excluded/excluding forms after registered alias detection. It does not parse arbitrary negation or alter campaign rules. Limits, ambiguity diagnostics, raw-request reopening and historical compiler snapshots remain unchanged.

Nonempty graph text always retains the complete shared compiled seed and context. The final literal entity filter and traversal remain separate and unchanged. Seed support alone is not a visible entity match. Empty graph browsing remains bounded.

Compiler v4 checks each non-CJK Unicode alphanumeric alias edge independently. An adjacent non-CJK letter/number rejects that edge; a CJK transition permits it, including Latin/digit aliases attached to Kana/Hangul. Positive aliases and catalog-resolved exclusions use the same original matched spans. Multi-character CJK aliases remain valid inside CJK prose, and the one-character CJK safeguard and separate whole-span literal-exclusion rule stay unchanged. Accented edges cannot split a longer word into a new interest. Existing index, ranking, matching-profile and function-word versions stay unchanged. Saved scopes, digests, manifests and exact query/answer/cursor retries retain their recorded compiler; only new derivations use v4.
