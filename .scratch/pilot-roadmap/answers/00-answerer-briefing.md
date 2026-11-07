# Answerer recovery briefing

As of 2026-11-07. Product-owner perspective for the pilot implementation loop.
Application code is read-only for this role. Write decisions only under `.scratch/pilot-roadmap/answers/`.
Answer Implementor questions through the Orca coordinator. Escalate paid authority, credentials, actual human acceptance, and explicitly human-gated decisions.
Favor complete local workflows and small owner interfaces. Do not remove requirements to accommodate missing access or narrow existing code.

## Product destination and source authority

The platform joins market/brand intelligence, creator/campaign decisions, and measurement/learning over shared governed evidence.
Start with Korean and Japanese beauty, using one multilingual core with market-specific extensions.
Help marketers investigate signals, compare creators, plan campaigns, and reuse attributable learning.
Actual outcomes, rule-based attribution, and defensible causal estimation remain later goals. Attribution does not establish incremental effect.
Creator outreach, content publishing, media buying, and external campaign activation are outside the product boundary.

Accepted requirements and ADRs govern behavior. The roadmap and target architecture are proposed implementation contracts, not installed features or successor ADRs.
The r2 design is already approved. That approval establishes neither rendered UI correctness nor live readiness or human usefulness.
Preserve glossary distinctions: reference, observation, assertion/interpretation, task, publication, recommendation, and human decision are separate records of authority.

## Local pilot scope and constraints

- Deliver a campaign-first, single-workspace loopback application with EN/KO UI and chat, question-scoped retrieval, automated work, monitoring history, interactive graph, spending controls, inbox, and email.
- Retain modular Python, PostgreSQL, local payload storage, owner-specific SQL, and public cross-owner ports. No hosted tenancy, broker, graph database, microservices, or framework replacement is needed.
- Keep the proposed plain ES-module client with no build step. Node state tests and actual human browser checkpoints cover interaction while browser automation remains declined.
- Continuous operation means finite, fair runtime ticks with restart recovery, per-task/per-topic fencing, health, and bounded expiry/reconciliation maintenance.
- One validated configuration names capabilities, secret environment-variable references, finite limits, retention, thresholds, models, and cost settings. Cost controls and recurring activations require explicit recorded operator actions.
- Current `.env` availability is supplied context: Bright Data and TikTok credentials only. No model API, X API, or SMTP credentials exist. A key is neither source-use permission nor paid-call authorization.
- Build missing capabilities with simulated external I/O and real PostgreSQL. Keep capability-specific live/human checks visibly blocked until their actual prerequisites exist.
- Engagement/semantic-shift monitoring, progressive acquisition, one supplementary detail route, and email stay required pilot work. Missing readiness cannot reclassify them as optional later features.
- S01 establishes a complete time-stable baseline first. S06 supplies interpretations for discovered posts; S07 must retrieve relevant support beyond the newest small publication slice.
- S05 probes precede premise-dependent readiness claims. S08 and S25 require actual early marketer/browser evidence; S31–S34 record independent capability readiness; S35 records actual release acceptance and blocked journeys.
- Evaluated retrieval depth, richer research/synthesis, hosted operation, multimodal ontology, portfolios, actual outcomes, and causal methods remain explicit later work in S36–S45.

## Non-negotiable behavior

1. Campaigns start from a marketer brief. Visible, versioned executable interpretations preserve human requirements, exclusions, and unknown handling.
2. Rank only permitted published KB candidates. Stable platform identity plus one ingested supporting observation is enough for eligibility; incomplete profiles remain eligible with explicit unknowns. Handles and URLs alone are discovery seeds.
3. Save the supported ranked shortlist automatically, including empty/thin results, with producer, exact brief/profile/method, order, reasons, gaps, and support. Human curation is separate and optional.
4. Save before automatic bounded coverage discovery admission. Notify after usable publication and offer explicit regeneration; completion never changes an existing shortlist.
5. Assistant reads need no acquisition approval. Every assistant-origin acquisition needs actual approval of one exact immutable human-scoped proposal and authorizes at most one logical task. Approved scope may exceed scheduled keywords.
6. Collection, ingestion, publication, and completion are distinct. Raw/pending fetch results cannot answer questions. Only later explicit queries use newly published support.
7. Monitoring topics and scheduled keywords are independent. X detection uses bounded recent evidence without full ingestion of every post. Investigation uses existing KB only, with no external search or automatic campaign creation.
8. Quantitative and semantic methods retain explicit windows/baselines, method versions, actual inputs, sampling/measurement limits, and uncertainty. Missing or incomparable evidence cannot become zero activity or a change claim.
9. Selective monitoring promotion uses normal ingestion/publication and inherits original provenance, retention, withdrawal, and expiry. Every source-dependent copy, graph detail, chart, answer, and result honors current policy.
10. Register at most 10 scheduled keywords. Initial configurable allowance is 50 unique eligible new posts total per accounting day across them. Refreshes/duplicates do not consume new-post admission; neither number promises throughput or cost.
11. Progressive acquisition prioritizes recency, engagement, and trend evidence where supported, selects valuable supplementary fields/routes, avoids unnecessary work, and stops at permission, capability, value, or resource bounds.
12. Acquisition approval, recurring authority, source permission, resource/daily-post limits, monetary admission, and value stopping are independent server-side gates across browser, CLI, and tools.
13. Actual spend, bounded in-flight commitments, forecasts, and unknown charges remain separate. Enforce configured metered ceilings jointly across workers. Meter failure blocks controlled work; forecasts cannot imply an enforced monetary ceiling.
14. Exact retries preserve one logical effect; changed inputs conflict. Lost paid responses retain liability and cannot trigger blind reissue. Billing reconciliation, response recovery, and meter recovery are different operations.
15. Graph and lineage expose governed evidence, observed/derived/human distinctions, transformations, failures, and usable publications. Never expose secrets or unrestricted provider payloads.
16. Email is a required source-free notification channel with governed links, separate inbox attention and transport state, and durable delivery identity. Ambiguous acceptance cannot cause an automatic duplicate send.
17. Preserve loopback Host/Origin/CSRF protection, bounded escaped inputs, trusted server actors, immutable histories, and current-policy checks. Client display expiry/revalidation must withhold values when revalidation fails.
18. Preserve proposed measurement plans and attributable human notes. Technical checks, fixtures, review packets, translations, and model judgments cannot manufacture human review, verified facts, campaign outcomes, or sales lift.

## Accepted ADR constraints

| ADRs | Binding constraint |
| --- | --- |
| 0001–0002 | Ingestion owns canonical evidence; knowledge and decisions have separate owners. Pin historical membership while applying current policy to every use. |
| 0003, 0010 | Automatic shortlist persistence needs no human approval. Save before discovery admission; explicit regeneration creates a successor. |
| 0004, 0019–0022 | Recent X has its own bounded evidence owner. Quantitative history is source-free; semantic outputs are provisional; KB context and promotion preserve exact dependencies and lifecycle. |
| 0005–0007 | One PostgreSQL ownership session fences local effects, with no transaction across I/O. Cost admission precedes dispatch; final accounting and meter recovery remain separate. |
| 0008–0009 | Generated criteria are additive exact-brief revisions. Ranking is a constrained permutation of eligible candidates with supported criterion judgments, not arbitrary factual prose. |
| 0011–0012 | Stable timezone/day accounting survives edits and restarts. Unique eligible new-post admission commits atomically with canonical effects. No implicit missed-day backfill. |
| 0013–0016 | Original captures determine freshness. Discovery/billing identities and explicit live-schedule authority persist. Supplementation stays within exact parent scope, target, and remaining limits. |
| 0017–0018 | Pilot answers select exact published findings with full actual-input dependencies, including unselected inputs. Human supplies executable enrichment scope. No inferred research scope or fluent factual synthesis. |
| 0023 | One explicitly activated topic revision, one official recent-search page of at most ten posts per window. Pagination/counts need successor authority; lost responses do not authorize another request. |

Flag material conflicts before changing a contract. W02 affects 0019/0023; richer synthesis/scope affects 0017/0018. Neither design approval nor a planning default silently amends an accepted ADR.

## Plan-start decision positions

| ID | Position | Reason and implementation constraints |
| --- | --- | --- |
| U1 | ESCALATE | Actual paid authority, commercial bounds, accounts, and credentials require the human. Exact question: "Do you authorize the smallest useful S05 live probes and S08 discovery corpus, and what per-capability call/window/post caps, one total spending ceiling with currency/accounting period, approved source uses, and accounts may we use? Please provide model, X, and mailbox credentials through the secret configuration, and confirm whether existing Bright Data/TikTok credentials may be used." No calls or sends until the specific capability is authorized. |
| W02 | ESCALATE | Recommend the default yes to all three, but S19 explicitly gates enablement on accepted W02 and the decision file requires actual human direction. Exact question: "May new live-X method versions use response receipt time as an upper bound on capture/metric measurement, treat an unsaturated single page as complete only for the provider's literal-query results with market coverage unknown, and allow saturated windows only lower-bound threshold crossings while saturated baselines/non-crossings stay not assessable?" Draft/test disabled versions and projections now; preserve stored coverage and v1 history. |
| U3 | ADOPT DEFAULT | Choose shorter configured cadence plus explicit saturated lower-bound display, retaining one page and finite cost limits. This adds no recurring paid authority. Revisit with the actual S05 X evidence; counts or pagination require a successor ADR, more authority, and the extra spec before S32. |
| U4 | ADOPT DEFAULT | Task-integrate Bright Data profile/post detail fields because it reuses the selected route without inventing tiktok-web permission. Keep tiktok-web unavailable. Exact field capability, native target, parent scope, and live acceptance remain required. |
| U5 | ADOPT DEFAULT | Preserve the existing browser-test decline, including headless tests in CI or by agents. Use Node state tests and human S25/S35 browser evidence. New browser permission must come from the human. |
| U6 | ADOPT DEFAULT | Prepare only the disabled W01 candidate under non-binding yes assumptions for human-reviewed draft scope and independently validated synthesis. Pilot ADR 0017/0018 remain binding; S38 evidence and actual W01/successor acceptance gate S39 enablement. |
| U7 | ADOPT DEFAULT | One configured recipient via operator-mailbox SMTP submission is sufficient for local end-to-end email. If the operator supplies only an HTTP email account, keep the same delivery identity contract. Missing mailbox credentials/activation and actual receipt verification remain U1/S34 prerequisites. |

The coordinator's tracker records W02's recommended default as in force. This briefing flags the narrower S19 enablement gate, not a new build blocker or a rejection of the default.
No validation row passes merely because it records a blocked outcome. Preserve per-capability blocked states and required human evidence without blocking independent build work.

## Briefing verification

All seven decision positions are present, and every local Markdown link resolves. Only this briefing was written by the Answerer.
`uv run --locked python tools/check.py` passed lint, documentation links, physical ERD coverage, and instruction-symlink checks.
The command then exited 1 because test PostgreSQL was unavailable. Pytest did not run; no complete baseline or application-behavior pass is claimed.

## Recovery references

- [Proposal](../../../POPOSAL.md), [core flows](../../../FR.md), [operational requirements](../../../docs/functional-requirements.md), and [glossary](../../../GLOSSARY.md).
- [Documentation index](../../../docs/README.md), [public-operation/acceptance contract](../../../docs/implementation-spec.md), and [accepted ADRs](../../../docs/adr/).
- [Roadmap index](../../../implementation-roadmap/README.md), [sequence and decisions](../../../implementation-roadmap/implementation-sequence.md), [decision map](../../../implementation-roadmap/decisions/000-product-map.md), [W01](../../../implementation-roadmap/decisions/001-richer-agent-boundary.md), and [W02](../../../implementation-roadmap/decisions/002-x-metric-measurement-time.md).
- [Target architecture](../../../implementation-roadmap/architecture-target.md), [gap analysis](../../../implementation-roadmap/gap-analysis.md), and [coordinator-owned execution state](../orchestration-state.md).
