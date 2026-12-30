# Operational functional requirements

This document is the accepted target contract for the flows in [`FR.md`](../FR.md) and in the [product proposal](../POPOSAL.md). It includes these accepted decisions:

- recommendations that the system saves automatically
- eligibility of accounts that have an incomplete profile
- a lightweight path for X evidence
- hybrid control of spending

A requirement that this document describes as target behavior is not a claim that the functionality is implemented.

Marketing terms in this document:

- A **marketer** is the end user. A marketer plans brand promotion on social media.
- A **brand** is the commercial name under which products are sold.
- A **campaign** is an internal planning context that a marketer creates. A campaign brief and the related decision records describe it. The creation of a campaign does not start any external promotion.
- A **campaign brief** is the input record that a marketer writes to start campaign planning. It gives the brand and product scope, the objective, the target market, the platforms and at least one rule to select creators.
- A **creator** is a person, group or organization that makes social media content. A creator is different from a platform account.
- A **shortlist** is a saved, ordered list of candidate accounts for one campaign.
- **Engagement** is the measured audience reaction to a post, for example likes, comments and shares.

The [glossary](../GLOSSARY.md) gives the full definitions.

## Current implementation and target coverage

“Installed” describes the behavior of the local software. These states are different from one another:

- explicit model and live configuration
- simulated verification
- live acceptance
- actual human review of quality

See the [roadmap](roadmap.md).

| Area | Installed bounded behavior | Remaining target/readiness |
| --- | --- | --- |
| Campaigns | Human briefs and typed criteria. A visible, additive model interpretation of the exact brief. Comparisons against frozen data or the current KB, with eligibility for incomplete accounts. Automatic shortlists that are deterministic or that a validated model orders. Separate human curation. Coverage discovery that saves the result first, and explicit regeneration of a successor | Live acceptance of the model and sources. Human usefulness of the ranking. A richer semantic assessment. Assessment of the objective, which is the result that the campaign must get. Assessment of the portfolio, which is the full set of creators that a campaign uses |
| Knowledge and assistant | Catalogs, provisional interpretations that spans support, atomic publication, bounded literal queries and exact manifests. Extractive selection of relevant facts for free-form questions, with full inputs, dates and uncertainty. Saved conversations with follow-up turns, bounded prior-question context and per-thread drafts (S15). An exact, human-scoped journey from a gap to a proposal, approval, task and completion | Semantic retrieval, freshness for each attribute, richer grounded synthesis and broader orchestration of research |
| Acquisition and schedules | Bounded adapters for supplied references. Snapshot import, replay and resume. Schedule tasks, campaign tasks and tasks with exact approval. Explicit fencing of workers and sessions, recovery of partial and waiting tasks, and an inbox. Keyword discovery, offline avoidance that uses captures, and a shared daily admission of unique posts. Gated activation of live keyword schedules in software, and one exact optional fill of a nickname. A finite acquisition plan that records each step, its stop class and the comparison with existing support across the two installed routes. The optional `smi-runtime run` process advances due schedules and executes admitted tasks continuously under one configured automation | Authorized live receipts and commercial configuration. Progressive acquisition through more routes and fields, selection by trend, and operation beyond the one local runtime process |
| Monitoring | Frozen investigations. Bounded recent X topics, windows and captures. Configured volume alerts over comparable windows, provisional alerts about quality controversy (a public dispute about product quality), provisional semantic shift alerts (a change in the coded negative share of posts between a baseline window and a detection window, S24), and local notifications. Bounded context from the existing KB. Selected promotion and the parent lifecycle. Gated software for polling official recent X data. The optional local runtime polls activated topics and registers volume detection continuously | Live access, use, compliance and acceptance. Methods for engagement metrics other than likes, broader semantic analysis than the installed provisional semantic shift method, a human evaluation of its codes and richer explanations |
| Permission and visibility | Trusted local human and automation roles, support that is aware of purpose, exact approvals and immutable histories. Panels for evidence, publication, tasks and the inbox. One inbox list of task completions and alerts with a read state, and an optional source-free email channel that a person activates (S29). Bounded graph traversal and a read-only lineage from task to publication and cost | Hosted authentication and tenant operation, and broader governed exploration of operations |
| Spending | Synthetic usage and rates, forecasts and uncertainty, shared bounded admission, final reconciliation and separate meter recovery. Configured model usage that the provider reports, deferred source commitments and final operator evidence | Verified commercial rates, billing, bounds and lag. Invoice handling that someone checks independently, and deployment operation. Scopes that cannot be metered stay forecast-only |
| Quality and learning | Exact review packets, a recorder for attributed annotations, proposed measurement plans and human decision notes | Actual human review is pending. Adjudication of the Japanese original text needs its own evidence. Ingestion of outcomes (the real commercial results of a campaign) needs its own evidence. Attribution (rules that assign a result to a cause, for example to one creator) needs its own evidence. Causal measurement (proof that the campaign caused the result) needs its own evidence |

Bounded offline A/B/C journeys are installed. Simulated checks do not validate a complete live operational product or its usefulness. The [architecture](architecture.md), the [data model](data-model.md) and the owner contracts describe the exact current boundaries.

## A — Campaign-based recommendations and shortlists

1. A marketer starts a campaign with structured criteria. The criteria use natural-language descriptions, predefined options or both. Any interpretation of the criteria into executable criteria or ranking profiles is visible and versioned. The criteria keep requirements, preferences and the handling of unknown values separate.
2. Search the current permitted KB. Filter and rank the candidates with deterministic rules and with LLM assessment that has a method version. The results show the supporting rationale, the evidence, the unknowns and the freshness. A rank shows the fit to the stated criteria. It does not prove sales effectiveness, and it does not verify the claims of a source.
3. An account is eligible for ranked output when the KB already contains its stable platform identity and at least one supporting permitted source observation. These are not prerequisites:
   - a complete profile
   - a complete post history
   - a known fee (the price that a creator asks for a promotion)
   - a measured audience (the measured set of people who follow or see the account)

   Missing or stale attributes stay explicit, and they affect the stated assessment and coverage. URLs or handles that are not registered can start discovery, but they do not appear as ranked KB candidates.
4. The agent can save its ranked recommendation as a shortlist automatically. Human review, confirmation or approval is not necessary to persist it. Record these items:
   - the actual producer
   - the method and ranking versions
   - the ordered membership
   - the reasons
   - the gaps
   - the exact brief
   - the pinned supporting knowledge

   A save does not claim that a human reviewed the result. Optional human curation creates an attributable successor. It is not a mandatory gate.
5. Assess the quantity of candidates, their relevance and the freshness of their data against an explicit, versioned coverage profile. If the coverage is not sufficient, the system automatically queues bounded discovery for that campaign. Return the current result that the KB supports, with its limits, even if it is not sufficient. Do not fill the result with discoveries that are not ingested.
6. When discovery has produced usable KB updates, notify the user and offer regeneration. Only an explicit regeneration action creates and saves a successor result. The completion of acquisition does not silently change an existing recommendation or shortlist.
7. A result pins its actual input membership, its assertion and support versions, its ranking profile and its method. A retrieval of current knowledge must not rewrite old decisions or change the membership of an imported evidence set.

See the [campaign contract](campaigns.md) for the implemented automatic persistence (deterministic, and bounded model-ordered) and for human selections. [Automatic shortlist persistence](adr/0003-automatic-shortlist-persistence.md) records the accepted decision about authority.

## B — Agentic knowledge assistant

1. Accept free-form questions and requests in natural language. Answer from the current permitted KB knowledge with supporting references, relevant dates, uncertainty and coverage limits. A read of existing knowledge does not need enrichment approval.
2. When information is missing, stale or incomplete, propose a scoped enrichment task. The task can refresh outdated records, fill attributes, or expand around specified accounts, posts, brands or topics. Show the purpose and the search or subject scope before submission.
3. Every enrichment submission that comes from the assistant needs explicit user approval. The approval is bound to that proposal and to the workspace and actor. Approved tasks can go beyond the registered scheduled keywords. A task that is materially broader needs a corresponding approval. Text that a model generates is not approval.
4. Submit approved work asynchronously through the normal ingestion pipeline. The system must persist, normalize and publish newly fetched results as usable KB knowledge before they support answers. Do not return raw fetch results as the answer. Do not use them before ingestion and publication.
5. Return the acknowledgment and status of the approved task, and later a completion notification. Later queries can use the updated knowledge. A successful fetch with a failed ingestion or publication after it is not a successful KB update.
6. Task authorization on the server keeps assistant approval separate from automatic campaign acquisition and scheduled acquisition. An agent cannot bypass approval when it claims a different task origin.

## C — Lightweight X monitoring and anomaly detection

Market monitoring is the continuous observation and investigation of accessible market evidence, for example social media posts about brands, products and topics. An anomaly is an unusual change in that activity.

1. Periodically fetch recent X posts for the configured monitoring topics. Keep the configuration of monitoring topics separate from the scheduled keywords for KB discovery. The two can overlap intentionally.
2. Detect quantitative anomalies, for example spikes in post volume or engagement. Detect semantic anomalies, for example sentiment shifts (changes in the positive or negative opinion that posts express) or emerging controversies (new public disputes). Use explicit comparison windows and baselines, versioned methods and coverage limits. If no comparable baseline is available, do not make a quantitative claim of change.
3. Investigate significant anomalies with existing KB context only. This investigation must not start more external searches, automatically create campaigns or silently expand the configured monitoring scope.
4. Use a separate bounded collection of recent monitoring observations. Full ingestion of every fetched post into the ontology, entities and relationships is not a prerequisite for timely detection. Keep the necessary source evidence and detection context for alerts. Selectively promote useful material into the full KB through the normal ingestion and publication pipeline.
5. Notify users with a short explanation and supporting evidence. Keep the relevant alert history with its source support, windows, baseline and method versions, and uncertainty. Alert evidence stays subject to the retention and display policy of the source, to expiry and to withdrawal. Saved alerts must show when support becomes unavailable.
6. Acquisition settings, source constraints and the applicable spending controls continue to limit the light path. “Lightweight” does not remove provenance, and it does not permit alert claims that cannot be traced. The exact collection cadence, the retention windows for evidence and the significance parameters are explicit operating configuration. They are not guarantees that come from the current snapshot fixture.

See [monitoring](monitoring.md) and the [light-path ADR](adr/0004-lightweight-monitoring-evidence.md). These monitoring capabilities are installed:

- Bounded offline collection of recent X topics and windows, with its governed timeline, is installed separately.
- Configured quantitative volume alerts over comparable windows, with local notifications, are installed.
- One bounded provisional method for product-quality controversy is installed. It has exact recent inputs and metered Responses calls.
- One provisional semantic shift method with a comparable baseline is installed (S24). One metered call codes the posts of both windows, and a deterministic comparison gives the coded negative shares and the change.
- Bounded literal investigations with existing KB context are installed for the volume, controversy and semantic shift alert methods.
- Explicit promotion of selected captures through normal ingestion and publication is installed. It inherits the behavior of policy, withdrawal and deadlines.
- Gated periodic software for live recent X data is installed. It has explicit topic activation, coordinated bounded workers and deferred shared accounting. A bounded live probe collected 11 windows on 2026-12-29 and 2026-12-30. Current source authorization, commercial configuration and live readiness stay external prerequisites.

The installed semantic shift method is provisional: no human evaluation of its codes has run. Broader semantic analysis and richer explanation stay future work. Current snapshot investigations keep their independent meaning as frozen samples.

## Shared acquisition and worker pipeline

- **Scheduled discovery:** register at most ten keywords for each workspace. The initial configurable default is **N = 50 unique eligible new posts per day total across the scheduled keywords**, not for each keyword. Give priority to recency, engagement and trend evidence (evidence that interest in a subject increases). This value is an admission allowance. It is not a count of provider requests, a target that the system must fill or a verified estimate of cost or throughput. Source limits and operational limits can give fewer records.
- **Progressive acquisition:** start with a configured broad discovery route. Selectively use supplementary APIs, oEmbed or permitted web collection for valuable records or missing fields. Select routes by coverage, source capability, freshness, cost and expected information value. Stop when the allowed scope or limits are used up, or when more retrieval is not worthwhile. The installed supplementary detail is one kind for one approved profile: the nickname, the profile counts or a bounded list of posts. Bright Data is an example route. It is not a claim that its current supplied-profile adapter does query discovery or has validated access.
- **Incremental updates:** track native identities, prior queries and retrievals, capture times, freshness, failed attempts and the versions of processing and methods. Avoid redundant searches and unnecessary processing of unchanged data. Keep legitimate new observations and the separate metric semantics of each source. Reconcile KB updates with their supporting observations.
- **Task origins:** scheduled work uses its configured authorization. Feature A can automatically submit campaign coverage discovery. Feature B needs its approved proposal. The scheduled limit of ten keywords does not prohibit on-demand enrichment that has an explicit scope.
- **Structured operations:** expose search, task submission and task status through internal endpoints or MCP-compatible tools over the same domain contracts. Authorization, approval and spending checks are on the server, and they do not depend on the prompts of the caller. A second protocol must not create a bypass.
- **Durability and completion:** persist the task identity, scope, origin and approval, attempts, status, partial failures, actual coverage and the resulting KB publication. Retries and resumption must not duplicate effects. Completion notifications keep usable updates, partial results and failure separate. Queue acceptance is not completion of acquisition.
- **Separate X path:** recent X polling and detection use the owner of light monitoring evidence. Full KB enrichment must not become a prerequisite for each detection window.

## Hybrid spending control

Costs whose actual spend the system can derive get configured ceilings (maximum spend amounts). Costs that the system cannot derive reliably stay forecast-only. The original approximate all-in operating target stays a planning target. This contract does not invent provider prices, currencies, numerical ceilings or billing periods (the time intervals for which a provider sends a bill).

For metered cost scopes:

- Record attributable usage or charges with these items:
  - units
  - versioned rates where applicable
  - currency
  - accounting period (the time interval for which the system adds up the spend)
  - provider or service
  - task and attempt
  - the source and time of the measurement

  Keep actual derived spend, outstanding commitments (spend that is reserved for work that is not finished) and estimates separate. Unknown cost is not zero.
- Apply configured ceilings on the server across competing workers and tools. Before more chargeable work starts, include the actual spend and the bounded commitments that are in flight. Pause or refuse more work when the allowance of the scope is used up. Reconcile actual charges and retries, and do not count them two times.
- Use known charge bounds or limits on the provider side where strict enforcement before a call is necessary. If billing is delayed or charges are unbounded, the system cannot promise zero overshoot (spend above the ceiling). Show the meter lag (the delay before the provider reports a charge) and the enforcement limits.
- A failure of an expected meter is a visible control failure. It is not permission to silently change that scope to unlimited forecast-only operation. Keep the classification as metered or forecast-only explicit.

For scopes that cannot be metered, keep the forecast amounts and assumptions, and show clearly that their coverage is incomplete. Do not claim an enforced monetary ceiling for these scopes. Limits for each job on requests, bytes or records, source quotas, task approval and stopping by value stay separate controls, and they continue to apply. Assistant approval does not override a spending ceiling. Automatic shortlist saves do not authorize external expenditure.

The [offline accounting contract](costs.md) implements these capabilities:

- attributable derivation of synthetic units and rates
- separate forecasts and declared commitments
- explicit uncertainty

Configured bounded admission against a synthetic ceiling is installed across the public adapters and the fixture worker. Explicit final synthetic usage reconciles named reservations, declarations and uncertainty idempotently. Recovery of meter health after a failure is separate, and the limits of billing and enforcement are visible. Derivation of commercial charges and reconciliation for a specific provider stay future capabilities. Forecast-only scopes keep independent resource bounds without an enforced monetary claim.

## Graph explorer and pipeline lineage

The **knowledge graph explorer** lets a user search, filter and traverse permitted KB entities and relationships, and inspect entity details and source evidence. It keeps observed, derived and human associations separate. The interaction is similar to Obsidian and Neo4j, but this does not mandate a graph database. The graph is a governed read model, or projection, of shared knowledge.

The **pipeline and data-lineage view** shows acquisition tasks and jobs, status and failures, source provenance, transformations and the update history of the KB. It connects tasks to runs, observations, derivations and publications. Source restrictions apply to displayed payloads and excerpts. Secrets and unrestricted provider responses are not UI content.

Bounded search for graph entities, multi-hop traversal that is safe against cycles, filters and exact governed evidence details are installed through [the graph](knowledge.md#governed-entity-graph). The interactive graph screen (S18) shows the seed and the branches on a canvas with a camera, pins, a list view and keyboard actions ([the local graph surface](local-review.md#knowledge-graph)); its named human browser check belongs to S25. A bounded read-only lineage view from task to publication and cost is installed through [the task contract](tasks.md#read-only-task-pipeline-lineage). Broader exploration of operations stays target behavior.

## Evaluation and delivery boundaries

Validate ranking relevance, language interpretation and monitoring methods against attributable reviewed examples. Test the boundaries of approval, budget, versioning, policy and publication independently. Human evaluation of product quality stays necessary as evidence of usefulness. It is not a mandatory review before each runtime shortlist save.

These items need explicit configuration and validation during implementation:

- model and provider choice
- coverage and freshness thresholds
- anomaly parameters
- ceiling amounts and periods
- retention settings

These requirements do not fix their precise values. These requirements do not add these activities:

- creator contact
- publishing
- media buying (the purchase of paid advertising space)
- external campaign activation
- a claim of measured sales lift (an increase in sales that a campaign caused)

Existing measurement plans and notes stay supported. Actual outcomes, attribution and causal estimation stay longer-term work.

## Installed bounded question journey

The current local pilot implements free-form questions. It does one extractive model selection of relevant facts over exact, current, permitted published knowledge. The answer has source dates, full input and model provenance, reopening under the current policy and explicit limits for missing, stale or ambiguous data. The answer operation shares metered admission, and it reads published knowledge.

S15 installs saved conversations. A marketer keeps threads of questions, sends follow-ups and keeps a draft for each thread. Each turn is one bounded extractive answer of its own question. The prior questions of the thread go to the model only as context references, within 10 turns and 16,384 bytes. They add no support and no scope. A deletion or the end of the retention removes the human text. See [saved conversations](knowledge.md#saved-conversations). Fluent synthesis and inferred executable scope stay future work.

A separate explicit follow-up composes these parts:

- a template for the gap purpose
- a keyword scope that a human sets
- exact human approval
- task and completion status

It adds no provider and no autonomous research loop. Exact findings that a model selects prove neither semantic entailment nor human usefulness. Pending or unpublished fetched data never answers a question. Only later explicit questions use usable updates. See [the installed enrichment contract](tasks.md#assistant-knowledge-gap-enrichment) and [the installed answer contract](knowledge.md#bounded-free-form-knowledge-answers).
