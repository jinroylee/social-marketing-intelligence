# S22 plan notes

Contract: `contracts/S22-contract.md`. First checked against `4a3df164`, and again against `d51020e7` for the gap merge. No code or test was changed. Each statement about an existing test comes from reading. The section "Gap merge" names the two probe runs.

## Inputs read

- Spec 22. AT §Shared contract and the M2 row of `architecture-target.md`. FR-C04, FR-C07, PROP-04, PROP-07 and UD-08 in `plan.json`, `traceability.md`, `POPOSAL.md` and `docs/functional-requirements.md`.
- S20 contract, S20 constraints and gap decisions, S21 contract and notes, S18 contract, S18 known issues, S18 retro notes, `answers/OWNER-2026-12-02-W02-acceptance.md`. The edge-case catalog and the lessons, from the control checkout.
- The context, promotion, recent, alert, semantic and knowledge query owners; the ingestion support reader; the campaign readers; the four English view modules; `app.py`; `monitoring_reads.py`; `conversation_reads.py`; the M1 client and its reducer; the tests that open the old pages.

## Lessons applied

- IMPLEM-011: facts with start and end events, a checker oracle for each rule, no-stuck and never-returns oracles, one row per read kind and status.
- IMPLEM-010, IMPLEM-020: the owner lock of each check and write; the saved request is compared before the current state.
- IMPLEM-014, IMPLEM-015: existing-test pins and document hits before the risk flags; one owner question for all of them.
- IMPLEM-008, IMPLEM-021: bounds on stored values; worst reply size; the installed owner rules are used again.
- IMPLEM-016, IMPLEM-019, IMPLEM-022, IMPLEM-023: row to assertion map, sibling clauses, one recorded real response, one predicate for one state.

## Facts that shaped the contract

1. The two owners already do the difficult work. Exact requests, limits, the lock order, inherited policy and permanent withholding are installed and tested. S22 adds bounded lists, a governed read, a disposition and the screen.
2. The installed `read` of an investigation uses its own transaction and gives no envelope. IR2 needs the alert, the KB members and the claims with one check time. The new `record(moment, ...)` runs in the transaction of the recent snapshot.
3. The installed owners decode JSON with the ordinary cursor. A stored integer of 5,000 digits raises an unnamed exception, which would be a 503. The contract separates damaged from lost. A damaged value must not cause the permanent withheld flag, because a repair must bring the record back.
4. `investigate` returns the full record. A replay thus reads the KB result again and can write the withheld flag. IC1 needs only an ID, so it uses `save`, which stops at the row.
5. The search inside IC1 can raise `retrieval_support_changed`. It has no text today. It is in the reason list.
6. The finding and uncertainty are fixed English sentences in the owner. The adapter maps them to codes, as S20 did for its method sentences. The owner text stays for other callers.
7. One member can have hundreds of assertions. Nested lists cannot be cut by the installed reply budget, so `support`, `assertions`, `metrics` and `claims` are flat lists with the observation ID.
8. A promoted X post has no account. It can never be a campaign candidate. The campaign row of S22-A02 therefore checks a comparison whose pinned KB result holds the copy (E102).
9. The `/inbox` links use the two alert addresses. If these addresses serve the shell, the inbox does not change.
10. After S22, no page uses the four English view modules. They can be removed completely.
11. The investigation list does not check current support. A check for each row would read up to 50 KB results. The row says `not_checked`, and the record gives the current state.

## Design options

- **Alert content in M2**: a copy in IR2, or MR8 beside it. The contract uses MR8. One read then owns each alert value, and IR2 stays small. Cost: two leases in one view (E73).
- **Reducer**: add two commands to the S20 reducer, or a new one. The contract uses a new one. The S20 reducer is about topics, versions and edits. S20 is in review, and its checker would grow. The new reducer has nine facts.
- **Confirmation before a promotion**: a second step, or the list of selected captures beside the button. The contract uses the list. The marketer sees the exact IDs, and the old page also had one step.
- **Selection over member pages**: keep it, or limit it to one page. The contract keeps it, because the old page showed all captures at one time.
- **Unknown result**: resend or discard. A "check saved" control as in S20 is not necessary, because the exact resend is safe for both commands.
- **A damaged capture in a promotion**: refuse the command, or add an item state. The contract refuses it with the installed reason. A new item state would change the owner contract.
- **Lists**: for each alert and each window, or for the full workspace. The contract uses the first. A workspace list has no user story in the spec.

## S20 interfaces that S22 uses

A change of one of these in a S20 correction needs a new check of the contract.

| Module | Name | Use in S22 |
|---|---|---|
| `smi_monitoring/recent/store.py` | `RecentMonitoring.moment`, `snapshot`, `read_window_in_transaction`, `require_operator`, `StateUnreadable` | one transaction for each governed read; promotion checks |
| `smi_monitoring/recent/snapshot.py` | `RecentSnapshot`: `window`, `window_facts`, `validity`, `connection` | IR1, IR2, IR3 and their envelope |
| `smi_ingestion/stored_json.py` | `marked_cursor`, `DAMAGED`, `bounded` (S20 made the monitoring owners use them) | lists and `recent_dependencies` |
| `smi_monitoring/alerts/store.py`, `semantic/store.py` | `read_alert`, `assessment(moment, id)`, `notifications` (`href`) | alert summary, support, inbox links |
| `smi_review/monitoring_reads.py` | `m1_fault`, `command_call`, `not_found`, `VALUE_UNREADABLE`, `unreadable`, `text`, `time`, `count`, `codes`, `fields`, `_one_of`, `text_code`, `Page`, `_query`, `_limited`, `_payload`, `_exact`, `_canonical`, `_HISTORY_CURSOR`, `_paged` | parsers, faults, projections. The private names become public or get an equal public name |
| `smi_review/decisions/reply.py` | `read`, `command`, `ReplyShape`, `CappedList` | routes and reply budget |
| `smi_review/api/contracts.py` | `compose_governed`, `ApiRead` | envelope |
| Routes | MR5 `/monitoring/windows/{id}`, MR6 `/monitoring/captures/{id}`, MR8 `/monitoring/assessments/{method}/{id}` | window view, capture view, alert content |
| `monitoring.mjs` | `kit`, `nav.link`, `nav.select`, `windowNodes`, `assessmentNodes`, `captureNodes`, `pager`, `readAddress`, `readMonitoringSelection`, `wanted`, `sync`, `openRead`, `windowKey`, `dynamic`, `keepingFocus`, `enable`, `stateNodes`, `announce`, `monitoringEvent` | the four views |
| Inspector kinds | `monitoring_window` (`?window=<id>`), `monitoring_alert` (`?assessment=<method>:<id>`), `registerInspectorKind` | the two changed links |
| Freshness keys | `monitoring-window:<id>:<cursor>`, `monitoring-assessment:<method>:<id>` | shared leases |
| `monitoring-display.mjs` | `MONITORING_DISPLAY`, `MONITORING_MAPS` (`outcome`, `captureState`, `currentSupport`, `methodVersion`, `actorKind`), `monitoringDisplay`, `monitoringDisplayAt`, `countDisplay` | texts of alert and capture values |
| Catalog keys | `monitoring.window.*`, `monitoring.capture.*`, `monitoring.captureState.*`, `monitoring.value.*`, `monitoring.view.*`, `monitoring.page.*`, `monitoring.command.*`, `monitoring.operatorRequired`, `monitoring.alert.investigateLink` | shared texts; two texts change |
| `app.py` | `MONITORING_ADDRESS`, `views.monitoring_shell` | the five addresses |
| `smi_monitoring/recent/documents.py` | `window_readable`, `body_readable`, `recorded_window`, `observation_document` | neighbours of the new predicates for a readable capture and a damaged window |
| `smi_monitoring/recent/rules.py`, `route.py` | `policy_readable`, `METRICS`, `instant` | the written form of a policy and of a capture |
| `smi_monitoring/semantic/store.py` | `_read`, `context` | the correction for a damaged capture time |
| `app.py`, `server.py` | `_post` (CSRF check, `request_id`), `do_GET`, `do_POST` | the statuses of E141 and E142 |
| Tests | `tests/s20_support.py` (`set_stored`, `TAMPER_VALUES`), `tests/live_x_support.py`, `tests/client/monitoring-harness.mjs` (`setup` with `server` and `command`), `monitoring-values.mjs`, `monitoring-form-check.mjs` | fixtures, stub and checker form |

From other tickets: S15 `ConversationReads._owners` (composition of `ingestion` and `knowledge` validity) and the missing-information kind of `catalogs.mjs`; S04 `freshness.mjs`; `KnowledgeQueries.validity`; `IngestedEvidence.validity`.

## Risks

- S20 is in review. A change of `monitoring.mjs` or of the snapshot changes this plan.
- S21 and S22 change the same four product files and three of the same tests. The counts of the second ticket depend on the first (`compose_governed`: 8, then 9).
- IR2 holds the recent lock and the KB source locks in one transaction. E66 tests the lock order. I will measure the time of IR2 with 20 members in the implementation.
- The spec gives the size S. The parity rows, the checker and the damaged-value rows make the ticket larger than the spec size. The estimate of the diff is in the risk flags.
- The spec trace shows no separate item for the investigation list. AC1 and AC5 are the "bounded list/history adapters" of S22 §Data.

## Implementation order

1. Record the 17 legacy pages and the real answers at the base commit.
2. Owners: `save`, `record`, `page`, `promote_with_disposition`, damaged values.
3. M2 adapter, routes, reply bounds, envelope.
4. Reducer and checker, then the display schema and the catalogs.
5. Views, focus, inspector links, addresses. Parity tests pass.
6. Remove the English pages and migrate the 18 test entries. Documents and `AGENTS.md`.

## Questions for the product owner (answered)

S22-Q1: A. S22-Q2: the 17 entries and the four `AGENTS.md` files. The binding text is in `reviews/S22-constraints.md`.

### S22-Q1 — Which English pages retire, and what do the old addresses do?

The ticket names the window page and the two alert pages. The saved investigation page and the promotion result page show the results of their forms.

- A: Retire all five pages. The five addresses stay and open the new screen. Old links from the inbox and bookmarks work.
- B: Retire the three form pages only. The two result pages stay in English. The marketer then goes from a Korean screen to an English result.
- C: Retire all five pages and give 404 for the old addresses. The inbox links need a change.

Recommendation: A.

### S22-Q2 — Do you approve the edits of protected files?

S22 changes 17 existing test entries (contract, "Existing tests that S22 changes") and four `AGENTS.md` files (`smi_review`, `smi_review/static/client`, `smi_monitoring/context`, `smi_monitoring/promotion`). The old tests open pages that S22 removes. Each edit keeps its assertion and reads the new route.

- A: Approve this exact list. Each edit comes back to you at sign-off. A new entry is a new question.
- B: Keep the old pages until a later ticket and approve no test edit. S22-A03 then stays open.

Recommendation: A.

## Gap merge

Inputs: `reviews/S22-constraints.md`, `reviews/S22-contract-gaps.md`, the DECISION and RULE lines of the two answer files, the lessons and the code at `d51020e7`. `git diff ffb90a11 HEAD -- src tests docs tools` is empty, so the code is the same as for the plan.

### Changes from the constraints

| Constraint | Contract change |
|---|---|
| S22-Q1 | AC15 names the five pages and the five addresses. The mark is now binding |
| S22-Q2 | The 17 entries stay. Entry 18 is a separate table |
| S22-G3 | AC5, AC6; E128 |
| S22-G4 | AC5 note, AC6; E129 |
| S22-G6 | Definitions "Readable capture" and "Damaged window"; AC1, AC2, AC6; E134, E135 |
| S22-G8 | AC4 order of the states; E139 |
| S22-G13 | Alert summary, AC1, AC9 lease table; E145, E146, E147 |
| S22-G14 | AC2, AC3 `diagnostics` and `unknowns`, AC13, the C1.8 note, P53; E148, E149 |
| S22-G15 | AC10, AC11 F5 and R6; E150; E81 changed |

### Changes from the other gaps

| Gap | Contract change |
|---|---|
| G1 | AC2, AC6; E126 |
| G2 | AC8; E127 |
| G5 | E130, E131, E132, E133; E30 changed |
| G7 | AC2 and AC6 order; E136, E137, E138 |
| G9 | E140 |
| G10 | AC15; E141, E142 |
| G11 | E143 |
| G12 | AC10; E144 |
| G16 | AC11 F2, R2; AC12 stays oracle; E151 |
| G17 | AC10; E152 |

### The nine items that could not be tested

1. Offer table: the first matching row applies.
2. R10 names the controls that need F7 or F8. `resend` does not need them.
3. F2: a page without the ID changes nothing for it. AC12 has a stays oracle.
4. AC12: 55 mutations (12 rules, 34 ends, 9 offer rows). The time limit is now a limit of 3,000,000 transitions. The S20 default profile has 2,604,869.
5. AC10: the probe walks the property `state`, the label functions and the document. E75 uses it.
6. AC14: a `data-key` for each control.
7. AC15: a `git merge-base --is-ancestor` check; E154.
8. AC16: `docs/knowledge.md` and row T27 of `docs/implementation-spec.md` are in the list. `docs/development.md` has no sentence about these pages.
9. AC9: E153 has three different owner check times.

Added for exact tests: canonical ID, ties of `recorded_at` (E155), order of the flat lists (E156).

### Facts from the check against the code

Two probe runs in the managed test database, with files outside the repository (28 cases, all completed). One run of the server with no database gave the statuses.

- **G5, G6**: `promote` publishes a capture with `body.text` `5`. An integer of 5,000 digits or a time in the year 10000 raises `TypeError`. `investigate` of a volume alert saves a row over a capture with `body` `5`. The refusal of S22-G6 is thus an owner change.
- **G7**: the gap file says that a damaged value raises before the saved-request check. For most values this is not so: the S20 readers return a marker, and the replay gives the saved row. Two cases are different. `SemanticAlerts.read_alert` raises `TypeError` for a damaged capture time. A replay of `investigate` over a damaged policy stores the withheld flag.
- **G8**: the flag for damage alone must go for `read` and `investigate` also. One function gives the order for all three methods.
- **G10**: `HEAD`, `PUT` and `DELETE` give 501 for each address, from the Python base server. The gap file offers 404 or 405. S22 does not change the server, so the contract has 501. A missing or repeated token gives 422, not 403.
- **G1**: IC2 from an actor that is not human gives `monitoring_operator_required`. The role check comes before the saved request (E62). A second operator gives the conflict.
- **G5**: `metric_definitions` is a constant. It has no stored value and no case.
- **G14**: `🙂`, `!!!`, `show posts`, `aster -asterisk` and `not aster` are literal searches. They give no insufficient diagnostic, and they match a caption that has the full text. The only insufficient case without a brief is text of single CJK characters, for example `신`. E148 has the wordings of the constraint with their real result. E149 has the diagnostic. The owner stores the diagnostic in `coverage` only, so the adapter adds it to `unknowns`.
- **G4**: with display denied, the promotion is `published` and a reader with purpose display gets the member as `unavailable`.

### Existing tests

- New entry 18: `tests/test_s20_monitoring_limits.py:203`, 15 → 21. The S22-Q2 line does not name it. It goes to the owner with the other entries at sign-off.
- `tests/client/monitoring-harness.mjs` needs no edit. Its `setup` takes stub routes and a command function. A new harness file calls it.
- `tests/test_alert_investigations.py`, `test_monitoring_promotion.py`, `test_quantitative_alerts.py`, `test_semantic_alerts.py`: no test stores a damaged value, so the refusals do not reach them. `tests/test_s20_alert_owners.py` pins the results of the alert owners for damaged documents; the new predicate is separate and does not change them.
- `tests/test_s20_monitoring_routes.py` and `tests/test_decisions_reply_budget.py` stay, because `InvestigationReads` is its own class beside `MonitoringReads`.

### Parity

P84 to P125 are new. They list the alert detail of the two alert pages, the error page with its recovery steps, the empty form and the page frame. The contract has the list of rows for each page. The parity test fails for a legacy item with no row.

### Lessons applied

IMPLEM-008 and IMPLEM-021 (written form and bounds of each stored value), IMPLEM-010 and IMPLEM-020 (saved request before state), IMPLEM-011 (counts of oracles and mutations), IMPLEM-014 and IMPLEM-015 (test pins and documents), IMPLEM-016 and IMPLEM-017 (one row for each gap), IMPLEM-019 (sibling callers `read` and `investigate`), IMPLEM-022 (real owner results), IMPLEM-023 (one predicate for a damaged window).
