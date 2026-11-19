# S19 contract gap examination (plan gate, harness v2 step 6)

Examiner output saved verbatim from one fresh Claude subagent (no prior context). Inputs: spec `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`; staged `S19-contract.md` with `S19-contract-changes.md` applied; binding `S19-constraints.md`; `.scratch/pilot-roadmap/harness/edge-case-catalog.md`; the named code. Review head 503f88b1d81e34e18cfbbb3ee637b07825fd5519.

Edge-case review of S19 (contract plus gate changes, constraints binding). Read-only: spec, contract, changes, constraints, catalog, and the code in `polling/route.py`, `polling/store.py`, `recent/store.py`, `alerts/store.py`, `semantic/method.py`, `semantic/store.py`, `context/store.py`, `quality/store.py` and `alert_views.py`/`semantic_views.py`. No tests were run.

Notation: "Spec" means the S19 spec. "AC" and "C" are the contract AC and the constraints file. A gap marked (Q) is also listed under Questions of intent.

## Gaps

| Gap | Catalog class or 'new' | Concrete input | Expected output per spec (cite section) | Why reachable (<=15 words) |
|---|---|---|---|---|
| G1 Saturated and incomplete at once (Q) | new | Page: 10 returned, one `withheld`, `next_token` present. Baseline B: 2 posts, unsaturated. Live-page volume, then live-page semantic. | Class `incomplete` (C6, AC4). Volume `not_assessable` with `collection_incomplete`, no alert. Semantic no-call `collection_incomplete`, zero calls. Whether `collection_saturated` is also listed is unsettled. | `next_token` and `withheld` can arrive in one X response. |
| G2 `max_records` equality boundary | C2.2 | Topic `max_records: 5`. Five in-window matches, no `next_token`. Repeat with six matches. Repeat with five plus `next_token`. | Five and no token: `record_limit_reached: false`, `complete_sample` (Spec §Scope 3, AC4). Six: `incomplete` (R3). Five plus token: `saturated_sample`. | The code truncates only when selected is strictly greater than the cap. R3 tests 10 against 5 only. |
| G3 Publication-window edge | C2.2 | Two records, no token. One published exactly at `window_start`, one exactly at `window_end`. | `scanned_records: 2`, `selected_records: 1`, `complete_sample`. The window is half-open, and the non-member does not change the class (C6). | X `start_time` is inclusive and `end_time` exclusive. Edge timestamps occur in real data. |
| G4 Zero and limit elapsed time | C3.3 | Stored `elapsed_seconds` of `0.0`, `0`, `20`, `20.0` and `20.000001`. | `retrieval_bound_seconds` is 0, 0, 20, 20.0 and `null`. The first four are non-null, so they do not force `incomplete` on that field (AC2, Spec §Scope 2). | A simulated `monotonic` clock yields `0.0`, so a falsy check would wrongly null it. |
| G5 Receipt value types and formats | C3.5 | `retrieved_at` as `...Z`, as `+09:00`, with microseconds, and as date-only `2026-10-28`. `elapsed_seconds: "0.25"`. `pagination_remaining` as `1`, `0` and `null`. | UTC-normalized string for the aware forms (AC2). `null` for date-only. `null` for the string. `collection_saturated: null` for 1, 0 and null (AC1: JSON boolean only). The sample rule gives `incomplete` for each `null`. | The builder or the trusted save port accepts arbitrary acquisition values. R22 and R17 do not cover these. |
| G6 Response-shape variants | C3.5 | HTTP: `meta.next_token: null`. Separately `next_token: ""`. Separately `data` key absent with `result_count: 0`. | Null token: `pagination_remaining: false`, `complete_sample`. Empty token: `live_x_invalid_pagination`, no window saved. Absent `data`: same as R23, `complete_sample` (Spec §Invariants, AC11). | The code tests `next_token is not None`, and X omits `data` when there are no results. |
| G7 Saturated window with no members (Q) | new | Page with `next_token` whose records are all outside the window, or an empty page with `next_token`. Live-page semantic. Live-page volume as B or as D. | Volume: `not_assessable` with `collection_saturated` (C7). Semantic: C8 says exactly one call, but `eligible` returns `no_recent_text` and no call is possible. The spec is silent. | Saturation depends only on the token, not on the member count. |
| G8 Saturated window without support (Q) | new | Saturated window whose bodies are gone: retention expiry, `can_process` revoked, or a withdrawal after save. Live-page semantic `detect`. | C8 says exactly one call, but `eligible` says `source_support_unavailable` means no call. The spec does not set the precedence. | `retain_until` and policy changes remove bodies after save. |
| G9 Where `collection_saturated` is recorded for semantic (Q) | new | Live-page semantic on a saturated window. Case 1: R58 non-crossing. Case 2: `model_route_unavailable`. Case 3: invalid model output. Case 4: transport uncertain. Reread each one. | Case 1: reason `collection_saturated` (C8). Whether the stored `limitations` also has the code is unsettled, and so is the outcome in cases 2 to 4. The claim row stores `eligible()` as `[]` at claim time. | R12 and R58 do not say what the limitations list holds. The finalize UPDATE does not write limitations. |
| G10 v1 on saturated live windows | C6.1 | v1 volume owner: B complete, D saturated. v1 semantic owner: a saturated window. | Volume: `not_assessable`, limitations exactly `['collection_incomplete']`, comparison `null`, no `collection_saturated`. Semantic: no-call `collection_incomplete`, zero calls (C3, AC6, R59). | v1 is the product default and meets saturated pages. R1, R6 and R59 use unsaturated windows. |
| G11 Cross-version reads | C6.1 | Live-page assessment created by a live-page owner. Read through `read_assessment`, `history`, `notifications` and `read_alert` by a v1-constructed owner, as `smi_review`, `context` and `quality` do. | Each row is evaluated by its stored version (C10). `collection_saturated` and `detection_count_bound` are present. The R37 or R66 message is exact. `history` mixes v1 and live-page rows. | Every product composition constructs v1 owners but must read live-page rows. |
| G12 Saturated baseline below minimum (Q) | new | B: 1 member with `next_token` present. D: 5 members, unsaturated. Live-page volume. | `not_assessable` (C7). Limitations are `['collection_saturated']`, or that plus `baseline_below_minimum`. R10 lists both, but only for an unsaturated baseline. | Few members plus a token occurs when most results fall outside the window. |
| G13 Empty complete windows | C3.5 | B complete with 0 posts, D 5. Also B 2, D complete with 0. | First: `not_assessable`, `['baseline_below_minimum']`, no division error, comparison `null`. Second: `no_change`, increase -2, ratio 0.0, `detection_count_bound: 'exact'` (C7, AC5). | R23 shows empty windows are `complete_sample`. No row pairs one with a threshold. |
| G14 Withdrawal after save (Q) | new | Complete live window. Then `withdraw(native_id)` for one member. Then classify, `detect` volume, `detect` semantic. | The coverage count was frozen at 0. AC4's closed list gives `complete_sample`, but C6 says "A withdrawn record ... gives `incomplete`". Support loss gives `source_support_unavailable`. The class is unsettled. | An operator can withdraw at any time. R49 does not say whether the withdrawal came before or after save. |
| G15 Unknown-version alert row (Q) | C5.2 | Stored volume row with outcome `significant_change`, an alert, and `method.version = 'distinct-post-volume-v9'`. Call `notifications`. Call `read_alert`. | R39 covers the read (comparison `null`, `method_version_unsupported`). The notification message and `current_support` are unspecified. The installed fallback text claims "Current support unavailable". | The row is reachable after a version rollback or by test SQL. |
| G16 Method-version argument values | C3.3 | `QuantitativeAlerts(method_version='bounded-quality-controversy-v1')` and the swapped semantic case. `method_version=None`. Case or whitespace variants such as `' distinct-post-volume-live-page-v1'`. | The cross-owner string and the variants raise `unsupported_*_method_version` (AC9, C10). Whether explicit `None` means the default is unsettled. | R14 and R18 omit these. A trusted caller can pass any of them. |
| G17 Repeat window end | C6.1 | Window saved with `pagination_remaining: false`. `run_due` or `poll` again for the same `window_end`, with a response that now has `next_token`. | `duplicate`, zero HTTP requests, projections unchanged, no second page (Spec §Invariants, AC11, AC12). | Restart or retry re-enters `prepare_collection`, which finds `prior` before dispatch. |
| G18 Builder key set versus `run_due` | new | R61: builder through `save_collection_in_transaction` versus `RecentPolling.run_due` for the same response. | `run_due` saves `operation_id` (a cost operation id) in the acquisition. C12 requires equal key sets and also "no cost rows". They conflict (Q). | `polling/store.py` saves `{**acquisition, 'operation_id': oid}`. The builder bypasses cost accounting. |
| G19 HTML shows exact counts for a lower bound (Q) | C5.1 | GET `/monitoring/assessments/<id>` for a live-page saturated crossing (B 2, D 10). Page header and detail text. | C9 requires labels to follow stored `synthetic`, and Spec §User outcome requires truthful windows. The existing `alert_views` prints "Synthetic sample thresholds", and prints "2 → 10 distinct X posts" with no lower-bound wording. C14 forbids an HTML change. | The v1-constructed app reads live-page rows by stored version and renders them. |

## ACs not testable as written

- **AC10 and C12 (key-set equality).** The sentence "saved acquisition key set equals `RecentPolling.run_due`'s" cannot hold together with "creates no cost rows". `run_due` adds `operation_id`. "Equivalent response" is also undefined (same response ID? same clock?).
- **C12 ("each sample class" through `run_due`).** `not_live` cannot come from `run_due`, which only makes live windows. `incomplete` needs a withheld record or a cap below the member count, and the contract names neither.
- **AC2 appended text and C5 (universal negatives).** "No read, document or message presents ... any other value as an earliest capture time or proof of freshness" cannot be checked mechanically. R72 ("no sentence gives ...") is a reviewer judgment unless a forbidden-phrase list is given.
- **AC13 and the ASD-STE100 rule.** "Marketing terms explained on first use" and ASD-STE100 conformity have no named automated check. Only "headings unchanged" is testable.
- **C9 ("every message and label").** This is a universal claim and conflicts with C14 (no HTML change); see G19.
- **AC9 ("raises ... before any read or write").** The contract does not say whether the constructor or the first operation raises. A test must pick one.
- **AC4 versus C6 (withdrawn records).** AC4's closed list uses `coverage.withdrawn_records == 0`. C6 says "a withdrawn record ... gives `incomplete`". R49 does not say whether the withdrawal was before or after save (see G14).
- **AC11.** "No path ... stores the token or returns it in read output" has no defined scope. It is testable only if the tables and read outputs to scan are named (window, acquisition, occurrences, assessments, notifications).
- **R69 ("installed handling of unknown fields").** The exact response is not given. The app checks `form.keys() <=` an allow-list, so the expected result is an `invalid_form` error, but the row does not say so.
- **AC6 ("unchanged ... pair digests, stored rows").** Testing this needs golden pre-change digests and rows that the contract does not supply.

## Questions of intent

1. **G1: saturated and incomplete together.**
   - (a) Class `incomplete` wins and `collection_saturated` is omitted. The only limitation is `collection_incomplete`.
   - (b) `collection_saturated` is also listed, because the field is true. C7 says "whenever an assessed window is saturated".
2. **G7: saturated window with zero members under live-page semantic.**
   - (a) No call and no-call reason `no_recent_text`, following the installed order, with or without `collection_saturated` in limitations.
   - (b) Reason `collection_saturated`, since saturated windows never record `no_signal`, with still no call. C8's "exactly one model call" then needs an exception.
3. **G8: saturated window with support unavailable.**
   - (a) `source_support_unavailable` takes precedence and there is no call.
   - (b) The saturated rule forces a call. This is impossible without readable bodies.
4. **G9: where `collection_saturated` is recorded for semantic.**
   - (a) It appears in `limitations` for every live-page saturated assessment, including R58 and blocked, invalid or uncertain outcomes.
   - (b) It appears only for a crossing (as `limitations`) or a valid non-crossing (as `reason`).
5. **G12: saturated baseline below the minimum.**
   - (a) Only `['collection_saturated']`. A saturated baseline is rejected before the minimum check.
   - (b) `['baseline_below_minimum', 'collection_saturated']`, matching R10.
6. **G14: withdrawal after save.**
   - (a) The class stays `complete_sample`, because the coverage is frozen. Support loss gives `source_support_unavailable`.
   - (b) The class becomes `incomplete`, because C6 reads "a withdrawn record gives `incomplete`".
7. **G15: unknown-version alert notification.**
   - (a) Reuse the installed fallback text, "Retained X volume alert. Current support unavailable...".
   - (b) Use a distinct "method version unsupported" message and `current_support` value.
8. **G16: explicit `method_version=None`.**
   - (a) It is an unsupported value and raises.
   - (b) It is treated as omitted and defaults to v1.
9. **G18: builder acquisition key set.**
   - (a) The builder must write a fabricated `operation_id`, so the key sets match but "no cost rows" holds only loosely.
   - (b) The equality excludes `operation_id` (or any key added by cost accounting), so the AC must say so.
10. **G19: HTML rendering of a live-page lower bound.**
    - (a) Existing views may show exact-looking counts and "Synthetic" wording until S20 and S21. Truthfulness is carried only by the limitations line.
    - (b) S19 must make these labels truthful, which needs an HTML change that C14 forbids.

Files read, all under `/Users/makinarocks/smi-h2/sources/review/e724a8e0aa3047509c6eedb1c31d5aed/tree`: `implementation-roadmap/specs/19-monitoring-depth-and-timing.md`, `.scratch/pilot-roadmap/harness/edge-case-catalog.md`, `src/smi_monitoring/{polling/route.py, polling/store.py, recent/store.py, recent/route.py, alerts/store.py, semantic/method.py, semantic/store.py, context/store.py}`, `src/smi_review/{quality/store.py, alert_views.py, semantic_views.py, app.py}`.
