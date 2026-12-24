# S21 contract

Lane: full — public /api/v1 change, additive DDL, protected files.

Status: plan. Checked against `d397cf1c` (S18, S19 and S20 installed; S20 product code head `3989a70f`). Source spec: `implementation-roadmap/specs/21-monitoring-history.md`, cited as "S21 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S21-A01 to S21-A06). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Design: `.scratch/product-design-2026-11/task3/r2/design-spec.md`, R2-STREAM, cited as "R2-STREAM". The marks S21-Q1 to S21-Q6 name open questions of `implementor/S21-plan-notes.md`. The text of this contract states the recommended option of each question. It becomes binding when the answer is recorded.

## Objective

A marketer sees the stream over time, recognizes the latest interval and inspects the own support of an older selected interval. S21 implements the R2-STREAM bounded history pages, the metric selector, the latest highlight, the independent shading of the selected window, the evidence links and the keyboard and table alternative. Engagement and shift show as unavailable until S23 and S24 return real method results. No fixture number is a default. (S21 §User outcome, §Scope)

## Definitions used by this contract

- **Owners**: recent owner `RecentMonitoring`; polling owner `RecentPolling`; volume owner `QuantitativeAlerts`; controversy owner `SemanticAlerts`. **History owner**: new module `smi_monitoring/history/`, class `MonitoringHistory`. It holds no SQL. It calls only the four owners and the registered series.
- **MR10**: `GET /api/v1/monitoring/topics/{topic_key}/history`. Governed. Query keys `metric`, `from`, `to`, `cursor`, `limit`, each at most one time. `metric` default `posts`. `limit` 1–50, default 12. `from` and `to`: ISO 8601 times with a UTC offset, at most 64 characters, `from` earlier than `to`.
- **History adapter**: new module `smi_review/history_reads.py`, class `HistoryReads`. It registers MR10 through `decisions.reply.read`, calls `MonitoringHistory.read` and composes the envelope with `compose_governed` (owner key `recent_x`, `request_time` set).
- **Known end**: the end of a stored window; the end of an attempt with no window; a due end.
- **Due end**: for one activation, `next_window_end` plus a whole number (0 or more) of pinned cadences, which has no window and no attempt, and which is not later than the bound of the activation. The bound of an enabled activation is the read time. The bound of a stopped activation is its `disabled_at`, and it is also earlier than the first known end of the next activation of the topic. A stopped activation with `disabled_at` null has no due end.
- **Interval row** (`intervals`, newest `interval_end` first). Keys: `interval_key`, `interval_start`, `interval_end`, `interval_count`, `status`, `reason`, `window_id`, `topic_version`, `activation_id`, `sample_kind`, `collection_saturated`, `metrics_retrieved_at`, `joins_previous`, `point`.
  - One row for each stored window (`interval_key` `window:<window_id>`), one for each attempt with no window (`attempt:<occurrence_id>`), one for each unbroken run of due ends of one activation (`missed:<activation_id>:<first end>`), and one for each gap (`gap:<gap start>`).
  - A window or an attempt with the same end is one row. The window has priority.
  - The start of an attempt or of a due interval is its end minus the window length that its topic version pins. A run row starts at the start of its first interval and ends at its last end. `interval_count` is the number of its ends. A window or attempt row has `interval_count` 1. A gap row has null.
  - A gap is the time between two consecutive known rows that no known row covers. No gap row is before the oldest or after the newest known row.
- **Status and reason of a row** (closed sets `HISTORY_STATUSES`, `HISTORY_REASONS`):

  | `status` | Case | `reason` |
  |---|---|---|
  | `collected` | window with class `complete_sample` or `saturated_sample`, or an offline window with `collection_status` `complete` | null |
  | `partial` | window with class `incomplete`, or an offline window with `collection_status` `partial` | `partial_collection` |
  | `missing` | offline window with `collection_status` `missing` | `collection_missing` |
  | `missing` | attempt with no window | `attempt_waiting`, `attempt_dispatched`, `attempt_uncertain` or `attempt_discarded` |
  | `missing` | run of due ends | `due_not_attempted` |
  | `not_scheduled` | gap | `stop_time_not_recorded` when a stopped activation with `disabled_at` null has its `next_window_end` in the gap or at its end; if not, `no_active_schedule` |
  | `unavailable` | window that lost current support | `support_unavailable` |
  | `unavailable` | window with a document that cannot be read | `window_unreadable` |

  The class is `live_page_sample` of the recent owner. `unavailable` has priority over the other window cases. **Current support** of a window: its policy permits process, display and retain now, and each member capture has its body for process and for display.
- **Point** (`point`; null for a row with no window and for a metric with state `unavailable`). Keys: `value`, `unit`, `bound`, `numerator`, `denominator`, `support_ids`, `measurement_age_seconds`, `reason`, `assessment_id`, `method_version`, `comparison`. `measurement_age_seconds` is the age of the native measurement as an upper bound, or null for a metric that has no native measurement. `bound` is `exact`, `lower_bound` or null. With `value` null, the fields `bound`, `numerator`, `denominator` and `measurement_age_seconds` are null and `support_ids` is `[]`. `comparison` has exactly `state`, `outcome`, `assessment_id`, `baseline_window_id`.
- **Point reasons** (closed set `POINT_REASONS`): `support_unavailable`, `window_unreadable`, `collection_missing`, `not_assessed`, `assessment_not_usable`, `method_version_unsupported`, `point_unreadable`; null with a value.
- **Comparison states** (closed set `COMPARISON_STATES`): `not_assessed`, `available`, `not_assessable`, `withheld`.
- **Metrics** (`metrics`, in this order): `posts`, `matched_age_likes`, `coded_negative_share`, `controversy_inputs`, then each other registered key in registration order. Item keys: `metric_key`, `version`, `unit`, `state` (`available` or `unavailable`), `reason` (`method_not_installed` or null).
- **History frontier**: SHA-256 of the stored text of each source policy that a window of the topic names, and of the number of captures of the topic with no body.
- **Page entry**: the state of the one MR10 read that the screen shows.
- **Fixture H1** (literal; made through the real owners, clock at 13:30 on the same UTC day): topic `cushion`, cadence 60 minutes, window 60 minutes. Activation A, first end 06:00: live windows 06:00 (3 distinct posts, complete), 07:00 (0 posts, complete) and 08:00 (10 distinct posts, more pages remain); the attempt 09:00 is `uncertain`; A stops at 10:30. Activation B, first end 12:00: live window 12:00 (2 distinct posts and one record that is not assessable). MR10 of H1 for `posts`, `limit=12`:

  | # | `interval_start`–`interval_end` | `status` / `reason` | `interval_count` | `value` / `bound` | `joins_previous` |
  |---|---|---|---|---|---|
  | 1 | 12:00–13:00 | `missing` / `due_not_attempted` | 1 | `point` null | false |
  | 2 | 11:00–12:00 | `partial` / `partial_collection` | 1 | 2 / `lower_bound` | false |
  | 3 | 10:00–11:00 | `not_scheduled` / `no_active_schedule` | null | `point` null | false |
  | 4 | 09:00–10:00 | `missing` / `due_not_attempted` | 1 | `point` null | false |
  | 5 | 08:00–09:00 | `missing` / `attempt_uncertain` | 1 | `point` null | false |
  | 6 | 07:00–08:00 | `collected` / null | 1 | 10 / `lower_bound` | true |
  | 7 | 06:00–07:00 | `collected` / null | 1 | 0 / `exact` | true |
  | 8 | 05:00–06:00 | `collected` / null | 1 | 3 / `exact` | false |

## Acceptance criteria

1. **AC1 — One governed history read.** (S21 §Owners, §Data; FR-C05, OFR-C01)
   - `MonitoringHistory.read(topic_key, actor, *, metric_key, from_time, to_time, cursor, limit)` opens one `RecentMonitoring.moment(actor)`. Every fact of the answer comes from that moment and its one clock value.
   - `data` has exactly `topic_key`, `metric` (one item of `metrics`), `metrics`, `limit`, `from_time`, `to_time`, `latest_window_id`, `latest_window_end`, `loaded_from`, `loaded_to`, `intervals`, `next_cursor`.
   - `loaded_from` is the earliest `interval_start` and `loaded_to` the latest `interval_end` of the returned rows. Both are null with no row. Each time is UTC ISO 8601.
   - `content_state` is `governed`. The frontier, checked time and expiries come from `validity()` of the moment after every point is read.
   - The read makes no source request, no model call and no KB query. It writes nothing except the reconciliation and purge that the owner reads of S20 already do.
2. **AC2 — Intervals.** (S21 §Owners, §Data; S21-A01; S21-Q1)
   - The rows are those of the definitions. MR10 of H1 equals the table of H1.
   - `joins_previous` is true only when the next older row is a window row, both windows pin the same topic version, and the two ends are exactly one pinned cadence apart. It does not depend on the page.
   - `from` and `to` keep each row whose time overlaps the open range. A kept row is not cut.
   - `monitoring_poll_activations` gets the column `disabled_at TIMESTAMPTZ` (nullable). Both forms of `deactivate` set it to the clock of the owner when they change `enabled` to false. A repeated `deactivate` does not change it. An older stopped row keeps null. No actor is stored. `RecentPolling.read` keeps its keys.
   - The number of rows that one read builds is bounded by the stored windows, attempts and activations of the topic. It does not grow with the number of due ends in a run.
3. **AC3 — Paging and cursor.** (S21 §Owners, §Failure; S21-A02)
   - `next_cursor` is `<microseconds of interval_end of the last row>.<digest>`, or null when no older row exists. The digest binds the topic ID, the metric key, the metric version, `from`, `to` and the history frontier.
   - A new window, attempt or due end that is newer than the cursor position does not refuse the cursor. A changed history frontier refuses it.
   - A malformed cursor, a cursor of another scope and a cursor of another frontier are each 400 `invalid_request` with reason `invalid_monitoring_cursor`.
   - `latest_window_id` is the window of the topic with the greatest `window_end`, on each page and for each metric, `from` and `to`. It does not depend on the import time or on current support.
   - The size of an answer at every bound is at most 1,048,576 bytes with all requested rows. The reply path cuts no row.
4. **AC4 — Request rules.** (S21 §Owners; AT §Shared contract)
   - The check order is: query keys, topic key pattern, `limit`, `from`, `to`, `metric`, `cursor` form, topic, cursor digest. Only the first failure is returned.
   - An unknown or repeated query key, a bad `limit`, `from` or `to`, and an unregistered `metric` are 400 `invalid_request`, reason null. A bad or unknown topic key is 404 `monitoring_topic_not_found`.
   - MR10 adds no reason code. `M1_REASONS` keeps 54 codes. A database failure is 503 `unavailable`, reason null.
5. **AC5 — Metric `posts`.** (S21 §UI, §Invariants; S21-A01, S21-A03; S21-Q6)
   - Version `window-distinct-posts-v1`, unit `posts`. `value` and `numerator` are the number of distinct native posts of the window. `denominator` is the number of member captures. `support_ids` are the observation IDs of the members in member order.
   - `bound` is `lower_bound` for a row with status `partial` and for the class `saturated_sample`. If not, it is `exact`.
   - A row with status `unavailable` or `missing` that has a window gives `value` null and the point reason of the same name as its row reason.
   - `comparison` comes from the newest saved volume assessment with this window as detection window: none gives `not_assessed`; current support and an outcome other than `not_assessable` give `available` with that outcome; the stored outcome `not_assessable` gives `not_assessable`; lost support or an unregistered stored version gives `withheld` with `outcome` null. The number values of the comparison are not in MR10.
   - `measurement_age_seconds` is null for `posts` and for `controversy_inputs`. The row gives the receipt time in `metrics_retrieved_at`.
   - The state of the comparison does not change `value`.
6. **AC6 — Metric `controversy_inputs`.** (S21 §UI, §Invariants; S21-A03; S21-Q2)
   - Version: the stored method version of the assessment in `method_version`; the metric version is `controversy-input-posts-v1`. Unit `posts`. The point uses the newest saved controversy assessment of the window.
   - A usable assessment gives `value` and `numerator` as the number of distinct native posts that the model read, `denominator` as the number of distinct native posts of the window, `support_ids` as its input observation IDs, and the `bound` of AC5.
   - No assessment gives `not_assessed`. A blocked, failed or not usable assessment gives `assessment_not_usable`. An unregistered stored version gives `method_version_unsupported`.
   - `comparison.state` is `not_assessed`. A null point changes no row status and removes no evidence link.
7. **AC7 — Series registration.** (S21 §Owners; S21-A05; S21-Q3)
   - `MonitoringHistory.register(method_key, version, read_points, *, unit)` adds one series. `read_points(moment, topic, window_ids)` returns `{window_id: point}` for windows of one page. A window that the result leaves out has the point reason `not_assessed`.
   - `method_key` matches `[a-z][a-z0-9_]{0,79}`. `version` matches `[a-z0-9][a-z0-9.-]{0,79}`. `unit` is `posts`, `likes` or `percent`. A bad argument or a registered key raises `ValueError` at registration.
   - `matched_age_likes` and `coded_negative_share` have state `unavailable`, `version` null and reason `method_not_installed` until a series with that key is registered. MR10 for such a metric is 200 with the interval rows and `point` null.
   - A point with a wrong key set, unit, type or bound, a value that is negative or not finite, a numerator greater than its denominator, a null numerator with a unit other than `likes`, a measurement age that is negative or not finite, or more than 200 support IDs becomes `value` null with `point_unreadable`. The other points stay.
   - A registered series appears in the selector, chart, summary and table with its own unit, denominator and support. No client module changes. Only catalog entries give its name; without an entry, the name is the unknown-code text with the key.
8. **AC8 — Damage.** (AT §Shared contract; S21 §Invariants)
   - Each stored JSON value that MR10 decodes (settings, coverage, acquisition, policy, method, judgments, capture body) can be damaged in one row, and MR10 stays 200. The damaged window has status `unavailable` and reason `window_unreadable`, or the point reason of its method. The other rows are unchanged.
   - A damaged cadence of a revision gives no due end for its activation and `joins_previous` false. A window end that is not finite gives no row.
9. **AC9 — Lifecycle.** (S21 §Failure; S21-A04, S21-A06; PROP-27)
   - After a withdrawal, a revoked, expired or changed policy or a retention end, the next MR10 gives no value, count or support ID that depends on the lost input. The rows, their times and the other values stay.
   - A chart, summary, table, accessible name, legend or notice of the screen shows no value of a page entry after the entry ends. No closure and no detached element keeps it.
10. **AC10 — Chart.** (S21 §UI, §Invariants; S21-A01, S21-A02; R2-STREAM; UD-07)
    - The topic view of M1 has one new panel, `stream`, directly after `polling-state` and its attempts. It holds, in this order, the heading, the metric selector, the size selector, the state or notice, the inline SVG chart, the legend, the page controls, the summary and the table disclosure.
    - One pure function `chartRows(data)` gives each row its texts, marker, value and flags. The chart, the summary, the table and the accessible names read only its result.
    - Geometry (`viewBox` `0 0 720 240`): the plot is x 56–704 and y 16–192. x is proportional to UTC time from `loaded_from` to `loaded_to`. A point is at its `interval_end`. y is proportional from 0 to the greatest tick. The status lane is at y 208.
    - y ticks: the smallest step of 1, 2 or 5 times a power of 10, at least 1, that gives at most 6 ticks from 0 to the first multiple at or above the greatest value. A greatest value of 0 gives the ticks 0 and 1. No value gives no tick and a text. The unit is a label of the axis.
    - x ticks: the smallest step of 1, 3, 6, 12 hours, 1, 7, 30, 90, 365 or 3,650 days that gives at most 6 labels at multiples from the UTC epoch. A label is `HH:mm`; the date `YYYY-MM-DD` is below the first label and below each label with another date. The axis has the text "UTC".
    - A line joins two consecutive loaded rows only when both have a value and the newer has `joins_previous` true. No line crosses a missing, not scheduled, unavailable, unloaded or nonadjacent interval. No value is interpolated.
    - Markers have different shapes: exact value, exact zero, lower bound, no value, missing, not scheduled. The legend names each shape that the page holds.
    - The latest window has the text "Latest" and a `#E6002A` marker with a dashed outline. The selected window has the text "Selected" and an `#F4ABAF` band from its start to its end. Both show when one window is latest and selected.
    - The only colours are `#E6002A`, `#F4ABAF`, `#3E3A39` and `#FFFFFF`. No inline style, script, image, animation or library is used.
11. **AC11 — Values in text.** (S21 §UI, §Invariants; S21-A01, S21-A05; UD-03)
    - An exact value shows as the number with its unit. An exact 0 of `posts` also shows "zero eligible observations in this bounded sample". A lower bound shows "at least N". Null shows the text of its reason and never a number or a dash alone. A measurement age shows as "at most".
    - The table has one row for each interval row with the same text as the chart: start, end, count of intervals, status, reason, value, numerator and denominator, sample kind, receipt time as "not later than", comparison state, and the "Latest" and "Selected" marks.
    - The panel and the summary show the ten result items of AT §Shared contract: decision (comparison state or no comparison), population (distinct X posts), market coverage (unknown), source coverage (row status and sample kind), time window, metric version with the definition text of the metric and the method version, evidence (number of support IDs and the evidence control), uncertainty (bound), freshness (receipt time and measurement age) and limits.
    - The panel states that the chart shows bounded query samples and that market coverage is unknown. It states the loaded range and, with `next_cursor`, that older intervals are not loaded.
    - Each producer value of `HISTORY_STATUSES`, `HISTORY_REASONS`, `POINT_REASONS`, `COMPARISON_STATES`, metric keys, units, versions, bounds and metric states has an EN and a KO catalog text. Null, an unreadable value, a wrong type and an unknown code each have a catalog text.
    - A language change changes texts only. It starts no read and keeps the metric, size, page, selection, focus and open table.
12. **AC12 — Selection and summary.** (S21 §UI, §Failure; S21-A02; R2-STREAM)
    - A row with a window is selectable. A row with no window is not selectable and is not a button.
    - To select a window sets the installed key `?window=<window_id>` and pushes one history entry. The installed inspector kind `monitoring_window` shows its evidence. MR10 is not read again.
    - The summary shows the selected window under the heading "Selected interval". With no selection it shows the latest window under "Latest interval". When that window is not in the loaded page, the summary shows only that fact and the control that opens its evidence.
    - The summary shows the value, numerator, denominator, number of support IDs, sample facts, comparison state and, with a saved assessment, a control that selects it (`?assessment=<method>:<id>`). It shows no comparison number.
    - Selecting an older window does not move the "Latest" mark or text.
13. **AC13 — State facts of the client reducer.** (S21 §Owners, §Failure; S21-Q4)
    - New pure module `monitoring-history.mjs` exports `initialHistory`, `reduceHistory(state, event)`, `offers(state)`, `readKey(state)`, `chartRows` and `chartLayout`. It uses no DOM, clock or request.
    - Facts, with each start and each end:

      | Fact | Starts or changes | Ends |
      |---|---|---|
      | HF1 metric | topic opened (`posts`); metric chosen; refused read with no cursor (`posts`) | topic left |
      | HF2 size | topic opened (12); size chosen (6, 12 or 24) | topic left |
      | HF3 cursor | "Older" with the shown `next_cursor` | "Newest"; metric or size chosen; refused read; topic left |
      | HF4 page entry | an answer of the current read key | another read key; withheld, expired or invalid metadata; failed read with no lease; topic left; screen closed |
      | HF5 selection | address with one valid `window` key | address without it, with an `assessment` key only, or of another view |
      | HF6 focus row | page shown (latest selectable row, else the newest selectable row); arrow, Home, End, focus or selection of a row | page with no such row (then as at the start); page entry ended |
      | HF7 restart notice | a refused read with a cursor | the next metric, size, "Older" or "Newest" event; topic left |
      | HF8 open table | the disclosure opened | the disclosure closed; topic left |

    - A refused read is a 400 answer of the current read key. With a cursor it clears the cursor, starts one read of the newest page and shows the notice. With no cursor and a metric other than `posts` it sets `posts` and starts one read. With no cursor and `posts` it shows the failure state with a retry.
    - An answer of another read key changes nothing.
    - `offers(state)` gives the enabled controls: metric and size always while a topic is open; "Older" only with a shown `next_cursor`; "Newest" only with a cursor; selection only for a loaded row with a window; retry only in a failure state. An event of a control that is not offered changes nothing.
14. **AC14 — Freshness.** (S21 §UI; S21-A06; AT §Shared contract)
    - The panel opens one view of the shared freshness controller with the key `monitoring-history:<topic>:<metric>:<size>:<cursor>`. It has no other timer and no other read. The chart, the summary and the table have the lease of that one entry.
    - The selected evidence keeps its own view and lease (`monitoring-window:<id>:<cursor>`, S20). The end of one lease does not change the values of the other.
    - An accepted M1 command starts no extra read of MR10; the timer, the focus event and the navigation event do.
15. **AC15 — Keyboard and focus.** (S21 §UI; R2-STREAM; UD-07)
    - The chart has one tab stop, the focus row. On a chart point: ArrowLeft and ArrowRight go to the next older and newer selectable row, Home and End to the oldest and the newest, Enter and Space select. A key with Ctrl, Meta or Alt, a key during IME composition and a repeated Enter or Space do nothing.
    - These keys have an effect only when the focus is on a chart point. A field, a button, the disclosure and a table button keep their native keys.
    - Each point is a button for assistive technology with an accessible name (time, status, value text, "Latest", "Selected") and `aria-pressed`.
    - A new render keeps the focus on the same row or control. When it no longer exists, the focus goes to the panel heading. A render never takes the focus from outside the panel.
    - The table disclosure has one ordinary button for each selectable row. Every fact and every selection of the chart is also in the table.
16. **AC16 — Model checker.** (S21 §Owners; AC13)
    - `tests/client/monitoring-history-check.mjs` explores the reducer against a model server with two metrics, three pages, a second writer, a policy change and a lost answer. Its oracle computes HF1 to HF8, the read key, the effects and the control table from the events and AC13. It does not read the reducer state.
    - Each fact and each rule of AC13 has one positive oracle and one named mutation that the checker finds. An exemption names an AC of this contract.
    - The run writes the number of states and transitions, the depth, the seconds and the controls offered per reached state.
17. **AC17 — Composition, compatibility and documents.** (S21 §Data, §UI)
    - S21 retires no page, form or route. The installed routes stay, and MR10 is the only new route.
    - `docs/monitoring.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/roadmap.md`, `docs/user-guide.md`, `docs/client-review-checklist.md` and the named `AGENTS.md` files describe the installed behavior. The table count stays 97.
    - The human checklist of S21 has the state "not run", names one existing Node test for each step, and is not a gate.

## Edge-case table

Times without a date are of the UTC day of H1. "H1" as input means MR10 of H1 for `posts`.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | S21-A01, C8.1 | H1, made with `activate`, `run_due`, `deactivate` | the eight rows of the H1 table; `latest_window_id` is the 12:00 window; `loaded_from` 05:00; `loaded_to` 13:00; `next_cursor` null | AC1, AC2 |
| E02 | S21-A01 | `chartRows` and the table over the recorded answer of E01 | eight table rows; values "at least 2", "at least 10", "0" with the zero text, "3"; four rows with a reason text and no number | AC10, AC11 |
| E03 | S21-A01 | Lines of H1 | exactly two lines: 06:00–07:00 and 07:00–08:00 | AC10 |
| E04 | S21 §UI | Geometry of H1 | x of 06:00, 07:00, 08:00, 12:00, 13:00: 137, 218, 299, 623, 704; y of 3, 0, 10, 2: 139.2, 192, 16, 156.8; y ticks 0, 2, 4, 6, 8, 10 | AC10 |
| E05 | S21 §UI | x labels of H1 | 06:00, 09:00, 12:00; the date below 06:00 only | AC10 |
| E06 | S21-A02 | H1, select the 06:00 window | address `?window=<id>`; the inspector shows that window; summary value 3 under "Selected interval"; "Latest" stays on 12:00; no new MR10 read | AC12 |
| E07 | S21-A02, C2.2 | H1 with `limit=3`, follow `next_cursor` | rows 1–3, 4–6, 7–8 of H1; the last `next_cursor` null; `latest_window_id` equal on each page | AC3 |
| E08 | S21-A02 | Chart of page 1 of E07 | no line; no marker of rows 4–8; the text that older intervals are not loaded; the 12:00 window is latest | AC10, AC11 |
| E09 | S21-A02 | Page 2 of E07, no selection | the summary says that the latest interval is not in the loaded range and offers its evidence; no value of page 1 | AC12 |
| E10 | S21-A03 | Offline pair 09:00 (2 posts) and 10:00 (6 posts), volume assessed as `significant_change`; withdraw one post that only the 09:00 window holds | the 10:00 point: `value` 6 `exact`, `comparison.state` `withheld`, `outcome` null; the 09:00 row `unavailable` | AC5, AC9 |
| E11 | S21-A03 | A usable controversy assessment; set its stored `method.version` to `future-v9` with SQL | `controversy_inputs`: null, `method_version_unsupported`; `posts` of the same window unchanged; MR5 still gives the captures | AC6 |
| E12 | S21-A03 | A window with no volume assessment | `value` unchanged; `comparison` `{not_assessed, null, null, null}` | AC5 |
| E13 | S21-A03 | A volume assessment with a baseline below the minimum | `comparison.state` `not_assessable`, `outcome` `not_assessable`; `value` stays | AC5 |
| E14 | S21-A04 | Withdraw one of the 10 posts of the 08:00 window of H1 | row 6: `unavailable`, `support_unavailable`, `value` null, `support_ids` `[]`; the other seven rows unchanged; no "10" in the chart, table, summary or accessible names | AC9 |
| E15 | S21-A04 | The selected window is the withdrawn one | the summary shows the reason text; the inspector shows the S20 withdrawn state | AC9, AC12 |
| E16 | S21-A05, C8.6 | Register the stub `stub_metric`, unit `percent`, numerator 1, denominator 4, value 25 for one window, with no catalog entry | the selector has the unknown-code text with `stub_metric`; chart, table and summary show 25 percent, 1 of 4 and its support count; no client file changes | AC7 |
| E17 | S21-A05 | Register `matched_age_likes` with a stub series | the item stays in position 2 with state `available`, its version and reason null | AC7 |
| E18 | S21-A05 | MR10 `metric=coded_negative_share` with no series | 200; eight rows of H1; each `point` null; the chart shows the text of `method_not_installed` and no y tick | AC7, AC10 |
| E19 | S21-A05 | Saturated live window with 10 posts | `bound` `lower_bound`, row `collected`; lower-bound marker; "at least 10" in the chart, table and summary | AC5, AC11 |
| E20 | S21-A06, C6.12 | Panel open; revoke the display right; the timer fires | the next answer has no value; chart, summary and table show the reason text; no page load; one MR10 read | AC9, AC14 |
| E21 | S21-A06 | As E20, but each later read fails | the values stay until the deadline of the last answer, then the failure state with a retry | AC9, AC14 |
| E22 | S21 §Invariants | Offline window with `collection_status` `complete` and 0 members | `value` 0, `bound` `exact`, `denominator` 0; the zero text | AC5, AC11 |
| E23 | S21 §Invariants | Live window with class `incomplete` and 0 members | `partial`, `value` 0, `lower_bound`; "at least 0"; no zero text and no zero marker | AC5, AC11 |
| E24 | S21 §Invariants | Offline window with `collection_status` `missing` | `missing`, `collection_missing`; `value` null; the window stays selectable | AC2, AC5 |
| E25 | S21 §Owners | Two captures of one native post in one window | `value` 1, `denominator` 2, two support IDs | AC5 |
| E26 | S21 §Owners | A usable controversy assessment of a window with 3 posts and 4 captures | `value` 3, `denominator` 3, four support IDs | AC6 |
| E27 | S21 §Owners | A blocked, then a failed controversy assessment as the newest one | null, `assessment_not_usable` for each | AC6 |
| E28 | S21 §Owners | An older usable and a newer usable assessment of one window with another configuration | the point has the ID of the newer one | AC5, AC6 |
| E29 | S21-Q1 | Enabled activation, cadence and window 60 minutes, `next_window_end` 10:00, no worker, read at 14:30 | one row 09:00–14:00, `missing`, `due_not_attempted`, `interval_count` 5; at 15:00 the count is 6 and the `interval_key` is the same | AC2 |
| E30 | S21-Q1 | Enabled activation, cadence 1 minute, `next_window_end` T, no worker, read at T plus 10,079 minutes | one row with `interval_count` 10,080; the read builds no list of ends | AC2 |
| E31 | S21-Q1 | Stop before `next_window_end`, next activation 5 cadences later | no `missing` row; one gap row `no_active_schedule` | AC2 |
| E32 | S21-Q1, C6.5 | The same data with `disabled_at` set to null with SQL (row of before S21) | no `missing` row; the gap reason is `stop_time_not_recorded` | AC2 |
| E33 | C6.1 | `deactivate(key, actor)` and `deactivate(key, actor, activation_id=...)`, each two times with the clock moved between | the first call sets `disabled_at`; the second changes nothing; results as in S20 | AC2 |
| E34 | S21 §Owners | A manual window at the end of a due interval, inside a run of 5 | the window row and two run rows; the counts and the window give 5 | AC2 |
| E35 | S21 §Owners | A manual window with the same end as an `uncertain` attempt | one row, `window:<id>` | AC2 |
| E36 | S21 §Owners | Window 120 minutes, cadence 60 minutes, two adjacent windows | no gap row; `joins_previous` true for the newer | AC2 |
| E37 | S21 §Owners | Two windows one cadence apart, with topic versions 1 and 2 | `joins_previous` false; no line | AC2, AC10 |
| E38 | S21 §Owners | Adjacent rows 6 and 7 of H1 on different pages (`limit=6`) | row 6 has `joins_previous` true; no line starts at the edge of the page | AC2, AC10 |
| E39 | S21 §Owners | The attempt states `waiting`, `dispatched`, `uncertain`, `discarded`, each with no window | `missing` with the reason of the state; no attempt reason or cost ID in MR10 | AC2 |
| E40 | S21 §Owners | A topic with no window, attempt or activation | 200; `intervals` `[]`; `loaded_from`, `loaded_to`, `latest_window_id`, `next_cursor` null; the empty text; no chart | AC1, AC10 |
| E41 | S21 §Owners | One row only | the chart shows the row; x from its start to its end; no division by zero | AC10 |
| E42 | S21 §Failure | An older window collected last (import order differs from end order) | `latest_window_id` is the window with the greatest end | AC3 |
| E43 | C2.1 | `from` 07:30, `to` 09:30 on H1 | rows 4, 5 and 6 of H1, not cut; `latest_window_id` is the 12:00 window | AC2, AC3 |
| E44 | C2.3 | H1 with and without `from` and `to` | each filtered row equals a row of the full result | AC2 |
| E45 | C2.4 | `limit` 0, 51, `+5`, `05`, empty | each 400 `invalid_request`, reason null; no owner call | AC4 |
| E46 | C2.4 | `limit` 1 and 50 | 200 | AC4 |
| E47 | C2.4, C3.10 | `from` with no offset; `from` equal to `to`; `from` later than `to`; `from` with 300,000 digits of fraction; `9999-12-31T23:59:59-05:00` | each 400 `invalid_request`, reason null; no owner call | AC4 |
| E48 | C3.10 | `from=2026-10-28T09:00:00%2B09:00` | 200; `from_time` is `2026-10-28T00:00:00+00:00` | AC1, AC4 |
| E49 | C2.5 | App with no controversy threshold and a saved controversy assessment | `controversy_inputs` stays `available` and its points stay | AC6 |
| E50 | C2.7 | `[review]` maximum display age 10 s; a member with a retention end 5 s after the checked time; then 60 s after | `display_valid_until` is the checked time plus 5 s; then plus 10 s | AC1 |
| E51 | C2.8 | 130 windows of one topic, each one cadence apart; follow MR10 with `limit=50` | 50, 50 and 30 window rows; each ID one time | AC3 |
| E52 | C2.8 | 105 attempts with no window, spread over 105 ends | each attempt occurs one time over all pages | AC2, AC3 |
| E53 | C2.9 | Feature pair: a topic edit while an activation is enabled, then 2 ends pass | one `missing` run with count 2; the enabled activation row unchanged | AC2 |
| E54 | C2.9 | Feature pair: the runtime collects a window while page 2 is open | page 2 keeps its rows and its cursor; `latest_window_id` changes | AC3 |
| E55 | C2.10 | 50 windows one cadence apart with 100 members each, `limit=50`; then a stub series with 200 support IDs for each | 200; at most 1,048,576 bytes; 50 rows; `loaded_from` is the start of row 50 | AC3 |
| E56 | C2.11 | Each `next_cursor` of E07 and E51; also when the cursor window has damaged `coverage` | the next page with 200 | AC3, AC8 |
| E57 | C2.11, S21 §Failure | The cursor of page 1, then a withdrawal of one capture of the topic | 400 `invalid_request`, `invalid_monitoring_cursor` | AC3 |
| E58 | S21 §Failure | The cursor of `posts` with `metric=controversy_inputs`; with another `from`; with another topic | each 400, `invalid_monitoring_cursor` | AC3 |
| E59 | C3.11 | Cursor position of 21 digits, of 4,300 digits, negative, `Infinity`; digest too short; empty cursor | the negative position with a valid digest gives 200 and older rows only; each other one 400 `invalid_monitoring_cursor` | AC3, AC4 |
| E60 | C3.5 | `metric` two times; key `metric_key`; `metric=` empty; `metric=unknown` | each 400 `invalid_request`, reason null | AC4 |
| E61 | C3.5 | Topic keys `A`, 81 characters, unknown | each 404 `monitoring_topic_not_found` | AC4 |
| E62 | C3.7 | SQL damage of `coverage`, `acquisition`, the revision `document`, the policy `document`, the capture `body`, the assessment `method` and `judgments`: 5,000-digit integer (control 4,300), `10**400`, `1e400`, depth 10,000 (control 5,000), boolean and string in place of a number, the two times outside the UTC range | 200 for each; the damaged window or point as AC8; every other row equal to the row before the damage | AC8 |
| E63 | C3.7 | The revision `cadence_minutes` as 0, `true` and `"60"` | no due end of that activation; `joins_previous` false | AC8 |
| E64 | C3.7 | `next_window_end` of an activation as `infinity` and `-infinity` | 200; no run row of that activation | AC8 |
| E65 | C5.1 | Each code of the new sets and each metric key, unit and version, in EN and KO | the catalog text at the chart, table and summary leaf; no code token in a visible text | AC11 |
| E66 | C5.2 | `status` `future_status`, `reason` a number, `value` a string, `point` a list | the unknown-code or unreadable text; no exception; no number drawn | AC11 |
| E67 | C5.5 | Class and bound of the 08:00 and 12:00 windows of H1 | equal to `live_page_sample` of the recent owner; no second rule in the history owner | AC5 |
| E68 | C5.6 | Every leaf of the MR10 data | one kind in one display schema; each catalog key of S21 exists in EN and KO | AC11 |
| E69 | C6.1 | MR1 to MR9, MC1 to MC6 and `RecentPolling.read` over H1 before and after S21 | the same bodies and keys | AC17 |
| E70 | C6.2 | Two MR10 reads over H1 with no lost support | no row changes in any table | AC1 |
| E71 | C6.1 | Run `migrate` two times over a database of `d397cf1c` with stopped and enabled activations | one new nullable column; each old value unchanged; 97 tables | AC2, AC17 |
| E72 | C6.6 | Status paths: rows, no row, unavailable metric, all support lost | the same `data` keys in each | AC1, AC7 |
| E73 | C6.7 | Point `value` for a window against MR5 of the same window | the number of distinct `native_id` over all member pages | AC5 |
| E74 | C6.8 | Process clock 10 ms and 1 s behind the database clock, and 1 s ahead | governed with data; no exception | AC1 |
| E75 | C6.10 | `deactivate` and `run_due` at the same time (barrier) | one order; `disabled_at` is set one time; the read shows the collected window or the missed end, not both | AC2 |
| E76 | C6.11 | The routes and pages of `d397cf1c` | each one installed with the same answer; MR10 is the only added route | AC17 |
| E77 | C6.13, HF1, HF3 | Page 2 open; choose another metric | cursor cleared; one read of the newest page of that metric; the old page is not shown | AC13 |
| E78 | C6.13, HF4 | Read of `posts` pending; choose `controversy_inputs`; the answers arrive in both orders | only the answer of the current key shows | AC13 |
| E79 | C6.13, HF3, HF7 | Page 2 open; a revalidation gives 400 | the page goes away; one read of the newest page; the notice shows; it goes away with the next choice of a control | AC13 |
| E80 | C6.13, HF1 | Metric `stub_metric` chosen; the server restarts without it and gives 400 | metric `posts`, one read; a second 400 gives the failure state with a retry and no loop | AC13 |
| E81 | C6.13, HF5 | Select A, select B, Back, Forward | the summary and band follow the address; MR10 is not read; "Latest" does not move | AC12, AC13 |
| E82 | C6.13, HF5 | `?window=` with an unknown ID, a malformed ID, and with `assessment` | unknown: the summary says not in the loaded range; malformed: no selection; both keys: the assessment is selected (S20 rule) | AC12, AC13 |
| E83 | C6.13, HF6 | The focus row leaves the page at a revalidation | the tab stop goes to the latest selectable row; the focus goes to the heading only when it was on the lost row | AC13, AC15 |
| E84 | C6.13, HF8 | Table open; a revalidation, a metric change, a language change | the table stays open | AC11, AC13 |
| E85 | C6.13 | Leave the topic with a read pending, then open another topic | the late answer changes nothing; metric `posts`, size 12, no cursor, no notice | AC13 |
| E86 | C6.13 | Each control event that `offers` does not give, in each reached state | the state is the same object; no effect | AC13, AC16 |
| E87 | C6.13 | Each mutation of AC16 | the checker names the broken rule | AC16 |
| E88 | C6.12 | A read of the shown key started before a policy change and arrived after it | the shared controller rule; the next revalidation removes the values; no older answer replaces a newer one | AC14 |
| E89 | C6.12 | Envelope of MR10 for each content state: governed, withheld, expired metadata, invalid metadata, error with a lease, error with no lease | shown; cleared; cleared; cleared; kept to the deadline; failure state | AC14 |
| E90 | C6.12 | The lease of MR10 ends while the inspector has a valid lease, and the reverse | only the values of the ended entry go away | AC14 |
| E91 | S21-A06 | After E20, a language change and a search in all elements, attributes and handlers of the detached nodes | no value, count or support ID of the old entry | AC9 |
| E92 | AC15 | Focus on a chart point: ArrowLeft, ArrowRight, Home, End | the focus row moves over the selectable rows only; at the end it stays | AC15 |
| E93 | AC15 | Focus on a chart point: Enter, then Space, then Enter with `repeat` | the first selects; the second keeps the selection and adds no history entry; the third does nothing | AC12, AC15 |
| E94 | AC15 | Focus on a chart point: Ctrl, Meta or Alt with ArrowLeft; Enter with `isComposing` or key code 229 | nothing; the default action is not stopped | AC15 |
| E95 | AC15 | Focus on a row that has no window (not reachable) or on the SVG | no key has an effect | AC12, AC15 |
| E96 | AC15 | Focus on the metric select, the size select, "Older", "Newest", the disclosure, a table button: ArrowLeft, Home, Enter, Space | the native action only; the focus row and the selection change only through a table button | AC15 |
| E97 | AC15 | "Older" to the last page with the focus on "Older" | "Older" is not offered; the focus goes to the heading of the panel | AC15 |
| E98 | AC15 | A revalidation with the focus on a point, on a table button, in the settings form | the focus stays on the same item; the form keeps its focus | AC15 |
| E99 | AC10 | Values 0; 1; 7; 101; 25.5 as the greatest value | ticks 0–1; 0–1; 0, 2, 4, 6, 8; 0, 50, 100, 150; 0, 10, 20, 30 | AC10 |
| E100 | AC10 | Loaded range of 1 hour, 40 hours, 400 days | at most 6 labels in each; each label is a multiple of its step in UTC; the browser zone has no effect | AC10 |
| E101 | AC10 | The latest window is also the selected one; the latest window has no value | both marks show; the latest mark shows in the status lane | AC10 |
| E102 | UD-07 | Colours, styles and elements of the new modules and CSS rules | the four colours only; no `style` attribute, `IMG`, `SCRIPT` or `IFRAME`; no network host | AC10 |
| E103 | C4.1 | `docs/local-review.md` | a section for MR10 and the panel outside the section of S20; the S21 row of the later-consumer table says "Installed in S21" | AC17 |
| E104 | C4.1 | `docs/monitoring.md` | the interval rules, the two metric definitions, the registration contract, `disabled_at` | AC17 |
| E105 | C4.1 | `docs/data-model.md` | `disabled_at` in the diagram and in the table row; the sentence on what changes in an activation names it; "all 97 installed tables" stays | AC17 |
| E106 | C4.2, C4.6 | The numbers 50, 12, 6, 24, 200 and 54 in the changed docs | equal to the constants of the code | AC17 |
| E107 | C4.4 | `git grep` for "no metric history projection" and for text that calls the monitoring history a target | each hit has the installed text, or it is a spec or planning snapshot that stays | AC17 |
| E108 | C4.5 | The documented `curl` line for MR10 and each checklist step | the line runs as written; each step names one existing Node test and has the state "not run" | AC17 |
| E109 | C4.8 | Docs sentences with "every", "all" or "never" on intervals | the docs say that values need retained and permitted captures, that a stop before S21 has no recorded time, and that a chart is not a census | AC17 |
| E110 | C8.1 | The client stub of MR10 | one recorded real answer of H1; a Python test makes it again and compares keys, list shapes and types | AC16, AC17 |
| E111 | C8.2 | Expected values of E01, E04 and E99 | literals of this contract | AC2, AC10 |
| E112 | C8.3 | Each test over all rows, codes or markers | it also asserts that the set is not empty | AC11 |
| E113 | C8.4 | Near misses: `bound` always `exact`; zero text for each 0; line without `joins_previous`; latest by import time | one test fails for each | AC5, AC10, AC11 |
| E114 | AC7 | `register` with a bad key, a bad version, unit `usd`, or a key that is registered | `ValueError`; the list of metrics is unchanged | AC7 |
| E115 | AC7 | Stub points: value -1, NaN, `true`, a wrong unit, numerator 5 of denominator 4, measurement age -1, 201 support IDs, an extra key, a list | each null with `point_unreadable`; a valid point in the same page stays | AC7 |
| E116 | AC7 | A stub that returns points for only 2 of 3 windows, and one point for a window outside the page | the third is `not_assessed`; the outside point is not in the answer | AC7 |
| E117 | AC1 | A policy that permits display but not process | rows `unavailable`; no value; MR5 keeps its own S20 rule | AC5, AC9 |
| E118 | AC1 | A reader who is not the monitoring operator | 200 with the same data | AC1 |
| E119 | AC4 | Database down | 503 `unavailable`, reason null; no connection text in the body | AC4 |
| E120 | PROP-15 | The panel and summary of H1 with no selection, for `posts` and for a stub with `measurement_age_seconds` 600 | each of the ten result items has one element with a catalog text; the stub shows "at most" 10 minutes | AC7, AC11 |
| E121 | AC14 | One MC4 accepted while the panel is open | one read of the topic (S20); no extra MR10 read before the timer | AC14 |

C1 not applicable: S21 matches, splits, normalizes and indexes no human text.
C2.6 not applicable: no graph or seed input.
C3.1, C3.2, C3.3, C3.4, C3.6, C3.8, C3.9, C3.12 not applicable: no request body, CLI, path, foreign language or stored text.
C4.3 not applicable: no second method version is added.
C4.7 is in Risk flags, "Existing tests that S21 changes".
C5.3 not applicable: no test helper and tool share a grammar.
C5.4 not applicable: S21 stores no code.
C6.3, C6.4, C6.9 not applicable: S21 adds no command.
C7 not applicable: S21 starts no external program.
C8.5 applies when an answer or a constraint changes a row.

## Interfaces touched

- **New modules**: `smi_monitoring/history/` (`__init__.py`, `store.py`, `codes.py`, `AGENTS.md`, `CLAUDE.md` symlink); `smi_review/history_reads.py`; client `monitoring-history.mjs` (reducer, rows, geometry), `monitoring-history-view.mjs` (DOM and SVG), `monitoring-history-display.mjs` (display schema and code maps).
- **Recent owner**: new `RecentSnapshot.window_spans(topic)` (window ID, version, start, end, cadence) and `RecentSnapshot.history_frontier(topic)`. Read only.
- **Polling owner**: column `disabled_at`; `deactivate` writes it; new `RecentPolling.schedule(moment, topic)` (activations and attempts with no window, source-free).
- **Volume and controversy owners**: new `newest_for_windows(moment, window_ids)`, which returns the installed `assessment` document of the newest record of each window.
- **Composition**: `smi_review/app.py` builds `MonitoringHistory` and adds `HistoryReads.routes()`; `smi_review/http.py` serves the three client modules.
- **M1 client**: `monitoring.mjs` puts the `stream` panel in the topic view and gives it the installed `nav`; `catalogs.mjs` gets the keys `monitoring.history*`; `review.css` gets the rules of the panel.
- **`/api/v1`**: MR10. No other route changes.
- **Tables**: one nullable column. No new table.
- **Docs**: the files of AC17. `AGENTS.md`: `smi_monitoring`, `smi_monitoring/recent`, `smi_monitoring/polling`, `smi_monitoring/alerts`, `smi_monitoring/semantic`, `smi_review`, `smi_review/static/client`.

## Out of scope

- The methods of S23 and S24, and each value of `matched_age_likes` and `coded_negative_share`.
- A retired page. The English window, alert, investigation and promotion pages stay until S22.
- Fields for `from` and `to`, a metric or a page in the address, zoom and pan (S21-Q4).
- A copy or cache of a value, a backfill of `disabled_at`, and a change of collection, retention or permission.
- A model call, a source request, a live gate, a credential and a cost change.
- The human browser checklist run (S25 and S35).

## Risk flags

- **Migration/DDL**: yes, if S21-Q1 is (a). One nullable column on `monitoring_poll_activations`. The installed-table count stays 97.
- **Auth, secrets, credentials, live provider**: no.
- **Public `/api/v1` change**: yes. One new governed read.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/`, CI and agent configuration no. Protected: the seven `AGENTS.md` files above and the existing tests below (S21-Q5).
- **Owner behavior for other callers**: `deactivate` writes one more column. Its results do not change (E33, E69).
- **Expected product diff size**: about 1,700 added lines in `src/`, about 2,800 lines of tests and fixtures, about 250 lines of docs. These numbers are estimates.

### Existing tests that S21 changes

| Test | Exact change |
|---|---|
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` | add `S21_ROUTES` with the MR10 route to the union and the count |
| `tests/test_graph_screen.py`, `STATIC_FILES` | add the three new client modules |
| `tests/test_task_reads_http.py:485-488` | count 7 → 8; add `smi_review/history_reads.py` |
| `tests/client/monitoring-harness.mjs` | add the MR10 route with the recorded answer to the stub routes |
| `tests/client/monitoring.test.mjs:55-64` | add the MR10 read to the exact list of reads; add `stream` after `attempts` in the exact list of panels |
| `tests/client/monitoring.test.mjs:449` | read count 8 → 9 |

No assertion becomes weaker.

Expected without change (read at `d397cf1c`, not run for this plan):

| Test | Reach of S21 |
|---|---|
| `tests/test_s20_monitoring_routes.py`, `tests/test_s20_docs.py` | `MonitoringReads` keeps 15 routes, 9 shapes and 54 reasons; the documents of S20 keep their section and tables |
| `tests/test_s20_client_display.py`, `tests/client/monitoring-maps.mjs` | the S21 maps are in their own module |
| `tests/test_s20_client_values.py`, `tests/client/monitoring-parity.test.mjs` | the S20 recordings stay; MR10 has its own recording |
| `tests/test_s20_polling_owner.py`, `tests/test_s20_monitoring_commands.py`, `tests/test_operator_commands.py`, `tests/test_live_recent.py` | the results of `deactivate` and `read` stay |
| `tests/test_s19_live_windows.py:222-240` | the columns are equal before and after a repeated migration |
| `tests/test_graph_pages.py:1268`, `:1836`, `tests/test_conversation_docs.py:41` | 97 tables |
| `tests/test_h3_registry_golden.py`, `tests/test_h3_registries.py` | the covered registries keep their sets |
| `tests/test_graph_docs.py` | the pinned phrases and file set stay |

A needed edit of an existing test that is not in the first table is a new owner question.
