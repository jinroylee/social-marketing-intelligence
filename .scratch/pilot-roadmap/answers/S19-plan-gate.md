# S19 plan gate

Reviewed the [spec](../../../implementation-roadmap/specs/19-monitoring-depth-and-timing.md), the [contract](../contracts/S19-contract.md), the [plan notes](../implementor/S19-plan-notes.md), the [W02 decision issue](../../../implementation-roadmap/decisions/002-x-metric-measurement-time.md), ADR 0019 and ADR 0023, `docs/monitoring.md`, the installed recent, polling, alerts and semantic owners, the briefing positions for W02 and U3, and lessons ANSWER-001 to ANSWER-004. No tests were run and no product file was changed.

## VERDICT: APPROVED WITH CHANGES

The thirteen ACs cover the four spec acceptance items. The intent is approved after the changes below. This approval is for intent. It does not accept W02, does not enable a live-page version in the product, and does not approve protected or test-path bytes.

## Contract changes

Five AC changes, three changed rows, eight added rows, no removed AC or row.

### AC changes (ready to paste)

**AC2 — append:**

> `metrics_retrieved_at` is an upper bound only: the provider's capture time and metric-measurement time are not later than it and are otherwise unknown. `retrieval_bound_seconds` is the stored duration of the one request that ended at about that time. It is not a lower bound on capture or measurement time. No read, document or message presents `metrics_retrieved_at − retrieval_bound_seconds`, or any other value, as an earliest capture time, an earliest measurement time or proof of freshness.

**AC5 — replace the last sentence ("For offline windows, the outcome and limitations equal v1.") with:**

> For a pair of offline windows, the outcome and limitations equal v1 and the comparison has `detection_count_bound: 'exact'`. Every message and label that names the kind of sample follows the windows' stored `acquisition.synthetic` value, not the method version. The live-page method document's `uncertainty` text is exactly `Sample only: one recent-search page or a synthetic fixture; not independent statistical proof or complete market coverage.`

**AC8 — append:**

> For an offline window the live-page version applies the installed v1 eligibility. `no_signal` is never recorded for a `saturated_sample` window. The judgments of a saturated non-crossing result stay retained under the installed lifecycle, and a repeated request reopens the same assessment without a second model call.

**AC9 — append:**

> No environment variable, configuration key, CLI flag, HTTP parameter, form field or stored value supplies `method_version` to an owner constructor. Every owner construction under `src/` omits the argument.

**AC13 — append:**

> `docs/monitoring.md` states that W02 is open, that both live-page versions are implemented and not enabled, and that enablement needs a recorded human acceptance of W02 and a separate change. The drafted amendment restates the three W02 rules, limits them to the new method versions, states that v1 behavior and history are unchanged, and states that receipt time gives an upper bound only. `docs/monitoring.md` and the decision file keep the repository's documentation writing rule (ASD-STE100, marketing terms explained on first use, headings unchanged).

### Changed rows (ready to paste)

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R7 | C2.3 | Offline complete pair (B 2, D 5) under v1 and under live-page volume | both `significant_change`, limitations `[]`; counts equal; method versions differ; two distinct assessments (different pair digests); the live-page comparison has `detection_count_bound: 'exact'`; both notification messages are exactly `Synthetic sample volume threshold crossed: 2 → 5 distinct X posts. Market coverage is unknown.` | AC5, AC9 |
| R37 | C5.1 | Live-page volume notification, saturated crossing (B 2, D 10) | message exactly `X recent-search sample volume threshold crossed: 2 → at least 10 distinct X posts (lower bound; more provider results were not collected). Market coverage is unknown.` | AC7 |
| R66 | C5.1 | Live-page semantic notification for R57 | message exactly `Provisional automated possible quality-controversy signal in the supplied X sample. No verified controversy or change-over-time claim. Counts are lower bounds; more provider results were not collected.`; unsaturated live-page and v1 messages unchanged | AC8 |

R36 is unchanged.

### Added rows (ready to paste)

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| R67 | C2.6 literal vs derived | Live page returns 3 records inside the window, no `next_token`, none withheld; two texts contain `cushion`, one text is `cush ion compact` | `coverage.scanned_records: 3`, `selected_records: 2`, `unassessable_records: 0`; sample rule `complete_sample`; the third record is not a member and does not make the page incomplete | AC4 |
| R68 | — real poll path | Standard topic; B (2 posts) and D (5 posts) saved through `RecentPolling.run_due` with simulated HTTP only, no `next_token`; then the same with `next_token` on D's response | first: both windows `complete_sample`; live-page volume `significant_change`, limitations `[]`, `detection_count_bound: 'exact'`; v1 on the same pair `not_assessable`, `['collection_incomplete']`. With `next_token`: D is `saturated_sample`; `significant_change`, `['collection_saturated']`, `'lower_bound'`. One HTTP request per window | AC4, AC5, AC7, AC10, AC11 |
| R69 | C5.1 selection | Every construction of `QuantitativeAlerts` and `SemanticAlerts` under `src/` (`smi_review/app.py`, `smi_monitoring/context/store.py`, `smi_monitoring/store.py`, `smi_review/quality/store.py`); the review application built from the pilot configuration; a browser detect request that carries an extra `method_version` field | no call site passes `method_version`; new assessments made through the application have method versions `distinct-post-volume-v1` and `bounded-quality-controversy-v1`; the extra field gets the installed handling of unknown fields and never yields a live-page assessment | AC9 |
| R70 | — controversy, offline | Live-page semantic owner: offline window with fixture coverage `complete`, model returns 2 concern + 2 counterposition distinct posts; separately an offline window with coverage `partial` | first: `possible_controversy`, `collection_saturated` not in limitations, method version `bounded-quality-controversy-live-page-v1`; second: `not_assessable`, reason `collection_incomplete`, zero model calls | AC8 |
| R71 | — controversy, retention | The R58 assessment read again; then `detect` repeated with the same request ID, and with a new request ID for the same window and configuration | judgments present with resolved spans while support is current; `alert_id` null; both repeats return the same assessment; total model calls 1 | AC8 |
| R72 | C4.1 doc | `docs/monitoring.md` text on `metrics_retrieved_at` and `retrieval_bound_seconds` | states the upper bound only and that `retrieval_bound_seconds` is the request duration; no sentence gives an earliest capture or measurement time or a freshness claim | AC2, AC13 |
| R73 | C4.1 doc | `docs/monitoring.md` sections that name the live-page versions | state that W02 is open, that the versions are not enabled in the product, and that enablement needs recorded human acceptance and a separate change | AC13 |
| R74 | — volume | B saturated (10 posts) + D saturated (10 posts), live-page volume | `not_assessable`; limitations include `collection_saturated`; comparison `null`; no alert | AC7 |

## Decisions

1. **Q1 — Option C.** W02 stays open. I do not accept it for the human; the briefing position for W02 is ESCALATE and the decision file requires actual human direction. Build per the contract with no enablement and no ADR edit. My recommendation to the human stays "accept all three".
2. **Q2 — Option A.** The versions are selectable only by the trusted `method_version` constructor argument. No product path selects them (AC9 addition, R69). Enablement is a separate change after a recorded W02 acceptance.
3. **Q3 — Option A.** A withdrawn record, an unassessable record, a reached record limit or a withheld record makes the page `incomplete`. Only `pagination_remaining: true` means saturation. A returned record outside the window or without the literal query is not a member and does not affect the class (R67).
4. **Q4 — Option A.** A saturated window makes the one model call. A crossing is `possible_controversy` with `collection_saturated`. A non-crossing is `succeeded` / `not_assessable` / `collection_saturated`, never `no_signal`. Judgments stay retained (R71).
5. **Q5 — Option A.** v1 `limitations` are unchanged. Saturation on a v1 assessment read is visible only as the nested window field `collection_saturated`.
6. **Q6 — Option A.** The builder is `tests/live_x_support.py`. It is not in `tests/support/` and not in product code. New `tests/` files need the exact human guard approval before the green record.
7. **Q7 — Option A for the value, with a changed meaning.** `retrieval_bound_seconds` is the stored `elapsed_seconds` verbatim. It is documented as the request duration. The proposed "no earlier than about" sentence is removed: receipt time is an upper bound only (AC2 addition, R72).
8. **Q8 — Option A with two changes.** In both saturated messages, "more results remained" becomes "more provider results were not collected" (R37, R66). An offline synthetic pair under the live-page volume version keeps the installed "Synthetic sample" message (R7).
9. **Additional decision — offline windows under the live-page versions.** The live-page versions apply the installed v1 rule to offline windows. Sample-kind wording follows the stored `acquisition.synthetic` value, and the method `uncertainty` text is the exact string in AC5.

## CONSTRAINTS (neutral)

1. W02 is open. Implement and test both live-page versions. No product composition, configuration key, environment variable, CLI flag, HTTP parameter, form field or stored value selects them. Every owner construction under `src/` omits `method_version`. The default is v1.
2. ADR 0019 and ADR 0023 are unchanged. The W02 amendment text is a draft section in `implementation-roadmap/decisions/002-x-metric-measurement-time.md`, marked not accepted. The W02 Status line is unchanged. The draft restates the three W02 rules, limits them to the new method versions, and states that v1 behavior and history are unchanged.
3. v1 is unchanged for every window kind: method documents, pair digests, stored rows, recomputed limitations, comparisons and notification messages. A v1 assessment read does not add `collection_saturated` to `limitations`.
4. Window reads return top-level `collection_saturated`, `metrics_retrieved_at` and `retrieval_bound_seconds` with the exact type rules of AC1 and AC2. `null` means unrecorded. Offline windows return `null` for all three. No column, row, backfill or write is added, and no read substitutes `imported_at` or another time.
5. `metrics_retrieved_at` is an upper bound on provider capture and metric-measurement time. `retrieval_bound_seconds` is the stored `elapsed_seconds` verbatim and is the request duration. No read, document or message states an earliest capture time, an earliest measurement time or freshness. Receipt time is never presented as a capture or source timestamp. Observation `captured_at` and `metric_measured_at` stay unchanged.
6. One public function in the recent owner classifies a window as `complete_sample`, `saturated_sample`, `incomplete` or `not_live`, with the closed condition list of AC4. A withdrawn record, an unassessable record, a reached record limit or a withheld record gives `incomplete`. Only `pagination_remaining: true` gives `saturated_sample`. A returned record outside the publication window or without the literal query is not a member and does not change the class. Both live-page versions use this function; there is no second definition.
7. Live-page volume: a comparable pair of `complete_sample` windows is assessed by the installed threshold rule with `detection_count_bound: 'exact'`. A `saturated_sample` baseline is `not_assessable`. A `saturated_sample` detection is `significant_change` only when its count, read as a lower bound, meets both thresholds, with `detection_count_bound: 'lower_bound'`. A saturated non-crossing is `not_assessable` with comparison `null`. `collection_saturated` is in `limitations` whenever an assessed window is saturated.
8. Live-page controversy: a `complete_sample` window is eligible. A `saturated_sample` window makes exactly one model call. A crossing is `possible_controversy` with `collection_saturated`. A valid non-crossing is status `succeeded`, outcome `not_assessable`, reason `collection_saturated`, with no alert; `no_signal` is never recorded for a saturated window. Its judgments stay retained under the installed lifecycle. An `incomplete` live window is a no-call `collection_incomplete` assessment.
9. Under the live-page versions an offline window gets the installed v1 eligibility and outcome. Every message and label that names the kind of sample follows the stored `acquisition.synthetic` value. The live-page volume method `uncertainty` text is exactly `Sample only: one recent-search page or a synthetic fixture; not independent statistical proof or complete market coverage.`
10. The full method document, including `version`, is pinned on each assessment. Reads, history, alerts and notifications evaluate each row by its stored version. An unknown stored version reads with its stored outcome and `method_version_unsupported`, without an exception. An unsupported `method_version` argument raises before any read or write. Reuse of a request ID across versions is a request conflict. The semantic cost operation records the selected version.
11. No path sends a second source request, follows `next_token`, stores the token or returns it in read output.
12. The shared builder is `tests/live_x_support.py`. It drives the real `XRecentRoute.collect` with simulated HTTP and saves through the public `save_collection_in_transaction` port. Its saved acquisition key set equals that of `RecentPolling.run_due` for an equivalent response. It makes no network call, needs no credential and creates no cost rows. At least one acceptance path for each sample class also runs through the real `RecentPolling.run_due` with simulated HTTP.
13. Notification strings are exactly those in R36, R37, R38, R7 and R66.
14. No schema or DDL change, no CLI change, no `/api/v1` change and no HTML view change. Existing tests pass unmodified. No skip, xfail or deselection is added. New `tests/` files need the exact human guard approval before the green record.
15. `docs/monitoring.md` and the `recent`, `alerts` and `semantic` AGENTS.md files describe the implemented projections, the sample function, both versions and their selection. `docs/monitoring.md` states that W02 is open and that the versions are not enabled. `docs/monitoring.md` and the decision file follow the repository's documentation writing rule and keep their headings.
16. Verification uses real PostgreSQL and simulated external I/O only. The completion report states that W02 is open, that no live provider call was made, and that no live alert, live readiness or product enablement is claimed.

## Rationale

**W02 (Q1, Q2).** The spec says the live-page versions are enabled only under an accepted W02, and the decision file says the recommendation is not consent. The human was asked on 2026-11-07 and has not answered. The build does not depend on the answer: projections, the sample rule, both versions, the builder and the draft amendment are the same in either case. A trusted constructor argument is the smallest gate that keeps the acceptance tests executable. A configuration gate adds an S02 configuration edge that the spec excludes, and holding the code back blocks S20, S21, S23 and S24, which consume the rule and the builder. R69 closes the list of ways the argument can be reached (lesson ANSWER-001).

**Receipt time (Q7).** W02 rule 1 gives an upper bound only. The stored duration tells how long the request took. It does not tell when the provider captured a post or measured a metric, because the provider can serve cached values. `docs/monitoring.md` already says that the local retrieval time is not a source timestamp or proof of freshness. The proposed "no earlier than about" sentence would add a lower-bound claim that nothing supports and that S23 could later read as a measurement age. The value itself stays the stored number, as the spec names it.

**Sample rule (Q3).** The route sends the window's `start_time` and `end_time` and an exact-phrase query, so an absent `next_token` does mean that the provider returned all its results for that window. Each of the four loss cases removes records that the provider did return, so the page is no longer that complete result set. Treating truncation as saturation would give saturation two meanings; an operator avoids truncation with `max_records` of 10. R67 fixes the opposite case: local filtering by literal query is the topic's own definition and is the same for baseline and detection, so it must not make every real page incomplete. R68 applies lessons ANSWER-003 and ANSWER-004: the rule is shown on windows saved by the real poll path, not only by the builder, so a rule that classified every real window as incomplete would fail a row.

**Controversy (Q4).** The spec applies the lower-bound rule to the controversy thresholds, so the call must be made: without it no lower-bound crossing can exist. Distinct-post counts on a saturated page can only rise with more pages, so a crossing stays valid and a non-crossing is unknown, not `no_signal`. The judgments are exact-input positions under the normal policy lifecycle, and clearing them would discard paid, valid support. R71 keeps the installed one-call rule visible for this new outcome.

**v1 reads (Q5).** Adding a limitation to recomputed v1 output changes installed read behavior, which the spec forbids, and v1 already reports `collection_incomplete` for every live window. The window field carries the fact.

**Offline windows under the live-page versions (decision 9, Q8).** The proposed design kept v1 behavior for offline pairs but gave the live-page version one fixed message, "X recent-search sample …", and an uncertainty text without the synthetic statement. An offline synthetic fixture assessed under that version would then be announced as a live X sample. A fixture must not be presented as live evidence. Keying the wording on the stored `synthetic` value keeps one owner able to assess both window kinds, which is what a later enablement needs, without a false label. The exact strings are fixed now because S20 will translate them.

**Wording (Q8).** "More results remained" does not say where they remained. "More provider results were not collected" states the limitation in the product's own terms and matches ADR 0023's one-page rule.

**Builder (Q6).** A top-level test module follows the existing `tests/*_support.py` pattern and keeps test fixtures out of product code. Driving the real route keeps the receipt from drifting.

**Documentation.** The repository rule is to separate implemented behavior from accepted future design. The versions exist but are not accepted product behavior, so the docs must say both things, and the ADRs must stay as accepted until the human decides.

## ESCALATE: none

No spec requirement must change. W02 is an existing open human decision, asked on 2026-11-07; this gate does not raise it again and S19 can complete without the answer. After S19, live alerts still cannot fire in the product until the human accepts W02 and a separate enablement change is made.
