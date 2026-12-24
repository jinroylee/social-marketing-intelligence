# S21 plan notes

Contract: `contracts/S21-contract.md`. Checked against `d397cf1c`. No code or test was changed or run for this plan. Each statement about an existing test comes from reading.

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
6. `validity()` depends on the values that the read returned, so its frontier is different on each page. A cursor cannot bind it. The contract adds a history frontier for the topic: the policy texts and the count of purged captures. A new collection does not expire a cursor. A withdrawal, a purge or a policy change does.
7. Retention is at most 720 hours. After that, a window keeps its times and coverage and loses its captures, so its count is withheld. The chart shows older intervals with no value. A retained count would be a copied claim, which the spec does not permit. `docs/monitoring.md` must say this.
8. When a retention end purges a capture, an open older page restarts at the newest page. With a short retention this can occur one time in each cadence. The spec asks for this restart. The notice explains it.
9. MR10 in a new adapter module keeps the S20 pins for 15 routes, 9 shapes and 54 reasons unchanged. The history display module does the same for the S20 code maps.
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
| `smi_monitoring/recent/snapshot.py` | `RecentSnapshot`: `topic`, `window`, `window_facts`, `allows`, `policy`, `validity`, `now`, `connection`; `position` in microseconds | points, support, envelope, cursor position |
| `smi_monitoring/recent/sample.py` | `live_page_sample`, `receipt_projection`, `SAMPLE_CLASSES` | status, bound, receipt time |
| `smi_monitoring/recent/documents.py` | `window_readable`, `iso`, `window_document` keys `current_permissions`, `support_permitted`, `observations` | damage and support |
| `smi_monitoring/polling/store.py` | `deactivate(..., activation_id=)`, `_installed`, `read`, the activation and occurrence columns | `disabled_at`, `schedule` |
| `smi_monitoring/alerts/store.py` | `assessment(moment, id)`: `current_support`, `outcome`, `windows`, `limitations`; `PRODUCT_METHOD_VERSION` | comparison state |
| `smi_monitoring/semantic/store.py` | `assessment(moment, id)`: `usable`, `status`, `method`, `input_observation_ids`; `METHOD_VERSIONS` | `controversy_inputs` |
| `smi_monitoring/alerts/codes.py`, `semantic/codes.py` | outcomes, `METHOD_VERSION_UNSUPPORTED` | outcome and point reason |
| `smi_review/monitoring_reads.py` | `OWNER_REFUSALS`, `m1_fault`, `not_found`, `VALUE_UNREADABLE`, `sample_kind`, `time`, `version`, `_query` and `_limited` (these two become public or get an equal public name) | request rules and faults of MR10 |
| `smi_review/decisions/reply.py` | `read`, `ReplyShape` | route registration |
| `smi_review/api/contracts.py` | `compose_governed`, `ApiRead`; owner key `recent_x` | envelope |
| Routes | MR2, MR5 (`/monitoring/windows/{id}`), MR8 | topic state, evidence, comparison numbers |
| `monitoring.mjs` | `readAddress`, `readMonitoringSelection`, `nav.select`, `nav.link`, `kit`, `dynamic`, `keepingFocus`, `stateNodes`, `LAYOUT.topic`, `sync` | the `stream` panel |
| Inspector kinds | `monitoring_window` (`?window=`), `monitoring_alert` (`?assessment=<method>:<id>`) | evidence of a selection |
| Freshness keys | `monitoring-window:<id>:<cursor>` | the separate lease of the evidence |
| `monitoring-display.mjs` | `MONITORING_MAPS` (`outcome`, `sampleKind`, `methodVersion`), `monitoringDisplayAttributes`; engine `createDisplay`, `catalogMap`, `DISPLAY_KINDS` in `catalogs.mjs` | texts |
| Catalog keys | `monitoring.value.none`, `.unreadable`, `.unknown`, `.notRecorded`, `.unknownTime`; `monitoring.outcome.*`; `monitoring.sampleKind.*`; `monitoring.view.*`; `monitoring.page.*` | shared texts |
| `freshness.mjs`, `api.mjs`, `workspace.mjs` | `createFreshness().open`, `UNAVAILABLE`, `api.read`, `registerInspectorKind` | view, read, evidence |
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
