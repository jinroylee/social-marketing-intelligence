# System architecture

Social Marketing Intelligence is a modular Python application for market investigation and campaign decisions that evidence supports. A campaign is an internal planning context that a marketer (the end user) creates. It plans the promotion of a brand or product with creators (people or groups that make social media content). PostgreSQL stores identities, provenance, immutable inputs, workflow state and decisions. Permitted raw payloads are in a local evidence directory. The browser and the CLI compose the same public domain interfaces. The [glossary](../GLOSSARY.md) defines the domain terms.

The [requirements](functional-requirements.md) define the accepted product. The [roadmap](roadmap.md) keeps installed capabilities separate from readiness and future work. The [data model](data-model.md) contains every physical table, its purpose and the conceptual future model.

## Runtime and deployment

```mermaid
flowchart LR
    Human[Local marketer / operator] --> Browser[smi-review: loopback HTTP]
    Human --> CLI[smi-ingest / quality tools]
    Browser --> Owners[Public application and domain owners]
    CLI --> Owners
    Worker[Explicit bounded worker invocation] --> Owners
    Runtime[smi-runtime: one local process] --> Owners
    Owners --> PG[(PostgreSQL)]
    Owners --> Files[Permitted payload files]
    Owners -->|explicitly configured and gated| External[Source / Responses transport]
```

`compose.yaml` starts **PostgreSQL only**, and binds it to `127.0.0.1:6543`. By default, `smi-review` runs a separate standard-library HTTP server on `127.0.0.1:8765`. A submission acknowledges durable work. `OfflineTaskWorker.run_one(task_id, actor)` executes or resumes one named task. The keyword `tick` acknowledges due work, but it does not collect. `RecentPolling.run_due` is a bounded monitoring worker.

The optional `smi-runtime run` process calls these same public operations continuously, under one configured automation. It is one process with one main loop and a bounded thread pool for task executions. PostgreSQL stays the only durable work source. There is no broker, workflow engine or separate service for each component. A service manager (launchd or systemd, as the [operator guide](user-guide.md#24-continuous-local-runtime) documents) restarts the process. The review server does not start or stop it. See [the runtime owner](../src/smi_runtime/AGENTS.md).

The default development path imports frozen evidence and does deterministic local work. Model operations need an explicitly configured Responses route. Live sources also need these items:

- recorded authority
- runtime enablement
- source policy
- credentials
- cost configuration

The software tests of the installed transports use simulated connections. A bounded live probe of the model, keyword, X and email routes passed on 2026-12-29 and 2026-12-30. It gives no receipt of current account access and does not establish live readiness. See [source readiness](source-integrations.md).

Both `smi-review` and `smi-ingest` use `smi_review.configuration`. `PilotConfig.load` validates immutable TOML settings, and it does no lookup in the environment, database or sources. `compose` resolves the declared environment references and constructs one current graph of owners. It also resolves the model name and the endpoint of the model route one time, when the file names variables for them. The server, the runtime and readiness then use the resolved digest, which covers the two values. This graph includes explicit factories for task workers and polling. The result exposes its shared database directly. It defers the construction of the rooted evidence and the runner until an explicit ingestion operation. Workers continue to use the configured root when they request it. The server, readiness, inspection and migration do not depend on payload storage that they do not use. Entry points use those owners again. The module imports no CLI entry point, and the domain stores and the review app do not import the parser. Flags that do not need configuration adapt through this same boundary. The [schema and precedence](development.md#validated-pilot-configuration) define the installed contract.

`readiness` and the loopback `GET /readiness` use public reads of the catalog and accounting. They report the route modes, the states of local prerequisites and the digest. For a file with a model reference, they also report the resolved model name, the endpoint and the mark of the model contract. They do not report credentials, DSNs, paths, source payloads or provider handles. Provider acceptance stays unverified. Startup creates no schema, cost configuration, catalog, task, topic activation or schedule authority. File edits affect new composition and explicit future work, and they keep the recorded scopes and history. The local fixture Responses transport implements only these items under synthetic admission:

- configured additive criteria
- deterministic ranking by input ID
- answer selection that uses the first support

It gives no evidence of language, quality or semantic detection. The optional `smi-runtime run` process gives continuous local operation, and the launchd or systemd definitions of the [operator guide](user-guide.md#24-continuous-local-runtime) supervise it. The optional runtime component `notifications` sends source-free emails after a person activates the email channel.

The `configuration.operator.OperatorCommands` facade adapts eight explicit CLI controls to the composed public ports for accounting, polling and conversation expiry (`expire-conversations`, S15). Named TOML cost definitions stay inert configuration until an operator selects them explicitly. Humans control scopes, bindings, ceilings and activation. Only due work uses the composed allowed automation. Domain owners keep the SQL, authorization, immutable request identities, uncertainty and locking. There is no new receipt or audit table, no automatic setup, no polling loop and no source authority. The CLI projects selected accounting fields and generated IDs with a fixed diagnostic vocabulary. [Operator contract](development.md#explicit-operator-commands).

The installed client foundation uses the common server shell, one bundled navigation registry and `src/smi_review/static/client/*.mjs`. The English legacy feature bodies stay until their owning UI specs migrate them. S12 migrated the campaign decision pages. A locale change patches the marked chrome (the interface text that is marked for translation). It does not rebuild the controls. The approved four-colour layout has destinations on the left, work in the center and the evidence region with the shared inspector. API transport, catalog completeness and the scheduling of freshness are shared. They are not specific to one screen. [D1–D4 contracts and inherited obligations](local-review.md#shared-client-foundation).

`src/smi_review/api/` owns these items:

- finite `/api/v1` adapters for methods and paths
- explicit DTO parsing
- an immutable trusted RequestContext
- bounded projection of JSON and errors

Production installs the source-free bootstrap, the S10 campaign workspace routes, the S12 campaign decision routes, the S13 task reads TR1 to TR4, the S14 A1 routes and the S15 conversation routes CR1 to CR4 and CC1 to CC6. `smi_review.ReviewWorkspace` is the read facade of the campaign workspace. It composes the public reads of `CampaignStore`, `IngestedEvidence`, `EvidenceSetReader` and `KnowledgeQueries`, holds no SQL, and serves the campaign index, the campaign detail and the evidence inspector. Owner validity reads supply checked time, an opaque frontier and expiries; the router takes its request time from the owner transaction. `smi_review` owns the locale preference table and command. The remaining form routes stay separate. Both paths share the protections for loopback, Origin, no-store and CSP. API commands need a CSRF header. They cannot select a context, and they cannot dispatch an owner method by name. Public owners keep the SQL, the business decisions and the request semantics. No business table, receipt store or implicit setup is added.

`smi_review.decisions.DecisionWorkspace` is the S12 facade of the campaign decision routes R1 to R19 ([decision routes](local-review.md#campaign-decisions)). It composes the public calls of `CampaignStore` (start, revise, interpret, compare, curate and the history reads), `CampaignRecommendations` (recommend with the discovery disposition, the admission retry, the regeneration offer and regenerate), `AcquisitionTasks`, `CompletionInbox` and `KnowledgeStore`. It holds no SQL. The configured human reviewer starts commands and confirms curation, and the server automation prepares, recommends, regenerates and admits. Every command uses `include_synthetic=False`. Each refusal maps an owner code to the existing error codes plus `error.reason` from one closed list. The shortlist and comparison reads are governed through the owner validity ports; the other reads are source-free. The facade adds no table and no receipt store. The legacy campaign form routes are retired; only the frozen-dataset comparison form stays.

`smi_review.task_reads.TaskReads` serves the S13 task reads TR1 to TR4 ([task reads](local-review.md#task-reads)). It calls only `AcquisitionTasks.page`, `AcquisitionTasks.status`, `AcquisitionTasks.events` and `TaskLineage.current`, and it holds no SQL. Each read registers through `reply.read` with a `ReplyShape`, so it fits the S12 reply budget. TR1 to TR3 are source-free. TR4 is governed through the owner validity ports when the task has support. `GET /tasks` and `GET /tasks/{id}` serve the client shell of the task screen T1. The legacy task list, task detail and lineage pages are retired.

The governed controller uses local generations, public owner metadata, monotonic elapsed time and the earliest bounded deadline. Invalidations and expiry clear dependent copies. Late responses cannot restore a newer tombstone. The controller keeps no snapshot of source values. S04 does not invent leases over existing readers. S10 exposes the owner ports for expiry and frontier and uses them for the first inspector response that contains source data. Every later consumer inherits that integration obligation. Humans keep the actual acceptance of rendering, CJK, browsers and language under U5.

## Module ownership and dependency direction

| Owner | Public responsibility | Depends on |
| --- | --- | --- |
| `smi_ingestion` | Bounded collection, observations, mapping, canonical identity of accounts and content, assertions, metrics, replay and resume, and source policy | Contracts for collectors and mappers, PostgreSQL and evidence files |
| `smi_ingestion.support` / `evidence_sets` | Exact ingested support. Immutable import and membership of frozen datasets, and reads that are aware of purpose | Evidence and derivations that ingestion owns |
| `smi_knowledge` | Brand and Product catalogs, supported caption interpretations, explicit publications, bounded literal queries of the current KB and exact result manifests | Public evidence interfaces |
| `smi_knowledge.graph` | Governed entity search, traversal that is safe against cycles, relationship evidence, and governed seed and branch pages with source-free page manifests (`knowledge_graph_pages`, `knowledge_graph_seed_pages`) | Public queries, evidence and catalog reads |
| `smi_campaigns` | Human briefs, visible executable criteria, comparisons, deterministic and model recommendations, automatic shortlists and optional human curation. A brief is the input record that starts campaign planning. A shortlist is a saved, ordered list of candidate creator accounts | Public knowledge and evidence. Shared Responses port |
| `smi_campaigns.planning` | Proposed measurement plans and human decision notes | Public interfaces for campaigns and exact support |
| `smi_assistant` | Durable questions and bounded extractive model selection of relevant facts. The question context port (prior human questions as context references) and the removal of the question of a turn answer | Public knowledge queries and the shared Responses port |
| `smi_assistant.conversations` | Saved conversations (S15): threads, turns, bounded context selection, drafts, turn states, deletion and expiry (`assistant_conversations`, `conversation_turns`, `turn_context_members`, `conversation_drafts`) | `KnowledgeAssistant` of the same workspace. No task, review or campaign import |
| `smi_tasks` | Admission of configured campaign and schedule tasks and of exactly approved assistant tasks, worker ownership and recovery, outcomes, source-free progress events, the task reads TR1 to TR4 and the completion inbox | Public campaigns, ingestion, publication and injected cost operations |
| `smi_tasks.campaigns` / `assistant` | Coverage discovery that saves first, and regeneration. The exact journey from an answer gap to a proposal, a separate human approval and a separate task submission | Campaign and answer owners, and the interfaces for tasks and completion |
| `smi_tasks.schedules` / `discovery` / `supplementation` | Keyword authority and day allowance, avoidance that uses captures, and the policy and the exact approved target for a missing field | Task composition and public ports for sources, canonical data and costs |
| `smi_tasks.plans` | The finite acquisition plan of a keyword task: one broad step, one optional detail step (route `brightdata-tiktok-profile` for the nickname, route `brightdata-tiktok-detail` for the profile counts or the posts), the field support, the stop classes, the comparison with existing support and the plan reads | The fenced transaction of the task, the discovery decision, and public ports for sources, knowledge and costs |
| `smi_costs` | Configuration of scopes and rates, usage, forecasts, commitments, admission, final reconciliation, meter recovery, the S1 scope selection claims and the strict and tolerant reads (`ledger.py`) | PostgreSQL and an injected resolver for task attribution |
| `smi_monitoring` | Frozen investigations. Separate recent X evidence, volume alerts, provisional semantic alerts, matched-age engagement alerts and provisional semantic shift alerts, KB context, promotion, gated periodic polling and the interval history composed from them | Public knowledge and evidence, shared Responses and cost ports |
| `smi_runtime` | The continuous local runtime: fixed-order ticks over schedule, tasks, polling, volume, engagement, notifications and maintenance (`schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`), heartbeats, per-instance health and bounded maintenance records | Public task, schedule, polling, alert, notification, evidence and knowledge operations. Its own runtime tables only |
| `smi_notifications` | Registration of source-free events, the read state, the email channel with its activation frontier, and the email deliveries with their attempts (S29) | The event ports of the task and alert owners, which the composition gives. Its own seven tables only |
| `smi_review.configuration` | Bounded versioned settings, explicit overrides, shared composition, selection of the fixture model and readiness without source data | Public owner constructors and readers. No business SQL or activation |
| `smi_review` / `quality` | Local forms and governed views, with the P1 adapter `learning_reads`. Operational review packets and human annotations | Public owners. Each owner keeps its own persistence |

Source route capabilities belong to ingestion. `smi_ingestion.adapters.capabilities` holds the versioned literal entries of the installed routes, also the recent-X route that monitoring owns; tests keep each literal equal to its owner's constants. The readiness facets are configuration facts: pilot composition supplies them to `SourceCapabilities` from the `/readiness` reader, so ingestion imports no review code. Tasks pin the capability and the selection policy in scope and recheck the capability before the first dispatch. The review workspace serves the source-free capability reads.

These owners are boundaries in one application and one database. They are not separate deployments. Each owner writes its own tables. Downstream modules use public readers and transactions that the caller owns. They do not use adapter schemas or SQL across owners. Tasks point toward campaigns and answers. Those owners do not import task authority. Accounting uses an injected task resolver, and it has no dependency on tasks. Monitoring promotion uses a dependency port that ingestion owns, so ingestion never calls back into monitoring.

## Evidence and knowledge flow

```mermaid
flowchart TD
    Request[Bounded source request / local export] --> Collect[Collector / snapshot importer]
    Collect --> Raw[Source observation + checkpoint + usage]
    Raw --> Map[Deterministic mapper]
    Map --> Canonical[Canonical identities + assertions + metrics]
    Canonical --> Exact[Exact support / frozen membership]
    Exact --> Interpret[Optional provisional interpretation]
    Exact --> Publish[Explicit atomic knowledge publication]
    Interpret --> Publish
    Publish --> Query[Bounded current-KB query + pinned result]
    Query --> Campaign[Comparison / recommendation / shortlist]
    Query --> Answer[Extractive answer]
    Query --> Graph[Governed graph projection]
    Exact --> Snapshot[Independent snapshot investigation]
```

Collectors do bounded I/O. Mappers return deterministic candidates. `CanonicalWriter` owns identity matching and the effects of derivations. When the system saves an observation, it atomically advances the checkpoint, the resource counters and the final-input marker of that observation. Resume processes the saved pending evidence first. A saved final capture can finish at its request or record limit without another source call. A replay with the same mapper and policy is idempotent. The system checks the hash of retained payloads. It cannot replay transient payloads after they are lost.

`EvidenceStore.save(..., complete=False)` accepts an explicit final-input marker with a default that is backward-compatible. The observation, checkpoint, usage and completion commit together. A supplied connection stays owned by the caller for commit, rollback and cleanup of retained files. `CanonicalReader` is the administrative inspector of current values. It filters active source and display support, but it does not authorize application actors and it does not pin decisions. `EvidenceSetReader` intersects the trusted workspace, actor and purpose with exact frozen support. `IngestedEvidence` selects exact IDs of fresh or imported observations, derivations, assertions and metrics, and it does not create a dataset. New computations use `purpose="process"`. Evidence panels use `purpose="display"`. Both keep the current checks of sources and derivations.

An external identity is `(platform, namespace, resource kind, native string ID, synthetic flag)`. Handles and URLs are references or mutable fields. Alternate namespaces and metric definitions that are specific to a source stay separate until supported equivalence or comparability exists. The canonical entity kinds are currently account and content. The association of a Creator or person is future work.

The [data-model reading guide](data-model.md#reading-the-records) keeps observed information, derived interpretation and human judgment separate. It follows a real sample through the tables, and it explains every table. Frozen sets pin the membership of observations and derivations and the original export lineage. Later posts never enter that set implicitly.

Queries of the current KB search a publication window at the committed frontier. Each query charges the metadata plus the candidate inspections (default 5,000, maximum 10,000). It selects at most 100 support members, and it saves exact manifests of support, method and freshness. Ingestion owns these items:

- bounded versioned literal term arrays and the core GIN index
- batch features that are aware of policy
- permanent index tombstones

Knowledge owns the ranking inside a window, typed published targets and a pure compilation of human scope. It also owns private continuation state that is bound to a context. Tokens contain no source values. [Retrieval decision](adr/0024-governed-literal-retrieval.md). New queries select the newest current publication for each observation or derivation before the filters. Thus an explicit reinterpretation replaces older claims without duplicate search members. Historical results keep their original inputs.

Interpretations pin the source assertions, the Unicode spans and the status of the catalog, method and review. The items in this list do not prove the stance of the author or the geography of the audience:

- literal product mentions
- kana script
- PR markers (labels that show a sponsored post) and Qoo10 markers (Qoo10 is an online marketplace)

These items also do not prove contracts, the identity of a shade (a product color variant) or sales.

Preparation from support reads the exact ingested membership, and it does not create a dataset. Automated tasks pin registered catalogs, run deterministic rules on their fenced session and save the claim IDs before publication. If a deterministic batch fails, the eligible source members can still publish, with explicit partial coverage of interpretations. Publication atomically makes exact permitted ingested support and selected existing interpretations usable. Fetch success, normalization and publication are separate stages.

## Task authority, execution and completion

```mermaid
flowchart LR
    Brief[Configured campaign role + exact brief] --> Task[Durable bounded task]
    Schedule[Recorded keyword occurrence] --> Task
    Proposal[Explicit bounded proposal] --> Approval[Human approves exact saved scope]
    Approval --> Submission[Separate submission of the saved approval]
    Submission --> Task
    Task --> Worker[run_one: one owned attempt/run]
    Worker --> Ingest[Existing ingestion pipeline]
    Ingest --> Interpret[Catalog-pinned caption preparation]
    Interpret --> Publication[Exact members and claims + task receipt]
    Publication --> Outcome[Terminal outcome + completion event]
    Outcome --> Inbox[Inbox N1 / explicit follow-up]
    Outcome -. event_refs .-> Notices[(notification_events)]
    Notices -->|channel active| Email[Source-free email]
    Task -. accepted .-> Events[(task_progress_events)]
    Worker -. one event per committed effect .-> Events
    Events --> Reads[TR1-TR3 owner reads, TR4 lineage]
    Reads --> T1[Task screen T1 and inspector]
```

Trusted composition establishes the actor roles. Assistant enrichment needs exact human approval of one immutable proposal revision. Campaign coverage and keyword schedules use independent configured authority. Forms, model or source text and actor labels grant no role. One approval authorizes at most one logical task. Identical request retries for the same workspace and operation reopen the original. A changed payload causes a conflict.

The worker holds a PostgreSQL session advisory lock and an execution ID for each task. Every dependent mutation of sources, canonical data, publications, tasks or accounting joins that session and validates the execution under a row lock. No transaction spans source or model I/O. A disconnect aborts pending local effects and fences late writes. A connected worker that is paused keeps ownership. Recovery keeps the original attempt and run, the exact prepared support and the publication producer. This fences local effects. It does not guarantee exactly-once behavior on the provider side or semantic novelty across tasks.

The publication and the receipt that the task owns commit together. Request text alone establishes no ownership. Later, the terminal outcome and one completion event without source data commit together. Usable, partial, no-update and failed outcomes keep the actual coverage and the sanitized phase that failed. A valid subset can publish when another input fails. Historical completion stays separate from the current availability of support. The inbox N1 at `/inbox` shows each event. The optional email channel sends a source-free message with a link to it ([ADR 0030](adr/0030-source-free-external-notifications.md)).

The task owner records source-free progress events in `task_progress_events`. The admission transaction writes `accepted`. The worker writes each other event in the owner transaction of its effect, with a unique effect identity, so a rollback leaves no event and a replay writes no second event. A task keeps its newest 1,000 events. The task owner serves the list page (TR1), the status (TR2) and the resumable event read (TR3). `TaskLineage.current` composes the task lineage with the current support state (TR4). The reads write no row and start no work. TR3 is a poll read; there is no event stream. Each owner read keeps its own committed frontier; the system claims no atomic pipeline snapshot. See [task progress events and task reads](tasks.md#task-progress-events-and-task-reads).

Keyword configuration permits at most ten registrations. Initially, it permits 50 unique eligible new posts for each workspace and day **total**, with a fixed timezone for accounting. Due ticks handle only the current local day. Edits keep the identity of occurrences and days, and the consumption. New-post admission commits with the canonical effects, after normalization, the current policy and identity locking. Known refreshes and duplicate identities use no extra debit. The bounds on requests, bytes, records and spending stay independent. The system gives no promise to fill the allowance or of throughput.

Offline avoidance compares the exact context of the query, input, mapper and processing, and the usable support of every original capture. A fresh complete reuse creates no source call, cost dispatch, daily debit or publication. Unknown or stale captures, partial work and quota exclusions stay eligible. The live keyword scope is one returned post for each bounded query. A recorded live schedule activation and an optional exact supplementation of a nickname keep independent authority, source identities and unknown capture times. The [acquisition plan](tasks.md#acquisition-plans) records both requests as steps with one closed class for each stop. [Tasks](tasks.md) owns all schemas, bounds and the behavior for stopping and recovery.

## Campaigns, answers and human decisions

A human creates a campaign brief and an immutable executable profile. Generated criteria append validated additions to the unchanged human requirements. A later explicit selection pins the visible interpretation. Deterministic eligibility admits a stable platform account with one permitted published observation. It allows incomplete profiles, and it keeps seeds that are only handles as gaps.

`CampaignStore.recommend` automatically saves deterministic ordered `generated` revisions. `recommend_ranked` adds one bounded exact permutation of candidates and constrained judgments for each criterion, with reasons that the server renders and full input provenance. Both keep the exact brief, profile and support, the producer, the gaps, the retry identity and the head checks. Human curation that selects and reorders creates a separate successor with an optional explicit confirmation. A save does not contact a creator, and it does not activate a campaign.

Coverage records the quantity, literal relevance and capture freshness under a versioned policy. On the task side, `CampaignRecommendations` saves the result first. Then it commits one discovery disposition and task, or a refusal. A refusal keeps the saved recommendation, even when it is empty. An admission failure after the save also keeps it, with the disposition `not_recorded` until one explicit admission retry. A usable discovery completion offers explicit regeneration in the current context, with at most one successor for each completion event. It never changes the prior membership or order.

The answer owner accepts free-form questions, but one bounded model selects exact published fact IDs and fixed uncertainty codes. Values and dates render through their owners. Every actual model input governs reopening, and this includes support that the model did not select. The conversation owner saves threads of questions. Each turn answer is one ordinary bounded answer. Prior human questions of the thread go to the model only as context references: they add no support, no query term and no authority. A deletion or expiry removes the human text and keeps the answers and costs. On the task side, a journey starts from a supported gap. It creates a human scope of keywords, subjects and window, a saved proposal, an exact approval and a completion status. Only later explicit questions use new publications.

Measurement plans describe the intended outcomes, the sources, the assumptions for matching and attribution, and the gaps. Outcomes are the commercial results that a campaign must get. Attribution is a set of rules that assign a result to a cause, for example to one creator. Decision notes record human learning. Neither stores actual commercial results or causal lift (an increase in results that the campaign caused). See [campaigns](campaigns.md), [knowledge](knowledge.md) and [planning](planning.md).

S20 adds the M1 reads MR1 to MR9 and commands MC1 to MC6 (`smi_review.monitoring_reads`, registered through `decisions.reply`) and the monitoring screen (`monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs`). They replace the old topic, capture and assessment pages and their five form POSTs. `MonitoringReads` calls only the recent, polling, volume, controversy and snapshot owners. MR4, MR5, MR6 and MR8 are governed reads over the policies and the captures that they show. An activation in M1 records the decision of the named operator; the runtime gates and the worker of `run_due` stay separate. See [the M1 screen](local-review.md#monitoring-workspace-and-the-m1-screen).

S22 adds the M2 reads IR1 to IR4 and the commands IC1 and IC2 (`smi_review.investigation_reads`, registered through `decisions.reply`) and the four M2 views of the monitoring shell (`investigation.mjs`, `investigation-form.mjs`, `investigation-display.mjs`) at `/monitoring/windows/{id}`, `/monitoring/alerts/{id}`, `/monitoring/semantic-alerts/{id}`, `/monitoring/alert-investigations/{id}` and `/monitoring/promotions/{id}`. They replace the English window, alert, alert investigation and promotion pages and their three form POSTs. `InvestigationReads` calls only `RecentMonitoring`, `AlertInvestigations`, `MonitoringPromotion` and the validity ports of ingestion and knowledge, and it holds no SQL. IR1, IR2 and IR3 are governed reads; IR4 and the receipts are source-free. The context and promotion owners refuse a new request for a damaged window (`window_damaged` of the recent owner) with `StateUnreadable`, and damage alone never sets the withheld flag of an investigation. S22 adds no table. See [the M2 views](local-review.md#alert-investigation-and-promotion-m2).

S23 adds the engagement owner `smi_monitoring.engagement` (`EngagementAlerts`) with three tables, the M1 command MC7, the method `engagement` of MR7 and MR8, the key `methods.engagement` of MR1 and MR2, and the shell addresses `/monitoring/engagement-assessments` and `/monitoring/engagement-assessments/{id}`. `MonitoringReads` calls the engagement owner beside the volume and controversy owners. The owner calls the comparability rule of the volume owner (`comparability` of `smi_monitoring.alerts.store`) and the damage rule of the recent owner, and stores no metric value. The review application registers its series `matched_age_likes` in the interval history, and the runtime component `engagement` assesses collected pairs. The alert investigation of M2 keeps two methods at S23. See [matched-age native engagement](monitoring.md#matched-age-native-engagement).

S24 adds the semantic shift owner `smi_monitoring.semantic.shift` (`SemanticShift`) with three tables, the M1 command MC8, the method `semantic_shift` of MR7 and MR8, the key `methods.semantic_shift` of MR1 and MR2, the action `assess_semantic_shift`, the M1 shell addresses `/monitoring/semantic-shift-assessments` and `/monitoring/semantic-shift-assessments/{id}` and the M2 alert address `/monitoring/semantic-shift-alerts/{id}`. One metered call codes the posts of both windows with no window role. The separate pure function `validator.validate_coding` checks every output before the owner stores a judgment, and each read computes the shares and the change from the stored judgments. The owner calls the comparability rule of the volume owner, and it shares the window rule and the model readiness rule with the controversy owner. The context owner accepts the third alert kind `semantic_shift`, so the alert investigation of M2 has three methods. The review application registers the series `coded_negative_share` in the interval history. The runtime has no shift component, so no automation starts a paid call. See [provisional semantic shift](monitoring.md#provisional-semantic-shift-with-a-baseline) and [ADR 0029](adr/0029-jointly-coded-semantic-shift.md).

S26 adds the S1 reads SR1 to SR4 and the command SC1 (`smi_review.spending_reads`, registered through `decisions.reply`) and the spending screen (`spending.mjs`, `spending-form.mjs`, `spending-display.mjs`). They replace the legacy cost pages of `cost_views`. `SpendingReads` calls only `UsageAccounting` and `AcquisitionTasks`. The reads are tolerant: [`src/smi_costs/ledger.py`](../src/smi_costs/ledger.py) holds the arithmetic of the strict and the tolerant reads, and a stored value that its producer does not write reads as the unreadable marker. SC1 and `configure-cost-scope --section NAME` call one function, `smi_review.spending_scopes.apply_cost_definition`. It records one claim row in `cost_scope_requests` and the scope in one transaction, for the configured spending operator only. SC1 never sets a rate, a ceiling or a measurement. See [the S1 screen](local-review.md#spending-and-the-s1-screen) and [ADR 0026](adr/0026-operator-scope-selection-and-tolerant-spending-reads.md).

S30 adds the P1 reads LR1 to LR5 and the commands LC1 to LC3 (`smi_review.learning_reads`, registered through `decisions.reply`) and the measurement and learning screen (`learning.mjs`, `learning-form.mjs`, `learning-display.mjs`) at `/learning`, `/campaigns/{id}/planning` and `/learning/packets/{id}`. They replace the old server page of `/campaigns/{id}/planning` and its form routes: `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row. `LearningReads` calls only `CampaignPlanning` and `OperationalReviews`, holds no SQL and writes as the server human actor. LC1 saves a plan, LC2 records a note and LC3 exports a review packet. LR1, LR2 and LR4 are source-free. LR3 and LR5 are governed: a lost permission gives null leaves with safe attribution, and a read is withheld only for broken owner metadata or an expired lease. P1 exports and previews packets and makes no browser review record; records stay with `tools/operational_quality.py record`. The planning and quality owners read stored JSON as text, so a damaged value becomes a marker at its leaf. A default gap sentence of a new plan is stored in the UI locale that the form shows; stored text is original input and is not translated later. See [the P1 screen](local-review.md#measurement-and-learning-and-the-p1-screen) and [ADR 0027](adr/0027-p1-packet-preview-without-browser-review-records.md).

S29 adds the notification owner `smi_notifications` with seven tables, the reads NR1 to NR3 and the commands NC1 to NC3 (`smi_review.inbox_reads`, registered through `decisions.reply`), and the inbox screen N1 (`inbox.mjs`, `inbox-form.mjs`, `inbox-display.mjs`) at `/inbox` and `/inbox/{id}`. N1 replaces the English inbox pages. The task owner and the four alert owners each give two ports: `event_refs` pages identity, time and outcome, and `event_item` gives the current item of one event. The notification owner reads no table of these owners, and their transactions do not change. `smi_ingestion.event_pages` holds the shared page and position rule of the ports. The runtime component `notifications` calls `sync` (register new events), `run_due` (send due emails) and `purge` (delete old attempt details) in each tick. An attempt has a committed row before the connection and a committed time before the message content. An attempt with an unknown result gives the state `uncertain`, and only a person can plan a second message. The review application gets the channel configuration and one fact, that a credential is present; only the runtime composition gets the credential. An accepted email is not proof of receipt. Actual delivery validation belongs to S31. See [N1](local-review.md#inbox-and-email-channel-n1) and [the operator guide](user-guide.md#25-inbox-and-email-notifications).

## Independent monitoring

```mermaid
flowchart LR
    Topic[Separate configured X topic] --> Window[Bounded recent window]
    Window --> Volume[Comparable-window volume assessment]
    Window --> Semantic[Provisional quality-controversy positions]
    Volume --> Alert[Retained alert + local notification]
    Semantic --> Alert
    Window --> Shift[Provisional semantic shift with a baseline]
    Shift --> Alert
    KB[Exact existing KB query] --> Context[Bounded alert explanation]
    Alert --> Context
    Window -->|explicit selected promotion| Normal[Normal ingestion/publication]
```

Frozen investigations answer independent questions about products or topics over selected samples. They do not prove continuous trends. Recent X monitoring separately owns the topic revisions, the original windows and captures, the source policy and retention. Detection does not need a KB publication of every post.

Volume detection compares complete samples that have equal duration and do not overlap. The samples must have a matching context of topic, query, source, acquisition, schema, sampling and limits. Baselines that are missing or not comparable give limitations. The provisional semantic method classifies exact spans about product quality into positions of concern, counterposition or unresolved. This is a quality controversy: a public dispute about product quality. The controversy method has no baseline. It makes no claim of verified sentiment (positive or negative opinion) or of change over time. The separate semantic shift method codes the attitude of the posts of a detection window and of a comparable baseline window and compares their coded negative shares. Its codes and languages are provisional model output, not verified public opinion. Thresholds are configured rules for samples. They are not independent statistical significance.

Investigations pin the recent dependencies and one exact query of the existing KB. The M2 views of the monitoring shell start and reopen investigations and promotions ([M2](local-review.md#alert-investigation-and-promotion-m2)). A deterministic explanation puts those contexts next to each other, with no authority for acquisition or campaigns. Selected promotion uses normal ingestion and publication, and it keeps identity, metrics, unknowns and policy. A dependency record that ingestion owns enforces the withdrawal and deadlines of the parent on independent KB reads. Gated official recent X polling keeps the topic authority and uncertain response and cost identities that the system can use one time only. An operator invokes its worker explicitly. Live readiness stays unverified. See [monitoring](monitoring.md).

The interval history (`src/smi_monitoring/history/`) composes the recent, polling, volume and controversy owners on read, the series `matched_age_likes` that the engagement owner registers and the series `coded_negative_share` that the semantic shift owner registers. It holds no SQL and no table. `smi_review.history_reads` serves it as MR10, and one lease governs the chart, the summary and the table of the topic view. A later metric registers one series at composition time ([interval history](monitoring.md#interval-history)).

## Spending and bounded model transport

`UsageAccounting` keeps these items separate:

- synthetic usage or usage that the provider reports
- forecasts
- declared commitments (spend that is reserved for work that is not finished)
- unknown coverage and coverage of meter failures

The configuration of scopes, rates, currency and period is immutable. A lock on the scope admits one bounded dispatch against the measured use plus all unresolved commitments. Forecast-only scopes keep resource bounds, and they do not claim monetary enforcement.

The shared Responses route serves criteria, ranking, answers and semantic monitoring. It has an explicit model, method and schema, finite bounds on input, output and bytes, no tools, `store=false` and no automatic retry. Reported tokens and configured weights put a value on consumption. They do not verify invoices (the bills that a provider sends). Missing or invalid usage keeps the liability (the amount that the system possibly owes) and fails the meter. Source responses keep their declared commitments until final provider evidence arrives. Returned rows cannot settle a bill.

Final reconciliation names exact liabilities, keeps audit entries and truthful overage (spend above the ceiling). It never restores a lost response or grants another dispatch. Meter health needs a separate recovery. Billing lag and charges that are unverified or unbounded stay visible. For these charges, the system cannot promise zero overshoot. Commercial rates and real billing acceptance stay external readiness work. See [costs](costs.md) and [source integrations](source-integrations.md).

## Application, exploration and quality

S14 adds the A1 scope review reads and commands (`smi_review.research_reads`, registered through `decisions.reply`) and the in-process agent tool adapter `smi_review.tools.AgentTools`. The adapter calls only public owners with an automation actor that trusted host code supplies. It has no HTTP route, it cannot approve or regenerate, and it can propose only a scope that the human requester entered ([A1 and tools](local-review.md#research-proposals-and-the-a1-screen)).

S15 adds the conversation reads CR1 to CR4 and commands CC1 to CC6 (`smi_review.conversation_reads`, registered through `decisions.reply`) and the conversation screen (`conversations.mjs`, `composer.mjs`). They replace the old question form and answer page. `ConversationReads` calls only the public conversation owner and the validity ports. CR3 and CR4 are governed reads over every actual input of the answer. The configuration section `[conversations]` turns the storage on; without it, only the answer read works ([conversations](local-review.md#conversations-and-the-k1-screen)).

S16 adds the D1 reads DR1 to DR3 and commands DC1 to DC3 (`smi_review.schedule_reads`, registered through `decisions.reply`) and the discovery operations screen (`discovery.mjs`, `schedule-form.mjs`). They replace the old `/schedules` settings page and its form POSTs. `ScheduleReads` calls only `ScheduledDiscovery`, `AcquisitionTasks` and `RuntimeStore`; the D1 screen shows the runtime health of `smi-runtime run` and never starts or ticks it. See [the D1 screen](local-review.md#scheduled-discovery-and-the-d1-screen).

`ReviewApp` constructs trusted local actors and composes public owners into escaped forms. It enforces a loopback Host, same-origin writes, CSRF, bounded input, bundled assets and a restrictive response policy. After a restart, the user must reopen the page to get a fresh token. Hosted authentication is future work. Ingestion and catalog registration use the CLI. The browser has no general editor for the database or catalog, and no translation tool. A named automation actor records actual automated preparation. It is not an autonomous agent or a human review.

Graph search saves manifests of queries and filters that contain no source data. Bounded traversal of 1–3 hops that is safe against cycles, and exact source narrowing, resolve the current governed labels and edges. Observed authorship, provisional derived mentions and human catalog associations stay separate. This read projection infers no Creator identity across platforms. The graph screen of `/knowledge/graph` (S18) saves a search through GC1 (`KnowledgeGraph.save`), reads the saved header through GR1 (`KnowledgeGraph.header`) and the governed seed and branch pages through PR; the camera, the layout positions and the pins stay in the browser page. Task lineage composes the frontiers of tasks, sources, publications and costs as read-only data. It shows explicit truncation and unknown costs. It is not an atomic snapshot across owners. The task screen T1 shows the task list, the progress timeline and the task facts. The shared inspector shows the task lineage (TR4) as its `task_lineage` selection kind.

Quality packets pin the membership of recommendations, answers or semantic alerts, and all input dependencies. Original text, spans and dates reopen from their owners. Actual annotations keep the attribution of reviewer, translator and method, full denominators and corrections. Technical correctness, judgments that use translation, adjudication of the Japanese original and marketer usefulness stay separate. The P1 screen exports and previews packets; a review record stays a trusted Python or CLI operation. No actual human quality review is complete. See [local review](local-review.md) and [evaluation](evaluation.md).

## Policy and operational limits

Computations need the current process and output permissions. Display needs display permission. Retained dependent copies need retention rights. Locks on sources and derivations continue after dependent commits. The system gets them again after cost contention and before dispatch. A later loss of support can hold back a full derived result, even when the selected citations continue to exist. Pinned history grants no permanent access to content.

Explicit operations for revocation and expiry hide support and remove retained payloads. Reads reconcile the copies in interpretations, campaigns, answers, alerts and context, and reviews, as the owner contracts specify. Some owners permanently purge derived bodies. Safe membership, attribution and tombstones stay. Cleanup for canonical retention is explicit: frozen reads alone do not erase every canonical value. Promoted monitoring copies directly inherit the lifecycle of the parent. Cleanup is synchronous on the documented public operations. There is no universal guarantee of background deletion. Original manifests, exports, translations and other files that operators manage stay outside the automatic cleanup of copies.

Request IDs prevent duplicate logical effects. Expected versions reject stale edits. Digests find changed bytes or configuration, and they have no meaning for relevance. The time of source capture, the time of post publication, the time of local ingestion or import and the time of KB publication stay separate. Unknown is different from zero. Complete processing of bounded input is different from complete coverage of the market.

The [ADRs](README.md#design-decisions) keep the trade-offs. The [roadmap](roadmap.md) keeps the larger product destination and the remaining work. It keeps installed software, live acceptance and actual human validation separate.
