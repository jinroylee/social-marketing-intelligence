# Product documentation

Start with the [complete user and operator guide](user-guide.md). It gives the setup, every implemented workflow, the exact steps to run and recover each workflow, the IDs and the technical path behind each action. The root [README](../README.md) gives a short quickstart. Read the [architecture](architecture.md) for the current system. Read the [requirements](functional-requirements.md) for the accepted behavior. Read the [roadmap](roadmap.md) for live and human readiness and for the larger product destination. The [glossary](../GLOSSARY.md) defines the shared domain language, which includes the marketing terms that this documentation uses.

## Current system and target

| Document | Purpose |
| --- | --- |
| [User and operator guide](user-guide.md) | Numbered end-to-end manual, feature coverage matrix, environment and startup, offline smoke walkthrough, explicit workers, configuration, recovery and troubleshooting |
| [Architecture](architecture.md) | Runtime, module ownership, end-to-end data flow, and the boundaries of authority and failure |
| [Data model](data-model.md) | Physical tables and ERDs, table dictionary, sample lineage and a conceptual domain that is marked separately |
| [Functional requirements](functional-requirements.md) | A/B/C workflows, and the requirements for acquisition, spending and the explorer, with current coverage |
| [Interface and acceptance contract](implementation-spec.md) | Shared semantics of operations, invariants and the T01–T30 acceptance obligations |
| [Roadmap and readiness](roadmap.md) | Human and live validation that is not complete, and the long-term goals that the project keeps |
| [Implementation roadmap](../implementation-roadmap/README.md) | A proposed build order of 45 specs that are not implemented. It goes from the installed system to the approved product and lists the open decisions |
| [Product proposal](../POPOSAL.md) / [core flows](../FR.md) | Product thesis, multilingual ontology, measurement goals and short target workflows |

## Implemented contracts

| Owner / workflow | Contract |
| --- | --- |
| Frozen import and exact source support | [Evidence sets](evidence-sets.md) |
| Catalog, interpretations, publication, queries, answers, saved conversations and graph | [Shared knowledge](knowledge.md) |
| Campaign briefs, model criteria, comparisons of creators, shortlists, coverage and regeneration. A campaign brief is the input record that a marketer writes to start campaign planning. A creator is a person or group that makes social media content | [Campaigns](campaigns.md) |
| Proposal approval, tasks, schedules, recovery, completion and lineage | [Tasks](tasks.md) |
| Inbox, read state and the email channel | [Inbox and email channel](local-review.md#inbox-and-email-channel-n1) |
| Usage, forecasts, admission, reconciliation and meter recovery | [Costs](costs.md) |
| Snapshot investigations, recent X, alerts, context, promotion and polling | [Monitoring](monitoring.md) |
| Proposed measurement (plans that describe how to measure the result of a campaign) and human learning | [Planning](planning.md) |
| Browser routes, protected forms and configuration | [Local review](local-review.md) |
| Source capability, provenance and live prerequisites | [Source integrations](source-integrations.md) |
| Human review rules and exact operational packets | [Evaluation](evaluation.md) |
| Human client review | [S25/S35 browser and language checklist](client-review-checklist.md). It is not an automated acceptance record |
| Local and CI checks | [Development](development.md) |

## Design decisions

[ADRs](adr/) keep the durable rationale, the alternatives and the consequences of each decision. They cover these decisions:

- [evidence ownership](adr/0001-canonical-evidence-ownership.md)
- [pinned support and current policy](adr/0002-pinned-support-current-policy.md)
- [automatic saves](adr/0003-automatic-shortlist-persistence.md)
- [lightweight monitoring](adr/0004-lightweight-monitoring-evidence.md)
- ownership of tasks and sessions
- spending
- constrained model outputs
- stable schedule accounting
- uncertainty of source responses
- explicit enrichment scope
- inheritance of the monitoring lifecycle
- [graph layout and client state](adr/0025-graph-layout-and-client-state.md)
- [operator scope selection and tolerant spending reads](adr/0026-operator-scope-selection-and-tolerant-spending-reads.md)
- [P1 packet preview without browser review records](adr/0027-p1-packet-preview-without-browser-review-records.md)
- [finite acquisition plans](adr/0028-finite-acquisition-plans.md)
- [jointly coded semantic shift](adr/0029-jointly-coded-semantic-shift.md)
- [source-free external notifications](adr/0030-source-free-external-notifications.md) (proposed)

For a specific decision, follow the links from the related feature contract.

## Agent workflow and maintenance

Before you change the domain or an interface, use the [domain documentation rules](agents/domain.md). Use the [local issue workflow](agents/issue-tracker.md) for active tickets. Use the [configured labels](agents/triage-labels.md) for triage roles.

Keep one authoritative description of each contract. Obey these rules:

- If responsibilities or deployment change, update the architecture.
- If the schema changes, update the physical ERDs and the dictionary.
- If an interface or an invariant changes, update the owner contracts.
- Label accepted future design separately from installed software and from live or human validation.
- Keep durable trade-offs in ADRs. Use Git for the chronology of code and design.

Temporary implementation notes can stay in `.scratch/` while they are useful. You do not have to keep completed plans, duplicate ticket drafts or session histories. Keep real work that is not complete in the roadmap. Raw source evidence and verification evidence stay subject to their own retention policy.
