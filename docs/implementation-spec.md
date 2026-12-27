# System interface and acceptance contract

The [functional requirements](functional-requirements.md) are the accepted product behavior. This document keeps the shared semantics of public operations and the acceptance scenarios. The owning [feature contracts](README.md#implemented-contracts) contain the exact installed types, limits, errors and schemas. The [roadmap](roadmap.md) identifies the remaining readiness work and the future design. A required scenario is an acceptance obligation. It is not, by itself, evidence of a live pass or of a pass for human quality.

Marketing terms in this document: a **campaign** is an internal planning context that a marketer (the end user) creates. A **campaign brief** is its input record. A **creator** is a person or group that makes social media content. A **shortlist** is a saved, ordered list of candidate creator accounts for one campaign. See the [glossary](../GLOSSARY.md) for the full definitions.

## Public operations and authorization

Thin wrappers for the browser, the CLI, internal endpoints or future MCP-compatible tools delegate to the same owning operations. Trusted server composition resolves the authority of the workspace and actor. Source text, generated output and submitted actor or origin fields stay data. A second protocol must keep these boundaries for authorization, source policy and spending.

| Operation | Required context/input | Observable result and invariant |
| --- | --- | --- |
| Query current knowledge | Trusted workspace and actor, purpose, subject or search scope, constraints on relevant time and freshness | Permitted knowledge with exact support references, relevant times, method and publication versions, coverage, and explicit missing states. No raw fetch output that is pending |
| Propose enrichment | Workspace and actor context, purpose, subject or search scope, requested refresh or expansion | An immutable, identifiable proposal revision that a person can review. No submission of acquisition |
| Approve and submit assistant enrichment | Actual human approval of an exact proposal revision and scope, workspace and actor, request identity | A durable task acknowledgment that is tied to that approval. The system rejects a changed scope, a wrong workspace or an unsupported origin before it dispatches work |
| Submit configured acquisition | Schedule or campaign context that the server establishes, bounded scope, request identity | A durable task with a recorded basis of configuration and coverage. An assistant cannot select this authority when it changes an input field |
| Execute/resume task | Trusted worker authority and an admitted durable task | Bounded progress through the existing ingestion and publication, with recoverable attempts and accurate coverage. Logical effects stay safe for retries |
| Inspect task and updates | Trusted workspace and actor, and task identity | Sanitized phase and outcome, attempts, failures, coverage, publication links and attributable usage. An acknowledgment is different from a completion |
| Recommend and save | Exact campaign brief, versions of the executable criteria, ranking and coverage profiles, request identity, and the concurrency context of the revision | Ordered KB candidates that evidence supports, and an attributed shortlist revision that the system saves automatically. Incomplete coverage is explicit |
| Regenerate recommendation | Explicit user action and the current context of the campaign revision | A successor that the system assesses again and saves automatically. Discovery completion alone cannot start it |
| Inspect alert or graph/lineage | Trusted workspace and actor, purpose, selected records or filters | Governed views of permitted records, and markers for unavailable support. No exposure of unrestricted source data or secrets |

The scope of a submission request identity is the operation and the workspace. An identical retry returns the original logical result. The system rejects a reuse of the identity with a materially different payload. Revision heads that humans edit keep the conflict behavior of expected versions. An approval binds to one proposal revision and its resulting task. A retry must not change one approval into many different tasks.

## Shared invariants

- Keep the modular Python and PostgreSQL foundation, the collector and mapper interfaces, the bounded runner and the SQL of each owner. Composition across owners uses public ports. This contract does not require a broker, a graph database, microservices or a framework migration.
- Ingestion owns canonical evidence. Knowledge owns business references, interpretations and publications. Campaign decisions and monitoring decisions keep their own owners. Platform and native namespaces, metric definitions of each source and relevant times stay explicit. Handles alone cannot prove a Creator or an equivalence across sources.
- Frozen membership and the consequential manifests of actual inputs are immutable. New evidence, captures or methods support explicit successor work. Current source permission, expiry and derivation health continue to govern reads, model dispatch and dependent writes.
- Keep collection, ingestion and publication separate. A task acknowledgment does no collection. Persist these items:
  - exact authority
  - scope and limits
  - original actors
  - attempts and runs
  - phase and coverage
  - publications

  Retry identities and ownership fencing keep committed effects. Partial success shows both the usable support and the remainder that failed. Remote outcomes that are unknown keep their uncertainty. They do not authorize a blind paid reissue.
- Only marketers start campaigns. Visible executable interpretations keep the requirements, exclusions and policies for unknown values. Candidate admission needs a stable platform identity and permitted, published, ingested support, and it allows incomplete profiles. Seeds that are only references stay discovery gaps. Record truthfully if a method is deterministic or uses a model.
- Save recommendations automatically with the actual producer, the exact order, support, reasons and gaps, and head checks. Human confirmation and curation stay separate. Save the supported result before the admission of automatic coverage discovery. Completion offers explicit regeneration. It cannot rewrite history.
- Answers use existing permitted published knowledge. The approval of an exact assistant proposal grants one task. It grants no broader scope and no exemption from spending controls. Approved on-demand work can go beyond the registered keywords. Work that is materially broader needs a new approval. Only later queries can use new publications.
- Scheduled keywords and monitoring topics have separate authority. At most ten keywords share an initial configurable daily allowance of fifty new posts. A stable day, timezone and identity, and atomic canonical admission, keep the usage across restarts, overlap and edits. Refreshes stay separate from new posts. Engagement is the measured audience reaction to a post, for example likes and comments. An operator-configured selection policy orders each bounded discovery sample by recency buckets and the route's main engagement metric. Without the policy, discovery uses the source order. The trend input stays unknown because no route has a supported trend baseline. General progressive route selection stays explicit target policy.
- Detection on recent X data can occur before full KB publication. Comparable windows and baselines govern numerical change. Semantic methods show their actual inputs and provisional limits. Alert context uses only existing KB knowledge. An investigation cannot expand external research or create campaigns. Selected promotion keeps the original policy, provenance and lifecycle.
- Coordinate metered admission across workers and tools with the actual derived use plus bounded commitments (spend reserved for work that is not finished). Keep actuals, forecasts and unknowns separate. A meter failure stays a control failure. Final reconciliation is idempotent and names the liabilities (the amounts that the system possibly owes). It grants neither the recovery of a response nor another dispatch. Strict limits before a call need defensible bounds or provider caps. Delayed or unbounded charges keep visible limits on overshoot (spend above the ceiling).
- Copies that depend on a source, in every result, follow their exact dependencies and the rules for retention and withdrawal. Keep safe metadata where it is permitted. Graphs are governed read projections. Lineage keeps the source response separate from the publication. Existing measurement plans and notes stay proposals and human input. They are not fabricated outcomes.
- Keep the loopback checks for Host, Origin and CSRF, the bounded escaped forms and the actors that the server owns. Hosted identity is separate future work. Never show credentials or unrestricted provider payloads through operational views, errors or retries.

## Verification boundaries

Use the highest public operation that shows a behavior. Use real isolated PostgreSQL schemas and temporary evidence directories. Restart tests construct the owners again or use separate processes. Concurrency tests use competing connections or operations. Replace the transports for external providers, models and notifications, and the boundaries for the controlled clock and faults, with deterministic doubles. Keep the real handling of tasks, ingestion, publication, budget and policy. The public campaign and monitoring journeys and the local HTTP journeys test their own responsibilities, without a universal catch-all service. Test observable outcomes, not private helpers, incidental SQL layout or a queue library.

Run [the shared checks](development.md) for each change of behavior. Live route acceptance and actual review of language and usefulness need evidence that is attributed separately, independently of simulated software tests. Missing configuration is a visible unavailable capability. Do not invent values to suggest readiness.

## Acceptance scenarios

| ID | Scenario | Required observation |
| --- | --- | --- |
| T01 | Submit approved offline enrichment, execute it, restart, and query | The same durable task and the actual producer and approval stay visible. The declared published support is queryable, and the completion links to it |
| T02 | Submit with a missing approval, a changed proposal scope, a foreign workspace, or a forged schedule or campaign origin | The system rejects the submission. No acquisition work for a collector or model is dispatched |
| T03 | Retry the same submission, publication and completion delivery concurrently | One logical task, publication and event for each request. A changed payload under that identity causes a conflict. Transport retries do not invent a second update |
| T04 | Interrupt after the persistence of raw evidence, the canonical commit, the publication commit or the completion commit | Resume uses the committed work, keeps the exact support, and does not repeat chargeable work or duplicate effects |
| T05 | The fetch succeeds but mapping, permission validation, interpretation or publication fails | The accurate failed or partial phase is visible. Unpublished records cannot support KB answers, and the system does not claim a usable update |
| T06 | A search gives no usable new records, or only unchanged published support | The coverage and the no-update outcome are explicit. The system returns no fictitious benefit of publication and no claim that something is absent from the market |
| T07 | Competing workers claim or resume the same task | Shared coordination prevents duplicate logical execution. It keeps completed effects after a worker loses acknowledgment |
| T08 | Withdraw or supersede support during preparation and after publication | Consequential stale writes fail, or they exclude invalid support consistently. Current readers redact or flag dependencies, and they do not put new evidence into history |
| T09 | Query after a later publication, and reopen an older result | New queries can see the update. The old result keeps its exact membership, methods, times, order and authorship under the current policy |
| T10 | Rank an incomplete supported account together with a seed that is only a handle | The supported account stays eligible, subject to the unknown policy of the criterion. The seed that is not ingested is not ranked. All gaps are visible |
| T11 | Interpret structured and natural-language criteria, and assess a constrained candidate set | The recorded versions of the criteria and profile determine the filter and the order. The rationale refers to permitted assessed support. The system does not invent missing information |
| T12 | The model returns content that is malformed, unsupported, expands the scope or forges authority | The output cannot approve acquisition, override controls, add unsupported candidates or pretend to be a valid completed assessment |
| T13 | Generate, automatically save, retry and optionally curate a shortlist | Automation can persist without human approval. The exact rank and support reopen. Retries return the original result. Curation creates an attributed successor |
| T14 | No candidate qualifies, or the campaign coverage is not sufficient | The system saves an explicitly empty or thin supported result and shows the coverage reasons. It queues bounded discovery, or the failure of its admission is visible |
| T15 | Campaign discovery publishes new knowledge | The notification offers regeneration. The old shortlist does not change until an explicit regeneration saves a successor |
| T16 | Ask one supported and one unsupported assistant question | Supported claims cite current permitted KB support. Unsupported information stays explicit. Reads of existing data need no enrichment approval |
| T17 | Approve an expansion outside the scheduled keywords, then request broader work | The system accepts the exact approved scope independently of the keyword subscriptions. A material expansion cannot use that approval again |
| T18 | Repeat or overlap scheduled queries across keywords and workers at a day boundary | At most ten registered scheduled keywords. The initial allowance of fifty new posts is shared across the configured day. Duplicate posts use no extra new-post admission. A restart does not reset the usage |
| T19 | A source route has no discovery capability, returns partial coverage, or has paid work that is pending or ambiguous | The system reports the limitation of capability or coverage. It does not call a success with supplied references query discovery. It does not blindly repeat a paid scrape |
| T20 | Refresh known evidence, or run a new mapper while prior queries are recorded | The system avoids unnecessary unchanged work. Legitimate new observations, separate namespaces, metric semantics and older pins stay |
| T21 | Concurrent metered work comes near a configured ceiling (the maximum spend for a scope) | The system coordinates the actual spend plus bounded commitments before calls. Work that it refuses or pauses makes no more chargeable calls |
| T22 | Billing arrives late, an attempt is retried, or an expected meter fails | Commitments and actuals reconcile one time. Uncertainty and lag stay visible. A meter failure does not silently permit unlimited work |
| T23 | A cost cannot be metered, or strict charge bounds are not available | The forecast assumptions and enforcement limits are shown. Unknown is not zero, and the system makes no unsupported claim of zero overshoot |
| T24 | X collection has a comparable baseline, a missing baseline and changed sampling coverage | Justified quantitative changes show their context. Baselines that are not adequate or not comparable cannot produce unsupported claims of a spike (a sudden large increase) |
| T25 | Recent X evidence contains an attributable semantic anomaly (an unusual change in the meaning or opinion that posts express) | A versioned semantic assessment and the relevant recent evidence support the alert. The existing KB context has a separate label |
| T26 | Detect and investigate without full KB publication, and try an external search or campaign creation | The alert can use permitted recent evidence. The investigation authority rejects more external acquisition and campaign creation |
| T27 | Promote selected monitoring evidence, retry, then expire or withdraw the original support | Promotion is traceable and safe for retries. Both the monitoring and alert dependents and the KB dependents obey the applicable policy lifecycle. The [M2](local-review.md#alert-investigation-and-promotion-m2) window view sends IC2, and the promotion view reopens the result (IR4) |
| T28 | Traverse the graph and pipeline across visible and denied support | A user can navigate permitted entities, relationships and links from tasks to publications. Denied text and secrets do not leak through details, errors or notifications |
| T29 | Upgrade an existing local database, and reopen pilot records and forms | Existing evidence IDs, historical human decisions, snapshot investigations, proposed plans and notes, and the form-origin and CSRF protections keep their meaning |
| T30 | Evaluate relevance, translations and usefulness | Attributable reviewed examples record membership, methods, denominators and corrections. Success of automated tests cannot manufacture human evaluation |

## Configuration and product boundary

The product requirements fix only two numerical values: the maximum of ten keywords and the initial configurable daily total of fifty new posts. These settings need explicit configuration and validation:

- model and source contracts
- policies for ranking, coverage and freshness
- anomaly windows and thresholds
- retention
- cost scope, rate, ceiling and period settings

Each owner specifies its installed bounds. They are not universal promises of throughput.

The broader [proposal](../POPOSAL.md) keeps these items as the product destination:

- multilingual intelligence
- supported Creator associations
- portfolio planning (the selection of the full set of creators for a campaign)
- outcome ingestion (the import of the real commercial results of a campaign)
- attribution (rules that assign a result to a cause, for example to one creator)
- causal measurement (proof that the campaign caused the result)

Their acceptance needs the relevant data, permission, assumptions and evaluation. These activities stay outside the product boundary: creator outreach (contact with creators), publishing, media buying (the purchase of paid advertising space) and external campaign activation. Human review is necessary to establish evidence of quality. It is not necessary before every automatic shortlist save.
