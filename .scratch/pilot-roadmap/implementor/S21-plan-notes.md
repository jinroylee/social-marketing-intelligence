# S21 plan notes

Contract: `contracts/S21-contract.md`. Plan checked against `d397cf1c`; gap merge checked against `c21ee710` (section "Gap merge"); refreshed against the S20 final head `fe4e1f94d8b8c570a54328fad08f84791480286f` (section "Refresh against the final S20 code"). Where an older section and the refresh differ, the refresh applies. No code or test was changed or run for this plan. Each statement about an existing test comes from reading.

## Inputs read

- Spec 21, and specs 22 to 25 where they use the history. R2-STREAM in the November design. AT §Shared contract. `POPOSAL.md` and `docs/functional-requirements.md` for FR-C02, FR-C03, FR-C05, FR-C06.
- S20 contract, S20 constraints and plan-gate decisions, S18 contract, S18 known issues and S18 retro notes. The edge-case catalog and the lessons, from the control checkout.
- The recent, polling, volume and controversy owners, the M1 adapter, the M1 client, the freshness controller, the S20 tests and stubs.
- `answers/OWNER-2026-12-02-W02-acceptance.md`. The spec needs no more than this acceptance. S21 adds no live-page method version and uses only the installed sample rule.

## Lessons applied

IMPLEM-004, 011, 014, 015, 016, 017, 019, 020, 021, 022, 023: one row per focus place and per read status, facts with every end event, a checker oracle from the rule text, recorded stubs, producer values with EN and KO text, pins found before the risk flags, no exemption without a contract ID.

## Facts that shaped the contract

1. A live window always stores `collection_status` `partial`, also when the page is a complete sample. A status that copies this field would mark each live window as partial. The contract uses the installed rule of the volume owner: `live_page_sample` for live windows and `collection_status` for offline windows (`alerts/store.py:124`).
2. An activation moves `next_window_end` only after a collected window. Thus the ends that were due but not collected start at `next_window_end`. The first end of an activation is its first occurrence, or `next_window_end` when it has none. No stored value is necessary for this.
3. The time of a stop is not stored. A worker that was off for five hours before a pause and a topic that was paused for five hours give the same rows. This is the only case that history cannot separate. The spec permits metadata exactly for such a case (S21-Q1).
4. With cadence 1 minute, a stopped worker can miss 10,080 ends in seven days. The contract gives one row for each run, with a count. The number of rows then depends on stored records only.
5. `last_window` of the recent owner sorts by import time. An offline import of an old interval would become "latest". MR10 uses the greatest window end.
6. (The frontier of this item is replaced by S21-G11, see "Gap merge".) `validity()` depends on the values that the read returned, so its frontier is different on each page. A cursor cannot bind it. The contract adds a history frontier for the topic: the policy texts and the count of purged captures. A new collection does not expire a cursor. A withdrawal, a purge or a policy change does.
7. Retention is at most 720 hours. After that, a window keeps its times and coverage and loses its captures, so its count is withheld. The chart shows older intervals with no value. A retained count would be a copied claim, which the spec does not permit. `docs/monitoring.md` must say this.
8. When a retention end purges a capture, an open older page restarts at the newest page. With a short retention this can occur one time in each cadence. The spec asks for this restart. The notice explains it.
9. MR10 in a new adapter module keeps the S20 pins for 15 routes, 9 shapes and 53 reasons unchanged. The history display module does the same for the S20 code maps.
10. S20 already retired the topic, capture and assessment pages. No English page shows a metric over time. S21 replaces no page, so the contract has no parity map.

## Design options

- **Pages**: one page at a time, or pages that add up in one chart. The contract uses one page at a time. The chart, summary and table then have one read and one lease. Added pages would need a combined lease and a replay, which caused most S18 findings. Cost: a line does not continue over a page edge, and a comparison of two pages needs a larger size.
- **Projection owner**: SQL over four owners, or a module that calls the four owners. The contract uses calls. Each owner keeps its SQL.
- **Loaded values**: the reply path of S20 can cut a page to its byte limit. `loaded_from` would then be wrong. The bounds (50 rows, 200 support IDs) keep an answer below the limit, and E55 proves it.
- **Selection**: the installed key `?window=` and the installed inspector. A second selection state would be able to disagree with the evidence.
- **Comparison**: MR10 gives only the state, the outcome and the ID. The numbers stay in MR8, so a withheld comparison has no second copy to clear.
- **Lines over lower bounds**: the spec breaks lines at missing, unloaded and nonadjacent intervals only. Two adjacent lower bounds keep their line, and the marker and text show the bound.

## S20 interfaces that S21 uses

A change of one of these in a S20 correction needs a new check of the contract.

| Module | Name | Use in S21 |
|---|---|---|
| `smi_monitoring/recent/store.py` | `RecentMonitoring.moment(actor)` | the one moment of MR10 |
| `smi_monitoring/recent/snapshot.py` | `RecentSnapshot`: `topic`, `window`, `window_facts`, `allows`, `policy`, `validity`, `now`, `connection`; `allows` and `policy` also for each member; `position` in microseconds; `imported_at` of a window. S21 reads through `moment.window(...)` with `as_text` False (the default) and never through `read_window` | points, support, envelope, cursor position |
| `smi_monitoring/recent/sample.py` | `live_page_sample`, `receipt_projection`, `SAMPLE_CLASSES` | status, bound, receipt time |
| `smi_monitoring/recent/documents.py` | `window_readable` (false also for a damaged member time), `iso` (it also passes a text), `window_document` keys `current_permissions`, `support_permitted`, `observations` | damage and support |
| `smi_monitoring/polling/store.py` | `deactivate(..., activation_id=)`, `_installed`, `read`, `window_lineage`, `INDEXING_DELAY`, the activation and occurrence columns and states | `disabled_at`, `schedule`, the due rule, `activation_id` of a window row |
| `smi_monitoring/alerts/store.py` | `assessment(moment, id)`: `current_support`, `outcome`, `windows`, `limitations`; `PRODUCT_METHOD_VERSION` | comparison state |
| `smi_monitoring/semantic/store.py` | `assessment(moment, id)`: `usable`, `status`, `method`, `input_observation_ids`, `judgments`, `recorded_at`; `METHOD_VERSIONS`; `CONTROVERSY_STATUSES` | `controversy_inputs` |
| `smi_monitoring/alerts/codes.py`, `semantic/codes.py` | `VOLUME_OUTCOMES`, controversy statuses and outcomes, `METHOD_VERSION_UNSUPPORTED` | outcome and point reason |
| `smi_review/monitoring_reads.py` | `OWNER_REFUSALS`, `m1_fault`, `not_found`, `VALUE_UNREADABLE`, `sample_kind` (its two values, E151), `unreadable`, `time`, `version`, `_query` and `_limited` (these two become public or get an equal public name) | request rules and faults of MR10 |
| `smi_review/decisions/reply.py` | `read`, `ReplyShape` | route registration |
| `smi_review/api/contracts.py` | `compose_governed`, `ApiRead`; owner key `recent_x` | envelope |
| Routes | MR2, MR5 (`/monitoring/windows/{id}`), MR8 | topic state, evidence, comparison numbers |
| `monitoring.mjs` | `readAddress`, `readMonitoringSelection`, `nav.select`, `nav.link`, `kit`, `dynamic`, `keepingFocus`, `stateNodes`, `LAYOUT.topic`, `sync` | the `stream` panel |
| Inspector kinds | `monitoring_window` (`?window=`), `monitoring_alert` (`?assessment=<method>:<id>`) | evidence of a selection |
| Freshness keys | `monitoring-window:<id>:<cursor>` | the separate lease of the evidence |
| `monitoring-display.mjs` | `MONITORING_MAPS` (`outcome`, `sampleKind`, `methodVersion`), `monitoringDisplayAttributes`; engine `createDisplay`, `catalogMap`, `DISPLAY_KINDS` in `catalogs.mjs` | texts |
| Catalog keys | `monitoring.value.time`, `monitoring.value.atLeast`, `monitoring.value.none`, `.unreadable`, `.unknown`, `.notRecorded`, `.unknownTime`; `monitoring.outcome.*`; `monitoring.sampleKind.*`; `monitoring.view.*`; `monitoring.page.*` | shared texts |
| `freshness.mjs`, `api.mjs`, `workspace.mjs` | `createFreshness().open`, `UNAVAILABLE`, `api.read`, `registerInspectorKind` | view, read, evidence |
| `catalogs.mjs` | `discoveryTime(value, 'UTC')` | the time text |
| Tests | `tests/s20_support.py` (`M1`, `live_topic`), `tests/client/monitoring-harness.mjs`, `monitoring-values.mjs`, `tests/live_x_support.py` | the H1 fixture and the client stub |

## Risks

- S20 is in review. A change of the topic view, `nav` or the snapshot changes this plan.
- The clock of the owners decides the due ends. A run row at the newest edge grows by itself at a revalidation. Its key stays the same, so the focus and the table stay.
- MR10 with `limit=50` reads up to 50 windows and their newest assessments under the workspace lock. MR7 has the same kind of cost. I will measure it in the implementation and record the number.
- The controversy read purges judgments when their support is lost, as MR7 and MR8 do. E70 therefore uses data with no lost support.

## Questions for the product owner

**S21-Q1 — When a topic stops, do we record the time?** Today, "the worker missed this interval" and "the topic was paused" look equal after a pause.
- (a) Add one nullable time, `disabled_at`, to the activation. It holds no person. Older stops have no time, and the chart says so.
- (b) No schema change. After a pause, each interval with no attempt shows "not scheduled", also when the worker missed it.
- Recommendation: (a). The spec permits metadata only for this case. S20-Q4 left columns for later and did not record a person; (a) keeps that.

**S21-Q2 — What does "controversy input count" count?**
- (a) The distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window. It is a count of input and not a finding.
- (b) The posts with a concern or a counterposition. This is nearer to a finding.
- Recommendation: (a).

**S21-Q3 — The registration contract for S23 and S24.** The spec writes `read_points(topic, from, to, cursor)`. Then each method has its own pages, and its points can disagree with the intervals of the chart.
- (a) `read_points(moment, topic, window_ids)`: the history owner makes the page, and the method gives a point for each window under the same lock and clock.
- (b) The signature of the spec. The history owner joins two sets of pages.
- Recommendation: (a). Specs 23 and 24 then use this signature.

**S21-Q4 — Which history controls does the screen have?** The design shows "last six" and "last four" windows as an example.
- (a) Metric, 6, 12 or 24 intervals for each page (default 12), Older and Newest. The time range `from` and `to` is only in the API.
- (b) As (a), and two time fields in the screen.
- (c) Only 4 and 6 intervals, as in the design.
- Recommendation: (a).

**S21-Q5 — Protected files.** Do you approve the six edits of existing tests in the contract table and the changes of the seven named `AGENTS.md` files, at sign-off? Each test edit adds the new route, module, read or panel to an exact list. No assertion becomes weaker.
- (a) Approve this list. A further edit is a new question.
- (b) Do not approve. S21 cannot add a route or a client module then.
- Recommendation: (a).

**S21-Q6 — A partial window.** Some records of the collection could not be used.
- (a) Show the count as "at least N" with the status "partial".
- (b) Show no count.
- Recommendation: (a). The count is a true lower bound, and the status is visible.

## Gap merge

Inputs: `reviews/S21-constraints.md`, `reviews/S21-contract-gaps.md`, and the DECISION and RULE lines of the two answer files. The six questions above are answered as recommended. `git diff d397cf1c c21ee710` has no change in `src`, `tests`, `tools` or `docs`. The contract now has 17 ACs and 171 rows. Each of the 32 gaps has at least one row.

### Changes from the constraint lines

| Decision | Change in the contract |
|---|---|
| Q1 to Q4, Q6 | the stated options are binding; no change of their text |
| Q5 | the six test entries and the seven `AGENTS.md` files stay the full list (S21-Q5b, S21-Q5c and S21-Q5d later added three test entries, so the list has nine) |
| G1 | `prepared` is `attempt_waiting`; new reason `attempt_state_unreadable`; E39, E124 |
| G2 | due bound is the read time minus `INDEXING_DELAY`; E29 and E30 have new times; E125 |
| G3 | E126; one docs sentence in AC17 and E104 |
| G4 | the gap rule uses the enabled time of the activations; E127, E128 |
| G5 | null start, x range and table text; E129, E130, E131 |
| G7 | order of the two `unavailable` reasons and a definition of lost support; E133 |
| G11 | new history frontier and a cursor with the read time; E54, E57, E138, E139, E140 |
| G15 | newest usable assessment; E144, E146, E147 |
| G16 | order and IDs of the comparison; E148, E149 |
| G17 | `joins_previous` needs one `sample_kind` and one route; E150 |
| G18 | the two values and null; E151 |
| G20 | failure of a series; E152, E153, E154 |
| G24 | start and end labels; E160 |
| G25 | drawing order and click target; E161, E162 |
| G26 | HF5, the summary control and two window cases; E163, E164 |
| G30 | AC17 says that no legacy route is replaced and records the deviation; E76 |
| G32 | closed gap with the start included; E171 |

### Changes from the gap table

G6: exception in AC8 and E62, E132. G8: greatest finite end, E134. G9: "usable stop time", E135, E136. G10: `read` leaves the column out, E137. G12: E141. G13: E142, E143. G14: E145. G19: AC11, E65, E68. G21: AC7, E114, E155. G22: time text, E156. G23: number and age text, tick rule, E157, E158, E159. G27: FR1 to FR4, E165, E166. G28: E162, E167. G29: AC10, E168. G31: E169, E170.

### Statements that changed for another reason

1. H1 stopped A at 10:30 and had no activation time for B. With G4, row 3 would then be 10:30–11:00. H1 now stops A at 10:00:00 and activates B at 11:00:00. The eight rows of the table stay. E128 has the 10:30 case.
2. A pause in the middle of an interval leaves a part of that interval with no row (10:00–10:30 in E128). The activation was enabled in that time, so G4 permits no `not_scheduled` row, and the interval did not end, so it is not due. The line breaks there because the ends are not one cadence apart.
3. An offline import can save an older window after the first page. The policies and captures of that window would change a frontier that covers each older window. The cursor therefore has the read time, and the frontier covers only windows that were saved at or before it.
4. An end that passed less than 30 seconds before a stop is due, as in S21-Q1: the stop time is the bound of a stopped activation.
5. E116 had a point for a window outside the page and kept the other points. G20 makes such a key a failure of the whole result, so that part is now E154.
6. A `succeeded` controversy assessment can have the outcome `not_assessable` (saturated page). The owner key `usable` is true for it, and the model read the posts, so it gives a count (E147).
7. `smi_monitoring` cannot import `smi_review` (import contract I7). The two `sample_kind` values are in the registry of the history owner, and E151 compares them with the S20 function.

### Items that were not testable

| Item | Definition now |
|---|---|
| AC1 one clock value | a clock that moves at each call, E122 |
| AC2, E30 no list of ends | exact count over ten years and an equal number of SQL statements, E123 |
| AC9, E91 closures | sentinel search in a closed list of places, E91 |
| E14 "10" | the unique text "at least 10" and the attribute `data-history-value` |
| AC10, E04 rounding | one decimal, `Math.round(v * 10) / 10` |
| AC7 key set | "Registered point" and the list of rules in AC7 |
| AC11, E02 same text | time, number and age text in the definitions; `sample_kind` values |
| AC4 first failure | rows with two failures, E145 |
| AC16, AC17 | the rule list is HF1 to HF8, FR1 to FR4, the other-key rule and `offers`; E103 to E109 are the full check of the docs |

I ran the literal expectations that need no product code: the ticks of E99 and E157, the ages of E159, the x and y values of E04 and the number texts of E158 with Node, and the time spellings of E141 with `instant()`.

### Existing tests traced again

(This result was not complete: see "Refresh against the final S20 code".) No new edit of an existing test is necessary. The table "Expected without change" has the added files: the tests that read each file of `src`, the literal scan, the tests that read `RecentPolling.read`, the callers of `deactivate`, and the client tests that count rows or notes by attribute. The panel must not use `data-window-row`, `data-monitoring-state` or `data-monitoring-note`, because `tests/client/monitoring.test.mjs` counts them.

`tools/registry_literal_exceptions.toml` needs no entry. The scan reads string literals only and compares them with the API registry, where `unavailable` is the only word that S21 also uses. The client modules use it as a property key, compare the metric state with `available`, and take the withhold reason from the export `UNAVAILABLE` of `freshness.mjs`.

### Lessons applied in the merge

IMPLEM-004, 011, 014, 015, 016, 017, 019, 020, 021, 022, 023.

## Refresh against the final S20 code

Ticket S21-regm. S20 final head: `fe4e1f94d8b8c570a54328fad08f84791480286f`. Its `src`, `tests`, `docs` and `tools` are those of `bb0b95d26110`. Inputs: `reviews/S21-drift.md` (12 rows, checked at `670c6fd7`), S21-Q5b and S21-D1. S20 round 2 changed code after that drift check, so each citation was checked again at the new head. The contract now has 17 ACs and 172 rows.

### Drift rows

| Row | Change |
|---|---|
| 1 | 53 reasons in AC4, E106, the table "Expected without change" and fact 9 of these notes |
| 2, 3 | holdout tests; not changed here |
| 4 | the status line defines "S20 final head"; E71, E76, E137 and the table heading use it |
| 5 | the repeated stop is at `tests/test_s20_polling_owner.py:295-303`, with the test name |
| 6 | `,f,` is at `tests/test_s20_docs.py:303`: E170 and the table |
| 7 | seventh test entry: `tests/client/monitoring.test.mjs:571-572` (S21-Q5b). The drift check cites `:551-552`; round 2 of S20 moved the lines by 20 |
| 8 | AC8, E62 and the new row E172 |
| 9 | E69 defines "before S21"; MR2 has `blocking_attempt` |
| 10 | E76 also checks the **Assess volume** links of the four kept pages |
| 11 | AC17 names the pinned sentences; constraint S21-D2 |
| 12 | the interface table of these notes: `as_text`, `read_window`, `iso` |

Other moved lines in `tests/client/monitoring.test.mjs`: `:449` is now `:469`, `:67-94` is `:87-114`, `:195-211` is `:215-231`. `:55-64` did not move. These citations are still exact: `test_task_reads_http.py:485-488`, `test_graph_pages.py:1268` and `:1836`, `test_conversation_docs.py:41`, `test_s19_live_windows.py:95` and `:222-240`, `test_s19_live_volume.py:435-448`, `test_s20_enablement.py:86-101`, `test_workspace_inspector.py:912-922`, `test_pilot_configuration.py:235-241`, `test_decisions_commands.py:711-725`, `test_discovery_rows.py:369-385`, `test_task_parity.py:460-515`, `test_task_callers.py:571`, `graph.test.mjs:683-699`.

### Existing tests that the plan missed

I put a small mock of the panel in a copy of the client outside the repository: two enabled `select` elements, one MR10 read, the text "at least 10 posts" and a failure state with a retry. Then I ran `monitoring.test.mjs` and `monitoring-parity.test.mjs` on it. This check uses a mock and not the S21 implementation.

- Five tests fail. Three have an entry in the contract (`:55`, `:464`, `:557`). Two do not:
  - `:137-149`, the assertion at `:141`: each shown `select` must be disabled without the operator role. The metric and size selectors are enabled for each reader.
  - `:354-380`: after a revocation, "at least 10" must be in no element. The test changes the answers of MR4 and MR5 and not the answer of MR10.
- Both tests were the same at `c21ee710`. The first plan missed them; S20 did not cause this.
- When the retry of the panel has `data-action="retry"`, the test at `:589` also fails, because the panel is before the panel with the MR2 retry. AC10 now excludes this attribute value.
- In the copy, these edits made the two tests pass: at `:141`, assert that exactly the two selectors are enabled and that each other field is disabled; at `:354-380`, also give the MR10 answer after the revocation. Neither edit makes an assertion weaker.
- The coordinator approved both as S21-Q5c and S21-Q5d. In S21-Q5c, "change no state" means the state of the topic form and the stored state: a selector does change the metric or the size of the panel (HF1, HF2) and starts one MR10 read.

### Note for the implementation

S20-R2-C1: a plain object inherits `constructor` and `__proto__`. The key pattern of a registered series also admits `constructor`. Look up metric keys, topic keys and window IDs in a `Map`, in an object with no prototype, or after `Object.hasOwn`.

Lessons applied in the refresh: IMPLEM-001, 014, 017, 019, 022.

## Decisions D2 and D3

Two decisions of the coordinator (`reviews/S21-constraints.md`, 2026-12-25) close the conflict that ticket S21-r1 returned. The mark S21-D2 has two lines in that file. This section is about the line on E132. The contract writes it as "S21-D2 on E132".

| Decision | Place in the contract | Change |
|---|---|---|
| D2 | Definition "A document that cannot be read" | a third clause: the settings of the pinned revision are not readable (`settings_readable` false); only the history read uses it |
| D2 | AC8 | one more rule: a value that the installed reader accepts follows the class rule; the damage of a method is in `method.version` |
| D2 | E62 | names the damaged field and each value, and needs a new assessment for each value |
| D2 | Table "Damage values of E62" | new; it names the owner flag that is false for each value, as measured with the real owners |
| D2 | E63 | the windows that pin the revision are also `window_unreadable` |
| D2 | E132 | the result stays; the row names the two flags |
| D2 | E129 | names the flag; the result stays, because its one window pins another revision |
| D3 | AC17, E71, E105, Risk flags, table "Expected without change" | 97 tables becomes 98 (S26 added `cost_scope_requests`) |

## Decisions D4 and D5

Two decisions of the coordinator (`reviews/S21-constraints.md`, 2026-12-25) answer the QUESTION of ticket S21-r1c. The first full pytest run found both subjects.

| Decision | Place in the contract | Change |
|---|---|---|
| D4 | Risk flags, table "Existing tests that S21 changes" | the 10th entry: `tests/test_s20_monitoring_limits.py:203`, 15 to 16 routes |
| D4 | the same table | the 11th entry: `tests/test_s19_regression_docs.py:28`, five more headings of `docs/monitoring.md` |
| D4 | Risk flags, table "Expected without change" | line 203 of `tests/test_s20_monitoring_limits.py` is not in it |
| D5 | E47 | the value with 300,000 digits: no key `reason` through the router, reason null in the MR10 parser |

`src/smi_review/api/router.py` stays as at the ticket base (D5).

## Gate fix 1

An independent acceptance check found differences between the product and the contract. The decisions S21-GF1 to S21-GF6 are in `reviews/S21-constraints.md`. Three of them change files:

| Decision | Place | Change |
|---|---|---|
| GF3 | `reduceHistory` in `monitoring-history.mjs` | an event of an unknown type gives the same state object and no effect; before, it threw an error |
| GF3 | `tests/client/monitoring-history-check.mjs` | one oracle: in each reached state, each type of `UNKNOWN` changes nothing |
| GF6 | the evidence control in `monitoring-history-view.mjs` | `data-window-id` becomes `data-history-window-id` |
| GF6 | AC10 bullet 7 | the exception `data-value` |
| GF2 | the header of `monitoring-history.mjs` and the client `AGENTS.md` | the list of the reducer events; no change of behavior |

The panel section itself keeps `data-monitoring-panel="stream"`. It is the S20 mark of each M1 panel, and `tests/client/monitoring.test.mjs` reads the list of panels from it.

GF1, GF4 and GF5 confirm the installed behavior and need no change.
