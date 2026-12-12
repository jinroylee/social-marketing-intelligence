# S14 plan notes (Implementor)

Goal: write the S14 contract for exact enrichment scope review (A1) and governed agent tools, against `3f8d5ea` (S13 and S10 installed). The contract is `contracts/S14-contract.md`. These notes give my reasoning, the design options and the owner questions. They are not for the review side.

## Lessons applied

- IMPLEM-014 and catalog C4.7: I ran `git grep` on `tests/` for the legacy routes, the API route set, views modules and the navigation registry before the plan gate. Each hit is one Risk flags line, and S14-Q5 asks for all edits in one question.
- IMPLEM-011 and catalog C5.6: A1 has one display schema `RESEARCH_DISPLAY` and one total display function from the start (AC14, E45, E46). This is the S13 round-3 method, not a site list.
- IMPLEM-020 and catalog C2.10: every A1 read registers through the S12 reply budget; E18–E21 size the worst input in U+0001 text. The tool results get one byte cap (E22, S14-Q6).
- IMPLEM-015 and catalog C3.7: E28–E30 tamper the stored proposal scope, the journey body and the approval row; the reads must answer 200 with unreadable values.
- IMPLEM-021 and catalog C5.5: the gap rule exists in `AssistantEnrichment._gap`; AR3 and AC1 call it (E44). AR2 and AR4 take task status from `AcquisitionTasks.status`, the TR2 owner (E53, IMPLEM-023).
- IMPLEM-022 and catalog C8: E55 and E56 require the real producers for every fixture and an emitter line for every projected key.
- IMPLEM-010 and catalog C6.3: the parsers validate before any owner call; E50 asserts byte-identical rows after each refusal.
- IMPLEM-023: one owner view per body (E53).
- Catalog C6.8 (S13-R4-C1): AR5 composes `compose_governed` with the owner request time (E54).

## Design reasoning

1. **No DDL.** Each command already has an owner idempotency key: the journey `request_id`, the proposal `request_id`, the approval `request_id`, the task `request_id` and the shortlist `request_id`. The spec allows an adapter receipt table only when an owner receipt cannot represent interrupted composition. The one interrupted composition (journey claim, then proposal save) already recovers through `find_proposal`. So the contract adds no table. This keeps the table count (93) and avoids a migration.
2. **Split approve and submit.** `AssistantEnrichment.approve` now does both in one call, and the legacy route does both. The spec asks for separate acknowledgments and approved-but-unsubmitted recovery. The only product caller is the retired legacy route, so I change `approve` to approval only and add `submit` (AC1). The task owner already enforces one task per approval.
3. **A1 addresses.** S13 kept the `/tasks` addresses and served a client shell there. I use the same method: `/proposals`, `/proposals/{id}`, `/knowledge/answers/{id}/enrichment/new` and `/assistant-enrichments/{id}` serve the A1 shell. Then the T1 proposal link, the navigation entry and `tests/client/tasks.test.mjs:232` need no change. Only the POST form routes retire.
4. **Governed partition.** The scope, approval and task facts are source-free (human input, IDs, codes, limits). The answer findings are source values. If one read held both, a support withdrawal would withhold the scope too, and a human could not approve a `published_support_unavailable` gap. So AR2 and AR4 are source-free, and AR5 (the `scope_review` inspector) holds the governed answer evidence. A06 uses AR5.
5. **Human-supplied scope for an agent.** The server cannot prove that a human typed a scope that an agent sends. The minimal enforceable rule is a trusted `ToolContext.supplied_scope`: trusted code (today the test or CLI host; later the S15 conversation owner) records the scope that the requester entered, and the tool accepts only exact equality. A scope that differs in one code point is agent-drafted and is refused. This needs no new table and matches ADR 0018. The C1 rows test exact equality (no normalization), because a normalized match would let an agent change the scope.
6. **Tool request identity.** A tool `request_id` is a UUID, and the owner request identity is `tool:<tool>:<uuid>`. Thus the same client ID in two tools is two commands, and the owner bound of 200 characters holds.
7. **Tool errors.** The tool boundary has a closed `code` list and passes the owner code as `reason`. One `except Exception` boundary after the owner call makes every exception kind (database, OSError, TypeError) `unavailable` (IMPLEM-011, C6.4).

## Options I did not choose

- An MCP stdio server or a `/api/v1/tools/{name}` route. Both add a transport and an authentication surface that the local pilot does not have (the API uses CSRF for a browser). The S13 route-set test also asserts that no `/api/v1` pattern holds `tool`. I recommend the in-process adapter with MCP-shaped descriptors and results (S14-Q1).
- A table of human-entered scope drafts that the agent references by ID. It needs DDL and a second UI action, and it only moves the trust to another row (S14-Q2 option b).
- Keep `/proposals/{id}` as an English HTML page. The spec asks to retire the legacy form views that A1 replaces.

## Questions for the product owner

**S14-Q1 — Tool transport.** FR.md:49 says "internal endpoints or MCP-compatible tools".
- (a) In-process `AgentTools` adapter with MCP-shaped descriptors (`name`, `description`, `inputSchema`) and results (`isError`, `structuredContent`); no network or stdio transport in S14. **Recommended.** Smallest authority surface; S14-A05 calls the adapter directly.
- (b) (a) plus a stdio JSON-RPC entry point (`tools/list`, `tools/call`) started by a trusted CLI that names the agent actor.
- (c) (a) plus `POST /api/v1/tools/{name}`. This needs an agent credential that the local pilot does not have, and it changes the S13 "no tool route" test.

**S14-Q2 — How the server knows that the human supplied the scope.**
- (a) Trusted `ToolContext.supplied_scope`; the tool accepts only exact equality (AC12). **Recommended.**
- (b) A new table of human scope drafts saved through a protected A1 action; the tool names a draft ID. Needs DDL.
- (c) The tool accepts no scope fields at all; it only reopens journeys that the human saved through AC1. Then `enrichment.propose` is a read, and S14-A05 "agent-drafted scope" is refused by the schema.

**S14-Q3 — Which legacy routes A1 replaces.**
- (a) A1 serves the shell at `/proposals`, `/proposals/{id}`, `/knowledge/answers/{id}/enrichment/new`, `/assistant-enrichments/{id}`. Retire the three POST approval/save form routes and their views. Keep `GET /proposals/new` and `POST /proposals` (supplied operator proposals with live route and profile supplement) as the legacy English form; it redirects to the A1 shell. **Recommended.**
- (b) Also move supplied-proposal creation into A1 (a fourth command with profile supplement fields). Larger diff; more test edits.
- (c) Retire only the assistant journey routes and keep `/proposals/{id}` HTML review.

**S14-Q4 — What `campaign.recommend` wraps.** The spec says "wraps only the installed CampaignStore.recommend operation". FR.md:3 says insufficient coverage queues discovery automatically.
- (a) `CampaignRecommendations.recommend_with_disposition` (deterministic, not ranked): it calls `CampaignStore.recommend`, then admits the coverage need once, as S12 R5 does. **Recommended.** The shortlist then has its discovery disposition, as every other generated shortlist.
- (b) `CampaignStore.recommend` only. The shortlist has the disposition `not_recorded` until a human R5 or `admit` call.
- Both never call `regenerate`, and both use the context agent as the automation actor, which needs the operator campaign role.

**S14-Q5 — Existing test edits (one approval for the list in Risk flags).** The edits are: the S13 route-set test gets an `S14_ROUTES` set; the HTTP tests of the retired POST routes call AC1–AC3 and assert AR JSON fields in place of HTML text; `tests/test_source_capability_docs.py` reads the route description from the A1 catalog in place of `proposal_views.detail`. Rule proposed, as S13-Q3: only the route calls and the text source change; the owner assertions stay; one parity test for each retired page.
- (a) Approve the list as written. **Recommended.**
- (b) Approve with changes (name them).

**S14-Q6 — Tool result size.** Tool results that carry source values (`knowledge.read`, `graph.read`) can be large.
- (a) One cap of 1,048,576 encoded bytes; a larger result is `tool_result_too_large` with no partial data. **Recommended.** Simple and total; agents can narrow the query.
- (b) Apply the S12 reply budget per tool (capped lists with counts). More code; better agent use.

**S14-Q7 — Synthetic visibility in A1.** S12 commands always pass `include_synthetic=False`. The assistant journey and its tests depend on explicit synthetic visibility, and S13-PC-F1 recorded the missing synthetic control as a known issue.
- (a) AC1 payload and AR4/AR5 accept an explicit boolean `include_synthetic`/`synthetic` (default false), as the legacy form did. Agent tools always pass false. **Recommended.**
- (b) A1 always uses false; tests use non-synthetic fixtures.

**S14-Q8 — Old revision after a successor.** When a human saves a successor revision, the old revision stays saved and has no approval.
- (a) Both revisions stay approvable; each approval admits at most one task; A1 shows the newest revision first. **Recommended.** No new state or DDL; matches "a separate revision and a separate approval" in ADR 0018.
- (b) A successor makes the old revision not approvable (`proposal_superseded`). Needs a successor link (DDL) or a journey-wide rule.

**S14-Q9 — Lane.** Full lane: public /api/v1 change (8 routes), legacy route retirement, protected `AGENTS.md` and existing-test edits. **Recommended: full.**

## Counts (plan task)

- Acceptance criteria: 15 (AC1–AC15).
- Edge-case rows: 63 (E01–E63); C7 not applicable.
- Questions: 9 (S14-Q1 to S14-Q9).

## Gap merge

Inputs: `reviews/S14-contract-gaps.md` (8 gaps, AC list), `reviews/S14-constraints.md` (copied into this tree), the DECISION and RULE lines of `answers/S14-g1-ans-decisions.md`. Head `05a70b3`; no product, test or docs file changed since `e3a1c62`. The lessons and the catalog in the control checkout are unchanged since the plan task (same line counts and `updated` dates).

Lessons applied in this merge: IMPLEM-014 (a new existing-test edit from S14-G4 goes into Risk flags), IMPLEM-021 (G5 uses the installed `smi_campaigns.reads.request_records`; G8 uses the installed `CampaignRecommendations.admit`), IMPLEM-015 (E72 tampers each new G1 field), IMPLEM-022 (E71 uses the real manifest producer; the 101-reference case is a SQL tamper control because the owner refuses more than 100 items).

### Decision merge

| Decision | Contract change | Rows |
|---|---|---|
| S14-G1 | AC2: AR2 adds `references` (capped list, at most 100), `profile_supplement`, `supplementation_policy`, `selection_policy`, `discovery_policy`, `capability`, each projected to its known keys. AC14: parity covers these fields; display leaves added. | E17 changed; E18 changed; E71, E72 new |
| S14-G2 | E10 compares AR3 with the union of all AR1 pages. | E10 changed |
| S14-G3 | AC1 payload: five required keys and optional `include_synthetic` (omitted = false). | E70 new |
| S14-G4 | Definition "saved synthetic choice". AC1: `read`, `approve`, `submit` take no synthetic argument; `propose` stores it. AC3/AC4: AR4 and AR5 have no synthetic key. AC5: AC2/AC3 refuse a synthetic key. AC6: recovery holds for a synthetic journey. AC11: tools refuse a synthetic journey (`refused`, `synthetic_evidence_excluded`). AC10: `include_synthetic` is not a tool argument. | E64, E65 new |
| S14-G5 | Definition "tool request identity" binds the target. AC11: `campaign.recommend` checks `request_records` first (`tool_request_conflict`). | E69 new |
| S14-G6 | Definition "tool name bound" (128 characters, `tool_not_found`, no name). Tool result `tool` is null for every name outside `TOOLS` and `HUMAN_ONLY`. AC10 check order. | E66 new |
| S14-G7 | AC11: `knowledge.search` receipt status `read` on each call; a repeat gives the same `result_id`. | E67 new |
| S14-G8 | AC11: `campaign.recommend` maps to `recommend_with_disposition`; on a replay with `not_recorded` it calls `admit` one time; an exception gives `not_recorded`. Receipt status `generated` or `duplicate` plus `disposition`. | E68 new |

Not-testable ACs of the gap list: AC2 and AC14 (G1), AC3, AC5 and AC6 (G4), AC10 and AC13 (G6), AC11 (G7, G8) now each name the exact field, input and result.

AR3 keeps an explicit `synthetic` query key (default false). It reads the answer, not a saved journey, so S14-G4 does not apply to it; S14-Q7 allows an explicit boolean that defaults to no. Each journey item in AR3 uses its own saved choice. I see no conflict between decisions.

[S14-Q5] stays open in the contract header and in Risk flags, with its rule text.

### Code check at the current head (statements changed)

1. `CampaignStore.recommend` returns `status` `generated` for a new revision (`src/smi_campaigns/store.py`), not `saved`. AC11 now says `generated`.
2. A removed manifest makes `OfflineRoute.snapshot` raise `invalid_offline_route` (`src/smi_tasks/contracts.py:126-127`), not `proposal_input_changed`. AC6 and E57 now separate the removed manifest (503 `configuration_required`, reason `invalid_offline_route`) from the changed manifest (409 `proposal_input_changed`). `invalid_offline_route` is added to the `configuration_required` reasons, and the reason map now states its order (listed codes first, then the `not_found` and `invalid_` prefixes).
3. An empty or whitespace-only query fails `EnrichmentProposal.validate` with `invalid_enrichment_proposal` before `keyword_scope` (`src/smi_tasks/contracts.py:202-206`). E07 is corrected. E13 now gives the exact code for each of its three inputs.
4. A journey proposal reads the requester before `require_approver` (`AssistantEnrichment._answer`). AC7 and E58 now give `answer_requester_required` for a non-requester and `proposal_human_approval_required` for a requester who is not a configured approver.
5. A fixture manifest has at most 100 items (`OfflineRoute.snapshot`). E71 uses 100 references; the 101-reference case moved to the E72 tamper control.
6. No public owner port finds an approval or a task by a request ID of another command kind, so the plan rule "an ID that another A1 command holds is `a1_request_conflict`" cannot be implemented through public owners. The contract now gives each A1 command the owner identity `a1:<command>:<request_id>` (as the tools do) and removes `a1_request_conflict`. A changed body or target keeps the owner conflict reason.
7. `list_proposals` has `LIMIT 100` and no cursor, and `read_proposal` decodes stored JSON in the driver. AR1 and the tamper rows need new owner reads: `proposal_page` (with the new owner code `invalid_proposal_cursor`) and `proposal_view`. `AssistantEnrichment.context` has `LIMIT 100` and no count; it gets `limit` and `journey_count`. AR2 needs `find_journey`. Interfaces touched lists them; `a1_value_unreadable` now belongs to `smi_tasks`.
8. `reply.command` takes the refusal reason of the admission check; the contract now says reason null.
9. The tool argument rule now also refuses U+0000 and lone surrogates (E34 already expected it; AC10 did not say it).

### Counts (after the merge)

- Acceptance criteria: 15 (AC1–AC15).
- Edge-case rows: 72 (E01–E72); C7 not applicable.
- Open owner question: [S14-Q5] (decided at implementation start). No new question.
