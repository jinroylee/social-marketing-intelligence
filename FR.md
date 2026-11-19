# Functional Requirements — Core Flows & Data Pipeline

## 1. Core Flows

### User-triggered

**Feature A — Campaign-Based Influencer Shortlist**

In marketing, a campaign is a planned activity that promotes a brand or a product for a period of time. A brand is the commercial name under which a company markets products. In this product, a campaign is an internal planning record that a marketer creates. An influencer is a creator: a person, group or organization that publishes content on social media platforms. A brand can pay a creator to promote a product. A shortlist is the saved, ranked list of candidate creator accounts for one campaign. See [GLOSSARY.md](GLOSSARY.md) for the exact project definitions.

1. **Input:** Structured campaign criteria. A field can accept a natural-language description, predefined options, or both. Campaign criteria are the conditions that a marketer sets to select creators for the campaign.
2. **Process:** Search the knowledge base (KB) for creators. Then filter and rank the creators with rules and with an assessment by a large language model (LLM).
3. **Coverage check:** Assess the quantity of candidates, their relevance, and the freshness of their data. If the coverage is not sufficient, automatically queue more creator discovery in the background.
4. **Output:** A ranked recommendation that uses only the current KB, with the supporting rationale. The system saves it automatically as a shortlist, without human review or approval. Human curation (a manual selection and edit of the shortlist by a marketer) is optional. An eligible account needs a stable platform identity and at least one permitted supporting observation that the system ingested into the KB. Full profile information is not required. Missing or stale attributes stay explicit. When discovery completes, notify the user and offer to regenerate the shortlist. Do not change the shortlist automatically.

**Feature B — Agentic Knowledge Assistant**

1. **Input:** Free-form questions or requests in natural language.
2. **Process:** Query the KB to answer the questions. If information is missing, stale or incomplete, suggest an enrichment task. The user must approve the task before the system submits it. An enrichment task can do these actions:
    - Refresh outdated information.
    - Add values for attributes that have the mark unknown or incomplete.
    - Expand searches around specific creators, posts, brands or topics.
    - An approved search can go beyond the registered keywords.
3. **Enrichment behavior:** Submit asynchronous requests that update the KB through the ingestion pipeline. Do not return newly fetched results directly as the answer. Do not use them before ingestion.
4. **Output:** An answer grounded in the KB, an enrichment proposal, or both. After approval, the output is a task acknowledgment, the task status and a completion notification. The updated knowledge is available for later queries.

### Automated

**Feature C — X Monitoring & Anomaly Detection**

1. Fetch recent X posts for the configured monitoring topics at regular intervals.
2. Detect quantitative anomalies and semantic anomalies. A quantitative anomaly is an unusual change in a number, for example a spike in post volume or in engagement. Engagement is the count of user interactions with posts, for example likes, replies and reposts. A semantic anomaly is an unusual change in meaning, for example a sentiment shift or a new controversy. Sentiment is the positive, negative or neutral attitude that a post expresses.
3. Investigate significant anomalies with **existing KB context**. Do not start more external searches for this investigation.
4. Notify users with a short explanation and the supporting evidence. Keep the relevant alert history.
5. **Data-path decision:** Use recent API data or scraped data for detection with little delay. Read the KB only when it gives useful context. Do not make full ontology ingestion of every post a requirement. (Here, the ontology is the structured model of the objects and relationships in the KB.)
6. The target design for this monitoring is a light path. This path keeps bounded recent observations and alert evidence separately. Selectively promote useful material into the full KB. Do not fully model every fetched post.

## 2. Additional Features

- **Knowledge Graph Explorer:** An interactive graph UI, inspired by Obsidian and Neo4j. In this UI, users search, filter and traverse KB entities and relationships. Users can also inspect entity details and evidence.
- **Pipeline & Data Lineage View:** A view that shows ingestion jobs, their status and failures, source provenance, transformations and the KB update history.

## 3. Worker Data Pipeline

- **Scheduled discovery:** Users register up to **10 keywords** (for example, `aprilskin`, `hero cushion`, `night routine`). Each day, discover and ingest up to **N** relevant recent or trending posts. Give priority to recency, engagement and trend signals. A trend signal shows that a topic or a post becomes more popular. The initial configurable default is **N = 50 unique eligible new posts per day total across the scheduled keywords**. This limit is not per keyword. It is not a validated claim about source cost or throughput.
- **Progressive acquisition:** Start with broad discovery (for example, Bright Data). Then use supplementary APIs, oEmbed or web scraping selectively to add values to missing fields or to expand valuable records. Stop when more retrieval is not worth the cost.
- **Incremental updates:** Track known posts and entities, their freshness and the prior retrievals. This prevents duplicate searches and unnecessary reprocessing. Reconcile new observations with the existing KB records.
- **On-demand enrichment:** Accept background discovery from Feature A and **user-approved** enrichment from Feature B. This includes searches beyond the scheduled keyword list.
- **Agent-accessible operations:** Expose the submission and the status of structured search and enrichment tasks through internal endpoints or MCP-compatible tools. Enforce the approval requirements on the server side.
- **X monitoring:** Use X APIs or scraping for recent posts. Keep fast anomaly detection separate from full KB enrichment.
- **Spending:** Derive the actual spend and enforce the configured ceilings wherever the system can measure or calculate the costs reliably. For costs that the system cannot derive, use forecasts with clear labels. Do not imply that those parts of the cost have enforced monetary limits. Keep spending controls separate from task approval, per-job acquisition bounds and value-based stopping.

The [operational functional requirements](docs/functional-requirements.md) define these accepted contracts. They also show the difference between the target functionality and the implemented local pilot.
