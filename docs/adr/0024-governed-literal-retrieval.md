# Governed literal retrieval and pinned query scopes

Status: accepted for the local pilot.

## Decision

Ingestion owns versioned, deduplicated `text[]` term arrays on the canonical field rows and metric rows. These arrays use PostgreSQL core GIN overlap indexes. Knowledge supplies the exact restrictions for published assertions and metrics in the caller transaction. Knowledge owns these items:

- eligibility
- publication successors
- typed interpretation targets
- bounded windows
- ranking
- immutable query manifests
- opaque continuation state.

There is no external index service and no semantic or model query planner.

Index normalization applies NFKC and then Unicode casefold. It is pinned to the Unicode database version of the runtime. Tokenization uses runs of Unicode letters and numbers, and it splits CJK runs from runs of other scripts. In CJK runs, Han, Kana and Hangul characters make adjacent bigrams. The index uses no stemming, transliteration, morphology, inferred geography or model expansion. Original values and interpretation spans stay unchanged.

A non-alias CJK run of more than two characters needs two distinct grams that match in one selected field. A two-character run needs its exact gram. If a longer run has only one distinct gram, it needs the whole normalized run. One-character CJK requires a typed registered alias or an explicit canonical identity. A logical run counts only once across repetitions, fields and grams.

Native identity and the observed caption and handle values have equal weight. A caption is the text that is published with a social media post. A handle is the user name of an account on a social platform. Explicit text stays a normalized literal substring. Typed interests match only the supported, selected interpretations in the chosen publication. An alias in a human question is not a source association.

Generation visits at most 1,024 scalar values and 65,536 characters. It stores at most 4,096 deduplicated terms for each row. It excludes tokens of more than 256 characters. Limited or outdated indexing is explicit coverage, and it is never a claim of complete recall. Metric-only support indexes the native identity, not the metric values. Unpublished fields and other unselected fields of the same observation cannot establish relevance.

## Scope and retry

`derive_scope(question|human_brief, catalog_contexts, controls)` is pure, and it requires exactly one original human input. A question pins the registered workspace catalogs. A brief pins its exact catalog. A brief is a campaign brief: the input record that a marketer writes to start the plan for a campaign (a time-limited marketing project for a brand). See [GLOSSARY.md](../../GLOSSARY.md) for these terms.

UUID subjects are hard source filters. Separate `(catalog_id, kind, reference_id)` interests keep ambiguous human aliases. A small, versioned, multilingual list of function words permits generic browse with a diagnostic. Informative nonmatches stay empty. Insufficient short CJK cannot become browse. A direct empty KB or graph scope resolves explicitly to browse within the bounds.

The compiler removes whitespace-only controls. This removal does not change the retry identity of the raw request. Deliberate literals that contain only punctuation stay literal.

The immutable query scope pins these items:

- logical runs
- targets
- the compiler, normalization, index, ranking and function-word versions
- catalog IDs and digests
- diagnostics
- controls
- the selection mode.

One later exception (S15) applies to the logical runs. When a person deletes a conversation or the conversation expires, `KnowledgeQueries.remove_question_words` sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]` in the saved query of each turn answer. The other pins, the members and `scope_digest` stay. See [question removal](../knowledge.md#question-removal).

Answers and comparisons refer to that query, and they record its digest, method and context. The system compares the raw request for retry and acquires the locks before it reads the current catalog. New query claims and answer claims commit before model I/O. Legacy scopes and absent contexts stay unchanged and unrecorded. Their retry compatibility is limited to their original controls.

## Windows, ordering and continuation

By default, the application does 5,000 inspections of metadata plus candidates for each page. This value is configurable from 1 to 10,000. Members are 1–100, and answers are at most 20. A metadata unit is one publication-support reference, including duplicates. A candidate unit is one inspected bundle, including rejected, denied, superseded and nonmatching bundles. The system reports materializations, publications, accounts and limited indexing separately. These bounds do not limit the I/O or the latency of the planner or the index.

The committed frontier uses a monotonic identity position. The system allocates this position with sequence CACHE 1, only after it acquires the workspace publication lock. It holds that lock through commit. The first page captures the maximum committed position under that lock. Later commits cannot enter or suppress this frontier, and this includes transactions with older publication timestamps.

Metadata traversal uses frontier position descending, then member position ascending. Successor choice stays ordered by publication timestamp descending, then UUID descending. This order applies across the full frozen frontier, before the relevance filters. A zero-claim or nonmatching successor suppresses older membership.

In the inspected window, the system ranks with these keys, in this order:

1. Exact typed target or canonical subject hit, descending.
2. Distinct logical hits, descending.
3. Valid source capture time, descending.
4. Observation, derivation and publication UUID, ascending.

Unknown and future captures come after valid captures, with stable UUID ties. Publication, reinterpretation and reindex clocks never renew source freshness. Ranking is retrieval that is local to the window. It is not global recall, semantic entailment or campaign fitness (how well a creator suits a campaign).

Each continuation token is a random UUID. It refers to immutable state that knowledge owns. This state contains:

- the bound scope digest
- the workspace, actor, purpose, synthetic and method values
- the committed frontier
- the metadata keyset
- the ordered pending exact references.

The token does not encode source text, capture time or scores, and the state does not contain copies of them. A very small budget can issue metadata-only pages. Uninspected work and ranked remainders advance on later, new request identities. Exact retries open the same page again. Foreign, malformed, incompatible or missing state fails explicitly.

Current policy can withhold pinned support. It cannot substitute later publications. The state, the query and the next cursor commit atomically.

Account mode admits the best bundle for each supported, stable platform, namespace and native account. A native account is the account on the social platform itself, for example a TikTok account. Account mode admits round-robin extras only after these best bundles. The limits are at most three for each account on each page, 100 candidate accounts and 100 total members.

Brand relevance and term relevance give priority to support, but they do not exclude every lower-priority account. A brand is the company or product name that a campaign promotes. Inspected associations and admitted or selected accounts are distinct counts. Overflow references stay in the continuation.

Campaign rules, known seeds and incomplete or metric-only eligibility keep their separate contracts. Campaign rules are the rules in a campaign brief that select creators. There is no campaign paging loop and no Creator inference. A Creator is a person, group or organization behind one or more platform accounts. A brand can pay a creator for campaign content.

## Governed lifecycle

A new indexed display selection needs the process, display and retain permissions. A process selection needs the process and retain permissions. The system takes source locks before index locks and copy locks, and it holds the source locks through the manifest commit. Materialization, and dependent dispatch and finalization, check the permissions again. Existing saved purpose-aware reads keep their separate authority. Non-retained source-only support can still have a publication, but it cannot enter a new indexed selection.

These actions use operations that ingestion owns and the existing caller transaction:

- canonical writes and remaps
- duplicate recovery
- migration and backfill
- selected-source reconciliation
- purge.

A retention loss, a revoke or an expiry permanently marks the observation `retrieval_purged`. It also clears the term arrays of every derivation, including payloadless captures and inherited captures. A restoration, remap or rebuild cannot create them again. A new eligible observation is independent evidence. A process or display restriction alone does not create a retention tombstone.

Selective materialization validates ownership and reconciles only the nominated sources. A page does not hide unrelated lifecycle work of the workspace. Healthy historical readers keep compatible share locks, and the needed lifecycle update locks are taken before them. Cleanup is synchronous in these owner operations. It is not a background worker.

## Alternatives and reference evidence

PostgreSQL full-text search does not have the required configured analysis for Korean and Japanese. `pg_trgm` adds an extension and different candidate semantics. A normalized term-posting table can implement equivalent overlap semantics with a B-tree. It is the isolated benchmark alternative, not a second production stack. Core GIN keeps writes and purge together with the existing canonical rows, and it avoids one more retained row store.

`tools/benchmark_retrieval.py` creates a disposable PostgreSQL schema through the public ingestion and publication operations. It compares equivalent exact-reference overlap on the GIN backend and the posting backend, in alternate order. It uses five warmups and twenty fresh samples for each category. It checks for identical order, policy negatives and actual work. It records these items:

- first observations, separately from warm timings
- retry-cache timings, separately
- the database configuration
- the hardware and load
- plans
- index sizes.

The local reference budget is p95 ≤2 seconds for the complete public selection, materialization and manifest commit. This budget does not include the fixture build or the provider and model I/O. The implementation verification records the measured evidence. This decision does not claim a universal SLA or semantic or language quality.

S12 consumes the exact account and evidence manifest. S15 consumes the immutable query reference and the compiler context. S17 uses the same governed seed selection before graph projection. Embeddings, broader research and human acceptance of usefulness and language stay separate obligations.


## Correction contracts

UUID subjects stay hard restrictions and a retrieval rank bonus. Explicit literal or logical interests still need a qualifying hit in literal mode. Subject-only browse, independent typed targets and lower-priority account-mode eligibility stay intact.

The query scope and digest pin optional inclusive source-publication bounds. Ingestion evaluates these bounds before account and member admission. They are separate from capture and freshness. The predicate uses the exact, selected, observed date assertions. It uses the same last-observed assertion-ID order as the comparison assessor.

Unknown or unselected dates fail configured windows. Eligibility without a window does not change. Only a source-free predicate crosses the owner boundary. Default absent controls serialize exactly as before.

Compiler v2 limits the generated output. It does not reject human questions or briefs that were valid before. It keeps the first 64 normalized, supported logical runs in Unicode lexical order. It omits runs of more than 256 characters, and it limits targets to 100. The compiler sorts explicit references. It accumulates ambiguous alias groups across catalogs, and it admits each group atomically or omits it with diagnostics.

All contexts stay pinned. The compiler masks the actual matched alias spans and does not create fragments. Pinned overflow diagnostics and `derived_scope_limited_recall` disclose limited recall. If the removal takes away all informative interests, the result is insufficient mode. This also applies to briefs, and the result is never implicit broad browse. Existing explicit-control bounds and historical snapshots stay unchanged.

## Controlled reference result

The correction-round-2 run at application revision `4bb5cd3` used this environment:

- PostgreSQL 16.15
- Apple M3 Pro
- twelve logical CPUs
- macOS arm64
- one database session.

The settings included 128 MB shared buffers and 4 MB work memory. Each of the ten categories had five warmups and twenty fresh samples for each backend, in alternate order. All 400 measured requests passed the output, order and work checks, with zero errors. The pages inspected 1,000 metadata references plus 1,000 candidates.

The automatic categories use compiler v3 and its matching profile. Three deliberate categories (explicit, account and date) keep their existing controls. The installed automatic question retrieved old Latin support. The public comparison kept the old account, although there were 150 competitor posts (posts from other, competing accounts).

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

The maximum GIN p95 was 0.362s. This is below the two-second controlled budget. The first-observation maximum across both backends was 0.347s, without a flush of the OS or database cache. The exact retry median was 0.017s, and it is not part of the fresh evidence. GIN array datums plus indexes measured 423,348 bytes. The isolated posting table plus indexes measured 1,499,136 bytes. This is not a whole-heap comparison.

PostgreSQL chose a sequential array scan and a bitmap B-tree lookup of the postings. This record makes no claim of a GIN speed advantage and no before/after causal claim about performance. The artifact keeps the desktop background load and the configuration. The backends alternate so that they share the noise.

The separate profile of the common query identifies SQL execute and wait round trips as the measured limiter. These round trips occur in candidate inspection and materialization. The index mechanism, terms and version stay unchanged. The run kept the raw samples, plans, settings, output and work checks, and the profile in `.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` as private implementation evidence. This evidence is unavailable in reader projections. This result establishes the controlled local budget. It is not a production SLA or a semantic-quality result.

## Automatic verification and exclusion amendment

Compiler `human-literal-scope-v4` pins `observed-human-fields-native-id-v1` for new automatically derived scopes of questions, briefs and nonempty graph seeds. The product amendment restricts automatic relevance to these values:

- exact, selected, observed scalar strings in caption/title/description/handle/nickname/display_name/biography
- selected entity native IDs
- only the native_id of a validated typed ExternalKey.

These values cannot supply automatic logical hits:

- structural identity components
- dedicated URL and date fields
- arbitrary fields
- nested objects and lists
- numbers and booleans
- metric values.

If a year or a URL is actually written in allowed prose or native identity, it stays text. Ingestion owns the verification projection before the logical counts and matched IDs. Typed claim targets and the OR/equal-field ranking rules stay unchanged. Account-mode nonmatches stay eligible.

Explicit text, deliberately supplied literal interests and old profile-less scopes keep broad compatibility with selected values. The existing GIN arrays are a valid superset accelerator. They stay unchanged, and this includes INDEX_VERSION and lifecycle. There is no index migration or rebuild.

Default scope serialization omits absent profiles. Old hashes, retries and saved membership keep their original meaning. New cursor contexts include the profile, and mismatches fail explicitly. Structural candidates that verification rejects still consume inspection work.

Brief exclusions use only the original human criteria and the exact pinned catalog and kind. The compiler masks complete literal runs and resolved ID, name and alias spans before positive aliases, and this includes shorter overlapping aliases. The mask does not delete fragments of another run, and it does not introduce excluded direct targets. Independent positive occurrences stay.

Function words v2 adds the finite but/not/exclude/excluded/excluding forms after registered alias detection. It does not parse arbitrary negation, and it does not change campaign rules. Limits, ambiguity diagnostics, the reopen of raw requests and historical compiler snapshots stay unchanged.

Nonempty graph text always keeps the complete shared compiled seed and context. The final literal entity filter and traversal stay separate and unchanged. Seed support alone is not a visible entity match. Empty graph browse stays bounded.

Compiler v4 checks each non-CJK Unicode alphanumeric alias edge independently. An adjacent non-CJK letter or number rejects that edge. A CJK transition permits the edge, and this includes Latin or digit aliases that attach to Kana or Hangul. Positive aliases and catalog-resolved exclusions use the same original matched spans.

Multi-character CJK aliases stay valid inside CJK prose. The one-character CJK safeguard and the separate whole-span literal-exclusion rule stay unchanged. Accented edges cannot split a longer word into a new interest. The existing index, ranking, matching-profile and function-word versions stay unchanged. Saved scopes, digests, manifests and exact query, answer and cursor retries keep their recorded compiler. Only new derivations use v4.
