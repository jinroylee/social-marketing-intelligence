# S28 plan notes

Role: implementor. Base read: `c77ffe89`. No product code, test or tool changed in this task. No test ran.

## Goal and smallest change

A plan step collects one named kind of Bright Data detail for one approved profile. The smallest change keeps the S27 plan as it is and adds one route, two values of the policy field, one collector, one mapper and one nullable column.

S28 adds: 1 capability entry, 1 column, 1 changed CHECK, 1 key in each TR2 step. S28 adds no route, screen, table, client module, client reducer, configuration key, reason code or stop class. It retires no page, route or form, so parity rows are not mandatory and the contract has none.

## Facts from the code that shaped the design

1. The runner gives each collector call the limits `RunLimits(remaining requests, 1, 1, remaining bytes)` (`src/smi_ingestion/runner.py`, method `resume`). So `limits.max_records` is always 1 in a step. One response with 10 posts is one observation and uses one of `records_used`. The record bound of the posts step must come from the task limits and `records_used` of the run. If the step used `limits.max_records`, it would always ask for one post.
2. With the default limits (`max_records` 10), the broad step uses one record, so the posts step asks for 9 posts. Ten posts need `max_records` 11 or more (E22).
3. The CHECK `cost_route_controls_max_units_check` allows 10 units only for `x-recent-search`. The detail route needs this DDL change as well as the Python check.
4. The direct adapter `brightdata-tiktok` cannot be the plan step as it is. It makes up to 24 HTTP requests, polls snapshots, has no strict byte bound and has no cost admission.
5. The proposal pins the policy. `submit_approved` does not compare it with the present operator policy (E12). This is installed behaviour.
6. `IngestedEvidence.select_run` accepts an observation that has metrics and no field. A profile detail member with four metrics can publish.
7. The receipt of 2026-10-12 shows the provider names of both datasets. It is one receipt for one account, before the S05 probe. In that receipt `share_count` was absent for one post of ten, so partial support is normal.
8. The interpretation of a member with no caption is not proved by an installed test for this shape. E134 checks it first during the implementation.

## Questions

Each question has the options that I see and my recommendation. The contract holds the recommendation.

**S28-Q1 — Step position and parent scope.**
(a) One detail step in position 2. The policy field picks one kind for each task. (b) A third step, so one task collects the profile and the posts. (c) One step that makes two paid requests.
Recommendation: (a). It agrees with "one supplementary observation per step" and with the S27 tables. (b) changes the CHECK on `number`, the read rules and the request limits. (c) breaks the rule of one request for each step. Cost of (a): follower count and posts for one creator need two tasks, and each task pays for its broad request.

**S28-Q2 — Capability entry and digest.**
(a) A new entry `brightdata-tiktok-detail`. (b) Change the entry `brightdata-tiktok` to `task_supplementation`. (c) Extend `brightdata-tiktok-profile`.
Recommendation: (a). The 11 digests stay, and the entry says what the plan step does. With (b), the entry would claim limits (6 paid requests, 24 HTTP requests) that a step does not have. With (c), the digest and the meaning of the nickname route change.

**S28-Q3 — Field set (provisional).**
(a) Four profile metrics; post ID, author, address, time and five counts. (b) Only the follower count for the profile. (c) Also captions, biographies and nicknames.
Recommendation: (a). One paid response has the four metrics, and the installed mapper defines them. (c) adds text to the knowledge base that the spec does not name. The S05 row confirms or changes this set.

**S28-Q4 — Subject identity.**
(a) A post needs the approved native ID in `profile_id` or `author_id`, and the profile URL or permalink must agree. (b) A permalink with the approved handle is sufficient when the author ID is absent, as in the direct adapter.
Recommendation: (a). A handle can change its owner, and ADR 0016 says that a handle gives no identity.

**S28-Q5 — Capture time.**
(a) Capture and measurement time are unknown; the retrieval time is in the coverage. (b) The retrieval clock is the capture time, as in the direct adapter.
Recommendation: (a). It is the rule of the keyword and nickname routes, and a cached provider result cannot look fresh. Cost: freshness is always `unknown` for this route.

**S28-Q6 — Post history window.**
(a) The posts that the provider returns, at most the record bound, with no filter by the broad publication window. (b) Map only the posts inside that window.
Recommendation: (a). The broad window limits the query. The human approves the detail kind for one profile. (b) makes most paid rows unusable. No document claims that the window is complete or in time order.

**S28-Q7 — Bounds and charge.**
(a) One unit for each requested record: 1 for the profile, up to 10 for the posts; the binding holds 10. (b) One unit for each request. (c) Ten units for each detail request.
Recommendation: (a). The unit of the scope is `declared-record-bound`. (b) declares too little for ten posts. (c) reserves ten units for one profile record. The number 10 is the installed `_MAX_POSTS`.

**S28-Q8 — HTTP 202.**
(a) Stop with `provider_pending_unresumed`, no poll. (b) Poll the snapshot with the installed limits.
Recommendation: (a). It is the installed rule of the nickname step. (b) needs a stored handle, a wait state and more requests. Cost: a paid response can be lost when the provider answers late.

**S28-Q9 — Match with retained support.**
(a) One observed metric of the kind for the exact identity is a match, and each match stops the step. (b) Each requested name must be observed. (c) A stale or unknown match permits a new request.
Recommendation: (a). With (b), one absent `share_count` causes a new payment in each task. (c) is a refresh rule, and S27-Q5 decided against it for the detail step. Cost: a task cannot collect a second follower count for a creator. If the product needs a history of follower counts, a later ticket must add a refresh rule.

**S28-Q10 — Runtime permission.**
(a) Use the permission of `brightdata_profile`. (b) Add a route `brightdata_detail` with its own permission.
Recommendation: (a). Three separate actions stay necessary: the operator sets the policy version and field, the operator binds the detail cost route, and a human approves the proposal. (b) is stricter: a permission that was given for nicknames cannot cover posts. It changes the readiness key set and its pins (`tests/test_source_capabilities_api.py:222,229`, `tests/test_pilot_configuration.py`, `tests/fixtures/s29/base-configuration.json`). Choose (b) if the source-use permission is given for each dataset.

**S28-Q11 — Policy shape.**
(a) Keep the six keys and accept two more field values with their own version. (b) A new policy type with a record bound.
Recommendation: (a). Old digests and schedules do not change, and the closed readers of the policy keep their key set.

**S28-Q12 — Storage and version.**
(a) One nullable JSON column for the field support; `broad-detail-plan-v1` stays. (b) A new table with one row for each name. (c) A new plan method version.
Recommendation: (a). The plan method does not change. An old detail result reads as `legacy_unrecorded`.

**S28-Q13 — Partial response.**
(a) Map the valid rows, and give each other row an unresolved reason. (b) Refuse the whole response when one row is wrong.
Recommendation: (a) for posts. A profile response has one row, so it is accepted or refused as a whole. A response above the record bound is refused as a whole, because it breaks the declared bound.

**S28-Q14 — Existing tests and protected files.**
Seven existing test entries (T1 to T7) and seven `AGENTS.md` files change. They need the approval of the product owner.
Options: (a) approve the list at the plan gate and the exact diff at sign-off; (b) approve each edit when it occurs. Recommendation: (a).

**S28-Q15 — A1 card and proposal form.**
(a) The A1 card shows the policy field and route with catalog texts, and the form names the kind and its record bound. (b) Keep the raw codes on A1.
Recommendation: (a). The human approves a paid request, so the card must say what it collects.

No SPEC CONFLICT was found.

## Interfaces of S02 to S29 that S28 uses

| Ticket | Interface | Use |
| --- | --- | --- |
| S02 | `PilotConfig` `[offline.supplementation]`, `[routes.brightdata_profile]`; `readiness()`; `SOURCE_CONTRACTS` | reads; the binding check picks the policy route |
| S09 | `smi_runtime` component `tasks` | runs the task; no change |
| S10 | `GET /api/v1/source-capabilities`, `/{route_id}`; the `/api/v1` envelope | one more entry |
| S11 | `capabilities.entries`, `entry`, `pin`, `BASELINE_DIGESTS`; `S02_ROUTES`, `source_facets`; `SelectionPolicy` | new entry and facets |
| S13 | TR2 `GET /tasks/{task_id}`; `tasks.mjs`; `TASK_DISPLAY`; `task.plan*`; tool `task.status` | one step key and its texts |
| S14 | AR2 proposal read; `POST …/approval`, `POST …/submission`; `research.field.*` | approval of the pinned policy; card texts |
| S15, S18 | `conversation.sourceField.*`, `graph.sourceField.*` | existing texts of the unavailable names |
| S16 | recorded route authority; `discovery.supplementationField.*`, `discovery.supplementationRoute.*` | two fields and one route |
| S17, S18 | `KnowledgeGraph`, author edge | reads the new nodes; no change |
| S26 | spending reads, reconciliation | show the new operation; no change |
| S27 | `AcquisitionPlan.prepare`, `execute_next`, `complete`, `evidence_not_saved`, `fail`, `read`, `check_steps`; `plans/codes.py`; `plans/store.py`; the three plan tables | extended |
| S29 | completion notification of the task | no change |

Older owners: `BrightDataTransport`, `UsageAccounting.configure_route`, `route_control`, `DeferredProviderOperationAdapter`, `IngestedEvidence`, `KnowledgePublications`, `KnowledgeQueries`. Settings table: `cost_route_controls`. No inspector kind changes.

## Lessons applied

- IMPLEM-014 and C4.7: each count, set and text was searched in `tests/` before the risk flags (T1 to T7 and the "stay unchanged" table).
- IMPLEM-015 and C3.7: E110 and E111 damage the new stored value.
- IMPLEM-016 and C6.5: old nickname results keep their rules; E101 and E102 separate the eras.
- IMPLEM-020: the byte, record and charge bounds have rows below, at and above the bound.
- IMPLEM-021 and IMPLEM-023: identity, number and time rules reuse the installed functions; the installed pairs live in one table in `plans/codes.py`.
- IMPLEM-022 and C8.6: literal expected values, and one recorded TR2 response feeds the client stub.
- Graph client lessons: no new reducer, timer, command or lease exists, so no model checker is planned. E126 covers the reload and the language change.

## Limits of this plan

- I read the S18 known issues, the S18 retro notes and the S20 constraints. I did not read the full S18 and S20 contracts again in this session. S28 changes none of their modules, except that the graph shows new nodes.
- The expected diff size is an estimate from the file list.
- The premises P1 to P6 need the S05 row. Live use also needs U1 and the final readiness record.

## Order of work after the plan gate

1. Policy, codes, capability entry (E1 to E17).
2. Transport, collector and mapper with recorded shapes (E20 to E54).
3. Cost binding and CHECK (E80 to E87).
4. Plan step, comparison, field support, migration (E60 to E78, E90 to E104).
5. TR2, readiness, facets, client texts (E110 to E127, E150 to E154).
6. Publication and readers, result rule (E130 to E141).
7. Documents and the edits T1 to T7 (E160 to E171).
