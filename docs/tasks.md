# Acquisition tasks

[`smi_tasks`](../src/smi_tasks/__init__.py) owns the durable admission and the outcomes of acquisition tasks. A task comes from one of these submissions: a configured schedule, a campaign, or an assistant proposal that a human approved exactly. A campaign is an internal planning record that a marketer makes for a marketing activity of a brand. Tasks use explicit synthetic offline capabilities and one live on-demand keyword route with separate gates.

Existing campaigns, ingestion evidence and knowledge publication keep their owners. Tasks are distinct from ingestion runs and publications. When the module accepts work, it does not fetch. A fetch alone does not establish usable knowledge.

## Submission and authority

`AcquisitionTasks(db, workspace_id="local", route=OfflineRoute(...), authority=TaskAuthority(...))` accepts trusted operator configuration. By default, the authority has no campaign submitters, no human approvers and no schedule operators or services. `TaskAuthority.for_human(actor_id)` assigns campaign submission and proposal approval to the named local human.

`campaign_automations=frozenset({...})` separately configures specific campaign service principals. A generic automation actor, an assistant identity or a human label that a client supplies grants neither role. Keep this configuration at the boundary of the application composition, outside the control of the assistant, model and forms. These are trusted local identities, not hosted authentication.

`OfflineRoute(manifest_path, version="offline-fixture-v1", limits=RunLimits(max_requests=10, max_pages=10, max_records=10))` permits `fixture-json` supplied references or `offline-keyword-json` query discovery, always with `synthetic: true`. `capability()` reports the configured route, the query support and method, and an explicit reason when the collection of supplied references is unavailable. Request, page and record limits are positive integers of at most 100. The byte limit is at most 10 MiB, and the default byte limit is 1 MiB. The configured manifest is at most 1 MiB.

The supplied-reference route has at most 100 input items. An empty item list is a completed empty input. The keyword corpus has its separate bounds, which a later section gives. The one live query route below needs separate runtime gates. Models stay unavailable through this task path.

`submit_campaign(campaign_id, actor, brief_id=..., purpose=..., request_id=...)` reopens an existing campaign that the workspace owns. It admits only the current exact brief of the campaign. A campaign brief is the input record that a marketer writes to start campaign planning.

The trusted caller makes `ActorContext`. Both its kind and its identity must have the configured campaign role. The operation establishes `origin="campaign"` itself. The acknowledgment commits these items:

- the task ID and the workspace
- the initiating human or automation actor
- the campaign, brief and version
- the purpose
- the unverified input references
- the route and configuration version and the manifest digest
- the request identity
- the resource limits and the limit of one attempt
- the queued status

It reads the configuration. It does not read payloads or execute the collector. Text from the purpose, a source or a model cannot select another origin or approve assistant work.

The campaign owner validates that exact current brief and holds a share lock on it through `CampaignStore.require_current_brief` in the admission transaction. A concurrent revision waits until the acknowledgment commits. The task owner reads no campaign tables directly.

A workspace and request identity binds that complete scope and initiator. Identical concurrent retries return one task. A change to the scope, configuration, limits or actor conflicts.

A successful retry can reopen the original acknowledgment after the campaign has a successor brief. New submissions against the old brief fail. The queued task keeps its original authorized scope. An unconfigured route, a foreign workspace or an unsupported route cannot dispatch work.

## Supplied proposal and exact approval

`EnrichmentProposal(purpose, intent, subject_ids=(), search_queries=())` supplies an explicit `refresh`, `fill` or `expansion` intent and at least one subject or search query. An enrichment proposal is a proposed acquisition of missing, stale or incomplete knowledge (see the [glossary](../GLOSSARY.md)). Each list has at most 30 unique nonempty values, and each value has at most 500 characters. The purpose has at most 1000 characters.

`from_document` parses these JSON fields and rejects authority fields and extra fields. `save_proposal(proposal, actor, request_id=...)` saves one immutable revision that has an identity. A changed proposal needs a fresh revision ID and a fresh approval. A save grants no acquisition authority and submits no task.

The saved scope includes these items:

- the workspace
- the purpose and intent
- the subject and search scope
- the configured fixture route and version
- the exact supplied references
- the manifest digest
- the resource limits

`read_proposal(id, actor)` reopens that scope, its digest, the actual proposer, the creation time and the optional human approval and task. `list_proposals(actor)` returns at most 100 recent revision summaries. The digest pins the full executable configuration and also the stated intent.

The `fixture-json` route executes its listed supplied references. Descriptive subject and search metadata grants no query-discovery capability and no semantic relevance. Explicit discovery time fields on this route fail with `keyword_discovery_unavailable_supplied_reference_route`. This route has no conversation input and no model generation. The saved conversations of S15 belong to the [knowledge assistant](knowledge.md#saved-conversations), and a conversation turn creates no task.

`approve_proposal(id, human_actor, scope_digest=..., request_id=...)` is the explicit human action. It needs the human kind and an approver identity that the operator configures. It records the exact revision and digest, the workspace, the actual human and the time. Saved assistant text, a generated `approved` statement, the actor kind alone and a supplied origin cannot create approval. Approval does not execute acquisition.

`submit_approved(id, actor, approval_id=..., scope_digest=..., request_id=...)` needs the actual stored approval for that exact workspace, revision and digest. It submits only the saved scope and limits and establishes the assistant origin itself. It keeps the actual submitter separately from the human approver. A replaced manifest fails before acknowledgment.

The worker checks again before collection. The current route configuration cannot broaden the saved scope. Explicit on-demand subjects and queries do not need to be scheduled keywords. Registered schedule authority stays separate, and a later section describes it.

Concurrent identical retries with the same request ID return the same proposal, approval or task. A changed payload under that identity conflicts. One proposal has at most one approval, and one approval has at most one logical task.

`proposal_page(actor, after=None, limit=25)` and `proposal_view(proposal_id, actor)` are the read ports of the A1 screen (S14 AC2, AC4). `proposal_page` returns at most `limit` (1 to 100) proposal summaries, newest first by `(created_at, id)`, and a `next_cursor` (the proposal ID of the last item); a bad limit or a cursor that is not a proposal of the workspace fails with `invalid_proposal_cursor`. `proposal_view` returns the stored scope key by key, the limits, the approval (`approval_id`, `approver`, `approved_at`, `task_id`) and `intact`. Each stored value is decoded separately: a value of a wrong type, a number out of range or a nesting that the reader refuses reads as `{state: "unreadable", code: "a1_value_unreadable"}`, never as an exception. `intact` is false when any value of the executable scope is unreadable; the A1 commands then refuse with `proposal_input_changed`. The route version and the limits are readable exactly when `OfflineRoute.validate` accepts them: the route version is non-blank text of at most 100 characters, and `max_requests`, `max_pages` and `max_records` are integers from 1 to 100 and `max_bytes` an integer from 1 to 10,485,760. For a keyword route, `intact` is also false when the stored `discovery` scope does not pass `validate_keyword_scope`; `discovery` is not a field of the projection. Both write no row.

If a caller uses an already approved proposal or a submitted approval again with a different request ID, the module explicitly rejects it. The error is `approval_request_conflict` / `task_request_conflict`. For retries, keep the original request identity. Approval reads expose that identity, so a human can finish an approved action that is not yet submitted after a restart. The scope, approver and attribution of an approved task stay historical, also when the server starts again with a different operator configuration.

## Bounded worker and outcomes

`OfflineTaskWorker(db, evidence_root, workspace_id="local").run_one(task_id, automation_actor)` executes or resumes one admitted task. Before collection, it commits the attempt ID, the initial worker actor, the ingestion run ID and the collecting phase. Recovery keeps the same attempt and run and the original authorized scope and limits. Attempts expose a total `recovery_count`, the most recent 20 recovery actors in `resumed_by`, and the most recent 100 phase entries.

The initial producer and the exact prepared support stay intact when the history is bounded. The registry contains only the saved synthetic capability for supplied references or keywords. The worker and the runner verify the saved manifest digest before collection. A prepared publication or a committed publication can finish without a reopen of the input files.

The runner commits each observation with its collection checkpoint. Then it commits the canonical mapping separately. Public `IngestionRunner.resume(run_id, on_commit=...)` reports `evidence_committed` and `canonical_committed` with the observation ID.

`inspect(run_id)` reads committed counts and does not advance the run. The task worker persists those phases and counts. Then, before publication, it saves the exact ordered selection of observations, derivations, assertions and metrics. That fenced selection transaction also pins every registered workspace catalog, sorted by ID, with its digest, its extraction method and the `task:TASK_ID` request identity.

This input checkpoint establishes no interpretation producer. A registration after that checkpoint cannot go into a resumed batch. Recovery processes retained pending evidence and uses applied mappings again. It publishes the saved selection, and it does not collect or select it again. If an interrupted payload is not retained and cannot be replayed, it fails explicitly. Recovery does not fetch it again.

Before publication, the worker calls `KnowledgeStore.prepare_support` on its ownership connection. One savepoint covers all selected catalogs. The successful run IDs, exact claim IDs, outcome and counts commit with the interpretation checkpoint of the task. They go into the existing coverage JSON.

The execution that commits this outcome becomes its producer atomically. This includes `no_catalogs` and a checkpointed deterministic failure. A rolled-back interpretation transaction establishes no producer. The batch does no external I/O.

Recovery uses the checkpointed result, also `interpretation_failed`, without new extraction or catalog discovery. Publication commits those exact claim IDs with the source members and the task receipt. If a handoff occurs before the interpretation commit, the outcome and any runs are attributed to the successor actor. A resume after that commit keeps its producer for publication and receipt recovery, also when another worker publishes. The initial acquisition worker of the attempt and `resumed_by` / `recovery_count` stay separately attributable. Existing committed outcomes keep their historical authorship.

Task progress shows these phases separately: collecting, evidence commit, canonical commit, publication preparation, interpretation preparation, publication commit, waiting and completion. Each committed phase entry also writes one source-free progress event in the same transaction ([progress events](#progress-events)). At trusted worker composition, `on_progress=callback` receives source-free task snapshots after these owner commits. Callback exceptions propagate as interruptions, and committed effects stay. The publication callback runs before the acknowledgment of task completion. The publication and its `acquisition_task_publications` receipt, which the task owns, commit together on the fenced execution session. The later terminal outcome and completion event keep that receipt.

`AcquisitionTasks.read_committed_publication(task_id, actor, connection=None)` reopens a publication that is bound to a request only when all of these conditions are true:

- Its receipt belongs to the task.
- Its exact ordered support and claim IDs match the durable checkpoint.
- Its producer matches the committed interpretation producer.
- `IngestedEvidence.require_run_support` validates that support against the run of the attempt.

`preparation_metadata`, which the knowledge owner owns, also validates the lineage of run, catalog digest, method, request, recorder and claims. It does not read source values. The operation uses the source-free membership, producer and coverage from `KnowledgePublications.find_request`, also after a policy withdrawal.

Task reads use this same validation to show progress with a committed publication after a lost acknowledgment. Recovery checks it before the filter for unchanged support. Under a different recovery actor, recovery keeps the original usable or partial outcome, the support, the producer and the publication identity. Current availability stays separate from this historical outcome.

A public publication with a `task:TASK_ID` request string cannot create a task receipt, also with the same worker actor and prepared support. Collisions before collection, after preparation or in a race with publication fail with `publication_request_conflict`. They create no task publication link and no claim of a usable update.

A duplicate public publication never becomes a worker receipt. Older completed tasks keep their existing links and outcomes. An interrupted publication from before the repair that has no atomic task receipt cannot establish task ownership, and it fails safely. Request text alone cannot repair that ambiguity.

Coverage reports these items:

- requested inputs
- collected, applied and quarantined observations
- remaining inputs
- eligible, unchanged, unpublished and published members
- the use of requests and bytes
- unresolved identities
- missing fields
- sanitized issue codes

Remaining inputs count uncollected, pending and quarantined records. Applied input without an identity is separately ineligible. A successful subset can publish, also when another input fails or a bound stops collection. Unpublished support stays outside current-KB queries.

If support is lost after the selection checkpoint, interpretation can refuse the task with `knowledge_support_changed`. If the loss is found at publication, the task keeps `publication_support_unavailable`. Neither refusal commits a usable update. These ordinary policy refusals stay distinct from a deterministic interpretation failure, which can publish source members that are still eligible.

Interpretation coverage shows `pending`, `prepared`, `no_catalogs` and `interpretation_failed` separately. Prepared counts show these items separately: missing captions, zero literal matches, retention exclusions and the claim count across pairs of caption and catalog. A caption is the text that an author publishes with a post.

If there are no claims, the `caption_interpretations_not_published` unknown of the query stays. More than 1,000 aggregate claims is an explicit batch failure, not a silent truncation. The task display translates only status and count labels into EN and KO. It withholds the recovery manifest.

Only enumerated deterministic claim failures become `interpretation_failed`. The full batch rolls back, but source members that are still eligible publish with `partial_update`. No subset of claims from the failed batch stays.

Earlier failures of collection, mapping or limits keep their original phase and code. In other cases, the failure phase is `interpretation`. Loss of a session or database, observer interruptions, loss of source policy and publication conflicts keep the normal semantics of recovery and refusal. A source update that cannot commit never gets the label partial success.

| Outcome | Meaning in this slice |
| --- | --- |
| `usable_update` | At least one newly usable exact selection committed, with no reported execution failure. This does not establish complete market coverage (all relevant records in the market) or business value. |
| `partial_update` | A valid source selection committed, but collection, limits, mapping or deterministic interpretation left a failed or incomplete remainder. The publication, the original failed phase and code and the actual coverage stay. |
| `no_usable_update` | The eligible input is empty, there are no supported fields or metrics, or all eligible support is already published and currently usable. There is no execution failure. No new publication and no claim that something is absent from the market are created. |
| `failure` | No newly usable subset could commit, because collection, limits, normalization, policy or publication failed. The phase, code and actual counts stay visible. |

`KnowledgePublications.unpublished` compares currently usable committed publications through identities of captures, mappings and selections that the source owns. If these items are equal, they are unchanged, also when a new run makes new UUIDs:

- bytes and provenance
- capture and source-as-of times
- mapper and policy methods
- selected logical fields and metrics

A later capture or mapping is distinct.

A publication time or ingestion time alone establishes no new benefit. The current process permission and derivation health apply to both inputs. This is a comparison of capture identities. It is not semantic deduplication or a freshness judgment.

`read(task_id, actor)` is available after a restart. It returns the immutable scope and attribution, the durable progress and the exact support and publication metadata. It does not copy source text or payloads. `list(actor)` returns at most the 100 newest workspace tasks, with the installed keys. S13 does not change it. To get one bounded page with filters, use `page(actor, *, status=None, outcome=None, origin=None, campaign_id=None, cursor=None, limit=25)` (TR1). `limit` is 1–100, and the default is 25. [Task progress events and task reads](#task-progress-events-and-task-reads) gives the TR1 rules. Publication details and `KnowledgeQueries` reopen values under the current permissions, with explicit synthetic visibility. Terminal retries reopen the same outcome without more collection.

### Simulated waiting and recovery limits

A trusted `collector=...` worker port can simulate fixture I/O. It still uses only the saved synthetic collector slot. It grants no live-route authority or admission authority.

`CollectedBatch` can return no observations, an opaque next checkpoint, actual `request_attempts` and `waiting="provider_pending"` or `"provider_operation_ambiguous"`. Ingestion atomically saves the checkpoint, the wait reason and the usage. `provider_pending` is a promise of the adapter that a replay of the checkpoint safely resumes an existing operation. It must not start another paid operation. The wait codes are:

<!-- registry: ingestion-wait-codes -->
- `provider_pending`
- `provider_operation_ambiguous`
<!-- /registry -->

Ambiguous operations stay waiting with `resumable=false`. A repeated worker execution makes no collector call. Exhausted bounds stop pending work before another call.

Task metadata exposes the reason and the resumability. It does not expose the opaque operation handle. No real provider is enabled. The reconciliation of ambiguous operations is future work for each route.

## Bounded offline keyword discovery

To enable one deterministic synthetic query capability, configure `OfflineRoute` with an `offline-keyword-json` manifest. Keyword discovery finds source records through an explicit query, subject scope and time window. `EnrichmentProposal` adds optional `published_from` and `published_before` fields. Discovery needs these values:

- exactly one nonempty `search_queries` value
- 1–30 exact subject IDs
- timezone-aware timestamps (inclusive from, exclusive before) that span at most 366 days

It never derives a query from purpose prose. Existing proposals for supplied references omit the new fields and keep their legacy digest shape. Campaign forms without an explicit search and time scope link to the proposal journey. They cannot give a purpose or a profile reference the label discovery.

Automatic campaign discovery is composed from saved coverage, as [the coverage contract](campaigns.md#automatic-coverage-and-discovery) describes. Coverage is a recorded judgment of whether the supported candidate accounts of a campaign meet an explicit policy for quantity, relevance and freshness. Registered scheduled discovery uses the same exact scope, which a later section describes.

The manifest pins `response_path` and its exact lowercase SHA-256 `response_sha256`, and the existing provider, format and policy fields. The fixture search corpus is local, with at most 1 MiB and 100 records in the shape of the source. Its `records` use the `account` and `video` source fields, explicit `subjects`, the original `captured_at`, an optional `source_as_of` and a `reference`. See [the example manifest](../examples/synthetic/keyword-discovery-manifest.json), [response](../examples/synthetic/keyword-discovery-response.json) and [proposal](../examples/synthetic/keyword-discovery-proposal.json). Admission reads only the configuration. Corpus processing simulates the search of the source with these rules:

- Every query term that whitespace separates must occur as a case-insensitive literal substring of the caption.
- Any requested subject must match exactly.
- `video.published_at` must be inside the window.

Results follow the response order of the source without a selection policy. With a pinned selection policy, they follow the bounded recency and engagement order (`priority='selection_policy'`) of [the bounded selection policy](#bounded-selection-policy). There is one selected record for each simulated page and request. An empty valid response uses one simulated request. The independent corpus cap bounds the fixture lookup. The bounds of the task for requests, pages, records and returned bytes limit the resulting pages. No real provider or network is used.

The saved proposal digest binds the scope, the configuration and the hard limits. A discovery execution digest also pins the exact executable task configuration. Before a new dispatch, the submission and the worker validate the configured capability and limits and the immutable digests again. Replaced response bytes fail with `discovery_response_changed`.

Trusted injection of source I/O, task-session fencing, cost admission and normal ingestion and publication stay the existing public boundaries. To use the shared configured synthetic meter, also for empty pages, bind `UsageAccounting.configure_route('offline-keyword-json', scope_id, operator, max_units='1')`. No price is inferred. A lost dispatch or settlement keeps its unknown liability and cannot be reissued.

In the coverage that the source owns, each permitted source member carries these items:

- the exact query, subjects and window
- the route and configuration
- the corpus digest
- the source and selection positions
- the counts of matching, unassessable and corpus records
- `priority='source_response_order'` / `method='literal-caption-subject-time-v1'` when the task has no selection policy. A task with a pinned selection policy has `priority='selection_policy'` and the keys of [the bounded selection policy](#bounded-selection-policy)

Native identities stay in the stable `offline-keyword:public` namespace across queries. Capture and source times and missing source fields stay distinct from local ingestion and publication times. Task coverage reports `scope='bounded_query_discovery'`, one requested query, the actual returned observations, requests and bytes, and the missing fields. `remaining_inputs` counts quarantined and pending records. When bounded work stops, it also counts one unresolved selection frontier. It does not estimate the number of market records that are still missing.

Valid nonmatches are excluded. If the caption, subject or publication-time selection fields are missing or invalid, the source records are unassessable. They go into ordinary retained evidence or quarantine and give sanitized `discovery_selection_unassessable` issues. A valid subset publishes as `partial_update`.

Input that is fully invalid fails. The current process policy can prevent ingestion and publication. The current display policy governs reads of the lineage that the source owns. An empty eligible selection and unchanged captures that were published before give `no_usable_update` without a new publication.

The wording or position of a query alone creates no new capture identity and no publication benefit. Recovery uses committed source support, exact prepared membership and publications with receipts again, also after the fixture files are removed. It never refreshes capture dates. It never changes a withdrawal into a false historical failure. Every result keeps `market_coverage='unknown'`. A complete bounded fixture selection is not market completeness.

Run the browser with `smi-review --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1`. Save, review and approve the explicit scope. Then execute its task with the existing bounded worker command.

The CLI `save-proposal` accepts the same example proposal and configured manifest. The form and the proposal do not accept route, actor, origin, approval or cost configuration. Provider fallback and supplemental acquisition are outside this capability. Registered offline schedules compose it, as a later section describes.

## Bounded selection policy

The optional pilot table `[offline.selection]` gives the operator's selection policy. `smi_tasks.discovery.SelectionPolicy` holds it. All seven keys are required, and there are no defaults:

| Key | Values |
| --- | --- |
| `version` | Operator label, 1 to 100 characters |
| `method` | `bounded-recency-engagement-v1` |
| `recency_rule` | `published_at_desc` |
| `recency_bucket_days` | Whole number of days, 1 to 366 |
| `engagement_rule` | `route_primary_metric_desc` |
| `trend_baseline` | `none` |
| `unknown_disposition` | `after_known` |

Any other value, a missing key or an added key stops startup with `invalid_selection_policy` for `offline.selection`. Without the table, discovery keeps the source response order.

The policy orders the candidates of the one pinned sample before the collector emits the first record. A candidate is a `matched` or `unassessable` record. The order is:

1. Known candidates: a `matched` record with a valid publication time and a non-negative integer value of the route's main engagement metric (`synthetic.views.v1` for `offline-keyword-json`, `brightdata.tiktok.play_count.v1` for `brightdata-tiktok-keyword`). They are sorted by the recency bucket `floor(published_at epoch seconds / (recency_bucket_days × 86400))`, newest first, then by the metric value, highest first, then by source position.
2. Candidates with unknown inputs, after all known candidates, in source order.

The trend input is always `unknown_no_supported_baseline`. No route has a supported trend baseline, so no read claims a trend. The policy never adds a record that the scope match rejects. It does not change the run limits, the request count or the request size. The live route asks for one record, so the live order ranks one record.

Each emitted ranked observation has `selection_policy` (`version`, `method`, `policy_digest`), `selection_rank` and `rank_inputs` in its discovery coverage. `rank_inputs` holds `published_at`, `recency_bucket`, `engagement` (`metric`, `value`), `trend` and `unknowns`; an input that is present is recorded, also for an unassessable record. The policy digest is the SHA-256 of the canonical JSON of the seven-key policy. The run checkpoint keeps only source positions and omission codes: `ranked` and `omitted`.

The omission reasons are `outside_query_scope` (a record that the scope match rejects, also a live record outside the publication window), `not_collected_run_limit` (a ranked candidate after a run that stopped at its record or request limit) and `not_collected_run_failed` (a ranked candidate after a run that failed). A live record outside the window keeps its observation, request and cost history, but it has no rank and no rank inputs.

`AcquisitionTasks.read` returns `selection` with one of these `status` values:

- `recorded`: the policy, the capability pin, `ranked_count` and `omissions` from the run checkpoint;
- `not_started`: a pinned policy with no recorded selection yet (queued, waiting before the first collect, or skipped by discovery history);
- `source_response_order`: a discovery task admitted with no policy;
- `not_applicable`: a supplied-reference (`fixture-json`) task, at all times and whenever it was admitted, because no selection applies to supplied references;
- `legacy_unrecorded`: a discovery task admitted before the capability pin existed;
- `unreadable`: a stored pin, policy or checkpoint selection that cannot be read.

`IngestedEvidence.rank_inputs(observation_ids, actor, include_synthetic=False)` returns the rank inputs of observations under the current display policy, `legacy_unrecorded` for an observation without a readable rank-inputs object and `unavailable` when display is not permitted. A member that cannot be read is null, and the other members stay. Synthetic observations need the explicit opt-in `include_synthetic=True`; without it the read raises `synthetic_evidence_excluded`. Offline keyword results are synthetic, so a read of their rank inputs needs the opt-in.

### Capability pin and dispatch recheck

Each discovery task that is admitted through a proposal, campaign coverage or a schedule tick has `scope.capability` (`registry_version`, `route`, `entry_digest`) and, when a policy is configured, `scope.selection_policy`. The execution digest covers both keys. A supplied-reference `fixture-json` scope does not change. A task orders by its pinned policy, also when the operator changes the configuration later.

Before the first dispatch of a task (before its ingestion run starts), the worker compares the pin with the installed registry entry. A task without a pin is compared with the version-1 baseline digest. A different digest, a missing route, another registry version or a discovery route without `keyword_discovery` ends the task with `source_capability_changed`: no request, no cost operation, no ingestion run and no observation. This check comes before the live gates. A task that has started its run finishes under its pinned capability. A scope that a person edited fails the execution digest first, with `task_configuration_changed`. Removed access or permission keeps the live waiting reasons, and no refusal starts a task on another route.

An offline schedule tick takes the current configuration. A live schedule activation records the pin and the policy in its route authority. A live schedule activated before the pin existed keeps the source order and no policy until the operator activates it again; its tick compares the authority without the pin and the policy, and requires the installed entry to equal the version-1 baseline.

## Capture-based discovery avoidance

`OfflineRoute(..., discovery_policy=DiscoveryPolicy(max_capture_age_seconds=86400, processing_revision="canonical-v1"))` enables avoidance for the offline keyword route. Avoidance is a recorded choice to omit unnecessary retrieval or processing. The example age is operator configuration. It is not a promise of product freshness.

Ages must be integer seconds from 1 through 366 days. The nonempty processing revision has at most 100 characters. Without a policy, fresh repeats keep their bounded retrieval behavior and record `freshness_policy_unconfigured`.

Newly admitted discovery scopes pin the policy and the context of response, provider and format, together with the existing immutable digest of selection and configuration. Historical scopes do not change. A changed proposal or configuration needs a fresh admission and, where applicable, an exact approval. Forms cannot supply policy or processing versions.

`smi_tasks.discovery.DiscoveryHistory` owns a decision for each task before source dispatch. It compares these items:

- the exact literal query
- the ordered subjects and the publication window
- the manifest or input digest and the provider and format
- the route version
- the hard limits
- the actual mapper key
- the canonical processing revision
- the pinned selection policy and the capability pin. A history entry recorded before these keys existed counts as no policy and the version-1 baseline pin of its route. A difference gives a new retrieval

Current governed operations for sources and publications verify the prior exact support. A successful `usable_update` **or `no_usable_update`** retrieval can support reuse if two conditions are true. Every retrieved observation must have eligible published support that is currently usable, and there must be no failed or incomplete remainder.

Publication links can refer to earlier authorized work. They give no task receipt and no publication ownership. An upgrade installs the history and does not invent old decisions. The first retrieval after the upgrade can record already published support for later avoidance.

Every original capture must be known, no later than the trusted worker clock and at most the configured age. A recent maximum cannot hide another capture that is unknown or old. Times of ingestion, processing, publication and skips never refresh capture dates.

Repeated skips refer back to the actual retrieval history. They do not extend its freshness. Empty results keep unknown capture freshness and stay eligible. These items stay eligible for bounded retrieval and processing:

- stale, unknown or future captures
- changed observations, input or configuration
- a changed mapper or processing context
- failures and partial work
- records that a quota excluded

Thus an increase of a scheduled cap can admit a record that was excluded before. A published subset never certifies the complete query as reusable. Canonical processing revisions use `IngestionRunner.resume(..., policy_version=...)` and the existing derivation `policy_version`. They do not give mapper software a new label. A new policy revision can create a new context of supported mappings and publications. It keeps the original capture and the old result pins.

A fresh skip finishes `no_usable_update`. It has zero of each of these items:

- collector calls
- use of requests and bytes
- new canonical effects
- synthetic cost operations
- daily post debits
- publications

The skip keeps the original approval, campaign or schedule authority of the new task and its own attempt and run. Prior support is provenance that explains the decision. It is never membership of a new task publication.

If a prior matching source response is withdrawn, the module withholds it with `prior_support_unavailable` and unavailable freshness. It does not reconstruct its source copies. Historical publication outcomes stay separate from current usable links and from the current policy. The module infers no merge across providers or namespaces, no fallback, no semantic equivalence of queries and no guarantee for concurrent retrieval across tasks.

`AcquisitionTasks.read` exposes `discovery_history` with these items:

- the decision and the reason
- the freshness **at decision**
- the policy
- the exact query and retrieval context
- the actual decision time
- the links to prior tasks and publications
- the actual owned publication
- the recorded usable-publication links and the current `usable_publication_ids`, which the module calculates again separately
- the completeness of processing
- the failure or outcome
- the task that is the basis for the captures

Capture IDs, original times, source identities and metric definitions reopen through the source policy. The history contains no copies of source values. Unavailable captures keep their IDs and health, but their source context is withheld. The task page labels the navigation to prior retrievals and publications separately. It explicitly states when no new publication was created.

Decisions are available after a restart. Committed skips finish without input files, and uncertain cost dispatches still cannot be reissued. Every mutation of the history joins the existing fenced ownership transaction. No transaction spans source I/O. See [ADR 0013](adr/0013-capture-based-discovery-avoidance.md).

## Registered offline keyword schedule

`ScheduledDiscovery(tasks, clock=...)` in `smi_tasks.schedules` composes the task owner with schedule tables that have an independent owner. `AcquisitionTasks.migrate` installs them after the task tables. `configure(document, actor, expected_version=..., live=False)` needs an exact human identity in `TaskAuthority.schedule_operators`, which the operator owns. `tick(actor)` needs that role or an exact automation identity in `schedule_automations`. `TaskAuthority.for_human` does not grant either role. Actor labels, assistant proposals and HTTP inputs cannot configure these roles or select the schedule origin.

The configuration document contains only these fields:

- `timezone` (IANA)
- `daily_at` (`HH:MM`)
- `lookback_days` (integer 1–30)
- `daily_allowance` (integer 1–100000)
- `keywords`

There are 0–10 keyword objects. Each keyword object has these values:

- a stable `key` (1–64 lowercase ASCII letters/digits/underscore/hyphen, starting with a letter/digit)
- one nonempty literal `query` (at most 500 characters)
- 1–30 distinct explicit `subject_ids` (each at most 500 characters)

Keys and trimmed case-insensitive query strings must be distinct in a configuration. Zero keywords pauses future work. These keywords are separate from monitoring investigations and topics. A changed document creates a successor integer version, a SHA-256 digest, the actual operator and the time. Stale expected versions fail with `schedule_configuration_conflict`.

The first accounting timezone stays fixed (`schedule_accounting_timezone_fixed` on change). The cadence is `daily-local-v1`, with accounting boundaries at local midnight. Each occurrence records these items:

- the exact UTC start and end of the day
- the local date and timezone
- the due instant
- the configuration and digest
- the allowance version and value
- the key, query and subjects of the keyword

During an overlap, the earlier due instant wins. A local time that does not exist moves forward by the gap of the timezone offset. The publication window is half-open. It goes from the due local time minus the configured calendar lookback days to the due instant, independent of a late tick.

The trusted injected clock must be aware. Ticks reject a clock regression. See [the accounting-day decision](adr/0011-stable-schedule-accounting-day.md).

`tick` acknowledges at most ten due occurrences of the current day, with a unique `(workspace, accounting_day, keyword_key)` across every configuration version. It takes the same workspace lock as configuration edits. It commits the occurrence dispositions and the nested task acknowledgments together. A transient `pending` occurrence exists only inside this transaction. A database failure rolls back the full tick.

No collection from sources or models occurs in it. `AcquisitionTasks.submit_scheduled(occurrence_id, actor, connection=...)` reopens the real authority of the schedule owner on that transaction. It accepts no supplied context for query, origin or configuration. Tasks keep `origin=schedule`, a unique `schedule_occurrence_id`, the actual initiator and the exact `scope.schedule` authority. They also keep `schedule-offline-v1`, the immutable digests of discovery and configuration, the route and the hard limits.

By default, the module admits only configured synthetic `offline-keyword-json` routes with process and retention permission. A later section describes explicit live activation. A missing route, a capability for supplied references and a policy refusal become retained `refused` occurrences with an explicit reason and no task. These events cannot generate another occurrence for that same key and day:

- a refusal
- an edit, removal or new registration of a keyword
- a changed daily time

A distinct key is a new registration, not a new accounting day.

The tick does not replay earlier missed dates. It reports `missed_days_not_replayed` for full dates between observed ticks. A restart keeps configurations, occurrences and task identities. `read(actor)` returns the current settings, all immutable configuration versions and at most 100 recent occurrences with the current task status. `read_occurrence(id, actor)` reopens any exact older identity. Repeated ticks show the existing status in the schedule view and create no other task.

Workers execute or resume the task separately through `OfflineTaskWorker.run_one`. This keeps normal bounded ingestion and publication, cost admission, waiting without reissue and exact receipt recovery. Completion uses the existing inbox. Monitoring topics and approved on-demand scope stay independent.

The daily allowance for new posts is enforced atomically at scheduled canonical ingestion. A post is one content item that an account publishes, for example a video. The initial allowance is 50 in total across all registered keywords and workers.

`ScheduledPostAllowance` owns `scheduled_post_days` and `scheduled_post_admissions` in the schedule owner. The runner passes a `CanonicalAdmission` operation to `CanonicalWriter.apply` on the existing fenced execution connection. Normalization and validation against the current process policy come before admission. Canonical identity locks establish if content is already known.

The day row serializes counts across disjoint identities. Admission, source mapping status and canonical writes commit or roll back together. Thus no separate reservation can leak after a failure. Collection and normalization stay outside transactions. Excluded observations keep raw evidence and checkpoints and the `skipped` mapping status. They have no canonical writes and no publication support.

One stable `(platform, namespace, native_id, synthetic)` content identity is a post. To be eligible, a mapped record must identify exactly one content identity. A missing or ambiguous identity is skipped as `ineligible_posts`.

Malformed records and records with denied processing keep the existing semantics of quarantine and failure. They use no new-post admission. The first successful admission of content that was unknown before increments `new_posts`. Content that is already known records `known_refreshes`. An identity that was already admitted or refreshed on this day records `deduplicated_posts`.

Both refresh categories can keep legitimate new observations and publish changed permitted support. This does not increase the new-post usage. When the usage reaches the cap, another unknown identity records `limit_excluded_posts` and is skipped before canonical writes.

Input that is empty or fully excluded by the limit can finish `no_usable_update`. Mixed valid subsets keep their ordinary usable or partial outcome. An exclusion is final for that observation. A later configuration does not silently replay it.

The consumption belongs to the recorded workspace and day of the occurrence, also when the execution is late and goes past midnight. Configuration changes update the cap and version of the current accounting day. They keep the used identities and the historical day bounds.

An increase of the cap opens the remaining capacity. A decrease below the used amount keeps that history with a remaining value of zero and prevents more new admissions. Earlier days keep their last applicable cap. Removal, a new registration, new keys and a process restart never reset the consumption.

Older task authority stays immutable. This includes a historical `allowance_enforcement=not_installed` marker if the task is older than this installation. The separate `daily_allowance.enforcement` read reports the current installed enforcement.

An upgrade initializes the day metadata from the latest configuration that was recorded before the end of each fixed day. It does not fabricate retrospective debits for canonical effects that committed before enforcement. The bootstrap of a missing day is serialized with the configuration. Cap versions advance monotonically across competing old tasks. See [the atomic admission decision](adr/0012-atomic-scheduled-post-admission.md).

Schedule `read` exposes the current-day `daily_allowance`. This includes zero usage and the applicable cap before the first tick of a new day, and the read creates no work or consumption. Task `read` exposes the current used, remaining, cap and version values of the exact task day, the aggregate disposition counts and its own `occurrence_counts`. These counts show source observations, unique new posts, known refreshes and exclusions separately.

The HTTP schedule views and task views render them together with independent hard limits and honest outcomes with fewer records. There is no promised fill, market completeness, per-keyword yield (the number of posts that one keyword finds) or measured throughput. Request, page, record and byte limits and monetary admission stay independent. A skipped result can still use a real simulated request, record or cost unit.

Use `smi-review --schedule-operator --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1` for the explicit local operator surface: the D1 screen at `/schedules` and the D1 commands (see [the D1 screen](local-review.md#scheduled-discovery-and-the-d1-screen)). The default server is read-only for schedule configuration and ticks. The D1 commands keep the Host, Origin and CSRF protections and reject forged authority fields.

GET never admits or executes. The default is visibly offline. The operator must explicitly select live execution and save its exact route authority, as a later section describes. The server does not tick the schedule. The separate [continuous runtime](#continuous-runtime-eligibility) can tick it under its configured automation.

## Competing workers and effect ownership

Workers claim a PostgreSQL session advisory lock for the specific task, without a wait. The worker normalizes the UUID spelling before it claims the lock and forms publication identities. The claim transaction locks the task row and checks its terminal outcome again. Then it records a fresh execution ID and the actual owner.

A competing `run_one` returns the current task view. It does not collect, create an attempt or record a recovery. Terminal retries do not change the original result. Different tasks own independent sessions and can progress concurrently, also when they refer to the same canonical account.

`read` exposes source-free `execution` metadata: its latest execution ID and owner and the `queued`, `running`, `recoverable`, `waiting` or `completed` state. Running means that PostgreSQL still holds the ownership lock of that exact task. A nonterminal task that is disconnected or interrupted becomes recoverable. Waiting keeps its distinction between safe resume and ambiguous. The phase status continues to describe committed work separately from active ownership. The task screen T1 and CLI inspection expose both.

The connection of the lock also does every mutation that depends on the task. Public `TaskExecution.transaction(phase)` yields that connection after it locks the task row and validates the execution ID and the nonterminal state. `IngestionRunner.resume(..., transaction=...)` uses this owner scope for these items: evidence, checkpoints and usage; issues and quarantine; canonical application; and run completion. Collector I/O and normalization occur outside database transactions. Ownership is checked before dispatch and again in the effect transaction. `EvidenceStore` mutation methods and `CanonicalWriter.reconcile_applied` accept connections that the caller owns.

`KnowledgePublications.publish` and `unpublished` accept the same optional connection. They keep the policy and support locks until the caller commits. A token check with later writes on a separate connection leaves a stale-write gap. That design does not satisfy this contract.

When the ownership session closes, it releases its lock and rolls back its open transaction. The old worker cannot connect again to commit a late result. Later writes raise `TaskExecutionLost`, and the progress of the successor stays intact.

A successor claims the same attempt and run. It resumes committed checkpoints, exact prepared support or the existing publication that is bound to the request. A lost publication acknowledgment keeps the original publication producer and coverage. If the worker survives, it cleans uncommitted retained evidence files after a rollback. A process crash can leave orphan files for the existing reconciliation operation of ingestion.

Trusted worker composition can receive these callbacks:

- `on_execution=callback`. Its `TaskExecution.disconnect()` closes the ownership session of that worker.
- `before_commit=callback`. It receives the source-free effect phase inside the transaction.

These are local ports for operations, diagnostics and controlled failures. Forms and proposal scope cannot use them. Observer exceptions propagate as interruptions and roll back the pending transaction. A before-commit observer must not recursively execute its own task while its transaction holds the task row.

This protocol has no lease expiry and no automatic takeover of a worker that is paused but connected. A handoff occurs after the session closes or the process stops, or after PostgreSQL detects the disconnect. The detection of network failures follows the database and transport configuration.

The protocol fences local committed effects. It cannot cancel an external operation that is already dispatched. It cannot guarantee exactly-once requests or charges on the provider side. A safe provider replay still needs the promise of its adapter. Ambiguous work stays waiting.

Separate tasks can both prepare identical capture support before one of them publishes. This gives separate attributable publications. The filter for unchanged support is not novelty admission across tasks or semantic deduplication. The completion event joins this same fenced terminal transaction.

Configured synthetic monetary admission and settlement also join the ownership session, as a later section describes. Recovery keeps the original exact authority of the schedule, the campaign or the proposal that a human approved. Existing direct ingestion commands keep their independent capabilities. Offline task authorization grants none of their live capabilities. See [ADR 0005](adr/0005-task-session-effect-ownership.md).

## Durable completion inbox

`CompletionInbox(db, workspace_id="local")` owns the local source-free completion surface. `list(actor)` returns at most 100 events, newest first by original completion time and identity. `read(event_id, actor)` reopens one exact identity. Both need the configured workspace of the actor.

Foreign event IDs return `completion_event_not_found`. This is the same trusted local actor boundary as task reads. It is not hosted authentication.

The worker inserts one `task_completion_events` row in `TaskExecution.transaction('completion')`, together with the terminal task outcome and the attempt completion. Any exact receipt of task and publication already committed atomically with the publication. It stays intact if the terminal acknowledgment is interrupted.

`UNIQUE(task_id)` makes repeated delivery and recovery one logical event. A crash before the commit rolls back all of these changes. A crash after the commit leaves the event readable without a worker acknowledgment. Session loss fences the actual event write together with the outcome.

The event storage contains only its identity, the task ID and the historical completion time. The immutable terminal task stays the source of truth for the outcome and coverage. No notification snapshot copies source wording or the text of the task purpose.

Messages show usable, partial, no usable update and failure separately. They show the actual published and remainder counts, the sanitized failed phase and code, the task link and the exact publication membership. Each read calls `KnowledgePublications.read(..., purpose='display')`. Thus the source and publication owners evaluate display denial, expiry, withdrawal and supersession.

Publication links appear only when some pinned support is both available and current. The original published counts and the outcome stay historical. Current unavailable support is explicit.

Events store no retained source text, no source URL and no cached availability. Existing publication views and task views keep their separate policy-aware read contracts.

The task migration backfills tasks that are already terminal, with their original finish time. It uses the submission time only for legacy rows without a finish time. `reconcile(actor)` idempotently inserts missing events only for terminal tasks in its workspace and returns `created_events`. It also handles a writer from before the upgrade that finished after the migration.

Concurrent reconciliation or delivery keeps the existing event identity and does not change queued or waiting work. The event history stays local. The bound of 100 events of `CompletionInbox.list` is a display bound, and older identities stay directly readable. The inbox screen N1 pages through each event with `event_refs`.

The inbox also returns source-free links for automatic campaigns and an offer for explicit regeneration that is currently permitted. Regeneration is a new assessment that saves a successor shortlist. A shortlist is a saved list of candidate creator accounts for a campaign. The completion value `regeneration_href` is non-null while an offer is open. It is not a link to open. The offer screen is `/?view=offer&offer=EVENT_ID`. The execution belongs to [the campaign application composition](campaigns.md#explicit-regeneration-after-discovery). `event_refs(actor, before=None, limit=...)` gives pages of source-free event references, newest first, and `event_item(event_id, actor)` gives one event with its current availability (S29). The read state and the emails belong to [`smi_notifications`](local-review.md#inbox-and-email-channel-n1). Automatic campaign regeneration is outside this surface.

The browser **Inbox** opens the screen N1 at `/inbox` and `/inbox/EVENT_ID`, independently of the configured fixture input. N1 also lists the monitoring alerts, and it links to the existing task, publication and alert pages. Local operator commands reopen the same public operations in separate processes:

```bash
uv run smi-ingest list-inbox
uv run smi-ingest inspect-completion EVENT_ID
uv run smi-ingest reconcile-completions
```

These commands accept `--actor` and `--workspace-id` (default `local`). The workspace selection is trusted operator configuration. These commands send no email. The optional [email channel](user-guide.md#25-inbox-and-email-notifications) is a component of the local runtime. No Slack or push transport is installed.

## Local operation

After you run `smi-ingest migrate`, create a campaign through the existing campaign operation. Then use its exact current brief:

```bash
uv run smi-ingest submit-campaign-task CAMPAIGN_ID --brief-id BRIEF_ID --purpose "Fill campaign coverage" --request-id task-1 --offline-manifest examples/synthetic/json-manifest.json --actor local-marketer
uv run smi-ingest inspect-task TASK_ID
uv run smi-ingest run-offline-task TASK_ID --worker-id local-offline-task-worker
```

The submission returns immediately. Run the bounded worker separately. To resume interrupted work, use the same command and task ID again. The worker uses the persisted configuration and needs no route from the caller. A failed task command exits with a nonzero code.

`submit-campaign-task` also works with `smi-ingest --config FILE`. When the operator gives `--offline-manifest` explicitly, the manifest of the flag replaces the manifest of the file. If the keyword route of the file (`[routes.brightdata_keyword]`) is enabled and its resolved mode is `simulated`, the keyword route is off for this one command. A file with no `mode` key has this mode. The command admits only supplied references, so it has no use for a keyword route.

The file, a provider route and the other commands keep their behavior. Without the flag, and for `save-proposal` and `smi-review`, a manifest of supplied references with an enabled simulated keyword route gives `incompatible_route_mode`. An equal request ID with another route version gives `task_request_conflict`. Use a new request ID when the configuration is different.

Operators can run `smi-review --offline-manifest examples/synthetic/json-manifest.json`. The campaign history screen links to a submission form with same-origin and CSRF protection. `/tasks` and `/tasks/TASK_ID` serve the task screen T1: the filtered task list and the timeline of one task ([T1](local-review.md#task-screen-t1)). Inspection needs no route configuration. The server establishes the browser actor, origin and limits. It rejects forged authority fields.

Supply and review an assistant proposal locally. Then explicitly approve its exact displayed digest:

```bash
uv run smi-ingest save-proposal proposal.json --request-id proposal-1 --offline-manifest examples/synthetic/json-manifest.json --actor local-assistant
uv run smi-ingest inspect-proposal PROPOSAL_ID
uv run smi-ingest approve-proposal PROPOSAL_ID --scope-digest DIGEST --request-id approval-1 --actor local-marketer --approve-exact-scope
uv run smi-ingest submit-approved-task PROPOSAL_ID --approval-id APPROVAL_ID --scope-digest DIGEST --request-id assistant-task-1 --actor local-assistant
```

`proposal.json` contains only `purpose`, `intent`, `subject_ids` and `search_queries`. The last two are JSON arrays, and at least one of them must be nonempty. The local CLI is an operator boundary. Approval runs as its named human. Save and submit use the named automation identity. Do not expose its approval or campaign commands as unrestricted assistant tools.

In the browser, **Proposals** opens `/proposals`. `/proposals/new` saves the supplied scope. `/proposals/ID` shows the immutable revision before a checked explicit approval action.

The protected approval POST saves the human approval and then acknowledges its one task. If an interruption occurs between those commits, the original request identity permits a safe completion. The proposal pages and task pages reopen the exact links of each other without access to the configured route. The existing Host, Origin and CSRF checks and escaped rendering apply.


## Source-free cost attribution

`resolve_cost_attribution(task_id, attempt_id, actor)` is the public seam of the task owner for accounting consumers. It normalizes IDs, reopens the existing workspace task and rejects any attempt outside that task. A caller cannot attach foreign or nonexistent tasks and attempts through arbitrary recorded strings.

The accounting owner receives this resolver by injection. It stores exact logical references without reads of task tables and without an import cycle. [Cost records](costs.md) keep independently measured synthetic units and rates and the source-free actor, method and provenance. Their forecasts, declared commitments and coverage of unknowns and failures never change task authority.

When an operator binds the synthetic fixture route through `UsageAccounting.configure_route`, the worker wraps the actual collector with the public bounded operation adapter. Admission and settlement join the task ownership connection. The full scope ceiling includes the existing actuals and the declared commitments.

Scheduled tasks, campaign tasks and exactly approved assistant tasks share this guard. A missing, exhausted or paused control becomes nonterminal waiting progress with a reason and no additional collector call. Refused work can resume when the control changes. Retry identities that are dispatched or settled pause and do not reissue uncertain work.

Final synthetic accounting can reconcile a named lost dispatch, but it keeps the dispatch settled. Meter recovery affects only future operations. Missing responses keep the task waiting. Neither operation bypasses task-session fencing or publication receipts.

The task detail reopens the current accounting bounds, billing state and health independently of the saved progress. Bindings with only forecasts keep independent limits for requests, records and bytes and make no enforced monetary claim. The unbound route stays only local file reads. See [the shared synthetic admission contract](costs.md#shared-bounded-synthetic-admission).

## Automatic campaign coverage admission

`submit_campaign_discovery` needs a campaign actor that the operator configures and the exact saved coverage. It uses the current human brief that `CampaignStore.require_current_brief` returns and locks. It does not read campaign views with much source content, and it does not trust a supplied scope. `read_campaign_discovery` reopens the disposition (one for each shortlist) and the current task view. Its transaction owns the disposition and the new task together.

The persistence of the recommendation comes before it, through `CampaignRecommendations`. A missing or denied source capability records a refusal. Worker cost admission keeps the ordinary behavior of waiting and resume. See the authoritative [coverage and scope contract](campaigns.md#automatic-coverage-and-discovery).


## Gated live on-demand keyword tasks

The existing public names `OfflineRoute` and `OfflineTaskWorker` stay compatible. A strict manifest can instead select these values:

- `brightdata-tiktok-keyword`
- provider `brightdata`
- format `tiktok-posts-2026-10-23`
- `synthetic:false`
- one explicit `policy` object (context ID, process/retain/display booleans, optional expiry/revocation)

The module rejects extra manifest fields and authority fields. To save a live proposal or to submit one as new, `AcquisitionTasks(..., live_discovery_enabled=True)` is necessary. The default configuration refuses those mutations, and it reads no route input at app startup. Existing tasks and receipts stay readable after the source inputs are removed. The scope pins these items:

- the same exact approved query, subjects and time
- the manifest hash
- the independent bounds
- the provider and schema
- the actual mapper key
- the optional processing and freshness policy

There is no claimed response hash for a future live result. Live on-demand admission needs the exact saved human approval of the proposal. Registered schedules need [explicit recorded operator activation](#recorded-live-keyword-schedule-activation), the trusted live mutation gate and the current gates for runtime, source and spending. Automatic campaign discovery stays offline.

`OfflineTaskWorker(..., live_discovery=LiveDiscoveryConfig(...))` is disabled by default. Its trusted configuration separately needs `enabled`, `operation_authorized`, `source_use_authorized` and a transient `api_key`. The worker reopens a persisted accounting route and ceiling.

If a prerequisite is missing, the worker waits before HTTP. To configure live proposal admission, the public review server also needs `--enable-live-discovery`. Browser form fields cannot supply route, credentials, enablement, actor, scope limits or approval authority. The CLI commands `save-proposal` and `submit-approved-task` also need `--enable-live-discovery` for a live route.

`run-live-discovery-task` accepts explicit flags for enablement, operation and source use. It reads `BRIGHT_DATA_API_TOKEN` transiently, and only when all three flags are set. The ordinary `run-offline-task` supplies no live gates. Server configuration and proposal approval do not prove source-use permission or live readiness.

The primary source collector makes one bounded HTTPS attempt for each invocation. The optional exact nickname extension below can append one separately admitted profile operation under the same original limits. The 202 handles, the progress and download phases and the Retry-After and not-before times stay opaque ingestion checkpoints. An early resume waits without another accounting operation or HTTP request. The states have these effects:

- `starting` and `running` wait.
- `ready` enables the existing snapshot download. A download 202 keeps the same pending GET phase and has the delay of a download request.
- `failed` and `canceled` fail terminally.
- Ambiguous work keeps its commitment and never reissues POST.

Requests, response bytes without observations, source records and publication counts stay distinct. Task coverage reports the actual counts of returned, selection-eligible, eligible, admitted, published, unchanged and failed records and the missing source fields. Unknown returned counts stay null. Complete valid work that is empty or out of scope is no usable update. Minimal or conflicting rows fail accurately. The bound of a single row means that this route cannot invent a partial success with many posts.

Task session fencing covers admission and the effects on sources, canonical data, publication and completion, with I/O outside transactions. Prepared support and actual publication receipts that the task owns recover without removed manifests or runtime credentials. The actual mapper is `brightdata-tiktok-keyword:v2`. Results from before L1 name the earlier version, `brightdata-tiktok-keyword:v1`. The canonical processing revision stays separately pinned.

Unknown capture times and metric measurement times never become current through the clocks of retrieval, import or publication. Thus they cannot establish fresh avoidance. The current policy governs the exact prior support and history. [The verified source contract](source-integrations.md#bounded-live-tiktok-keyword-discovery) and [ADR 0014](adr/0014-live-discovery-response-and-billing-identity.md) define the external bounds, the uncertainty and the remaining runtime prerequisites.


## Recorded live keyword schedule activation

`ScheduledDiscovery.configure(..., live=True)` needs these items: the configured human schedule operator, the trusted `AcquisitionTasks.live_discovery_enabled=True` mutation gate and the already verified `brightdata-tiktok-keyword` route. Each save records an immutable `route_authority` together with the document. The authority contains these items:

- the adapter and route version
- the exact manifest path and hash
- the hard limits for requests, pages, records and bytes
- the provider and schema
- the optional freshness and processing policy
- the capability pin and, when configured, the selection policy (activations after S11)

The configuration digest also covers this authority. The default `live=False` records offline authority, also when the process manifest describes a live route. A change of a manifest or of an enablement switch cannot activate an offline schedule. A later save with `live=False` changes future occurrences. Tasks that are already acknowledged keep their original exact authority and can finish or recover.

A live tick pins that binding into the occurrence context and `scope.schedule`, with `schedule-live-v1`. Admission compares it to the same manifest snapshot that the task uses. It denies a changed route version, hash, path, limits or policy, a changed capability pin, an added, removed or changed selection policy (activations after S11) and a missing trusted mutation enablement as visible durable refusals. A recorded authority that is not a JSON object is also refused.

Each task still uses the fixed accounting day and the atomic allowance across every keyword and configuration. The worker validates the binding and the execution digest. An origin label or a configuration edit does not give broader authority. This schedule authority replaces on-demand proposal approval only for genuine occurrences that the schedule owns.

These items stay independent requirements:

- the current source policy
- the worker enablement
- the credentials
- the authorization of source use and live operation
- the persisted commercial cost configuration

A save or a tick executes no source I/O.

Before every new scheduled live POST, the worker reopens the shared remaining new-post allowance of the occurrence day on its fenced connection. If the allowance is exhausted, the task waits visibly as `scheduled_daily_new_post_allowance_exhausted`. There is no HTTP and no cost commitment for that request.

An explicit increase of the applicable cap can let the same task continue. A restart, key changes and route changes do not reset the usage. This check does not reserve an unknown response as a successful post. Concurrent requests that started before the exhaustion can return, and the atomic canonical admission still prevents excess new posts.

Pending snapshots that are already dispatched can continue their bounded progress and download GETs after the exhaustion. This recovers that exact response and creates no new paid POST work. Every such HTTP attempt still needs these items of its own:

- shared monetary admission
- runtime and policy gates
- request and byte limits
- a saved not-before fence

Monetary exhaustion visibly stops both new POST work and pending GET work. Unknown dispatched billing commitments stay until a legitimate final reconciliation.

Live coverage shows `returned_records`, the selection-eligible, admitted, published and unchanged records and the missing and failed records separately. The separate daily allowance shows actual unique new posts separately from known refreshes, deduplication and cap exclusions. A returned record that the cap excludes gives no usable update.

Complete work that is empty or out of scope and unchanged support also give no usable update. Invalid work fails, and ordinary valid subsets keep their partial-update semantics. The verified route returns at most one record. Thus it makes no claim of a partial success with many records or of a yield of fifty posts.

Normal capture-based avoidance stays active. Unknown provider capture times cannot establish fresh reuse, and the clocks of retrieval and publication never replace them. See [ADR 0015](adr/0015-recorded-live-schedule-authority.md).

The D1 screen records the activation with `POST /api/v1/schedules/activation` (DC2, `ScheduledDiscovery.change_activation`) under the trusted schedule operator role. A settings save (DC1, `save_settings`) never changes the mode and is refused while the schedule is live. Live admission also needs the server flag `--enable-live-discovery` and a configured live manifest and version. Worker execution uses the existing live command, which has separate gates.

A read-only startup reopens the persisted history and reads no source manifests. Technical verification uses simulated HTTPS and real PostgreSQL. The live probe of 2026-12-29 and 2026-12-30 had its own authorization and published one post with `brightdata-tiktok-keyword:v2`. For other use, these items stay unmet runtime prerequisites: actual credentials, source-use permission, operation authorization, an enabled runtime and commercial limits. This software and the probe do not establish live readiness or human quality.

## Acquisition plans

A keyword task gets one finite acquisition plan at its first run (S27). `smi_tasks.plans.AcquisitionPlan` owns it. A supplied-reference task (`fixture-json`) has no plan. The plan is a record inside the approved scope of the task. It gives no new authority. See [ADR 0028](adr/0028-finite-acquisition-plans.md).

A plan has one or two steps:

| Number | Kind | Purpose | When it exists |
| --- | --- | --- | --- |
| 1 | `broad` | `discover_scope`: collect the bounded sample of the approved query. | Always. |
| 2 | `detail` | `fill_missing_field`: collect one detail kind for one approved profile: `nickname`, `profile_metrics` or `post_history` (S28). | The task is live and its scope pins a `supplementation_policy`. |

The worker writes the plan at its first run, before the first request, in the transaction of the discovery decision. A task that waits in the queue has no plan rows. A task from before S27 whose attempt already has prepared publication support gets no plan and finishes without one. A task that ends before this transaction, for example with `source_capability_changed` or `task_configuration_changed`, also has no plan.

### Step states

A step moves only forward: `planned`, `selected`, `returned`, and then `completed` or `stopped`. The broad step starts as `selected`, because the approval covers it. Each reached state has one decision row with its reason, estimate, bounds, comparison and support IDs. The first writer of a state wins. A repeat after a recovery writes nothing.

A saved `selected` state gives the scope of the step. It does not give permission to dispatch. After a restart, the worker reads the support, the installed detail kinds, the runtime gates and the cost binding again. A request with a dispatch record is never sent again.

### Stop classes

A stopped step has one reason and one of eight stop classes:

| Stop class | Meaning |
| --- | --- |
| `sufficient_fresh` | Fresh evidence is sufficient. |
| `low_marginal_value` | More collection adds too little value. |
| `capability_unavailable` | The source capability is not available. |
| `policy_denied` | A policy, a gate or an approval does not permit the step. |
| `hard_bound_exhausted` | A hard limit of the task, a scan or the day is used up. |
| `monetary_refusal` | The cost control refused the request. |
| `response_unknown` | The result of a sent request is not known. |
| `source_failed` | The source step failed or did not finish. |

`broad_source_failure` and `primary_source_failure` say that the step did not finish. They do not say that the source failed.

A stop of the detail step does not stop the publication of eligible broad evidence. When the payload of the detail response cannot be saved, the step stops with `source_failure` and the source outcome `evidence_not_saved`. The worker does not request the response again.

### Value estimate

The estimate of a detail step has the points of the operator policy: `expected`, `minimum` and `marginal`. This value is an operator estimate. It is not a measured fact. `marginal` is 0 when support exists, and it is null before the comparison. Selection by trend stays deferred.

### Comparison with existing support

Before the worker selects the detail step, it compares the retained support of the field from each route: the bounded knowledge search, the 100 newest earlier tasks with the same native ID, and the present run. A member matches only when the platform, the namespace `tiktok:public`, the kind, the native ID text and the field are equal. There is no folding of case or digits.

`avoidance` holds the counts `matched`, `other_namespace`, `unavailable` and `superseded`, the flag `reusable`, and one reason. The reason is the first of `support_withdrawn`, `fresh_support`, `capture_stale`, `capture_unknown`, `support_superseded`, `namespace_differs` and `no_support` that applies. `reusable` is true only for `fresh_support`. A stale match also stops the step, because the policy fills a missing field and refreshes no field.

The match rule of each kind is different (S28). A `nickname` needs the observed nickname. `profile_metrics` needs the observed follower count of the account. A response with the other counts and no follower count is no match, so a later task can pay for the same profile again. `post_history` needs one post in `tiktok:public` with this author and with one or more of the five post metrics. Support of one kind does not match another kind.

### Bounds and cost

All steps share the limits of the task. The detail step gets only the remaining requests, pages, records and bytes. Each request has its own admission in the one shared cost scope. The declared charge is a commitment, and the final charge is unknown. A detail step uses no daily new post.

Two tasks with one target that run at the same time can each pay for one profile request of the nickname kind. For the kinds of S28, two such tasks can each pay for one detail request of up to 10 units. No lock joins them. The ceiling of the cost scope bounds the spend.

### Plan reads

`AcquisitionPlan.read(task_id, actor)`, the member `plan` of `AcquisitionTasks.read` and the member `plan` of TR2 show the plan. The plan state is one of these values:

| Plan state | Meaning |
| --- | --- |
| `recorded` | The plan rows exist. |
| `not_started` | The task is not finished and has no plan. The plan starts at the next run of the worker. A task from before S27 whose attempt already has prepared publication support gets no plan. |
| `legacy` | The task is finished, has no plan and has a nickname document from before S27. The read shows the old nickname document as step 2 and invents no broad step. |
| `not_recorded` | The task is finished and has no plan and no document. It ran before S27, or it ended before the worker wrote a plan. |
| `unreadable` | The stored plan is damaged. |

One read uses one database snapshot. A damaged stored value reads as `{"state": "unreadable", "code": "task_value_unreadable"}` for the smallest member that holds it. The other members stay readable. A saved support reference is readable only when the workspace has its observation, its derivation and each of its assertion and metric IDs in that derivation. A version text in TR2 has 1 to 200 characters. A read writes no plan row.

Each step has two keys from S28, `field_support` and `earlier_unknown`, directly after `source_outcome`.

`field_support` says what the detail response gave. It has `state`, `requested`, `returned`, `records`, `fields`, `unresolved` and `unsupported`. It is null for the broad step and for a detail step with no accepted response. It holds counts and names only, and no source value. It is readable only when `requested` is the saved record bound of the step and `unsupported` is the list of the capability entry of its route.

`state` has one of these values:

- `recorded`: the response had one or more rows. `fields` counts each requested name as observed, not returned or unavailable. `unresolved` counts the rows that were not mapped, with their reasons.
- `no_rows_returned`: the source returned an empty list of posts. This does not show that the account has no posts.
- `legacy_unrecorded`: the step is from before S28. The other six keys are null.

`unsupported` names the facts that the kind does not collect. The system does not request such a name, and it does not count it as not returned. `available_count` says what evidence is available now, and `field_support` does not change after a withdrawal.

`earlier_unknown` is null for the broad step and for a `nickname` step. For the other kinds it counts the earlier tasks with the same approved native ID and the same kind whose detail result is unknown. The count uses the 100 newest earlier tasks, and no row stores it. The proposal review does not show this count. A person sees it in the plan after the approval.

When a task waits, the broad step shows the code that holds the task. `provider_pending` and `provider_retry_not_due` have no stop class. A code that is not known shows as `unclassified_wait`.

TR2 is source-free. It shows no profile URL, native ID, operation ID or support ID. For a finished task with a recorded plan, `result_statement` has ten items: `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness` and `limits`. Market coverage is always `unknown`.

### Step comparison

`AcquisitionPlan.check_steps(task_id, steps, actor)` compares one or two proposed steps with the approved scope. It writes nothing and starts nothing. The status `authorized` gives no new authority. The status `successor_required` names each difference. The path for a different step is a new proposal, a human approval of its exact digest and a new task. A list with a wrong shape raises `invalid_acquisition_plan_steps`. A task with no readable planned scope raises `acquisition_plan_not_available`. A stored scope is readable only when the admission validation accepts it. The publication times are compared as instants, in each spelling that the admission accepts (at most 100 characters).

Simulated tests establish no live readiness and no quality for marketers.

## One missing profile nickname

The optional implemented extension is one fill of the `nickname` field through the existing Bright Data profile dataset. A profile is the public account page of a creator on a platform. A creator is a person, group or organization that publishes content. The extension is configured through trusted Python composition with these items:

- `OfflineRoute(..., supplementation=SupplementationPolicy(...))`
- a live keyword proposal with `profile_supplement=ProfileSupplement(profile_url, native_id)`
- `LiveDiscoveryConfig(..., profile_supplementation_authorized=True)`

The default construction grants no supplementary I/O. The existing CLI live switches alone do not enable this extension, which the library configures. The browser proposal form offers the exact fields for URL and native ID only when the operator installed this policy. Before human approval, the immutable review shows the target, the field, the selection policy and the original limits. Policy, route, field, actor, enablement and cost configuration stay outside the authority of forms and the assistant. JSON proposals use the same exact `profile_supplement` object and reject extra authority fields.

The field of the version `missing-nickname-v1` is the `nickname` of the provider. [Other detail kinds](#other-detail-kinds) have their own version and route. The module does not give it the label of a verified display name. The target must be a canonical `https://www.tiktok.com/@HANDLE` URL and a numeric stable native ID.

The primary keyword support must corroborate that exact ID and handle. An approval of the query and window alone cannot authorize inferred or unrelated profile reads. Operator capability in a recorded schedule grants no approval of a profile target. Scheduled primary discovery does not change, also when the pinned configuration of the route includes the policy.

The selection records these items: missingness, capture freshness, permission, capability, expected information value, the original remaining limits and the cost basis. The default version `missing-nickname-v1` assigns one expected point of information value and needs at least one. If the configured value is zero or below the threshold, the extension stops. These values are operator estimates, not measured source quality. The default capture age is 86400 seconds.

Existing permitted nickname support for a `tiktok:public` account and native ID can come from ordinary profile publications or earlier supplementary tasks. In that case, the extension stops with `field_already_supported` and keeps the fresh, stale or unknown capture status. This capability only fills. It does not refresh a stale field that is already supported.

The KB lookup uses the existing bounded public literal search and an exact filter on identity and field. Denied or truncated scans stop conservatively. They do not declare that support is absent. The original source capture times govern freshness. The clocks of retrieval, import and publication never refresh them.

This request is the detail step of the [acquisition plan](#acquisition-plans). The plan records the selection or the stop, its reason and class, and the support IDs. A selected decision stays after an interruption, but the dispatch reopens its exact support and the current gates for runtime, source and cost. The plan reads count the present support and copy no nickname value. After a withdrawal, the historical `field_observed` is distinct from the current permission.

One request for only the profile uses the existing Bright Data transport with a fixed host, one input, `limit_per_input=1` and `custom_output_fields='id|account_id|url|nickname'`. The nickname request does not go on to posts. The identity fields are necessary corroboration for the single requested nickname. Only that field is mapped. Unexpected response fields and profile metrics give no additional canonical facts. Valid missing nickname support stays explicitly unknown.

Malformed, empty, multiple or identity-conflicted responses create no invented eligible record. A response envelope that cannot be assessed keeps an unknown returned count. A response that reaches its strict remaining byte bound stops, and the actual used bytes stay recorded. Network failures keep unknown consumption where no response receipt exists.

Both observations belong to the original ingestion run and to the exact publication that the task owns. The existing cumulative limits for requests, pages, records and response bytes are never reset. The primary keyword account stays in `brightdata:tiktok-posts`. The profile nickname stays in `tiktok:public`, with its own mapper and provenance and an unknown original capture and source-as-of time.

Matching native numbers establish only the scope of this target. Account equivalence and the comparability of metrics across providers stay unestablished. The nickname kind maps no profile metrics. No oEmbed response can become retained facts about creators or accounts through it.

The operator must explicitly bind `brightdata-tiktok-profile` to the **same** `provider_reported` Bright Data `tiktok-keyword` / `declared-record-bound` scope that the primary route uses. That service name identifies the existing local shared allowance. It does not identify a verified commercial contract for profiles. The operation method `brightdata-profile-nickname-http-v1` and the profile route stay distinct in accounting.

Each nickname attempt keeps its conservative declared commitment of one unit. The response row count is never a final bill or a verified bound on charges. If there is no binding, a mismatched scope or a denied allowance, there is no secondary HTTP. Costs can stay unknown for an indefinite time until explicit final evidence is available.

A successful subset can publish, also if supplementary work fails. The task reports a partial update for a known failed source result. HTTP 202 is explicitly `provider_pending_unresumed`. This extension has a single operation, so it does not poll or recover the profile snapshot.

Transport ambiguity is recorded separately. Pending, failed or lost supplementary work gets no paid reissue. A durable deferred admission prevents a replay after a lost evidence commit.

The original request and byte counters of the run describe committed ingestion receipts. The plan can separately keep a known response attempt whose evidence commit was lost. Reconciliation settles only billing. These items stay unmet external prerequisites until someone actually supplies them: current credentials, source-use permission, explicit operation authorization, profile authorization and commercial configuration. Simulated tests establish no result for live readiness or human quality. See [the source contract](source-integrations.md#profile-only-nickname-supplementation) and [ADR 0016](adr/0016-explicit-bounded-profile-supplementation.md).

## Other detail kinds

The detail step can collect one of two other kinds (S28). The operator selects the kind in the trusted policy with the version `supplementary-detail-v1` and the route `brightdata-tiktok-detail`:

| `field` | One request asks for | Evidence |
| --- | --- | --- |
| `profile_metrics` | One profile record. | The follower, following, like and video counts of the account. |
| `post_history` | The posts of the profile, up to the record bound. | For each post: the author, the address, the publication time and the play, like, comment, share and save counts. |

One task collects one kind. A second kind needs a second proposal, approval and task. The approval covers the policy and the exact target, and a form, a tool or a source value cannot change the kind. A policy whose version, field and route are not an installed combination stops the step with `capability_unavailable` and no request.

The approval rules, the runtime permission, the comparison, the shared limits and the stop rules are the rules of the [acquisition plan](#acquisition-plans). A broad result must first corroborate the approved handle and native ID. A task from a schedule has no approved target, so its detail step stops with `profile_target_not_approved`.

The record bound of `profile_metrics` is 1. The record bound of `post_history` is the smaller of 10 and the remaining records of the task (`max_records` minus the broad record). With the default of ten records, it is 9. The run counts one record for a response with one or more mapped posts, and no record for an empty list. The record bound is a second, separate limit: a response with more rows than the bound is refused as a whole.

The posts are the posts that the source returned. The list is not a complete history, and its order is not established. A post can be outside the publication window of the query. The original capture time stays unknown, so these counts do not show as fresh evidence.

The response must agree with the approved target. For `profile_metrics`, the URL and the native ID must be equal to the target. For `post_history`, each post must have the approved author. The other rows stay unresolved, each with one reason. The new evidence uses only the namespace `tiktok:public`. No code states that it is the same account or post as one of `brightdata:tiktok-posts`.

The step keeps one unit for each requested record as a commitment. The final charge is unknown until an explicit final reconciliation. A 202, a timeout or a lost response stops the step with `response_unknown`. The task does not send the request again. A new task with its own approval can send it, and its plan shows the earlier result in `earlier_unknown`.

A change of the configured kind, version or route stops each active live schedule at its next tick with `live_schedule_route_configuration_changed`. An operator must activate the schedule again. A task that is already approved keeps its pinned policy.

Simulated tests establish no live readiness of these kinds. See [the source contract](source-integrations.md#profile-counts-and-post-history) and [the cost contract](costs.md#shared-declared-allowance-for-one-profile-field).

## Assistant knowledge-gap enrichment

`smi_tasks.assistant.AssistantEnrichment(assistant, tasks)` composes the existing `KnowledgeAssistant`, `AcquisitionTasks` and `CompletionInbox` for the same database, schema and workspace. Its `migrate()` installs the prerequisites for answers and tasks and its own linkage schema, after the existing campaign and knowledge migrations.

`smi-ingest migrate` includes it. It owns only the source-free linkage. It does not own the tables for proposals, approvals, tasks or completions. The answer owner has no task import and no task authority. See [ADR 0018](adr/0018-explicit-assistant-gap-scope.md).

`context(answer_id, actor, include_synthetic=False)` reopens the answer of the original human who asked, the current gap and the newest 100 linked journeys. It submits no work. If the permitted published facts are empty, this qualifies as missing information. A successful selection can identify missing or ambiguous information or stale captures.

A later loss of current input qualifies as unavailable support. Generic unknown attributes beside a bounded supported answer do not declare a gap alone. Failures of the model, configuration, cost admission, invalid or incomplete output or uncertain calls do not justify acquisition alone. A gap is a research opportunity. It is not proof that the source can answer the question.

`propose(answer_id, actor, request_id=..., intent=..., subject_ids=(...), search_query=..., published_from=..., published_before=..., include_synthetic=False)` needs the exact human requester and workspace of the original question and a keyword capability that the operator configures. It generates a fixed source-free purpose from the gap code. The human explicitly supplies these items:

- the refresh, fill or expansion intent
- one exact query
- the subjects
- the existing bounded publication window (inclusive start, exclusive end)

The operation saves an ordinary immutable `EnrichmentProposal` through the task owner. The proposal has a distinct automation proposer, the original digest of the route and configuration and the hard limits.

A save does not approve or submit anything. Prose from the model, a source or the question cannot set the origin, actor, route, approval, cost or limits. A fill is a bounded search for support. It promises no arbitrary profile attribute. The installed offline route stays literal discovery by caption, subject and time. It is not semantic research.

Each workspace and request claim pins the human, the answer, the synthetic visibility and the exact supplied body. The claim also pins a fresh nested proposal request that the server owns. Changed retries conflict. The claim commits before the proposal save.

If the linkage is interrupted later, it can recover through `AcquisitionTasks.find_proposal(request_id, proposer)` without the current route files. That public read of the task owner validates the exact proposer identity and returns the already saved revision and configuration. It grants no approval authority and no submission authority. After a restart, the browser reopens the pending source-free scope and the original synthetic and request context. An interrupted claim without a saved proposal can retry its original scope through the configured route. Existing proposal IDs and digests stay immutable.

`read(journey_id, actor)` reopens the original answer, the proposal, the approval, the actual task status and the exact durable completion. `approve(journey_id, actor, scope_digest=..., request_id=...)` needs a separate actual action of a configured human on the exact digest that is shown. It records only the approval through `AcquisitionTasks.approve_proposal` and creates no task. `submit(journey_id, actor, approval_id=..., scope_digest=..., request_id=...)` is a separate step: it calls `AcquisitionTasks.submit_approved` with the saved approval and returns an immediate acknowledgment of a queued task. Neither step executes acquisition. One approval admits at most one logical task, whoever submits it: a second submission of the same approval with another request ID fails with `task_request_conflict`. An approval without a task stays visible, so a human can submit it after a restart (S14 AC1, AC6).

The S14 agent tool `enrichment.submit` submits a saved approved proposal through `AcquisitionTasks.submit_approved` with the agent (an automation actor) as the initiator. The tool cannot approve: `proposal.approve` is a human-only name, and an approval needs a configured human. `enrichment.propose` saves only the scope that the human requester supplied. See [agent tools](local-review.md#internal-agent-tools).

Each write checks its saved request before the current state (S14 AC5). `propose` first checks the workspace, the human actor and the answer requester. Then a saved request with the same request ID gives `duplicate` for an exact retry and `assistant_enrichment_request_conflict` for a changed body, also for a changed synthetic choice. Only a new request then gets the synthetic visibility check of the answer read (`synthetic_evidence_excluded`), the gap check and the route check. `AcquisitionTasks.approve_proposal` and `submit_approved` use this order. First, the proposal must be a proposal of the workspace (`enrichment_proposal_not_found`). Then the owner looks for a saved row of the request: an approval of the request ID or of the proposal, or a task of the request ID or of the approval. If there is no saved row, the stored scope, limits and approval must read whole (`proposal_input_changed`). Only then come the checks of the new request against the digest and the saved approval (`proposal_scope_conflict`, `proposal_approval_required`) and the configuration. Thus an exact retry stays `duplicate` after a stored scope is damaged, a changed body keeps its conflict, and new work on a damaged scope gets `proposal_input_changed`. A refusal writes no row.

`propose` stores its `include_synthetic` value at the first save of a journey (the saved synthetic choice). `read`, `approve` and `submit` take no synthetic argument: each reads the answer with the saved choice. `context(answer_id, actor, include_synthetic=False, limit=100)` uses its argument only for the answer read; each journey in its result uses its own saved choice. A `limit` outside 1 to 100 fails with `invalid_enrichment_journey_limit`. `find_journey(proposal_id, actor)` returns the journey of a proposal (`journey_id`, `answer_id`, `requester_id`, `include_synthetic`) or None for a supplied proposal, a malformed ID or a database where this owner is not migrated.

Repeated approvals cannot create work, change the origin or broaden the scope. An on-demand query with an independent scope can go outside the registered scheduled keywords. But a material expansion needs a new saved revision and a fresh approval, and it keeps all bounds of source, cost and task.

The worker runs separately. It keeps these items:

- the existing session fencing
- the original limits of task, run and request
- the exact publication receipt that the task owns
- the semantics of no reissue for unknown costs

The journey never treats records that are fetched, or ingested but not published, as knowledge. `CompletionInbox.read_task(task_id, actor)` gets the exact task event, also outside the bounded list window. The queued or waiting status is distinct from a durable completion (usable, partial, no update or failure). The current publication permission determines navigation and usable support, independently of historical counts.

A withdrawal can remove those links and the findings of later answers. It does not change the completion identity or the membership of the original answer. Only a later explicit `KnowledgeAssistant.ask`, for example a new turn in a conversation, can use newly usable publications. No new model or provider, no external notification and no autonomous acquisition loop is installed.

## Read-only task pipeline lineage

`TaskLineage(db, workspace_id).read(task_id, actor, include_synthetic=False)` reopens one exact task through the public readers for tasks, sources, publications and accounting. It needs the workspace of the trusted actor and a boolean flag for synthetic visibility. It needs no configured route, manifest, retained payload file, provider credential or transport. It creates no record and executes no acquisition work or model work. TR4 composes this read with the current support state ([TR4](#tr4-task-lineage)). T1 opens TR4 in the shared inspector ([task lineage in the inspector](local-review.md#task-lineage-in-the-inspector)). The legacy HTML lineage page is retired.

The projection keeps these items:

- the original campaign, brief and version
- the exact approved proposal, approval, digest and approver, or the authority of the scheduled occurrence, configuration, keyword and day
- the actual initiating actor
- the route and version

It connects every recorded attempt to these items:

- its original producer
- its start and finish times
- its bounded history of phases and recoveries
- its total recovery count
- its ingestion run

Prepared exact support stays distinct from a committed publication receipt that the task owns. Recovery uses these actual identities again. A committed publication with an interrupted completion stays published, with the completion pending until the worker finishes. Reads do not invent a continuous successful execution.

Source lineage exposes up to 100 observations for each run, the 20 newest derivations for each observation and explicit truncation. It includes the complete persisted status counts and the issue count. These items stay distinct: observation and derivation IDs, the adapter, provider and format, the actual mapper software, the canonical processing revision and the derivation health. Source capture and as-of dates can be unknown or withheld. Local ingestion, derivation and run times have separate labels. Only the current process, display and retention permissions and explicit synthetic visibility show source dates.

The projection contains no content, raw provider coverage, issue messages, checkpoints, opaque provider handles, paths or credentials. Arbitrary collector failure codes become `unclassified_failure`. The source reader limits waiting codes to the installed pending and ambiguous states, with a safe fallback.

Queue acceptance, source collection, ingestion, publication and historical completion have separate states. Partial collection can publish an ingested subset. Partial ingestion keeps quarantined observations. A publication failure keeps the prepared support without a usable publication.

Empty or unchanged inputs report no new update. Historical published counts do not change after a withdrawal, expiry or supersession. Current publication support and navigation separately need all three current permissions and the current derivation health. No source excerpt is copied into this projection. The source wording stays in the governed evidence pages.

Lineage keeps the installed S06 reasons for extraction, preparation and refusal through its explicit allowlist of safe codes. Arbitrary codes stay `unclassified_failure`. A policy refusal in the interpretation phase reports the publication as `not_reached`. `historical_coverage` exposes only the existing `interpretation_status` and approved scalar counts: `interpretation_members`, `interpretation_processed`, `interpretation_missing_caption`, `interpretation_zero_matches`, `interpretation_not_retained`, `interpretation_claims` and `interpretation_failed_catalogs`.

Only nonnegative JSON-safe integers are projected. Absent or invalid counts stay absent. Catalogs, run and claim IDs, source wording and nested interpretation coverage stay outside this scalar projection. `TaskLineage.read` itself adds no stage and no timeline. S13 adds the event timeline (TR3) and the task screen T1 beside it. The stages of TR4 are the stages of this projection ([task progress events and task reads](#task-progress-events-and-task-reads)).

Costs contain the newest 100 exact task operations, with an explicit truncation flag and `recorded_attribution_only` coverage (or `unknown` when absent). Each operation keeps these items:

- the exact attempt, actor and method
- the provider and service
- the currency, period and rates
- the entries and provenance
- the actuals, forecasts and commitments
- the unresolved liabilities
- the meter health and recovery
- the final reconciliation
- the limits for billing lag, bound and enforcement

Unknown cost is never zero. Amounts across scopes, currencies or periods are not added together. Synthetic values stay synthetic. Values that a provider reports do not establish verified commercial invoices, guaranteed bounds on charges or zero overshoot. Final accounting can exist together with an unfinished task.

Each owner read observes its committed frontier independently. A running worker or a concurrent mutation of policy or accounting can change later reads. This is not an atomic snapshot across owners or a complete log of audit events. The projection adds no schema, no generic telemetry platform, no second store for raw facts and no graph dependency.

## Task progress events and task reads

S13 adds a source-free progress event store and four task reads, TR1 to TR4. A marketer uses them to follow a task through retrieval, publication and completion. `smi_tasks` owns the events and the reads TR1 to TR3 ([`progress.py`](../src/smi_tasks/progress.py), [`status.py`](../src/smi_tasks/status.py)). `smi_tasks.lineage` composes TR4 ([`current.py`](../src/smi_tasks/lineage/current.py)). `smi_review` serves the four reads under `/api/v1` and renders the task screen T1 ([local review](local-review.md#task-reads-and-the-task-screen-t1)).

No read changes a task, attempt or event row. No read starts a dispatch or creates a cost operation. TR3 is a poll read. There is no event stream (server push). The S14 agent tools `task.status` and `task.events` are read-only tools over TR2 and TR3 ([agent tools](local-review.md#internal-agent-tools)). No `/api/v1` route serves a tool.

### Progress events

`AcquisitionTasks.migrate` installs the table `task_progress_events` ([data model](data-model.md#implemented-offline-task-model)). One row is one event. The wire item of an event is `{sequence, phase, status, outcome, attempt_id, attempt_number, execution_id, code, publication_id, recorded_at}`.

The admission transaction writes `accepted` with the task row. The worker writes all other events on its `TaskExecution.transaction` connection, in the transaction that commits the effect:

| Phase | Transaction that writes the event | Effect identity |
| --- | --- | --- |
| `accepted` | The admission transaction of each origin: `submit_campaign`, `submit_approved`, `submit_scheduled` and `submit_campaign_discovery` | `accepted` |
| `snapshot` | The migration, one time for each task that has no event | `snapshot` |
| `collecting` | The attempt-insert transaction | `collecting:<attempt_id>` |
| `resumed` | The recovery-claim transaction | `resumed:<attempt_id>:<recovery_count>`, with the count after the claim |
| `evidence_committed`, `canonical_committed` | The worker checkpoint transaction that adds the phase entry to `acquisition_attempts.phases`, after the run commit. One event for each observation | `<phase>:<attempt_id>:<observation_id>` |
| `waiting`, `publication_prepared`, `interpretation_prepared` | The checkpoint transaction of that phase | `<phase>:<attempt_id>:<recovery_count>` |
| `publication_committed` | The publication transaction, with the task publication receipt | `publication_committed:<publication_id>` |
| `completed` | The completion transaction, and the refusal before dispatch | `completed` |

Obey these rules when you add or change an event write:

- Write an event only inside the owner transaction of its effect, with `progress.record`. A rollback then removes the event together with the effect.
- Give each event an effect identity. The table has UNIQUE (`task_id`, `effect`). An insert with an existing effect identity writes no row and raises no error (`ON CONFLICT DO NOTHING`). Thus a replay of the same commit writes no event. Repeated waits and resumes have different identities, so each one is a new event. An event identity is kept only while its event is retained. When retention removes an event, its identity is no longer recorded, and no other table keeps it.
- `accepted`, `completed` and each `publication_committed` occur at most one time for each task. `collecting` occurs one time for each attempt.
- A discovery skip (a history hit) writes `accepted`, `collecting` and `completed`. A refusal before dispatch writes `accepted` and `completed`, with the stored failure code.

The event fields have these values:

- `sequence` is 1 for the first event of a task. Each later event of the task adds 1.
- `phase` is one value of the closed phase list: `accepted`, `snapshot`, `collecting`, `resumed`, `evidence_committed`, `canonical_committed`, `waiting`, `publication_prepared`, `interpretation_prepared`, `publication_committed`, `completed`.
- `status` is the stored task status after the transaction of the event. A `resumed` or `publication_committed` event has the stored status at the time of that event.
- `outcome` is the stored task outcome on a `completed` event and on a `snapshot` event. It is null on all other events.
- `attempt_id` and `attempt_number` are null for `accepted`, `snapshot` and a `completed` event with no attempt.
- `execution_id` is the execution session that wrote the event. It is null for `accepted` and `snapshot`.
- `code` is set only on `waiting` events and on the `completed` event. It is null on all other events and on a `completed` event with no stored failure code.
- `publication_id` is set only on a `publication_committed` event.
- `recorded_at` is `now()` of the transaction (the transaction start time, UTC, ISO 8601). It is null for `snapshot`. The `accepted` event has the same time as the task `submitted_at`.

The closed event code list is `lineage.TASK_FAILURE_CODES`, `runnable.RETRYABLE_WAIT_CODES`, `provider_operation_ambiguous`, `cost_operation_already_executed`, `cost_operation_in_flight_or_uncertain`, `unclassified_failure` and `unclassified_wait`. A stored failure code outside the list reads as `unclassified_failure`. A stored waiting code outside the list reads as `unclassified_wait`.

For an attempt with no replayed commit and at most 100 `phases` entries, its events other than `accepted`, `resumed` and `publication_committed` are equal to the `phases` entries, one for one and in the same order. With more than 100 entries, the newest 100 such events are equal to the stored list. `acquisition_attempts.phases` stays as installed.

**Retention.** A task keeps its newest 1,000 events (the retained events). The transaction that writes an event also deletes the events of that task with a `sequence` of at most head − 1,000. The head is the highest `sequence` of the task. `removed_through` is the oldest retained `sequence` − 1, and it is 0 when no event of the task was removed. The read uses the same bound: it treats only the newest 1,000 events as retained, also before the next write deletes older rows.

**Legacy tasks.** The migration writes one `snapshot` event for each task that has no event: `sequence` 1, `recorded_at` null and the stored status and outcome. A second migration writes nothing. The migration backfills no other historical phase. A new task gets `accepted` and never `snapshot`. When a worker resumes a legacy task, the task gets `resumed` at `sequence` 2.

### T1 state

TR1 and TR2 compute the T1 state with one predicate, `progress.state`. The first rule that applies gives the state:

1. Stored status `failed`: `failed`.
2. Stored status `completed`: `completed_usable` (outcome `usable_update`), `completed_partial` (`partial_update`) or `completed_no_update` (`no_usable_update`).
3. Stored status `waiting`: `waiting`.
4. Stored status `queued`: `queued`.
5. No live session holds the task (execution state `recoverable`): `recoverable`. This also applies after a fault between the publication commit and the completion.
6. A task publication receipt exists: `published`.
7. An evidence commit is recorded for the task, in the stored `phases` of an attempt or as an `evidence_committed` event: `retrieved_not_usable`.
8. Else: `running`.

A live session is the PostgreSQL session of the stored execution actor that holds the task execution lock.

### TR1 task list page

`AcquisitionTasks.page(actor, *, status=None, outcome=None, origin=None, campaign_id=None, cursor=None, limit=25)` returns `{tasks, next_cursor}`. Each item is `{task_id, origin, campaign_id, state, status, outcome, submitted_at, finished_at}`.

- The order is `submitted_at` descending, then task ID descending. `cursor` is the task ID of the last item of the previous page. The page holds the matching tasks after it in that order.
- Each filter restricts the result, and the filters combine with AND. `status` takes a stored status. `outcome` takes a stored outcome. `origin` takes `campaign`, `assistant` or `schedule`. `campaign_id` takes a canonical lowercase UUID string.
- `limit` is 1–100, and the default is 25. The owner reads `limit` + 1 rows. `next_cursor` is the task ID of the last item when a later task matches the filters, else null. Thus a last page that is exactly full has `next_cursor` null.
- A value outside a closed list, a UUID that is not a canonical lowercase string or a bad `limit` raises `invalid_task_list_query` before any SQL. A cursor that is not a task of the actor workspace raises `invalid_task_list_query` after one read of that task row and before the page query.

### TR2 task status

`AcquisitionTasks.status(task_id, actor)` returns the source-free status of one task. A task ID that is not a canonical lowercase UUID string, or a task of another workspace, raises `acquisition_task_not_found`. The keys are:

- The TR1 item keys, and `workspace_id`, `initiator`, `proposal_approval`, `scope_version`, `scope`, `limits` (`{max_requests, max_pages, max_records, max_bytes}`) and `attempt_limit`.
- `scope` holds only the closed scope keys (route, manifest hash, execution digest, campaign and brief keys, `purpose`, `intent`, `subject_ids`, `search_queries`, the publication window, platforms, coverage keys, `catalog_digest`, `discovery` and `schedule`) and `reference_count`. The stored references are not in the read. Each key keeps its stored value only when the value has the closed shape of that key, else the value is null: `route` is a task route (`fixture-json`, `offline-keyword-json` or `brightdata-tiktok-keyword`); the campaign, brief, shortlist and occurrence keys are canonical lowercase UUIDs; the hashes and digests are 64 lowercase hex digits; `brief_version` and `configuration_version` are integers; `intent` is `refresh`, `fill` or `expansion`; the times are timezone-aware ISO 8601 times; `accounting_day` is an ISO date; `route_version`, `coverage_profile`, `keyword_key`, `operator_id` and each item of `subject_ids` and the platform lists are identifiers (a letter or digit, then letters, digits or `. _ : @ + -`, at most 200 characters, with no space, slash, backslash or quote). Only `purpose`, `search_queries` and `discovery.query` keep any stored text.
- `execution` `{state, owner}`. `owner` is the stored execution actor only while a live session holds the task and the task is not `completed` or `failed`. A connected paused worker stays the owner. Else `owner` is null.
- `failure` `{phase, code}` when a failure code is stored, else null. `phase` is `collection`, `ingestion`, `interpretation`, `publication` or null. `code` follows the event code rule.
- `waiting` `{code, resumable, retry_not_before}` when the stored status is `waiting`, else null. `code` comes from the installed rule `runnable.waiting_code`. Two different codes in `code` and `reason` give `unclassified_wait`. `resumable` is true only when the code is in `RETRYABLE_WAIT_CODES`, the stored `progress.resumable` is the JSON boolean true and no live session holds the task. `retry_not_before` is an ISO 8601 UTC time from year 1 to 9999, else null.
- `historical_coverage` holds the stored coverage counts and two closed statements of what the coverage covers: `scope` (`bounded_query_discovery` or `bounded_requested_input`) and `market_coverage` (`unknown`). Another stored value of a statement reads as null. Current usability is only in TR4. When the stored coverage is a JSON object, `historical_coverage` and the `interpretation` input are the owner value of `AcquisitionTasks.read`: after the adoption of a committed publication (S13-G1) `published_members` is the committed member count and `unpublished_members` is 0, so `interpretation.published_claims` counts the committed claims. A stored value that is not an object reads as the unreadable value.
- `attempts`: at most 20, newest first (`started_at` descending, then `attempt_id` descending). Each item is `{attempt_id, number, run_id, recovery_count, started_at, finished_at}`. `attempt_count` and `attempts_truncated` go with the list.
- `publication_ids`: at most 20, in ascending `publication_id` order, with `publication_count` and `publications_truncated`.
- `completion` `{event_id, regeneration_offered}` or null. `regeneration_offered` is true only when the completion owner gives a non-null `regeneration_href`.
- `head`: the highest event `sequence` of the task.
- The parity keys of the retired task page: `progress` `{phase}`, `interpretation` (status and the six counts) or null, `discovery_history` or null, `daily_allowance` or null and `supplementation` or null. Each is a closed projection of the installed owner value. `supplementation` is `{state, decision, reason, current_support_count, available_count}`. `state` is the owner state (`selected`, `stopped`, `returned` or `completed`) and `decision` is the owner decision (`retrieve` or `stop`); another stored value reads as null. `reason` is the stored reason code. The provider operation ID, the HTTP attempts, the policy, the checks and the basis stay out of TR2 (AC7).

A stored count or scalar of a wrong type reads as null. A stored object or list of a wrong type (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value `{"state": "unreadable", "code": "task_value_unreadable"}`. TR2 then still answers.

### TR3 task events

`AcquisitionTasks.events(task_id, actor, *, after_sequence=0, limit=50)` returns `{events, cursor, head, removed_through, reset}`.

- `after_sequence` is an integer from 0 to 2,147,483,647. `limit` is an integer from 1 to 100, and the default is 50. Another value (a bool, a float, a string or a value out of range) raises `invalid_task_event_cursor` or `invalid_task_event_limit` before any SQL.
- An unknown task ID, a task of another workspace or an ID that is not a canonical lowercase UUID string raises `acquisition_task_not_found`.
- One SQL statement reads `head`, the oldest retained `sequence` and `events`. Thus the read sees one snapshot. A result with `reset` null never starts at a `sequence` above `after_sequence` + 1.
- `events` holds the retained events with `sequence` above `after_sequence`, in ascending order, at most `limit`.
- `cursor` is the `sequence` of the last returned event. When no event is returned, `cursor` is `after_sequence`.
- `reset` is `{oldest_sequence}` when `after_sequence` is less than the oldest retained `sequence` − 1, or more than `head`. Then `events` start at the oldest retained event. Else `reset` is null.

To follow a task, read from `after_sequence=0`. Then read again from each returned `cursor` until `cursor` is equal to `head`. On `reset`, drop the old rows and rebuild them from the returned events.

### TR4 task lineage

`TaskLineage.current(task_id, actor, *, include_synthetic=False)` composes `TaskLineage.read` with the owner validity ports `IngestedEvidence.validity` and `KnowledgeQueries.validity`. It returns the TR4 data and the metadata of each port that it called. The TR4 route uses the earliest owner `checked_at` as its request time (the S10 rule), so a database clock ahead of the application host does not withhold TR4.

- A support item is a distinct (`observation_id`, `derivation_id`) pair of the prepared support of the task attempts and of its publications. An item in both places is counted and shown one time. `support_count` is the number of distinct support items. Two derivations of one observation are two items. The validity port accepts each observation at most once in a call, so the read splits the checked items into calls: the k-th item of one observation goes to call k. Each item gets the answer of its call, and the ingestion owner entry has the earliest `checked_at` and one frontier digest over the call frontiers (the frontier of the single call when there is one call). An item whose derivation is not the current one is left out and counted in `support_restricted`.
- With `support_count` at most 10,000, the read checks all items. It leaves out each item whose current policy denies process, display or retention, whose support is revoked, or that is synthetic while `include_synthetic` is false. It counts each left-out item in `support_restricted`. It shows the first 100 remaining items, in stored order, each `{observation_id, derivation_id, run_id, state}` with `state` `usable`.
- With `support_count` above 10,000, the read checks only the first 100 items. It shows the remaining ones of them, counts the left-out ones of them in `support_restricted` and sets `support_truncated` to true.
- `support_visible` is the number of items that the read did not leave out (the usable checked items and the unchecked items). `support_truncated` is true when `support` holds fewer items than `support_visible`.
- The read calls a validity port only with a non-empty ID set. The frontier holds only the owners whose port the read called. A task with no support item and no publication member is a source-free read with `support` [] and the counts 0.
- `stages` holds `queue`, `source`, `ingestion`, `publication` and `completion` with the installed lineage stage values. Each owner value keeps its own frontier. The read claims no atomic pipeline snapshot.
- `publications`: at most 20, each `{publication_id, availability, available_members, unavailable_members}` (current availability), with `publication_count` and `publications_truncated`.
- `attempts`: at most 20, newest first, each `{attempt_id, number, run_id, recovery_count, started_at, finished_at, producer, resumed_by, phases, run}`. `producer` and each `resumed_by` entry are a known actor or null. `resumed_by` holds at most 20 entries. `phases` holds at most 100 entries, each a value of the phase list or `unknown`. `run` holds the run status, counts, waiting state and sources. `attempt_count` and `attempts_truncated` go with the list.
- `authority` is the installed `TaskLineage.read` authority, with its scope keys in the closed shape of the TR2 `scope` and `initiator` as a known actor or null. `limits` holds the resource limits. `costs_href` is `/tasks/<task_id>/costs`. `include_synthetic` echoes the flag.
- A known actor is an object with exactly `actor_id` (1 to 200 code points) and `kind` (`human` or `automation`). Another stored value reads as null.
- A stored JSON value of a wrong type in the task row or in the attempt columns `publication_support`, `phases` and `resumed_by` reads as the empty value of its type or as the unreadable value `task_value_unreadable`.

### Sanitized values and owner codes

No S13 read holds source prose, a caption, a provider handle or operation ID, a file or manifest path, a URL other than an in-app link, a credential or arbitrary error text. Codes come only from the event code list, the installed lineage allowlists or the S13 unreadable codes. The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`, as stored.

The owner codes of S13 are in `smi_tasks.progress`: `invalid_task_event_cursor`, `invalid_task_event_limit`, `invalid_task_list_query`, `unclassified_wait`, and the unreadable codes `task_list_unreadable` (TR1 item), `task_status_unreadable` (TR2), `task_events_unreadable` (TR3), `task_lineage_unreadable` (TR4) and `task_value_unreadable` (a stored value of a wrong type).

The installed owner reads can delete expired or withdrawn source data during a read, as the other reads do. A read failure never submits or resumes a task. `AcquisitionTasks.read`, `AcquisitionTasks.list`, `TaskLineage.read`, `runnable`, `CompletionInbox` and the CLI `inspect-task` give the same result as before S13. One change applies: the shared task reader gives the empty value of its type for a stored value of a wrong type, or for a JSON column that does not decode, and it does not raise. These are the cases. A `scope` that is not a JSON object reads as `{}`, and `selection` is then `unreadable`. A `schedule` or `accounting_day` of a wrong type, or an `accounting_day` that is not an ISO date, gives no daily allowance. A `supplementation` that is not a JSON object reads as null. A `support` that is not a list reads as `[]`, and the read skips a support entry of another shape. A `progress.phase` or a stored status that is not a string is never a member of a closed list.

## Configured one-shot workers

The [shared pilot composition](development.md#validated-pilot-configuration) exposes `task_worker(live=False)` for the existing one-shot execution. `run-offline-task` always uses a disabled live configuration, also when a file enables provider routes. The live command uses independently configured enablement, gates for operation and source use and exact credential references.

The trusted `LiveDiscoveryConfig.profile_api_key` supplies the distinct profile credential. Only a legacy construction with `None` falls back to the primary key. Tasks and supplementation still own the persisted exact scope, the original limits, the current permissions, the shared cost binding and the checks against reissue. File changes never rewrite admitted work or activate schedules.

## Continuous runtime eligibility

The separate `smi-runtime` process (owner [`smi_runtime`](../src/smi_runtime/AGENTS.md)) executes admitted tasks without a manual command for each task. It reads eligible work through `AcquisitionTasks.runnable(actor, cursor, limit)` and calls the existing `OfflineTaskWorker.run_one` for each returned ID. The task owner keeps its admission, scope, locks and SQL. The runtime never changes a task origin, broadens a saved scope or revives terminal work.

Each tick runs the enabled components in the order of `smi_runtime.codes.COMPONENTS`: `schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`. This section describes the `tasks` component. The [monitoring contract](monitoring.md#gated-periodic-live-recent-x) describes `polling`, `volume` and `engagement`.

`runnable` needs an automation actor that `TaskAuthority.runtime_automations` names. The installed workspace check comes first: an actor of another workspace gets `workspace_access_denied` and no task ID. Otherwise the refusal is `runtime_actor_required`. `limit` is 1–100, and other values give `invalid_runnable_limit`. A malformed cursor gives `invalid_runnable_cursor`. The result is `{"tasks": [{"task_id", "disposition"}], "cursor", "next_not_before"}`, in `(submitted_at, id)` order, strictly after the cursor. The cursor holds both values, so tasks with equal submission times come back once each, in ID order. `limit` counts eligible tasks only. Excluded tasks never fill the page or hide a later task. The read changes no row and no `recovery_count`.

| Disposition | Condition |
| --- | --- |
| `start` | Status `queued` |
| `resume` | A status other than `queued` and `waiting`, with no outcome and no live execution session |
| `resume_wait` | Status `waiting`; `progress.resumable` is JSON `true`; the waiting code is in the retryable set W; and `progress.retry_not_before` is absent or a timezone-aware instant that is not later than the trusted clock |

The waiting code is `progress.code` when that key is present, otherwise `progress.reason`. It must be a JSON string. Both keys with different values, a code that is not a string or a code outside W excludes the task with the reason `runtime_wait_unrecognized`. A `progress` value that is not a JSON object, or a `retry_not_before` that is not a readable timezone-aware string, excludes the task with the reason `runtime_wait_unreadable`. The runtime reads these progress facts as PostgreSQL text and JSON types, so a tampered stored number or nesting never raises. `next_not_before` is the earliest future readable `retry_not_before` of an otherwise eligible waiting task.

W is the closed set `smi_tasks.runnable.RETRYABLE_WAIT_CODES`: `provider_pending`, the keyword adapter gates `live_discovery_disabled`, `live_operation_authorization_required`, `live_source_use_authorization_required`, `live_discovery_credentials_required`, `source_policy_disallows_discovery`, `live_discovery_cost_configuration_required` and `provider_retry_not_due`, the worker wait `scheduled_daily_new_post_allowance_exhausted`, and the cost refusal reasons `smi_costs.codes.REFUSAL_REASONS`. `provider_operation_ambiguous` and the cost reasons for an identity that already has a dispatch decision are not in W. Such a task waits for verified owner recovery and is never resumed by the runtime. A resume of a task that waits on a closed gate makes no source request: the worker checks the gates before dispatch.

The runtime spaces repeated resumes. When a resumed task returns the same waiting code again, its next resume waits `defaults.runtime_interval_seconds` × 2^(n−1) seconds, capped at `runtime.max_backoff_seconds`, where n is the count of consecutive returns of that code. This backoff state is in the memory of each runtime instance. A new instance resumes each due task at once.

Task-built knowledge runs have no dataset (`dataset_id` is NULL). The runtime maintenance component purges their withdrawn copies in its own stage, through `KnowledgeStore.reconcile_support_runs`. An operator can start the same purge with `smi-ingest reconcile-knowledge --task-runs [--limit N]`. N is the largest number of copies to purge. `smi-ingest reconcile-knowledge --task-runs` without a limit purges all of them. Reads of task-built runs also recheck the source policy.
