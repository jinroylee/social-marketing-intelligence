# S22 plan notes

Contract: `contracts/S22-contract.md`. Checked against `4a3df164`. No code or test was changed or run for this plan. Each statement about an existing test comes from reading.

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
| Tests | `tests/s20_support.py`, `tests/live_x_support.py`, `tests/client/monitoring-harness.mjs`, `monitoring-values.mjs`, `monitoring-form-check.mjs` | fixtures, stub and checker form |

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
6. Remove the English pages and migrate the 17 test entries. Documents and `AGENTS.md`.

## Questions for the product owner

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
