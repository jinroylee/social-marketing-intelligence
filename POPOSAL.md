# Social Marketing Intelligence Platform

## 1. Thesis and product boundary

Build a shared intelligence foundation for brand marketers and agency marketers. A brand marketer works for the company that owns a brand (the commercial name under which products are sold). An agency marketer works for a marketing agency, that is, a service company that does marketing work for brands. Today, these marketers collect fragmented evidence by hand about social media, creators, campaigns and commerce. A creator is a person, group or organization that publishes content on social media platforms. A campaign is a planned marketing activity that promotes a brand or a product, and commerce evidence is sales data, for example orders from online stores.

The platform helps these marketers to observe markets, investigate signals, compare creators, plan campaigns, measure outcomes and use again what they learn. A market signal is an observed pattern or change in market activity, for example a sudden increase in posts about a product. An outcome is a measured result of a campaign, for example sales or website visits. The platform supports human decisions. It does not publish content, contact creators, purchase media or change connected marketing systems. (To purchase media is to buy advertising space, for example ad placements on a platform.)

The first domain to prove the platform is beauty (cosmetics and skin care) in South Korea and Japan. One multilingual core model (one data model for content in more than one language) and one system serve the two markets. Here, a market is a geographic area in which a brand sells products. These items extend that core model, but they do not redefine it:

- beauty concepts
- market-specific labels
- channels (the routes through which a brand reaches consumers, for example social platforms and stores)
- taxonomies
- effective-dated policies.

The [functional requirements](FR.md) and the [operational contract](docs/functional-requirements.md) define the target workflows below. The current local application implements these items:

- frozen and bounded current-KB evidence (KB is the knowledge base)
- supported deterministic and model recommendations, and automatic shortlists (a shortlist is a saved, ranked list of candidate creator accounts for a campaign)
- approved assistant enrichment
- explicit bounded workers
- recent X alerts
- graph traversal and lineage.

Optional model routes and live routes need trusted configuration, and their live readiness stays unverified. Broader autonomous research, semantic monitoring, hosted operation and actual measurement are future work. The [current roadmap](docs/roadmap.md) shows the difference between installed software, live acceptance and human validation.

## 2. Connected decision loops

| Loop | Decisions supported |
| --- | --- |
| **Market and Brand Intelligence** | What do people say about a brand, a product, a topic or a competitor? What changed? Which signals or risks need an investigation? |
| **Creator and Campaign Decision Support** | Which creators satisfy a brief, and why? Which shortlist or portfolio scenarios fit the objective, the audience, the budget and the risk constraints? |
| **Measurement and Learning** | What happened? What can be attributed under a stated rule? What incremental effect can be estimated? What is the next thing to test? |

The table uses these marketing terms:

- A brief (campaign brief) is the input record that a marketer writes to start campaign planning. See [GLOSSARY.md](GLOSSARY.md) for its fields.
- A portfolio is a set of creators that a marketer selects together for one campaign. A portfolio scenario is one possible set, with its assumptions.
- The objective is the goal of the campaign, for example product awareness or sales.
- The audience is the group of people who see a creator's content.
- Attribution assigns observed outcomes, for example sales, to campaigns, creators or posts under a stated rule.
- An incremental effect is the part of an outcome that the campaign caused. It is the difference between the outcome with the campaign and the outcome without the campaign.

Agentic Research gives a permission-filtered interface across all three loops. The interface is for the search, comparison, investigation and explanation of evidence. The operational product connects campaign recommendations, a knowledge assistant and independent X monitoring over shared evidence. Campaign measurement planning and a learning record stay supported. Actual outcome ingestion, attribution and causal measurement are longer-term capabilities. Causal measurement estimates what a campaign caused, not only what happened at the same time as the campaign. A marketer starts a campaign from a brief, and the detection of a monitoring signal does not automatically start a campaign.

### Operational flows and application surfaces

- **Campaign recommendations:** Interpret structured or natural-language criteria, search the current KB, and apply rules plus LLM assessment. The result is ranked recommendations with supporting evidence. Save the ranked recommendation automatically as a shortlist. Human review or approval is not a prerequisite. The system admits a candidate that has a stable platform identity and one permitted, ingested supporting observation, even if its profile information is incomplete. Assess the quantity, relevance and freshness of the candidates. If coverage is not sufficient, automatically queue more discovery. After usable KB updates, notify the user and offer explicit regeneration, and keep the existing saved results.
- **Knowledge assistant:** Answer free-form questions from the existing KB knowledge. If evidence is stale, missing or incomplete, propose enrichment. The user must approve each assistant-origin task before the system submits it. An approval can include searches beyond the registered keywords. Run the task asynchronously through ingestion and KB publication. Newly fetched material cannot directly become an answer, and the system cannot use it before ingestion. Return the acknowledgment, the status and a completion notification for later queries.
- **Independent X monitoring:** Collect recent posts for the configured topics at regular intervals. Detect quantitative anomalies (unusual changes in numbers, for example post volume) and semantic anomalies (unusual changes in meaning, for example a change in the attitude that posts express). Investigate these anomalies with the existing KB context, without more external searches. Use a lightweight path for recent observations, and do not fully model every fetched post. Keep bounded monitoring evidence and alert history, and selectively promote useful material to the KB. Notify users with short explanations and source support.
- **Knowledge graph explorer:** Give interactive search, filters, traversal, details and evidence for entities and relationships over governed KB read models. Navigation in the style of a graph does not need a graph database.
- **Pipeline and lineage view:** Show jobs and tasks, their status and failures, source provenance, transformations and the KB update history through linked operational records.

Scheduled discovery registers at most ten keywords for each workspace. The initial configurable daily allowance is fifty unique eligible new posts in total across those keywords. Priority goes to recency, engagement and trend evidence. Engagement is the count of user interactions with content, for example likes, comments and shares. Trend evidence shows that a topic becomes more popular over time.

On-demand campaign discovery and approved assistant enrichment use the same acquisition pipeline. The scheduled keyword list does not limit the approved on-demand scope. Progressive acquisition combines broad discovery with selective supplementary routes. It stops when more information is not worth its cost, or when it reaches the operational bounds. The structured operations for submission and status enforce origin-specific approval and spending rules on the server side. This applies to calls through internal endpoints and to calls through agent tools.

## 3. Intelligence and evidence

Listening (social listening, that is, the analysis of public social media conversation about brands, products and topics) combines these functions:

- retrieval across permitted text, image, audio and video observations
- entity resolution
- aspect and topic extraction (an aspect is a product property that people discuss, for example texture or scent)
- sentiment (the positive, negative or neutral attitude that content expresses)
- trend detection
- human investigation.

Listening describes the accessible conversation, with explicit limits on sources and samples. It does not claim to measure public opinion. Creator discovery uses eligibility filters. It also uses separate evidence for each objective about these qualities:

- brand and product fit (how well a creator matches the brand and the product)
- content
- audience relevance (how well the audience of the creator matches the people that the campaign wants to reach)
- collaboration history (the past work of the creator with brands)
- performance (the results of past content, for example views and engagement)
- cost
- availability
- authenticity risk (the risk of fake followers or fake engagement).

Marketers can describe optional criteria in natural language. The system changes these criteria into visible, versioned ranking profiles. Portfolio outputs compare feasible scenarios and assumptions.

Measurement has three levels:

1. Descriptive performance and attribution. Descriptive performance reports what happened, for example views and sales.
2. Randomized user lift or geographic lift, where it is feasible. A lift test compares a random group of users or regions that sees the campaign with a group that does not see it. The difference between the two groups is the lift.
3. Quasi-experiments or calibrated marketing-mix modeling, when the data and the assumptions support them. A quasi-experiment estimates an effect without random assignment to groups. Marketing-mix modeling is a statistical model that estimates the effect of each marketing channel on sales from aggregate historical data.

Attribution allocates observed outcomes under a rule. It does not establish an incremental effect. Every consequential result states these items:

- its decision
- the observed population
- the market coverage and the source coverage
- the time window
- the metric versions and method versions
- the evidence
- the uncertainty
- the freshness
- the limits.

Korean and Japanese language models and beauty-specific classifiers require local evaluation. These principles follow the communication evaluation and social measurement guidance from [AMEC](https://amecorg.com/amecframework/home/framework/introduction/) and the [Media Rating Council](https://mediaratingcouncil.org/sites/default/files/News/General-Announcements/MRC%20Social%20Measurement%20Guidelines%20v1.0%20Final.pdf). (AMEC is an international association for the measurement and evaluation of communication. The Media Rating Council is a US industry organization that sets standards for media measurement.)

Deterministic services own metric definitions, joins, constraints and reproducible calculations. Statistical models support retrieval, extraction, classification, ranking, anomaly detection and causal estimation under explicit assumptions. LLMs support natural-language criteria, investigation and explanation that is grounded in evidence. Routine KB analysis and the persistence of ranked shortlists do not require human approval. Human curation (a manual selection or edit by a marketer) is optional, and it stays separately attributable. When the system saves an automated result, this does not imply human review or verified claims.

Assistant-origin external enrichment always requires its scoped approval. Scheduled acquisition and campaign-coverage acquisition use their separately configured authorization. Spending ceilings and source constraints apply independently.

## 4. Operational Ontology

An ontology is a formal model of the object types in a domain and of the relationships between them. This design takes ideas from [Palantir's operational Ontology](https://www.palantir.com/docs/foundry/ontology/overview). The platform exposes a versioned, permission-aware business contract over canonical knowledge. The contract contains these items:

- stable objects
- meaningful relationships
- curated properties
- reusable analytical functions
- a small set of internal actions.

Applications and agents use this contract instead of source schemas. The save of a shortlist and the correction of an identity decision are auxiliary internal actions, with the trace that a correction needs.

The ontology definition and the graph below are examples only. Further research can refine or extend them.

```mermaid
flowchart LR
    Creator -->|controls| Account[Platform Account]
    Creator -->|creates| Content
    Creator -->|participates in| Collaboration
    Collaboration -->|for| Brand
    Collaboration -->|within| Campaign
    Brand -->|owns| Product
    Content -->|mentions| Product
```

In the graph, a Collaboration is a work arrangement between a creator and a brand, for example a sponsored post. The compact core also includes Topic, Audience Segment and Social Event. An audience segment is a defined group of people in an audience, for example young women in Japan. Supporting records hold metric observations, analytical estimates, evidence and measurement decisions. Stable internal identities stay separate from source accounts and mutable handles. (A handle is the user name of an account on a platform, and the owner can change it.)

A relationship that has its own dates, roles or evidence becomes an object. Consequential observed, derived and human assertions keep their provenance, relevant times, method versions and meaningful uncertainty. Canonical rules select a preferred current view. They also keep material conflicts and reversible identity decisions.

Where necessary, the beauty domain extends the core with these items: product categories, ingredients, shades, routines, concerns, sensory aspects, claims and substantiation. In beauty, a shade is a color variant of a product, and a routine is a sequence of products that a consumer uses. A concern is a skin or hair problem that a product addresses, for example dryness. A claim is a statement about the effect of a product, and substantiation is the evidence that supports the claim.

Market extensions contain localized labels and effective-dated disclosure policies or cosmetics policies. A disclosure policy is a rule about how paid promotion must show that it is advertising. Real marketer questions, permission checks, evidence and temporal cases validate the model when it changes over time. The ontology contract does not depend on RDF, OWL or a graph database.

## 5. Data architecture and governance

```mermaid
flowchart LR
    S[APIs, authorized accounts,<br/>licenses, partners, public web] --> R[Modular acquisition routes<br/>and source policies]
    R --> O[Permitted source observations]
    O --> N[Normalize and resolve<br/>evidence-backed assertions]
    N --> C[(Canonical state)]
    C --> P[Rebuildable search,<br/>vector, graph, analytics]
    C --> T[Ontology contract]
    P --> T
    T --> A[Applications and agents]
    X[Recent X collection] --> M[Bounded monitoring observations]
    M --> D[Lightweight anomaly detection]
    C --> K[Existing KB context]
    D --> K
    K --> H[Evidence-backed alerts and history]
    M -->|selected promotion| O
```

Source policy, configuration, cost, quotas, freshness and available resources control which independent acquisition routes are enabled or combined. These sources all contribute observations: APIs, customer-authorized integrations, licensed feeds, partnerships, customer data and permitted web collection. Each route records its access method, allowed uses, coverage, timestamps and retention rules. A versioned rule resolves conflicting facts by field and by context. The rule compares source authority, freshness and quality. Official APIs have priority for the facts that they report with authority. Sampled search results and web results can add evidence, but they do not imply complete coverage.

Canonical state is the authority for KB queries, campaign recommendations and assistant answers. X detection can use its own bounded recent observations before full KB publication. These observations and the pinned alert support can cause an alert, but the alert alone does not make them authoritative general KB facts. Anomaly investigation reads the existing KB context and does not start more searches. Versioned KB changes propagate idempotently to rebuildable projections with bounded staleness. Reconciliation detects missed updates and source corrections.

Revocation and deletion must propagate through retained observations, canonical fields, indexes, analytical extracts, monitoring and alert copies, and rebuilds. Tenant permissions, source rights, provenance and coverage stay attached to product results.

If the system can derive the actual spending reliably, record the attributed usage and charges, and enforce the configured ceilings across jobs and tools. Costs that the system cannot derive stay forecasts with clear labels. Track meter and rate versions, currency, the accounting period and in-flight commitments. Reconcile actual charges, and do not count retries twice. A strict pre-call limit requires bounded charges or a cap on the provider side. Limitations from delayed billing stay visible.

Bounds on requests and records, and expected-value stopping, are separate from monetary ceilings. Ceiling amounts are configuration values, not assumed provider prices. The approximate all-in operating target does not prove that a particular workload fits in it.

## 6. Starting technologies and growth

This table gives the accepted target options and growth criteria. It does not describe the current deployment. The installed local runtime contains a standard-library Python browser/CLI application, explicit bounded worker operations, PostgreSQL and local payload files. Compose starts only PostgreSQL.

| Capability | Start with | Expand when measured need appears |
| --- | --- | --- |
| Application and jobs | A modular Python/FastAPI service, separate workers, and a managed queue and scheduler | Durable workflow orchestration for long-running processes or complex backfills |
| Canonical knowledge | Managed PostgreSQL with typed domain tables, selective temporal assertions and a transactional outbox | Change-data capture or streaming, for sustained lag, replay or many consumers |
| Source evidence | Managed object storage with policy-based retention and encryption | Specialized catalog tools or lineage tools, when native records become hard to operate |
| Retrieval | PostgreSQL keyword queries and relationship queries. `pgvector` for useful embeddings | Dedicated Korean/Japanese search, vector or graph systems, when relevance, recall or traversal benchmarks fail |
| Analytics and intelligence | Parquet and DuckDB. Versioned Python/SQL methods and managed inference | A warehouse or specialized model serving, when workload, latency or cost benchmarks justify it |
| Operations | Code-native quality checks, health metrics for sources and projections, tenant authorization, secrets management and OpenTelemetry | Dedicated quality tools or governance tools, when ownership and policy operations become too large for the workflow of the founding team |

Every specialized store stays a rebuildable projection or a supporting service. The first delivery goal is a trusted intelligence loop with visible coverage, freshness, evidence and measurement limits. The maintained [architecture](docs/architecture.md), [data model](docs/data-model.md), [functional requirements](docs/functional-requirements.md), [source integrations](docs/source-integrations.md) and [quality review contract](docs/evaluation.md) define the boundaries of the implementation and the validation.
