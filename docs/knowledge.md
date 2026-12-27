# Shared knowledge contract

[`smi_knowledge`](../src/smi_knowledge/__init__.py) owns Brand and Product references, versioned interpretation catalogs and provisional caption interpretations. A Brand is the commercial identity under which a company sells products. A Product is an item or a product family that a brand sells. A caption is the text that an author publishes with a post.

A caption interpretation is a derived claim about a reference or a meaning in that text. See the [glossary](../GLOSSARY.md) for the full definitions. Preparation reads frozen datasets through `EvidenceSetReader` or exact ingested support through `IngestedEvidence`. Explicit publication uses the same support, which ingestion owns. These operations do not change source observations.

The implemented contract includes these operations:

- caption preparation that is bound to a dataset
- automated caption preparation that is based on support
- explicit publication by identity
- bounded literal queries over the current knowledge base (current KB), with pinned results

The sections below also describe three installed operations: bounded extractive answers to free-form questions, saved conversations of these questions (S15), and an explicit follow-up from a gap to approved enrichment. Enrichment is the acquisition of missing, stale or incomplete knowledge. Semantic retrieval and autonomous research are still [operational targets](functional-requirements.md).

## Business references and catalog

`Catalog` contains a `catalog_id`, a format `version`, Brand references, Product references and topic labels. Each entry has a stable ID that a human defines, a preferred name and literal aliases. Products also name their brand and their supported specificity (`family` or `variant`).

A family is a product line. A variant is one specific version in a family, for example one shade. The vocabulary for product categories and markets is in configuration. The extraction core accepts other catalogs, and its objects do not change.

Only a trusted human in the configured workspace can use `KnowledgeStore.register_catalog(catalog, actor)`. Brand and Product references are attributable human configuration. They are not platform facts that are independently verified.

A product ID cannot silently change its brand or its preferred name. An existing catalog ID pins its document digest. A change needs a new catalog ID. References keep their business IDs across catalogs.

The [beauty catalog](../examples/catalogs/beauty-v1.json) (a catalog for cosmetics products) is configuration for local development. It recognizes explicit family names, for example ヒーロークッション, and selected phrases for competing products. A generic mention of a cushion (a type of makeup product) gives only a topic. It does not identify a particular product family. The `curation` labels of the source are not extraction input. They are also not reference labels for accuracy measurement.

## Preparation and support

`KnowledgeStore.list_catalogs(actor, connection=None)` gives the catalog IDs, digests and registration attribution of one workspace. A transaction of the caller holds the catalog registration frontier through its dependent checkpoint. The operation returns human configuration metadata. It does not return interpretations that are derived from sources. `catalog` reads the exact selected configuration.

`KnowledgeStore.prepare(dataset_id, catalog_id, actor, request_id="initial")` creates a retry-safe `caption-literal-rules-v1` run. The run pins the registered catalog, the frozen dataset, the method version and the preparation request ID. It records the requesting actor, the preparation time and the actual counts of members that are processed, unavailable, not retained or superseded. Human callers and automation callers can prepare. Only humans can register business configuration.

```mermaid
flowchart LR
    Catalog[Human catalog] --> Rules[Pure caption rules]
    Reader[EvidenceSetReader process view] --> Rules
    Rules --> Claims[Typed values and exact spans]
    Status[EvidenceSetReader support health] --> Gate[Current process and retention checks]
    Claims --> Gate
    Gate --> Store[(Knowledge assertions)]
    Store --> Read[Policy-filtered knowledge read]
    Status --> Read
```

Each stored interpretation identifies its canonical content subject, its source caption assertion and its observation. Its excerpt must be equal to the original caption slice at its `[start, end)` offsets. Offsets count Unicode code points, as in a Python string slice. When a browser client highlights text that contains emoji, it must account for UTF-16 indexes. The record keeps the basis `derived`, the review status `provisional` and the method and catalog versions of its run.

| Predicate | Value and scope |
| --- | --- |
| `brand_mention` | A literal alias matches a configured Brand reference |
| `product_mention` | A literal alias matches a Product reference at catalog specificity. The rule marks competing matches for the same span as ambiguous |
| `script_evidence` | Kana characters (Japanese phonetic characters) are present. The actual caption language stays unknown |
| `topic_mention` | A configured topic phrase occurs. The rule does not assess the stance (the attitude of the author) |
| `literal_marker` | A literal PR marker or Qoo10 reference occurs. A PR marker is a caption label that marks a post as advertising. Qoo10 is an online marketplace |

A literal mention does not establish these items:

- use of the product
- endorsement (a public recommendation of the product by the author)
- product efficacy (proof that the product works)
- audience geography (the countries where the audience of the account lives)
- a sponsorship agreement (a contract in which a brand pays for the post)
- conversion (a user action that the brand wants, for example a purchase)

Negated, comparative or uncertain sentences still contain mentions. The rule does not resolve their stance or the actual product identity. A span that is technically exact is still only a provisional semantic interpretation.

The method makes no model calls and no platform calls. It treats captions as data. It does not read credentials, execute caption instructions or generate universal account scores. A future extraction method can use the same support envelope after an evaluation of its references, value types and semantic quality.

## Support-based preparation and reinterpretation

`KnowledgeStore.prepare_support(support, catalog_ids, actor, request_id=..., connection=None, include_synthetic=False)` prepares exact ingested support. It does not create a frozen dataset. `support` is an ordered tuple of 1–100 `SupportReference` values with distinct observations.

`catalog_ids` is a tuple of unique registered workspace IDs. Synthetic support needs explicit development visibility. The port applies only deterministic caption rules. It makes no provider calls and no model calls.

Each support run pins these items:

- the ordered IDs of observations, derivations, assertions and metrics
- the catalog, method and request
- the identity and kind of the original producer
- the synthetic mode
- a source-free input digest

The unique key of a support run is `(workspace, catalog, method_version, request_id)`. Frozen runs keep their existing key, which has the scope of a dataset. Under an existing run identity, a change to the support, catalog selection, producer or synthetic mode conflicts with `knowledge_preparation_request_conflict`. An equal retry returns the original run and claim IDs and the coverage, with the tombstones. `preparation_metadata(run_id, actor, connection=None)` exposes the source-free original lineage for receipt validation. It does not need the current permission for source values.

The complete batch of selected catalogs uses one savepoint. Invalid claim spans or values, invalid caption value types or more than 1,000 selected claims raise `InterpretationFailure` and roll back that batch. There is no successful truncated subset. Failures of source policy, derivation, workspace and database stay separate. Coverage shows these cases separately:

- no catalogs
- missing captions
- processed pairs of caption and catalog with zero matches
- retention exclusions
- prepared claims

Counts across catalogs describe pairs, not distinct posts. The selection of the worker includes every registered catalog. There is no active flag and no filter for a default catalog.

`read` and `read_interpretations` dispatch to the original public source reader of each run. Support runs keep exact source references in metadata. They do not keep caption copies. A selected claim depends on its original observation, derivation and assertions, not on unrelated members of the preparation batch. Thus a publication with only real support can select real claims from a mixed development batch, and it does not expose synthetic support.

Reads of a full run keep the visibility checks for the full original batch. The current process and display checks and the derivation health govern use. On reads, a retention loss, expiry or withdrawal purges every claim value and excerpt that the workspace owns for the affected observation. This includes copies outside the selected publication or run. A restoration or a retry of the same request cannot create purged copies again. Frozen runs keep their existing behavior.

To reinterpret an existing ingestion run explicitly, use fresh identities for preparation and publication. This recipe uses the public Python interface. Before you run it, set `SMI_DATABASE_URL`, `RUN_ID` and `CATALOG_ID` in the shell.

The recipe prints the new publication identity. Set `SMI_INCLUDE_SYNTHETIC=yes` only for development evidence. To retry the same operation, keep the printed request identity. A new invocation deliberately creates new work.

```bash
uv run --locked python - <<'PY'
import os
import uuid
from smi_ingestion.db import Database
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications, KnowledgeStore

db = Database(os.environ['SMI_DATABASE_URL'])
actor = ActorContext('local', 'explicit-caption-worker', 'automation')
synthetic = os.environ.get('SMI_INCLUDE_SYNTHETIC') == 'yes'
request_id = f'reinterpret:{uuid.uuid4()}'
print(request_id, flush=True)
with db.connect() as connection:
    support = IngestedEvidence(db).select_run(os.environ['RUN_ID'], actor,
        include_synthetic=synthetic, connection=connection)
    prepared = KnowledgeStore(db).prepare_support(support, (os.environ['CATALOG_ID'],), actor,
        request_id=request_id, connection=connection, include_synthetic=synthetic)
    publication = KnowledgePublications(db).publish(support, actor, request_id=request_id,
        interpretation_ids=tuple(prepared['interpretation_ids']), connection=connection,
        include_synthetic=synthetic)
print(publication)
PY
```

This creates a successor publication. It does no acquisition and no freshness renewal, and it does not rewrite old results. New searches choose its exact membership. They do not merge old claims. The [tasks](tasks.md#bounded-worker-and-outcomes) document describes the automatic preparation of the worker and its contract for failure and recovery.

## Explicit knowledge publication

`KnowledgePublications.publish(support, actor, request_id=..., interpretation_ids=(), include_synthetic=False, connection=None)` makes one bounded selection of already-ingested support available. A knowledge publication is a versioned release of ingested evidence and supported interpretations for KB queries. `support` is an ordered tuple of `SupportReference` values that ingestion owns: exact observation, derivation, assertion and metric IDs. The operation accepts fresh ingestions and imported observations. It does not create or extend an evidence set.

The operation can publish an account with a stable identity from a source, while its profile and interpretation attributes stay unknown. The operation rejects references without ingested assertions. Callers cannot submit arbitrary interpretation values. They cannot change a literal caption mention into a fact about efficacy or audience.

`IngestedEvidence.select_run(run_id, actor)` supplies up to 100 applied observation references with their current exact assertions and metrics. Public callers can select a subset. They can also make a reference to a narrower membership of assertions and metrics.

Each reference supports at most 1,000 assertion and metric IDs. Publication validates every identity and its owning workspace, current derivation and process permission. Optional interpretation IDs must identify existing supported caption interpretations whose exact source assertion is in the selection. Their catalog, method, basis, provisional review state and producer stay attributable to their original knowledge run.

All publication rows and the membership commit in one transaction. The ingestion owner and the knowledge owner hold the support locks until the commit. Thus policy withdrawals and derivation changes serialize against the publication. If any member is invalid, the operation rejects the complete request.

A workspace and request ID binds the ordered support, the interpretation selection, the publication method version, the synthetic mode and the actual producer. Identical concurrent retries return one publication. A change to that payload or producer returns `publication_request_conflict`. A retry of a withdrawn publication keeps its identity. It does not publish denied text again.

`KnowledgePublications.list(actor, limit=None, newest_first=False)` returns committed publication metadata that contains no source content. `read(publication_id, actor, purpose="display")` reopens the exact membership, the producer, the publication method and time, the original coverage and the current support counts. Members keep their capture, source-as-of and ingestion times, their source publication assertions and their mapper and policy versions. The knowledge publication time never refreshes an old capture. Process reads and display reads apply their own permissions. Denied members expose only IDs and support health.

Superseded members keep their old IDs and need review. They do not use a new derivation. List and read exclude synthetic publications, unless development visibility is explicitly enabled. List and read accept a `connection` that the caller owns. The source and derivation locks stay held until the dependent transaction commits. A read holds a shared lock on the interpretation rows until then. Thus other reads continue, and a purge waits. A supplied list limit must be from 1 to 1,000.

`KnowledgePublications.find_request(request_id, actor, include_synthetic=False, connection=None)` returns these items, or `None`:

- the committed source-free publication identity
- the actual producer
- the original coverage
- the exact ordered `support` IDs of observations, derivations, assertions and metrics
- the `interpretation_ids`

This metadata stays available after a source withdrawal. Reads of values under the current policy stay with `read`. The operation can join a transaction that the caller owns.

A request ID establishes publication idempotency. It does not establish authority over the task of another owner. Task recovery also needs its own atomic publication receipt, a durable prepared membership and a run validation that the source owns. A valid recovery keeps the original producer and the historical update before the filter for unchanged support.

`KnowledgePublications.unpublished(support, actor, include_synthetic=False, connection=None)` finds selections of captures and mappings that are not already usable in committed publications. One-way `content_version` identities, which the source owns, bind the payload, provenance, times, methods and selected logical fields and metrics. They are independent of fresh UUIDs. Both sides need the current process permission and the current derivation health. Later captures and mappings are distinct.

A new ingestion time or publication time alone does not make a capture new. The operation fills legacy publication identities lazily through public reads of permitted support. This operation helps tasks to report accurately that there is no update. It does not publish. It does not establish that something is new in the market.

The publish and unpublished operations accept a connection that the caller owns. The support locks and the legacy identity updates stay in that connection. Task execution uses its owning session for the actual fencing of effects. Two different tasks can both select the same capture before one of them commits. This is not novelty admission across tasks.

A publication stores IDs and count metadata, with no additional copies of source text. `KnowledgeStore.read_interpretations` still governs the selected interpretations. It reads identities across existing runs, checks dependencies again under transactions that the caller owns, and purges values and excerpts after a retention withdrawal.

A restoration of permission or a retry of a publication does not reconstruct purged interpretations. A source-only publication does not need retention permission for an additional copy, because it creates no copy. The canonical values of the source owner keep their existing lifecycle, which other documents describe separately. When another publication is added, the frozen evidence membership and the support of earlier publications do not change.

Operators can use `smi-ingest publish-knowledge RUN_ID --request-id ID`. To select a bounded subset, they can repeat `--observation-id`. To include existing claims, they can repeat `--interpretation-id`.

`inspect-publication PUBLICATION_ID` reopens the publication. Both commands use a named local human actor. Workers use the trusted Python interface with their actual automation context. The local browser links committed publications at `/knowledge/publications` and exact details at `/knowledge/publications/PUBLICATION_ID`. Search, task submission and acquisition are separate operations.

`KnowledgePublications.usable_publications(support, actor, include_synthetic=False, connection=None)` resolves the publication IDs that cover every exact capture, mapping and selection, under the current process permission and derivation health. If any selected support is unavailable, superseded or unpublished, it returns an empty result. It keeps the policy locks on a connection that the caller owns. These links establish current usability. They never establish task ownership for the caller or a new publication.

The offline discovery history uses them to recognize successful retrievals with no update, in which the support is already published. [Avoidance](tasks.md#capture-based-discovery-avoidance) (the decision to skip a repeated retrieval) does not change the exact older results and the source metric definitions.

## Assistant and recommendation boundary

The bounded query implementation below supplies exact published support across acquisitions. Assistant answers and recommendations keep that actual membership and the current policy contract. A recommendation is an ordered list of candidate creator accounts for a campaign. A campaign is an internal planning record for a marketing activity of a brand. Answers and recommendations add their own versioned methods and coverage profiles for specific attributes.

The system can recommend an account with a stable identity and at least one permitted ingested source observation, also when its profile information is incomplete. Missing attributes stay unknown. They can be a reason for enrichment. They do not silently become zero or a claim of a complete history.

The installed bounded assistant answers free-form questions from existing KB knowledge with extractive findings. The installed follow-up on the task side generates a template for the purpose of a gap. The template has an explicit query, subject and time scope from a human, for refresh, fill or expansion research. Each exact proposal from the assistant needs actual human approval.

The follow-up permits scopes that are independently approved and that go outside the scheduled keywords. The approval on the server is bound to the actual task. No claim of tool or caller origin can bypass it. Pure KB reads and automated shortlist saves do not need this enrichment approval. A shortlist is a saved list of candidate creator accounts for a campaign.

Approved work uses asynchronous acquisition, then ingestion, normalization and KB publication. A newly fetched tool response cannot directly support an answer. The system cannot use it before the publication gate.

The acknowledgment, the status and the completion notification show a successful fetch separately from a usable KB update. Later queries can use the updated knowledge. The existing knowledge preparation, explicit publication and source-policy reconciliation are foundations. The [campaign and exactly approved-proposal offline task](tasks.md) now records these items:

- durable execution
- fencing of competing workers for each task
- recovery
- partial outcomes
- simulated waiting
- a durable local completion inbox

The [assistant enrichment journey](tasks.md#assistant-knowledge-gap-enrichment) composes those owners without a new acquisition provider or model provider. The optional [email channel](user-guide.md#25-inbox-and-email-notifications) can send a source-free message about a completion. Broader autonomous research is still future work. The bounded free-form answer operation below reads only existing published knowledge.

## Persistence and source policy

Knowledge migrations install their own tables after the ingestion schema. The `migrate` command of the local CLI runs both. Brand, Product and catalog records stay separate from the account and content entity kinds of ingestion. The [ERD](data-model.md#implemented-shared-knowledge-model) documents the physical relationships.

Preparation persists claims only for current support with processing and retention permission. Display permission alone cannot authorize extraction. Before a run commits, the evidence interface locks the source policy and derivation health and checks them again. A withdrawal during extraction causes `knowledge_support_changed` and rolls back the run. If a caller repeats the same request ID in one workspace, dataset, catalog and method, the operation returns the existing run.

To prepare again explicitly after evidence permissions recover, or when another preparation is necessary, choose a new request ID. This creates a successor run with the same semantic configuration. It keeps the coverage, interpretation IDs and tombstones of the earlier run. The default `initial` request keeps the existing caller behavior. The migration moves legacy rows to that ID and does not replace their history.

`KnowledgeStore.read(run_id, actor, purpose="display")` checks the policy again and returns the exact interpretation IDs and support references. The process view applies the processing permissions instead. For denied support, the read returns tombstones that contain only metadata. A superseded caption returns `review_required`. A new caption never silently replaces the original support.

`KnowledgeStore.reconcile(dataset_id, actor)` removes retained `value` and `excerpt` copies when their observation no longer permits retention. This includes expiry and revocation. Reads and preparation start reconciliation automatically.

`KnowledgeStore.reconcile_support_runs(actor, include_synthetic=False, limit=None)` does the same for the copies of task-built runs, which have no dataset. It reads the current policy of each supported observation in pages of 500 observations, with one transaction for each page. It returns the number of purged copies. Without `limit`, one call purges each copy that is due, so a second call returns 0. With `limit`, one call purges at most that number and can leave copies. Repeat the call until it returns fewer than `limit`. The run, its support IDs and the publication membership stay.

Operators can reconcile explicitly after policy changes. Permitted dependency and audit metadata stays. A restoration of permission or a retry of the same request does not reconstruct purged values. Explicitly new work uses a new preparation request ID and checks the current permissions again.

This is synchronous reconciliation during knowledge operations. It is not an autonomous cleanup worker. The source evidence store still owns the cleanup of raw payloads. Canonical source values and input files that the operator manages keep their lifecycle, which other documents describe separately. Future campaign reasons and caches must take part through their own dependency tracking.

## Translation-assisted review

`KnowledgeStore.review_packet(run_id, actor)` generates a packet over the exact dataset, with checks against the current policy. Each available item includes these values:

- its reference to the post and the source assertion
- the original caption
- the proposed values and exact spans
- fields for the translation, the translator or method, the reviewer judgment, the materiality and the ambiguity

The packet labels synthetic challenges for negation, comparison and uncertainty separately. They are not dataset members.

The named rubric is `caption-support-review-v1`. Reviewers label items `supported`, `unsupported`, `ambiguous` or `not_assessable`. They also record if an error changes a finding or a candidate decision. The packet records the provisional provenance of the development set. If the same captions are used to develop the rules and to check them, this does not establish held-out generalization.

Translations and human judgments start empty, with the status `pending_translation_assisted_review`. This implementation prepares the packet. It does not fabricate translation results, claim accuracy on the Japanese originals or record reviewer acceptance. Consequential semantic judgments stay provisional until the accepted review is done.

The module generates the packet on demand, with checks of source display and retention. The application stores no cached packet file. If an operator saves an export, that export is an external copy. That copy needs its own retention management.

## Bounded current knowledge queries

`KnowledgeQueries(db, workspace_id="local").search(QueryScope(...), actor, request_id=..., purpose="display", include_synthetic=False)` searches committed publications. It returns a durable `result_id` with the actual selected support manifest. It needs no acquisition or enrichment approval, and it does no external I/O.

A new calculation of indexed filters needs the current **process**, **retain** and requested output-purpose permissions. A display grant alone cannot authorize a new search. `purpose="process"` permits downstream calculation. It does not grant display rights.

`QueryScope` accepts these values:

- a case-insensitive literal `text` of at most 500 characters
- at most ten exact `platforms`
- at most twenty canonical `subject_ids`
- optional timezone-aware `captured_from` (inclusive) and `captured_to` (exclusive) timestamps
- an optional nonnegative `max_age_seconds` (at most `2**53 - 1`)
- `limit` from 1 to 100

Filters combine at the scope of an observation member. Empty filters admit the bounded published scope. This includes accounts from a source that have incomplete profiles.

Text matches individual observed assertion values, native identities or supported published interpretation values. It does not join separate fields into invented text. It does not match placeholders for a missing state. The search uses a deterministic literal retrieval order in the local window. It uses no semantic or vector search and no graph traversal.

Queries use the [governed literal retrieval contract](adr/0024-governed-literal-retrieval.md) to inspect a bounded window of committed publications. The default combined budget for metadata and candidates is 5,000. `scan_bound=1..10000` configures it. `limit=1..100` bounds the members. Every inspected reference to publication support and every inspected candidate uses work. This includes duplicates and rejects.

The query chooses the successor for each observation and derivation across the frozen committed frontier, before the relevance filters. A successor with zero claims or with no match suppresses older claims. The query does not make a union of catalogs or historical claims. The query ranks results in the inspected window by exact typed interest, distinct logical-run hits, valid source capture recency and stable IDs. This is not a global rank and not complete recall.

`QueryScope` keeps the filters for UUID, platform and capture, and the explicit normalized literal text. It also pins these items:

- the derived logical terms
- the typed catalog targets
- the versions of the compiler, normalization, index and ranking
- the catalog contexts
- the diagnostics
- the mode and the work bounds

The versioned text-array GIN index of ingestion verifies the exact boundaries of selected fields. Metric and native identity stay available. A new selection needs process, retain and the requested purpose. A historical reopen keeps the pinned membership for its purpose.

Legacy v1 answers keep their original process and display guard. Answers from the indexed query method also need retention at dispatch, finalization and reopen. Source-only publications that are not retained cannot go into the new index. Permanent index tombstones for observations stay after permission restoration, remapping and backfill.

`coverage` reports these items: inspections of metadata and candidates, publications, materializations, members, exclusions, limited indexing, freshness, the rank in the local window and `result_limit_reached`. Its opaque `continuation` binds the scope, context, producer, purpose, synthetic mode, methods and committed frontier. For the next page, use a new request identity and `dataclasses.replace(scope, continuation=token)`. An equal retry reopens the exact order and the next token. Rejected trailing candidates move the cursor forward.

Tokens and state contain exact reference IDs and keyset positions. They contain no copied source text, timestamps or scores. Invalid, foreign or incompatible continuations fail. `unknowns` always declares that the coverage of the market and the window is incomplete. An empty result does not establish absence.

Freshness uses the **source capture time** and the explicit threshold of the caller. If there is no threshold, the result is `not_assessed`. A missing or future capture time returns an explicit unknown.

Source-as-of, ingestion time, source-publication assertions, derivation time and knowledge-publication time keep their separate meanings. Source permission (`availability`) and derivation health (`support_status`) are independent of age. Current support that is stale but otherwise permitted stays searchable, with the label stale. New searches exclude unavailable and superseded support.

The atomic manifest stores these items:

- the ordered IDs of publications, observations, derivations, assertions, metrics and interpretations
- the mapper and policy versions
- the run, catalog and method versions of interpretations
- the publication method, time and producer
- the original freshness assessment

It stores no source values, captions or interpretation excerpts. Public publication reads join the query transaction. They hold the source and derivation locks until the manifest commits. A new query selection and a publication commit share a lock on the publication frontier of the workspace. A `connection` that the caller owns on `search` or `read` keeps these locks until a dependent comparison commits.

The workspace and request identity binds the scope, purpose, synthetic mode, method and actual producer. An identical concurrent retry reopens one result. A changed request conflicts. Automation actors that the caller generates stay automation authors. The query infers no human endorsement.

`read(result_id, actor, purpose="display", include_synthetic=False)` reopens the saved selection through the publication owner, under the current requested read permission. It never runs the query again. The original coverage, versions, order, times and producer stay fixed. `current_coverage` reports unavailable or superseded members.

Each permitted member gets a current assessment of capture age. A later publication can appear in a new query. It cannot change an old manifest. If display is still permitted, a historical display result can stay readable after the process permission is removed.

A process reopen applies the process permission. After a withdrawal, the read returns source tombstones with only metadata and governed interpretation tombstones. By default, the read excludes synthetic support. Synthetic support needs explicit development visibility on both search and reopen. `KnowledgeStore` still owns the cleanup of interpretations that depend on retention.

`account_support(result, actor)` projects stable account keys from the permitted exact search or read result. The keys are account subject identities on assertions or metrics, and observed assertions about the author of a post. It does not use handles (the user names that an account owner can change) or URLs as identity. It does not need observed profile values.

`statuses(result_id, actor, connection=None)` returns the content-free current permissions for process, display and retention and the derivation health for the pinned source support. It holds the source locks in a transaction of the caller. It does not lock interpretation copies. Campaigns use these interfaces for eligibility in a comparison and for dependent policy checks. A comparison evaluates candidate creator accounts against the criteria of a campaign.

`member_support(result_id, actor, include_synthetic=False, connection=None)` returns, for each pinned member of the result, `readable`, `can_process`, `can_display`, `can_retain`, `current` and `claims_supported` (every pinned interpretation of the member is supported). It checks each member alone: a stored source policy that cannot be read gives `readable: false` and no permission for that member only, where `read` and `statuses` stop for the whole result. It reads no source or interpretation value. The alert investigation uses it to find lost support beside a damaged member (S22-GF4).

The local browser exposes `/knowledge/search` and `/knowledge/results/RESULT_ID`. The CLI exposes `search-knowledge` and `inspect-query`. These surfaces use the same public operations. They keep the named local human actor and show only current permitted source text. Technical checks do not establish language quality, semantic usefulness or complete coverage.

## Local commands

```bash
uv run smi-ingest migrate
uv run smi-ingest register-catalog examples/catalogs/beauty-v1.json
uv run smi-ingest prepare-knowledge jp-kbeauty-tiktok-public-video-sample-2026-10-05 beauty-caption-lexicon-v1
uv run smi-ingest prepare-knowledge jp-kbeauty-tiktok-public-video-sample-2026-10-05 beauty-caption-lexicon-v1 --request-id refresh-1
uv run smi-ingest inspect-knowledge RUN_ID
uv run smi-ingest publish-knowledge INGESTION_RUN_ID --request-id publication-1 --observation-id OBSERVATION_ID
uv run smi-ingest inspect-publication PUBLICATION_ID
uv run smi-ingest search-knowledge --text APRILSKIN --platform tiktok --max-age-seconds 604800 --request-id search-1
uv run smi-ingest inspect-query RESULT_ID
uv run smi-ingest review-packet RUN_ID
uv run smi-ingest reconcile-knowledge jp-kbeauty-tiktok-public-video-sample-2026-10-05
uv run smi-ingest reconcile-knowledge --task-runs --limit 500
```

`reconcile-knowledge` needs a dataset ID or `--task-runs`, and not both. `--limit` works only with `--task-runs` and takes 1 to 10000.

Use the `run_id` that preparation returns. Synthetic input needs the explicit `--include-synthetic` flag. All actions keep the trusted local workspace and actor context. These commands prepare knowledge. They do not prepare a campaign or a confirmed shortlist.

## Bounded free-form knowledge answers

`smi_assistant.KnowledgeAssistant(db, workspace_id="local", model_route=None, model_transport=None, model_credential=None)` composes the current `KnowledgeQueries` and the established shared transport for Responses and accounting. `migrate()` installs the knowledge and cost prerequisites and its answer table. `smi-ingest migrate` includes it. Source facts stay with their existing owners. This application is above both retrieval and transport. Thus campaign transport stays out of knowledge storage.

`ask(question, actor, request_id=..., scope=None, include_synthetic=False)` accepts a human question of at most 4,000 UTF-8 bytes. The default scope does these things:

- It derives literal interests from the original human question and the pinned registered workspace catalogs.
- It uses the budget of 5,000 inspections.
- It selects at most 20 members.
- It assesses the capture age against 30 days.

A `QueryScope` that is not null but is blank or contains only whitespace also derives automatically. The compiler removes whitespace from the compiled interests, but the original raw controls still bind retries. Explicit terms and targets stay deliberate input. A generic question with only function words gets a bounded browse with a diagnostic. Informative questions with no match and short CJK text that is not sufficient stay empty. Lock and reopen the raw request before you consult the current catalogs.

The answer refers to one compiled query scope and records its digest, compiler and context. The scope does not change, with one exception: the deletion or expiry of a conversation removes the question words of its turn answers (see [question removal](#question-removal)). Then `scope_digest` and the members stay. Retries never derive again or dispatch again. This is a bounded sample of publications. It is not semantic retrieval or complete market coverage. Pending or unpublished acquisition material never goes into it. Existing knowledge needs no enrichment approval.

The method projects at most 100 observed assertions, metrics and supported published interpretations in query order. It keeps their distinct bases and original dates. Fields with a missing state stay missing information. The method saves the actual support IDs and the input truncation together with the exact full query manifest. One model request without tools selects up to 20 unique supplied IDs and one fixed limitation: `bounded_support`, `missing_information` or `ambiguous_question`.

The independently validated output cannot add factual prose, citations, actors, roles, tools, approval, search authority or spending authority. The application renders the governed original values as **extractive findings**. A mention does not establish efficacy, sales or audience location. This relevance judgment is not semantic entailment, factual verification or completeness. See [ADR 0017](adr/0017-exact-supported-answers.md).

The model input JSON has a limit of 128 KiB. The explicit trusted route adds more bounds for the full request, the response, the deadline, the tokens and the output. A missing route, credential, configuration, rate or admission and an oversized context give visible blocked outcomes. When the model input with conversation context is larger than 131,072 bytes, the answer is `blocked` with the reason `answer_context_bound_exceeded`. This occurs before any model call and before any cost reservation. Empty support gives an explicit missing-information result with no call. Invalid, incomplete, meter-failure and uncertain responses stay visible without fallback. Valid reported usage settles, also for invalid or stale answers.

Unknown usage keeps the liability. All cost operations carry the requesting human. Generated authorship has the separate label automation. The answer pins the actual model snapshot, the measurement basis, the method, schema and bounds, the input IDs, the usage and the operation link. Simulated input bounds stay a declared contract for a fake service. Provider execution keeps the existing explicit runtime gates.

Claims commit before I/O. A retry with the identical workspace, request, question, scope and actor reopens the same answer. This includes an interrupted in-progress claim. A changed retry conflicts. If a response is lost, there is no automatic reissue.

After the shared allowance decision, an admission guard reopens the exact inputs under the current process, display and derivation checks. It keeps the source locks until the dispatch commits. A refusal commits no dispatch liability and no fabricated zero usage. Model I/O spans no database transaction. Before finalization exposes a successful selection, it checks all exact inputs again.

`read(answer_id, actor, include_synthetic=False)` reopens an answer without a configured transport. It keeps the historical input membership, the model, method and configuration, the requesting human and the usage. The read gets the source values and interpretation states again through the exact query, under the current policy. If any full input loses the process or display permission or the current support health, the read withholds all derived selected IDs and findings. Support that is independently permitted stays available for inspection.

The answer table contains no automatic copies of text from sources, so no purge is necessary in it. The read evaluates freshness again, separately. These items stay explicit: stale captures, source-as-of unknowns, gaps that the source declares, ambiguous or missing output, truncation and incomplete coverage. A new question can see later committed publications. This does not change an older answer.

The conversation screen of the local review application (`/knowledge/questions`, `/knowledge/conversations/{conversation_id}` and `/knowledge/answers/{answer_id}`) exposes this journey through [saved conversations](#saved-conversations). The old question form and its `POST /knowledge/questions` are retired. `smi-ingest ask-knowledge` stays. The answer operation does no acquisition and no external search. A supported gap offers the separate [exact-scope proposal, human approval and task/completion journey](tasks.md#assistant-knowledge-gap-enrichment).

The answer operation never treats a model or configuration failure alone as a knowledge gap. It never changes the saved answer. Technical tests use real PostgreSQL and simulated model I/O. Language quality and marketer usefulness need actual human review.

### Question context port

S15 adds the keyword-only argument `context` to `ask`: `ask(question, actor, request_id=..., scope=None, include_synthetic=False, context=None)`. `context` is null or a `QuestionContext` of `smi_assistant.context`. A `QuestionContext` holds 0 to 10 `ContextItem` values in ascending ordinal. Each item is one prior human question of the same conversation: `{"answer_id", "ordinal", "question"}`, where `answer_id` is the answer of that question or null. The item bytes are the length of the canonical JSON encoding (sorted keys, no spaces, characters not escaped, UTF-8). The total item bytes are at most 16,384. A wrong shape raises `invalid_question_context` before any row.

Context items are human statements, not evidence. Obey these rules:

- Context never adds a support fact, a query term, a subject or a target. The scope of the answer is the scope that `ask` pins for the same question without context.
- The allowed support IDs of the model output are the support facts of the query of this question only.
- With context, the model input JSON is `{"question", "context", "support"}`. The instructions add one sentence: context entries are prior human questions, not evidence, and they grant no scope, authority or approval.
- With context, the request digest adds the context digest (`QuestionContext.digest`, the SHA-256 of the canonical encoding of the item list). The answer configuration adds `context_version` (`prior-human-questions-v1`), `context_digest`, `context_items` and `context_bytes`. The answer row stores no context text.
- Without context, the request document and the request digest are the same as before S15. Thus an exact retry of an older answer reopens it with no model call.

If the model input with context is larger than the 131,072-byte answer bound, the answer is `blocked` with `answer_context_bound_exceeded`. If the full request is larger than the bound of the route, the answer is `blocked` with `model_request_bound_exceeded`. In both cases there is no model call and no cost reservation.

### Question removal

`remove_question(answer_id, actor, connection=...)` runs in the transaction of the caller. It accepts only an answer whose `request_id` starts with `k1:turn:`. For any other answer, it raises `knowledge_answer_not_found`. It sets `question` to the empty text and `question_removed_at` to the database time. Then it calls `KnowledgeQueries.remove_question_words` for the pinned query result of the answer. A second call changes nothing and returns false.

`remove_question_words(result_id, actor, connection=...)` accepts only a query result whose `request_id` starts with `answer:` (else `knowledge_query_result_not_found`). It sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]`. It adds no key and changes no other key, so the membership, the coverage, the digests and the graph continuations stay. A graph or search result is never changed.

After a removal, `read` returns `question` null and `question_state` `removed`. Before it, `question_state` is `kept`. `read` decodes the stored times with a marked loader: a time that Python cannot hold (`infinity`, year 10000) is the `DAMAGED` marker of `smi_ingestion.stored_json`, never a driver error. A damaged `recorded_at` or `finished_at` is that marker in the result, and a damaged non-null `question_removed_at` is a removed question. The K1 reads show the marker as the unreadable value. The status, the support IDs, the usage, the cost operation, the enrichment journeys and `scope_digest` do not change. `find_answers(request_ids, actor, connection=None)` returns the answer ID of each saved request ID; the conversation owner uses it to find the turn answers.


Selected recent X captures can go into this ordinary path for publication and queries through [explicit monitoring promotion](monitoring.md#selected-recent-evidence-promotion), which a monitoring operator starts in the window view of [M2](local-review.md#alert-investigation-and-promotion-m2) (IC2). The inherited policy, deadlines and tombstones that the source owns govern the copies directly. This is also true when callers never reopen the promotion result. The source mapper creates only support for native X content. A creator is the person, group or organization behind one or more platform accounts. Unknown associations with accounts, creators or products stay unknown, and source-as-of stays unknown.

## Saved conversations

S15 installs saved conversations of the knowledge assistant. The owner is `smi_assistant.conversations.Conversations(db, workspace_id, assistant, settings)`. `assistant` is the `KnowledgeAssistant` of the same workspace. `settings` is the `ConversationSettings` of the `[conversations]` section of the pilot configuration, or null. The owner imports no task, review or campaign module. `migrate()` runs `KnowledgeAssistant.migrate()` and then installs the four tables of the [conversation schema](data-model.md#saved-conversations). `smi-ingest migrate` runs it after the enrichment migration.

A conversation is one thread of one human actor. A turn is one human question in the thread. The answer of a turn is an ordinary bounded answer with the request ID `k1:turn:<turn_id>`. The answers stay labelled extractive selections ([ADR 0017](adr/0017-exact-supported-answers.md)). Fluent synthesis, generated factual prose, streaming and inferred executable scope are not installed.

### Storage, authority and bounds

Storage is off when the `[conversations]` section is absent or `enabled` is false. Then each operation except `answer` and `expire` raises `conversation_persistence_disabled`. Each other operation requires the workspace of the actor and a human actor (`human_action_required`). A conversation, turn or draft of another actor gives `conversation_not_found` or `conversation_turn_not_found`, and no row changes.

These bounds apply:

- A title is null or 1 to 120 code points. A turn input is 1 to 4,000 UTF-8 bytes. A draft text is at most 4,000 UTF-8 bytes.
- A title and an input must not be blank. Blank text has only the code points of `BLANK_CODE_POINTS` (the Unicode white space, U+001C to U+001F, U+200B and U+FEFF). The empty text is blank. A draft can be blank.
- No text can hold U+0000 or a lone surrogate.
- A conversation has at most 500 turns. At head 500, a send gives `conversation_turn_limit_reached`.
- The context window has 0 to 10 turns (`max_context_turns`) and 0 to 16,384 item bytes (`max_context_bytes`).
- Retention is 1 to 3,650 days (`retention_days`). Draft retention is 1 day to `retention_days` (`draft_retention_days`).

### Commands

Each command first calls `begin(actor)`: the storage check, the authority check, then `expire()` for the workspace in its own transaction. The K1 routes call `begin` before they parse the body, so a parse or body refusal also keeps this expiry. A later refusal of the command does not undo this expiry. Each command that has a request ID locks the request (`k1-request:<workspace>:<command>:<request_id>`) before the conversation (`k1-conversation:<workspace>:<conversation_id>`). The saved request identity is `k1:create:`, `k1:send:`, `k1:draft:` or `k1:delete:` followed by the request ID. An exact replay returns `duplicate`. The same request ID with another body gives `conversation_request_conflict`. A refused command writes no conversation, turn, member or draft row.

- `create(actor, request_id=..., title=None, include_synthetic=False)` saves an `active` conversation with head 0. No command changes the title or the synthetic choice later.
- `send(conversation_id, actor, request_id=..., expected_head=..., input=..., draft_version=...)` accepts one turn with the ordinal head + 1. The order of the checks is: authority, existence, the saved request, then `conversation_deleted`, `conversation_expired`, `conversation_state_unreadable`, `conversation_turn_limit_reached` and `conversation_head_conflict`. A prior turn in the context window with a damaged `cancelled_at` or an ordinal outside 1–500 also gives `conversation_state_unreadable` before any write. The send inserts the turn and its context members and commits before any answer preparation. It calls no model. When `draft_version` is the current draft version, the same transaction sets the draft text to `""` and increments the draft version.
- `prepare(turn_id, actor)` fixes the context, sets `preparation_started_at` and commits. Then it calls `KnowledgeAssistant.ask` one time with no open transaction. A cancelled turn gives `conversation_turn_cancelled`. A stored acceptance bound (`context_max_turns` 0–10, `context_max_bytes` 0–16,384) a member ordinal outside its range or a damaged member `cancelled_at` gives `conversation_state_unreadable` before any write and any model call. A turn whose preparation started returns `duplicate` with its answer when the answer row exists, else `conversation_turn_preparing`. Thus each turn gets at most one model call and one cost reservation, and no command sends the model call again. If the turn was deleted or expired during `ask`, `prepare` removes the answer question and gives `conversation_turn_not_found`.
- `cancel(turn_id, actor)` sets `cancelled_at` on a turn whose preparation did not start. After the start it gives `conversation_turn_preparing`. A second cancel returns `duplicate`. A cancel never changes an approval, a proposal, a task or a cost operation.
- `save_draft(conversation_id, actor, request_id=..., expected_version=..., text=...)` saves the draft text with version + 1. A stale version gives `conversation_draft_conflict`. A save never changes the head.
- `delete(conversation_id, actor, request_id=..., confirmed=...)` checks authority, existence and the saved deletion request, then `confirmed` true (`deletion_confirmation_required`), then `conversation_deleted` or `conversation_expired`. Thus a replay of a saved deletion is `duplicate` also with `confirmed` false. It removes the human text in one transaction (see [expiry and deletion](#expiry-and-deletion)).

Activity is a create, an accepted send, a preparation start or an accepted draft save. Each activity sets `last_activity_at` and sets `expires_at` to the database time plus the retention. A read is not activity.

### Context selection

At acceptance, the turn stores `context_max_turns` and `context_max_bytes` from the current settings. The owner examines the newest `max_context_turns` prior turns, newest first. A cancelled turn is `cancelled`. The byte bound counts each examined turn at its counted bytes: its item bytes, plus 34 when the turn has no answer yet. 34 bytes is the most that an answer ID can add (a quoted UUID in place of `null`), so each included item still fits when preparation fixes its answer ID. A turn whose counted bytes would make the counted total of the included turns larger than `max_context_bytes` is `omitted` with `context_byte_limit`, and the examination continues with the next older turn. A member row stores the item bytes, not the counted bytes. Each other examined turn is `included`. A turn outside the window never replaces a cancelled or omitted turn. `older_omitted_count` counts the prior turns outside the window.

At preparation, the byte bound does not apply again. Only an included member whose turn is now cancelled changes: it becomes `cancelled`. The owner fixes the answer ID and the item bytes of each included member and stores `context_digest` of the remaining included items. The included items then fit the 16,384-byte context port. Only a damaged stored row can make them larger: then `prepare` refuses with `conversation_state_unreadable` before any write and any model call. When the model request with the context is too large, the answer is `blocked` (see the [question context port](#question-context-port)). The owner passes the included items in ascending ordinal to `ask` as a [question context](#question-context-port). When no item is included, it passes no context. The scope of each turn answer is the scope of the same question without context.

### Turn states

`turn_state(turn, answer, now)` is the one rule for the state of a turn. It uses database time and the `usable` value of `KnowledgeAssistant.read`. `TURN_STATES` has these eight states:

- `accepted`: no answer, no cancellation and no preparation start.
- `cancelled`: `cancelled_at` is set.
- `preparing`: the answer is `in_progress`, or no answer exists after the preparation start, for at most 120 seconds.
- `interrupted`: the same cases after more than 120 seconds, or the answer is `transport_uncertain`.
- `complete`: the answer is `succeeded` and usable, with `bounded_support` and without `model_input_fact_limit_reached`.
- `partial`: another usable `succeeded` answer, or an `empty` answer.
- `invalid`: the answer is `invalid` or `incomplete`.
- `unavailable`: every other case, for example an answer that is not usable, `blocked`, `stale` or `meter_failure`, or an answer that the reader cannot read.

`accepted` and `preparing` are not final. No read shows a finding of a turn whose state is not `complete` or `partial`.

### Expiry and deletion

The effective expiry of a conversation is the earlier of the stored `expires_at` and `last_activity_at` plus the current `retention_days`. The effective expiry of a draft is the earlier of its stored `expires_at` and `saved_at` plus the current `draft_retention_days`. With storage off, the stored date alone applies. When one stored term of an effective expiry is a time that the reader cannot hold, the read gives the expiry as the unreadable value, also when the earlier term is readable. A read withholds the human text of an expired conversation or draft, but a read does not remove rows.

`expire(limit=None)` works in database time, in the order of effective expiry and ID. It removes each expired `active` conversation as a deletion does, with the state `expired`. It sets `text` to null and `expired_at` for each expired draft with text of a conversation that stays. It removes the question of each `k1:turn:` answer that has no turn row. With `limit` N (1 to 10,000) it removes at most N conversations, N drafts and N such answers. It returns `{conversations, drafts, answers}`, the counts of this call.

A deletion or an expiry removes the title, the turn inputs, the context members and the draft. It calls [question removal](#question-removal) for each turn answer. The answers, the costs, the enrichment journeys and the tasks stay. A later replay of a send to a deleted conversation gives `conversation_deleted` and makes no turn, no model call and no cost reservation. The operator command `smi-ingest expire-conversations` runs `expire` (see [development](development.md#conversation-expiry)).

### Reads

`list`, `read`, `turn` and `answer` give the rail, the log, the sources of one turn and the standalone answer. The local review application serves them as the [K1 reads](local-review.md#conversations-and-the-k1-screen). `answer` also works with storage off. A `k1:turn:` answer of another actor gives `knowledge_answer_not_found`; every other answer of the workspace stays visible to each human of the workspace.


## Governed entity graph

`KnowledgeGraph`, `GraphScope` and `GraphTraversal` from `smi_knowledge.graph` provide bounded `search(scope, actor, request_id=..., include_synthetic=False)` and `read(search_id, actor, entity_id=None, include_synthetic=False, traversal=None)`. Search atomically pins one public `KnowledgeQueries` support result and a source-free manifest. The manifest contains the exact human filter input, the query identity, the selection method and the actual requester.

S18 adds two public methods. `save(scope, actor, *, request_id, include_synthetic=False)` runs the authority, argument and digest checks of `search` under the same advisory lock and gives `{search_id, replayed}`. A new request ID inserts the row and gives `replayed` false. A saved request ID with the same digest gives `replayed` true and reads only the ID and the digest of the row, so a damaged stored scope does not stop an exact replay. A changed digest raises `graph_request_conflict`. `search` is `save` followed by `read`, and its results do not change. `header(search_id, actor)` gives the source-free header of a saved search (time, producer, methods, original query result ID, synthetic choice and scope). It writes no row and evaluates no source policy; a stored value that it cannot read gives `status` `stored_state_unreadable`. This includes a `created_at` that the driver cannot decode: a value that is not finite, or whose year in the session time zone is not 1 to 9999 (S18-R1-C5). The graph screen uses `save` through GC1, `header` through GR1 and `page` through PR ([the local graph surface](local-review.md#knowledge-graph)).

The graph stores no labels, source values, excerpts, copied catalog names or edges. A retry with an identical workspace, request, producer, filter and synthetic mode reopens the same selection. A changed request conflicts. Standard `smi-ingest migrate` installs the graph manifest and the page tables `knowledge_graph_pages` and `knowledge_graph_seed_pages` additively.

A scope selects source platforms and timezone-aware capture dates (inclusive start and exclusive end). It has 1–100 source members from the bounded query window of the committed frontier. Literal entity text, native namespaces and the kinds account, content, brand and product filter the projected matches. A platform filter also admits business references that have support from that platform. Native namespace filters select native nodes. Search returns 1–100 matches (default 50).

A selected entity returns at most 1–50 direct incident relationships (default 20), with at most that number of neighbor nodes. Each bound and truncation flag is visible, with the original scan coverage of publications and members. Empty filters examine only this bounded sample. An empty result does not establish that something is absent from the market. The transient projection is finite under the existing bounds of 100 members, 1,000 fields for each member and interpretation publication. Entity caps do not claim complete KB coverage.

Native subjects and observed author references keep the exact platform, namespace, kind and native ID. Missing profiles and subjects with only metrics stay valid entities with explicit unknowns. If the selected support has an identified observed assertion, a label uses it. Other assertions that can conflict stay available for inspection. They do not become identity evidence. Brand and Product nodes come only from published permitted mention interpretations, with exact catalog reference IDs and human registration metadata.

The installed edge kinds are these: observed `author_account`, provisional derived `brand_mention` and `product_mention`, and `catalog_brand`, which a human configures. A catalog association from a human is conditional navigation context for a supported published mention. It is not independent source verification. Derived edges keep the exact spans, the interpretation IDs, the catalog, method and review status and the producer. If an exact edge ID repeats, it keeps the newest permitted selected publication that actually includes its assertion or interpretation. Edges keep these items:

- the identity of the observation, derivation and assertion
- the source reference
- the native publication, capture, source-as-of and ingestion dates
- the original method, time and producer of the knowledge publication

The graph resolves source publication dates through the exact content subject. Dates of author references and ambiguous dates stay unknown. Unknown dates stay null. Publication does not renew the capture age.

Every reopen reads the exact support through the public query reader of the owner, for **both process and display**. It also needs the current retention permission and derivation health. For an interpretation edge, both purpose reads must stay supported. If any dependency is lost, the read removes the dependent labels, attributes and incident edges of that node.

Other nodes that are independently supported stay. If a selected opaque token is unknown or no longer permitted, the read returns an unavailable state. It does not reconstruct labels or source links. The original source-free support manifests and the unavailable counts stay. No later publication replaces lost support.

The source owners continue to enforce inherited withdrawal and expiry. The graph has no retained value cache to purge. Synthetic support needs explicit selection on search and reopen. Workspace checks apply before lookups. `KnowledgeStore.catalog_context` supplies one exact human configuration and its registration attribution, optionally on the graph transaction.

If a caller omits `traversal`, the read keeps the bounded immediate neighborhood of the selected entity and the original `neighbor_limit`. An explicit `GraphTraversal` supports breadth-first navigation with these bounds:

- `max_hops` 1–3 (default 1)
- `node_limit` 1–100, with the root included (default 51)
- `relationship_limit` 1–50 (default 50)
- `work_limit` 1–5,000 (default 5,000)

In a cycle, the traversal returns each exact relationship one time and puts each entity in the queue one time. `neighbors` contains all reached entities except the selected root. The endpoints of every returned edge are among those entities and the root. A stable opaque order of identities and relationships makes the same permitted sample deterministic.

`traversal_coverage` reports the depth reached, the inspected relationships, each reached bound and the combined `truncated` flag. A hop bound reports the omitted eligible edges, also the cycle edges that are not returned. This is a bounded partial sample. It is never a total count of the reachable graph.

Traversal filters combine these values:

- the direction (`both`, `incoming`, `outgoing`)
- exact `predicates` and `bases`
- neighbor `kinds`, `platforms` and native `namespaces`
- exact source `observation_ids`

Each list has at most ten values. Predicates, bases and kinds use the installed vocabulary. Source IDs are canonical UUIDs. Neighbor filters apply at every step.

A filtered node cannot connect a path. Business references have no native platform. A platform filter permits them, but a native namespace filter excludes them. The root stays independently available for inspection under neighbor filters.

Exact observation filters instead narrow the full transient projection. The labels of the root and the neighbors, and the assertions, metrics, supports and relationships, come only from the chosen observations that are currently permitted. A shared entity cannot use the label of an observation that is not selected. The original source-free query manifests and the original coverage stay separately available for inspection. `source_filtered_members` reports the current projected subset of sources.

The work budget counts inspections of traversal edges **after** the existing finite projection of saved support and the construction of adjacency. It is not a guarantee for the total work of the database or the projection. The projection still has the existing bounds of 100 members, 1,000 fields for each member and publication interpretation. Output bounds for nodes and relationships also apply. Filtered nodes and denied nodes do not add labels, relationship details or counts.

The checks of source and interpretation permission, retention, withdrawal and current derivation run again on every filtered read, navigation and reopen. The current traversal controls are in request URLs and responses. `read` writes no row. Only `page` writes source-free page manifests (see [Branch and seed pages](#branch-and-seed-pages)). Their opaque selections and filters describe the current exploration. They do not describe an immutable historical graph membership or a campaign decision.

Handles that match and visual adjacency never infer a Creator across platforms. Literal mentions do not establish use, endorsement or efficacy. There is no graph database and no provider, model or acquisition I/O. See [the local graph surface](local-review.md#knowledge-graph) and the existing ADRs about ownership and the current policy. Technical checks do not establish language accuracy or marketer usefulness.

A separate review journey can select a saved answer for an [operational quality packet](evaluation.md#operational-result-review-packets). `KnowledgeAssistant.read(..., connection=None)` accepts an optional local transaction that the caller owns. It keeps all policy locks on the original input through the dependent review writes. No transport, new query or acquisition runs on a reopen. For the packet, the read independently projects the original publication dates for each subject and the exact supporting publication bundles.


### Branch and seed pages

`KnowledgeGraph.page(search_id, actor, *, root_id=None, traversal=None, cursor=None, generation=0, branch_id=None, bounds=None, include_synthetic=False)` returns one bounded page of a saved search. `read` and `search` do not change. `read` uses seed ordinal 0 only, also after a page pinned more seed ordinals.

- A **seed page** (`root_id=None`) lists the matching entities of one seed ordinal, sorted by entity ID. Seed ordinal 0 is the query result that `search` pinned. When the query result of ordinal n has an S07 continuation token, the page returns a `cursor`. The page with that cursor pins ordinal n + 1 one time in `knowledge_graph_seed_pages`, through `KnowledgeQueries.search` with the saved compiled scope and the token. A repeated cursor uses the same pinned ordinal. Every ordinal keeps the publication frontier of ordinal 0, and every page of a search returns the same `selection_digest`.
- A **branch page** (a `root_id` of 64 lowercase hex characters) continues one `bounded-breadth-first-v1` traversal from the root. The branch projection is the usable members of the first `seed_pages` pinned ordinals, in seed order, cut to `projection_member_limit`. Exact `observation_ids` narrow it. The root is not an item. Over all pages of a branch, each entity ID and each relationship ID appears at most one time. Each page returns `branch_id` (the `sha256` of `{search_id, root_id, traversal_digest, seed_pages}`) and `memberships`. The server derives the branch ID; it only checks a `branch_id` that the client sends. The page echoes `generation`.

`GraphPageBounds(scan_bound=None, projection_member_limit=500, byte_limit=262144)`:

- `scan_bound`: `None` or 1–10,000, and equal to the saved scan bound of the search (installed value 5,000). Another value gives `invalid_graph_page`.
- `projection_member_limit`: 1–1,000 (default 500).
- `byte_limit`: 4,096–786,432 (default 262,144).

A range or type error (`bool` included) gives `invalid_graph_page` before any database statement. `GraphTraversal` limits apply to each branch page: a page stops before the item that does not fit, and the cursor continues from that item. `bounds` reports `scan`, `members`, `projection_members`, `nodes`, `relationships`, `work` and `bytes`, each with `limit`, `actual` and `reached`. On a branch page, `projection_members.actual` counts the members after the cut to `projection_member_limit` and after the exact `observation_ids` filter; `reached` tells that the cut removed a member.

Byte rule. The item size is the UTF-8 length of the canonical JSON of one `nodes` or `relationships` item. Items are taken in page order (sorted entities for a seed page; traversal order for a branch page, where a new endpoint node comes before its relationship). An item larger than the item cap of 786,432 bytes is not returned: its ID goes to `omitted_oversize` (the ID-list cap below applies). When the first item of a page is larger than `byte_limit`, the page holds that item alone. On a seed page, `entity_limit` and the byte rule cut the remaining candidates: `seed_truncation` counts them, and no later page of the chain returns them (`repeated_entity_ids` lists them).

ID-list cap. Each page has one ID budget of 2,500 IDs for its ID lists. The IDs in `memberships` use the budget first; a branch page has at most 149 of them. Then these lists use the budget, in this order: `seed_query_results` (the `[ordinal, query_result_id]` pairs of the used seed ordinals), `omitted_oversize`, `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids`. Each list holds the first IDs of its sorted list: at most 2,000, and at most the number that the budget has left. `list_truncation` gives `count` (the full number) and `truncated` (`true` when an ID of the list is not shown) for each list: `seed_query_results`, `omitted_oversize`, `repeated_entity_ids`, `unavailable_entity_ids` and `unavailable_relationship_ids`. `result_statement.evidence.omitted_oversize` gives the full number of oversize items. One ID takes at most 67 bytes of JSON, so the ID lists of a page take at most 167,500 bytes. The items of a page take at most 786,432 bytes, and a `restart_required` page has no item. So every page response, with its envelope, stays below the API response limit of 1,048,576 bytes at each `byte_limit`.

Statuses are normal result values, not errors: `ok`, `empty`, `root_unavailable`, `restart_required` and `stored_state_unreadable`.

- `empty`: a seed page with no usable member, or a first branch page with no eligible edge.
- `root_unavailable`: the root is not in the current branch projection. `unavailable_ids.entity_ids` is `[root_id]`.
- `restart_required`: the cursor expired, or the current policy frontier differs from the stored one. The page returns no item and no cursor. `unavailable_ids` lists the issued IDs that the current projection does not contain. `bounds` reports the same limits as a normal page of the same kind, with each `actual` 0 and each `reached` false. No row is written.
- `stored_state_unreadable`: stored JSON on the page path cannot be decoded (`knowledge_graph_searches.scope`; `query_scope`, `coverage` and `unknowns` of a used query result; `versions` of a used member; the cursor `state`), or a query-result or member value decodes with the wrong shape: a `query_scope` or `versions` that the owner read cannot use, a `coverage` that is not an object, an `unknowns` that is not a list of strings, or a saved scope key that `QueryScope` does not accept. The page returns only `search_id`, `workspace_id`, `status` and `checked_at`, and writes no row.

Policy frontier. Each page reads the frontier of its dependency set on its transaction. For a seed page, the set is the `(observation_id, derivation_id)` pairs of the usable members of the ordinal and the interpretation IDs that its projection uses; for a branch page, the pairs and interpretation IDs of the branch projection. An empty set gives `"none"` and no validity read. Else the frontier is the `sha256` of the canonical JSON object with the keys `ingestion` and `knowledge`. The ingestion value is the frontier of one `IngestedEvidence.validity` call over all pairs. The knowledge value is `null` when there is no interpretation ID; else it is the `sha256` of the list of the frontiers of the `KnowledgeQueries.validity` calls over the sorted interpretation IDs, in batches of 10,000. `expiries` holds the ingestion deadlines of the observations that the page displays.

Cursors. A cursor is the random UUID of one row of `knowledge_graph_pages`. The row binds the workspace, search, actor ID and kind, synthetic mode, root, traversal digest, generation, method version, the policy frontier and `expires_at` (transaction time plus 900 seconds). Its `state` holds only entity IDs, relationship IDs, hop depths and counts. Expired rows stay. A cursor with another binding, an unknown cursor, or a `state` with the wrong shape gives `invalid_graph_cursor`. A `branch_id` that is not the derived ID gives `invalid_graph_branch`. A seed continuation runs with the requesting actor and synthetic mode; S07 binds its token to the actor and mode of the search, so another actor or mode gets `invalid_graph_cursor` when the page must pin a new ordinal.

State bounds. Each count, depth, position and list of a stored `state` has an upper bound. A value above its bound gives `invalid_graph_cursor`, with no row written and no stored value shown. The page checks these bounds before expiry and frontier:

- seed `ordinal`: from 0 to the number of pinned seed ordinals minus 1, and equal to the row;
- branch `seed_pages`: from 1 to the number of pinned seed ordinals, and equal to the row;
- each queue depth: from 0 to `max_hops`, in breadth-first order (the depths do not go down, and the first and last differ by at most 1);
- the queue entities: unique and in `seen`; the root is in `seen`;
- `page_issued`: in `issued`;
- every list: strictly ascending (sorted, with no repeated ID).

When the page continues (no restart), the projection is the projection that issued the state, and the page also checks these bounds:

- branch `position`: less than the number of traversal relationships of the queue head;
- branch `seen`: in the projection entities, so the queue and `seen` are not longer than the projection;
- branch `seen_edges`: in the traversal relationships of the projection;
- seed `page_issued`: in the matching entities of the issuing ordinal.

Two lists have only the static bounds. A `restart_required` answer can come after a policy change, so the current projection does not bound the branch `seen` and `seen_edges` that it compares. The seed `issued` list also holds IDs of earlier ordinals, which have no restart check. An ID of `issued` that is not a current match never shows in a result.

Validation order: workspace, the structural rules (no database statement), search lookup (`graph_search_not_found`), the read of seed ordinal 0 (its synthetic check and the decode of its query-result and member JSON), the scan-bound rule, the cursor, the branch ID, the stored query JSON of the other used ordinals, then expiry and frontier. So a refusal of the ordinal-0 read (`synthetic_evidence_excluded` or `stored_state_unreadable`) comes before the scan-bound, cursor and branch-ID checks. A refusal writes no row.

Each page returns `result_statement` (`decision` `none_exploration_view`, `market_coverage` `not_complete_market_coverage`, `versions.method_version` `governed-graph-pages-v1`, and `freshness` with `checked_at`, `policy_frontier` and `cursor_expires_at`) and `limitations`, which adds `work_limit_excludes_projection_build` to the four installed limitations. The local route is `GET /api/v1/graph/searches/{search_id}/pages` (see [the local graph surface](local-review.md#knowledge-graph)).

### Deterministic scope compiler and installed commands

`derive_scope(question=...|human_brief=..., catalog_contexts=..., controls=QueryScope(...))` does no I/O and no model planning. It needs exactly one original human input. A human brief is a campaign brief: the input record that a marketer writes to start campaign planning. For a human brief, the compiler uses the catalog of the brief, its brand and product references and its positive literal criteria and prose. It excludes generated profiles, exclusions as positive interests and inferred geography.

Ambiguous catalog aliases keep every typed target. A target needs a selected supported published claim from the chosen successor. Full-width and decomposed text use the same NFKC and casefold normalization as the index. The original spans do not change.

`ask-knowledge QUESTION --request-id ID` and `prepare-current-comparison CAMPAIGN_ID BRIEF_ID --request-id ID` use the existing trusted composition, the human actor context, the explicit synthetic visibility and the guards for model and cost. They create no acquisition authority. `search-knowledge` also accepts `--scan-bound` and `--continuation`. The existing frozen `prepare-comparison` does not change. Graph text seeds use this same governed query port before projection. See the [reference benchmark and mechanism](adr/0024-governed-literal-retrieval.md).


Exact support materialization validates the ownership of the nominated observations and derivations before housekeeping. It reconciles only those sources, also denied or superseded historical members. It does not process unrelated workspace observations as hidden work for a page. Healthy historical reads keep compatible share locks. Lifecycle updates take the necessary update locks before the final source read.


### Publication controls and bounded compiler output

Canonical UUID subjects restrict the membership and give a rank bonus. They cannot replace supplied literal or logical interests in literal mode. A scope with only subjects still browses that subject. Typed targets qualify independently after the hard restrictions. Account mode keeps the eligibility of nonmatching items with a lower priority.

`QueryScope(publication_from=..., publication_to=...)` adds optional inclusive bounds for source publication. Equal endpoints are valid. These bounds are distinct from capture dates and freshness. Ingestion evaluates the exact selected observed `published_at` assertions before the knowledge caps for accounts and members. It uses the same last observed assertion in assertion-ID order as the existing comparison assessor.

A chosen date that is missing, malformed, naive or not selected is unknown and cannot satisfy a configured window. Every inspected rejection still uses candidate work. Without a window, missing dates stay eligible. Serialization omits absent controls. This keeps the existing default digests for queries, requests and cursors. Historical scopes are not reconstructed.

`human-literal-scope-v2` keeps the accepted input sizes for questions and briefs, and it bounds the generated output. It does these things:

- It keeps the first 64 distinct normalized supported runs in Unicode lexical order.
- It omits runs that are longer than 256 characters.
- It caps generated targets at 100.

It keeps direct human references in sorted order. For each normalized alias, the compiler assembles the complete ambiguous target group across all catalogs. It admits the full group, or it omits the group if the group cannot fit. An independent retained interest can still qualify.

Omitted aliases cannot come back as a literal fallback. All catalog IDs and digests stay pinned. Alias masking uses the actual matched spans with their boundaries, and the longest span first for overlaps. Thus `Aster asterisk` keeps `asterisk` and does not invent `isk`. The original source text and spans do not change.

The pinned diagnostics are `derived_logical_terms_limited`, `derived_overlong_runs_omitted`, `derived_targets_limited` and `ambiguous_alias_targets_omitted`. The query also exposes `derived_scope_limited_recall`. If the limits remove every informative interest, the compiler returns the insufficient mode, not an unrelated browse. This is also true for briefs.

The validation of explicit controls keeps its existing limits. The reopen of the raw request still comes before catalog reads and compilation. Existing compiler snapshots and the exact support and order stay the same after retries.

### Automatic matching profile and original brief exclusions

New automatic scopes for questions, briefs and nonempty graph seeds pin these items in their immutable document and digest:

- the compiler `human-literal-scope-v4`
- the function words `en-ko-ja-function-words-v2`
- the matching profile `observed-human-fields-native-id-v1`

Ingestion verifies logical hits only against two kinds of values. The first kind is selected observed scalar strings in `caption`, `title`, `description`, `handle`, `nickname`, `display_name` and `biography`. The second kind is the native ID of each selected entity. A validated observed ExternalKey gives only `native_id`, never platform, namespace or kind. Nested objects and lists, numeric and boolean values, metric values and arbitrary URL and date fields do not supply automatic relevance.

A year or URL that is really present in allowlisted prose or in a native identity stays searchable. Exact typed targets still need selected supported interpretations. Allowed fields have equal weight, and interests stay in an OR relation. There is no guarantee of a mandatory brand or of semantic entailment.

Deliberate explicit text or logical interests, and historical scopes without a profile, keep broad matching across the selected observed values. The unchanged broad term index is a superset accelerator. Before the rank, the field-aware verification calculates the automatic logical counts and the matched assertion IDs. Structural hits that the verification rejects still count as inspected work. No index migration, version change or rebuild is necessary.

Absent matching profiles stay absent from serialized default scopes. This keeps the old hashes of requests and contexts. Old retries of queries, answers and graphs reopen their pinned scope, order and manifests before catalogs or compilation. A new deliberate request uses the new profile. Continuations bind their recorded profile and cannot go across profiles. The current policy and the permanent non-resurrection of index entries still apply.

Compilation resolves the original human exclusion criteria against the exact catalog of the brief and the typed kind (brand, product or topic). It uses IDs, names and aliases, and it does not expand related references. It masks complete normalized literal runs and complete matched alias spans before the extraction of positive aliases. Shorter aliases that are fully inside an excluded span cannot become positive targets. The compiler removes excluded direct references.

Unrelated explicit interests and independent positive occurrences stay. The removal of substrings cannot invent fragments. The finite update of function words removes `but`, `not`, `exclude`, `excluded` and `excluding` from residual terms after the compiler recognizes the registered aliases. This is not a semantic negation parser. It is also not a change to the campaign assessment or to account admission. Generated profiles stay outside compilation.

Graph searches use this complete compiled scope for nonempty support seeds. This is true when a catalog alias matches and when no catalog alias matches. Then the projection applies the existing full literal GraphScope.text predicate to entity identities, labels, attributes and aliases. Seed membership and the entities that match are distinct. Graph text is not a new field for natural-language questions. A direct graph browse with empty input stays bounded.

Compiler v4 checks each non-CJK Unicode alphanumeric edge of an alias independently. If a non-CJK letter or number is adjacent, the compiler rejects that edge. A transition to CJK permits the edge. This includes Latin or digit aliases that are attached to Kana or Hangul. Positive aliases and exclusions that are resolved through the catalog use the same original matched spans.

Multi-character CJK aliases stay valid inside CJK prose. The one-character CJK safeguard and the separate rule for whole-span literal exclusion do not change. Accented edges cannot split a longer word into a new interest. The existing versions of the index, ranking, matching profile and function words do not change. Saved scopes, digests, manifests and exact retries of queries, answers and cursors keep their recorded compiler. Only new derivations use v4.