# Product direction and readiness

The product destination is a shared intelligence foundation for marketers at brands and at agencies (companies that do marketing work for brands). A marketer is the end user of the system. With this foundation, marketers can do these activities:

- observe accessible markets
- investigate market signals (patterns or changes in market activity that evidence supports, for example a sudden increase of posts about a product)
- compare creators (people or groups that make social media content)
- plan campaigns (internal plans to promote a brand or product with creators)
- measure outcomes (the real commercial results of a campaign)
- use learning again

Beauty products in South Korea and Japan are the first domain that will prove the product. This domain uses one multilingual core model. Each market has its own labels, channels, taxonomies and effective-dated policies. Channels are the platforms and routes through which marketers reach people. The complete [proposal](../POPOSAL.md) and the [accepted requirements](functional-requirements.md) stay authoritative. The [glossary](../GLOSSARY.md) defines the domain terms.

## Current system

The local Python and PostgreSQL application implements frozen evidence import, replay and resume, and reads that obey source policy. It also implements Brand and Product catalogs, provisional caption rules, atomic publications and bounded literal queries. Workflows in the browser and the CLI persist these records:

- campaign briefs (the input records that start campaign planning) and criteria
- deterministic recommendations, or bounded model recommendations that evidence supports
- automatic shortlists (saved, ordered lists of candidate creator accounts)
- optional human curation
- independent snapshot investigations
- proposed measurement plans and decision notes

Tasks support exact human-approved assistant enrichment, automatic campaign coverage discovery and configured keyword schedules. They have bounded execution and recovery, partial outcomes, a local completion inbox, a shared daily admission of unique posts and offline avoidance that uses captures. These capabilities are also installed:

- bounded extractive KB answers
- recent X collection
- configured alerts on sample volume
- provisional alerts about quality controversy (a public dispute about product quality)
- provisional semantic shift alerts with a comparable baseline
- one inbox for task completions and alerts, with a read state and an optional source-free email channel
- context from the existing KB
- selected promotion
- graph traversal
- task lineage
- quality packets

These are bounded local implementations. Compose runs only PostgreSQL. The browser is an explicit process. The task worker, the keyword tick and the monitoring worker are explicit operations. The optional `smi-runtime run` process calls these same operations continuously under one configured automation. A schedule tick acknowledges work. It does not collect. Optional model and live transports need explicit trusted configuration. Software tests simulate external I/O. Full operational delivery of A/B/C still needs the readiness evidence and the broader capabilities below.

## Outstanding validation and operational work

| Work | Completion evidence needed |
| --- | --- |
| **Actual marketer/language review — pending** | A named actual reviewer. A permitted saved recommendation, an answer and enrichment journey, and quantitative and semantic alerts, with exact membership of the corpus and window. An honest record of prior exposure and task order. A manual baseline before assistance where it is necessary. Real times, inspected counts, attribution of translations and methods, a useful finding, a reusable candidate decision or a deliberate deferral, and explicit errors and corrections. No human quality gate has passed. The accuracy for the Japanese original stays unvalidated without adjudication by a person who is qualified in the original language. [Procedure](evaluation.md#current-human-review-readiness) |
| **Model live readiness — unverified** | Explicit configuration of the model, credentials and runtime, and of the cost scope, rate and ceiling. Authorized bounded acceptance of the installed contract for input, output and usage. Real cost evidence and human review of relevance and language. Simulated schema validation proves neither semantic entailment nor usefulness. |
| **TikTok keyword/profile live readiness — unverified** | Authorization for source use and live operation. Actual access to the account and credentials. The exact policy, the commercial bounds and rates, and shared cost configuration. After that, a separately authorized receipt of requests, returned and usable records, times, missingness and charges that the system can derive. A historical receipt for a supplied profile cannot prove readiness for keywords or nicknames. [Source contract](source-integrations.md) |
| **Official X live readiness — unverified** | Approved access. Clearance for the intended analysis, storage, display and promotion. The applicable compliance procedure for current state, updates and deletions. Runtime and cost settings, and authorized bounded acceptance of parameters and responses. No automatic compliance feed and no refresh of the current display is installed. |
| **Email channel delivery — unverified** | An authorized mail account, sender and recipient. A real message that a named person received, with its time and its sender check, and a real refusal. Software tests use a loopback server and the simulated mode only. |
| **Commercial billing and production operation** | Verify the real reconciliation of usage against invoices (the bills that a provider sends), the lag and defensible charge bounds. Handle route binding, rotation of periods and recovery of missing responses under explicit contracts. Install and operate the services that a hosted service needs. Examples are a continuous scheduler or dispatcher, health and telemetry, backup and restore, and deletion reconciliation. Existing local controls do not prove deployment readiness. They do not prove zero overshoot (no spend above the ceiling) for delayed or unbounded charges. |

Select or provision permitted saved records through the normal workflow before you do a review. The curated file sample is an available asset. It is not an imported review workspace, and it is not a receipt of human validation. [Evaluation](evaluation.md) defines the necessary procedure and the actual inputs from the reviewer.

## Work that is not built

| Work | Purpose |
| --- | --- |
| Marketer check of the early product | A marketer and a Korean and Japanese reader judge the shortlists, the coded mentions and the extractive answers on real discovered data |
| Live readiness of the model, Bright Data, X and email | A signed record of real bounded receipts for each route, or a blocked record with its reason. This includes keyword discovery, recurring keyword work, the detail route, each alert method and a delivered email |
| Human acceptance of the screens | A person checks the graph, the charts, the campaign screens and the conversations in a real browser, and accepts the pilot on live data. See the [checklist](client-review-checklist.md) |
| Multilingual retrieval | Korean and Japanese support beyond literal matches, with recall and ranking limits that a person can inspect |
| Richer research and synthesis: decision | The product owner decides if an agent can draft the research scope for a human approval, and if it can write factual synthesis with an independent support check of each claim. Until then, [ADR 0017](adr/0017-exact-supported-answers.md) and [ADR 0018](adr/0018-explicit-assistant-gap-scope.md) apply |
| Richer research and synthesis: candidate | A bounded candidate with its failure cases, and named human review evidence for that decision |
| Richer research and synthesis: enablement | The accepted contract only, with exact human approval of each external step |
| Hosted workspace | Authenticated users and separate service identities, with access to authorized workspace records only |
| Reconciliation of copies and projections | Retained copies follow policy changes, and a tested restore does not bring back withdrawn values |
| Multimodal evidence and richer ontology | Supported beauty, creator, topic and event relationships that do not turn a mention into an identity |
| Objective-specific factors and portfolios | Comparison of creators and creator sets with supported costs, overlap, constraints and uncertainty |
| Outcomes and attribution | Observed campaign performance and attribution under a stated rule |
| Causal measurement | An incremental effect only under an accepted causal design |
| Word list with Korean names | The example word list has no Korean names of brands and products. A Korean search needs a list that has them |
| Open question: another spelling | The product owner decides if a post matches when it has another spelling of the search word. The installed match is literal |

## Accepted capability extensions

| Area | Product destination beyond installed bounds |
| --- | --- |
| Market/brand intelligence | Retrieval of permitted text, images, audio and video. Entity resolution. Extraction of aspects and topics, and investigation of sentiment (positive or negative opinion), trends and risk. Describe the accessible conversation and its sampling limits. Do not claim that it is public opinion. Evaluate the Korean and Japanese methods and the beauty classifiers locally. |
| Campaign recommendations | A richer semantic assessment that evidence supports, and human usefulness. Evidence about content for a specific objective (the result that the campaign must get), and about fit with the brand and product. Evidence about audience relevance (fit between the people who follow a creator and the target market) and collaboration history (prior work of a creator with brands). Evidence about cost, availability, performance and the risk of inauthentic activity (for example fake followers). Feasible shortlist and portfolio scenarios (sets of creators for one campaign) under budget and risk constraints. Keep the eligibility of incomplete accounts, the visible criteria, automatic saves and explicit regeneration. |
| Knowledge assistant/retrieval | Semantic and vector retrieval, freshness for each attribute, richer grounded synthesis and orchestration of research over operations that the server governs. Reads of the existing KB stay immediate. Each external enrichment that comes from the assistant keeps exact scoped approval and publication before the answer. Tool and MCP wrappers share those contracts. |
| Acquisition | Broader verified discovery. Recency and engagement (the measured audience reaction to posts, for example likes and comments) ordering inside one bounded sample is installed. Broader selection and selection by trend stay future work. A finite plan with one broad step and one nickname step, eight stop classes and avoidance across the two installed routes is installed. The detail step can also collect the profile counts or up to 10 posts of one approved profile, with no live readiness. More routes and fields, and an explicit supported recovery of responses, stay future work. Keep native identities, the metric semantics of each source, unknown captures, policy and independent spending bounds. The finite plan is not a general planner for progressive acquisition, and it establishes no live readiness. |
| Monitoring | Continuous live operation: the optional local runtime polls activated topics, registers volume detection and assesses engagement. The product assesses live X windows with the live-page method versions ([ADR 0031](adr/0031-live-window-receipt-time.md)). The M1 screen configures, activates, pauses and shows topics. The interval history shows the retained windows of a topic as a chart and a table. The M2 views investigate an alert with the existing KB and promote selected captures in the monitoring shell. The matched-age native engagement method is installed: it compares the median likes of two windows at one post age, keeps engagement alerts and gives the history series `matched_age_likes`. A live result is young-age engagement, because its age is an upper bound. Live activation still needs the live gates, the credentials and the cost limits. The provisional semantic shift method is installed: it codes the posts of a detection window and of a comparable baseline window in one metered call, compares the coded negative shares and gives the history series `coded_negative_share`. More quantitative metrics: engagement metrics other than likes. Broader semantic and controversy methods, and a named human evaluation of the semantic shift codes and languages. Richer explanation that evidence grounds. Alert investigation stays limited to the existing KB, and it cannot create campaigns or acquire data externally. |
| Knowledge and ontology | Creator and account associations that evidence supports, and human identity corrections that a person can reverse. Topic, Audience Segment, Social Event, and dated relationships with evidence, for example Collaboration. Beauty extensions include categories, ingredients, shades (product color variants) and routines (the sequences of products that a person uses). They also include concerns (skin or hair problems that a product addresses), sensory aspects, claims and substantiation (the evidence for a product claim). Localized labels and effective-dated policies extend one core. Similar handles, graph adjacency and topic references never prove identity or causation. |
| Measurement and learning | Ingestion of actual commercial outcomes, descriptive performance and attribution (rules that assign a result to a cause, for example to one creator) under stated rules. Randomized lift tests on users or regions where they are feasible. A lift test compares a group that sees the campaign with a group that does not. Quasi-experiments or calibrated marketing-mix modeling (statistical models that estimate the effect of each marketing channel on sales) when the data and assumptions support them. Attribution allocates outcomes. It does not prove an incremental effect (a result that does not occur without the campaign). Current plans and notes stay intent and human feedback. |
| Exploration and operations | Broader navigation of the graph and lineage, governed operational tools, health of sources and projections, and reconciliation with bounded staleness. Hosted authentication and tenant authorization, secrets management and deployment operation. Existing explorers are bounded read projections. They are not a complete view of the market or of billing. |

## Architecture and growth choices

Keep canonical evidence authoritative for KB answers and decisions. Search, vector, graph and analytics stay projections that the system can rebuild. Keep these items:

- observed, derived and human assertions
- the history of conflicts
- exact support
- relevant times
- metric and method versions
- uncertainty
- current permission

Reconcile missed updates and source corrections. Propagate withdrawal and deletion to every retained copy and rebuild. The separate bounded X path stays valid before full KB publication.

The technology choices of the proposal are **target options**. The project selects one when measured needs justify it. The options are:

- a Python/FastAPI service with workers, a managed queue and a scheduler
- managed PostgreSQL and a transactional outbox
- encrypted object storage under policy control
- PostgreSQL retrieval and useful `pgvector` embeddings
- Parquet/DuckDB analytics and versioned Python and SQL methods
- code-native quality and health, tenant authorization, secrets and OpenTelemetry

Some technologies come only after demonstrated needs for latency, recall, replay, workload, cost or ownership. These are durable workflows, CDC and streaming, dedicated Korean and Japanese search, vector and graph systems, warehouses, model serving and specialized governance tools. They are not the current deployed stack. They are not commitments to microservices or to a graph database.

Every consequential future output must state these items:

- its decision
- the observed population
- the market and source coverage
- the time window
- the metric and method versions
- the evidence
- the freshness
- the uncertainty
- the limits

The approximate all-in operating target stays planning context. Do not invent a price, currency, budget amount, retention duration, throughput or accuracy claim from it. Actual costs that the system can derive get configured controls. Portions that cannot be metered stay explicit forecasts.

The platform supports internal human decisions. These activities stay outside its product boundary:

- creator outreach (contact with creators)
- publishing
- media buying (the purchase of paid advertising space)
- creator contracting
- external campaign activation
