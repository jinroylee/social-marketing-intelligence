# S21 contract

Lane: full — public /api/v1 change, additive DDL, protected files.

Status: gap merge, refreshed against the final S20 code. Checked against the **S20 final head** `fe4e1f94d8b8c570a54328fad08f84791480286f` (S18, S19 and S20 installed; its `src`, `tests`, `docs` and `tools` are those of `bb0b95d26110`). Each row that names the S20 final head means this commit. Source spec: `implementation-roadmap/specs/21-monitoring-history.md`, cited as "S21 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery", §Acceptance holds S21-A01 to S21-A06). Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". Design: `.scratch/product-design-2026-11/task3/r2/design-spec.md`, R2-STREAM, cited as "R2-STREAM". The marks S21-Q1 to S21-Q6, S21-Q5b to S21-Q5d, S21-D1 to S21-D5 and S21-G1 to S21-G32 name the binding decisions of `reviews/S21-constraints.md`. A mark S21-G with no line in that file names the expected output of the same gap in `reviews/S21-contract-gaps.md`.

## Objective

A marketer sees the stream over time, recognizes the latest interval and inspects the own support of an older selected interval. S21 implements the R2-STREAM bounded history pages, the metric selector, the latest highlight, the independent shading of the selected window, the evidence links and the keyboard and table alternative. Engagement and shift show as unavailable until S23 and S24 return real method results. No fixture number is a default. (S21 §User outcome, §Scope)

## Definitions used by this contract

- **Owners**: recent owner `RecentMonitoring`; polling owner `RecentPolling`; volume owner `QuantitativeAlerts`; controversy owner `SemanticAlerts`. **History owner**: new module `smi_monitoring/history/`, class `MonitoringHistory`. It holds no SQL. It calls only the four owners and the registered series.
- **MR10**: `GET /api/v1/monitoring/topics/{topic_key}/history`. Governed. Query keys `metric`, `from`, `to`, `cursor`, `limit`, each at most one time. `metric` default `posts`. `limit` 1–50, default 12. `from` and `to`: ISO 8601 times with a UTC offset, at most 64 characters, `from` earlier than `to`.
- **History adapter**: new module `smi_review/history_reads.py`, class `HistoryReads`. It registers MR10 through `decisions.reply.read`, calls `MonitoringHistory.read` and composes the envelope with `compose_governed` (owner key `recent_x`, `request_time` set).
- **Known end**: the finite end of a stored window; the finite end of an attempt that has no stored window at the same end; a due end. A known row is a row with a known end.
- **Usable cadence** and **usable window length**: an integer (not a boolean) from 1 to 1,440, and from 1 to 10,080, in the settings of the pinned topic version. Each value is checked alone.
- **Usable stop time**: a `disabled_at` that is finite and not earlier than `activated_at`. Each other value counts as not recorded. For an activation with `enabled` true, `disabled_at` has no effect. (S21-G9)
- **Due end**: for one activation, `next_window_end` plus a whole number (0 or more) of pinned cadences, which has no window and no attempt, and which is not later than the read time minus `INDEXING_DELAY` of the polling owner (30 seconds). For a stopped activation the end is also not later than its usable stop time, and it is earlier than the first known end of the next activation of the topic (order: `activated_at`, then ID). A stopped activation with no usable stop time, an activation with no usable cadence and an activation whose `next_window_end` is not finite have no due end. Ends after an attempt that blocks the activation are due ends as all others. (S21-G2, S21-G3, S21-G9)
- **Enabled time** of an activation: from `activated_at` to its usable stop time, or to the read time for `enabled` true. With no usable stop time it ends at the last known end of the activation. With an `activated_at` that is not finite it starts at the first known end of the activation.
- **Interval row** (`intervals`, newest `interval_end` first). Keys: `interval_key`, `interval_start`, `interval_end`, `interval_count`, `status`, `reason`, `window_id`, `topic_version`, `activation_id`, `sample_kind`, `collection_saturated`, `metrics_retrieved_at`, `joins_previous`, `point`.
  - One row for each stored window (`interval_key` `window:<window_id>`), one for each attempt with no window (`attempt:<occurrence_id>`), one for each unbroken run of due ends of one activation (`missed:<activation_id>:<first end>`), and one for each gap (`gap:<gap start>`). A time in a key is UTC ISO 8601.
  - A window or an attempt with the same end is one row. The window has priority. No two rows have the same `interval_end`, so the order has no tie.
  - `activation_id` is the activation whose attempt collected the window (`window_lineage`), the activation of the attempt or of the run, and null for a manual window and for a gap. `topic_version` is the pinned version, and null for a gap.
  - `sample_kind` is `synthetic_sample` or `live_page_sample` from the stored `synthetic` flag of the window, and null for a row with no window. A flag that is not a boolean gives the M1 unreadable value and changes no status. (S21-G18)
  - The start of a window is its stored start. The start of an attempt or of a due interval is its end minus the usable window length of its topic version. `interval_start` is null when there is no usable window length, when the result is outside the range of the reader, and when a stored start is not finite. (S21-G5) A run row starts at the start of its first interval and ends at its last end. `interval_count` is the number of its ends. A window or attempt row has `interval_count` 1. A gap row has null.
  - A gap is an unbroken time between two consecutive known rows that no known row and no enabled time of an activation covers. One such time gives one gap row. Time that an enabled activation covers and no known row covers gives no row. (S21-G4)
  - No gap row is before the oldest known row, after the newest known row, directly before a row with `interval_start` null, or between two windows of one topic version whose ends are exactly one usable cadence apart. (S21-G4, S21-G5)
- **Status and reason of a row** (closed sets `HISTORY_STATUSES`, `HISTORY_REASONS`):

  | `status` | Case | `reason` |
  |---|---|---|
  | `collected` | window with class `complete_sample` or `saturated_sample`, or an offline window with `collection_status` `complete` | null |
  | `partial` | window with class `incomplete`, or an offline window with `collection_status` `partial` | `partial_collection` |
  | `missing` | offline window with `collection_status` `missing` | `collection_missing` |
  | `missing` | attempt with no window, state `prepared` or `waiting` | `attempt_waiting` |
  | `missing` | attempt with no window, state `dispatched`, `uncertain` or `discarded` | `attempt_dispatched`, `attempt_uncertain` or `attempt_discarded` |
  | `missing` | attempt with no window, each other state (also `collected`) | `attempt_state_unreadable` |
  | `missing` | run of due ends | `due_not_attempted` |
  | `not_scheduled` | gap | `stop_time_not_recorded` when a stopped activation with no usable stop time has its `next_window_end` in the closed gap (start and end included); if not, `no_active_schedule` |
  | `unavailable` | window with lost support | `support_unavailable` |
  | `unavailable` | window with a document that cannot be read, and with no lost support | `window_unreadable` |

  The class is `live_page_sample` of the recent owner. `unavailable` has priority over the other window cases, and `support_unavailable` has priority over `window_unreadable` (S21-G7). **Lost support** of a window: a member capture has no stored body, or the source policy of the window or of a member can be read, or does not exist, and does not permit process, display and retain now. **A document that cannot be read**: `window_readable` of the recent owner is false for the window, or a source policy document of the window or of a member cannot be read, or the settings of the pinned revision of the window are not readable (`settings_readable` of the recent owner is false). Only the history read uses the last clause (S21-D2 on E132). A window has current support when neither applies.
- **Point** (`point`; null for a row with no window and for a metric with state `unavailable`). Keys: `value`, `unit`, `bound`, `numerator`, `denominator`, `support_ids`, `measurement_age_seconds`, `reason`, `assessment_id`, `method_version`, `comparison`. `measurement_age_seconds` is the age of the native measurement as an upper bound, or null for a metric that has no native measurement. `bound` is `exact`, `lower_bound` or null. With `value` null, the fields `bound`, `numerator`, `denominator` and `measurement_age_seconds` are null and `support_ids` is `[]`. `comparison` has exactly `state`, `outcome`, `assessment_id`, `baseline_window_id`.
- **Registered point** (the value that `read_points` gives for one window): exactly the keys of `point` without `method_version`. The history owner adds `method_version` with the registered version.
- **Point reasons** (closed set `POINT_REASONS`): `support_unavailable`, `window_unreadable`, `collection_missing`, `not_assessed`, `assessment_not_usable`, `method_version_unsupported`, `point_unreadable`; null with a value.
- **Comparison states** (closed set `COMPARISON_STATES`): `not_assessed`, `available`, `not_assessable`, `withheld`.
- **Metrics** (`metrics`, in this order): `posts`, `matched_age_likes`, `coded_negative_share`, `controversy_inputs`, then each other registered key in registration order. Item keys: `metric_key`, `version`, `unit`, `state` (`available` or `unavailable`), `reason` (`method_not_installed` or null).
- **Cursor**: `<position>.<read time>.<digest>`. `<position>` is the `interval_end` of the last row of the page and `<read time>` is the clock value of the read that gave the cursor, each in microseconds from the epoch (`-?[0-9]{1,20}`). `<digest>` is a SHA-256 in 64 hexadecimal characters of the position, the read time, the topic ID, the metric key, the metric version, the normalized `from` and `to` and the history frontier.
- **History frontier** of a cursor: the context ID and the stored text of each source policy that the covered windows name, and the number of distinct captures of the covered windows with no body. The covered windows are the windows of the topic with an end earlier than the position and an import time not later than the read time of the cursor. This is a known limit of the clock resolution: a window imported at the same clock value as the read of the cursor counts as covered. (S21-G11, S21-R1-C3)
- **Time text** of the panel: the catalog entry `monitoring.value.time` with `YYYY-MM-DD HH:mm:ss` in UTC and the zone name `UTC`, in each language and each browser zone. An axis label has its own form (AC10). (S21-G22)
- **Number text**: digits with a comma for each group of three and at most three decimals. A number other than 0 that is less than 0.001 or at least 10^15 shows as mantissa, `E` and exponent, with at most three decimals in the mantissa. The form is the same in EN and KO. (S21-G23)
- **Age text**: the largest unit of day, hour, minute or second that the age contains at least one time, with the number rounded up to a whole number. An age below 1 second shows in seconds. (S21-G23)
- **Page entry**: the state of the one MR10 read that the screen shows.
- **Fixture H1** (literal; made through the real owners, clock at 13:30 on the same UTC day): topic `cushion`, cadence 60 minutes, window 60 minutes. Activation A, first end 06:00: live windows 06:00 (3 distinct posts, complete), 07:00 (0 posts, complete) and 08:00 (10 distinct posts, more pages remain); the attempt 09:00 is `uncertain`; A stops at 10:00:00. Activation B, activated at 11:00:00, first end 12:00: live window 12:00 (2 distinct posts and one record that is not assessable). MR10 of H1 for `posts`, `limit=12`:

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

  `sample_kind` is `live_page_sample` for rows 2, 6, 7 and 8, and null for rows 1, 3, 4 and 5.

## Acceptance criteria

1. **AC1 — One governed history read.** (S21 §Owners, §Data; FR-C05, OFR-C01)
   - `MonitoringHistory.read(topic_key, actor, *, metric_key, from_time, to_time, cursor, limit)` opens one `RecentMonitoring.moment(actor)`. The answer uses only the `now` of that moment as its time: `checked_at` equals it, and the due ends are those of it (E122).
   - `data` has exactly `topic_key`, `metric` (one item of `metrics`), `metrics`, `limit`, `from_time`, `to_time`, `latest_window_id`, `latest_window_end`, `loaded_from`, `loaded_to`, `intervals`, `next_cursor`.
   - `loaded_from` is the earliest `interval_start` that is not null and `loaded_to` the latest `interval_end` of the returned rows. `loaded_from` is null when no row has a start. Both are null with no row. `from_time` and `to_time` are the normalized request values, or null. Each time is UTC ISO 8601.
   - `content_state` is `governed`. The frontier, checked time and expiries come from `validity()` of the moment after every point is read.
   - The read makes no source request, no model call and no KB query. It writes nothing except the reconciliation and purge that the owner reads of S20 already do.
2. **AC2 — Intervals.** (S21 §Owners, §Data; S21-A01; S21-Q1)
   - The rows are those of the definitions. MR10 of H1 equals the table of H1.
   - `joins_previous` is true only when the next older row is a window row, both windows pin the same topic version with a usable cadence, the two ends are exactly one such cadence apart, and both have the same readable `sample_kind` and the same stored acquisition `route`. It does not depend on the page. (S21-G17)
   - `from` and `to` keep each row whose time overlaps the open range. A row with `interval_start` null is kept when its `interval_end` is later than `from` and not later than `to`. A kept row is not cut.
   - `monitoring_poll_activations` gets the column `disabled_at TIMESTAMPTZ` (nullable). Both forms of `deactivate` set it to the clock of the owner when they change `enabled` to false. A repeated `deactivate` does not change it. An older stopped row keeps null. No actor is stored. `RecentPolling.read` gives the same keys as before and not `disabled_at`. (S21-G10)
   - The number of rows that one read builds is bounded by the stored windows, attempts and activations of the topic. It does not grow with the number of due ends in a run, and the number of SQL statements does not grow with it (E123).
3. **AC3 — Paging and cursor.** (S21 §Owners, §Failure; S21-A02)
   - `next_cursor` is the cursor of the definitions, or null when no older row exists. A page has the newest `limit` rows with an `interval_end` earlier than the position.
   - A new window, attempt, due end, topic version or policy does not refuse the cursor. A withdrawal, a purge or a policy change that changes the history frontier refuses it. This is a known limit of the clock resolution: a window imported at the same clock value as the read of the cursor counts as covered, so an import with another policy at that clock value can refuse the cursor. (S21-G11, S21-R1-C3)
   - A malformed cursor, a cursor of another scope and a cursor of another frontier are each 400 `invalid_request` with reason `invalid_monitoring_cursor`.
   - `latest_window_id` is the window of the topic with the greatest finite `window_end`, on each page and for each metric, `from` and `to`. It does not depend on the import time or on current support.
   - The size of an answer at every bound is at most 1,048,576 bytes with all requested rows. The reply path cuts no row.
4. **AC4 — Request rules.** (S21 §Owners; AT §Shared contract)
   - The check order is: query keys, topic key pattern, `limit`, `from`, `to`, `from` earlier than `to`, `metric`, `cursor` form, topic, cursor digest. Only the first failure is returned (E145).
   - `from` and `to` accept each spelling that `instant()` of the recent owner accepts, in at most 64 characters. Digits of the fraction after the sixth are cut. Equal instants give the same echo and the same cursor. (S21-G12)
   - An unknown or repeated query key, a bad `limit`, `from` or `to`, and an unregistered `metric` are 400 `invalid_request`, reason null. A bad or unknown topic key is 404 `monitoring_topic_not_found`.
   - MR10 adds no reason code. `M1_REASONS` keeps 53 codes (S21-D1). A database failure is 503 `unavailable`, reason null.
5. **AC5 — Metric `posts`.** (S21 §UI, §Invariants; S21-A01, S21-A03; S21-Q6)
   - Version `window-distinct-posts-v1`, unit `posts`. `value` and `numerator` are the number of distinct native posts of the window. `denominator` is the number of member captures. `support_ids` are the observation IDs of the members in member order.
   - `bound` is `lower_bound` for a row with status `partial` and for the class `saturated_sample`. If not, it is `exact`.
   - A row with status `unavailable` or `missing` that has a window gives `value` null and the point reason of the same name as its row reason.
   - `comparison` comes from the newest saved volume assessment with this window as detection window: none gives `not_assessed`. The first rule that applies gives the state: lost support of the assessment (`current_support` `unavailable`) or an unregistered or unreadable stored version gives `withheld` with `outcome` and `baseline_window_id` null and the `assessment_id`; the stored outcome `not_assessable` gives `not_assessable` with both IDs; each other outcome gives `available` with that outcome and both IDs. (S21-G16) Newest is the latest `recorded_at`, then the greatest ID. The number values of the comparison are not in MR10.
   - `measurement_age_seconds` is null for `posts` and for `controversy_inputs`. The row gives the receipt time in `metrics_retrieved_at`.
   - The state of the comparison does not change `value`.
6. **AC6 — Metric `controversy_inputs`.** (S21 §UI, §Invariants; S21-A03; S21-Q2)
   - Version: the stored method version of the assessment in `method_version`; the metric version is `controversy-input-posts-v1`. Unit `posts`. The point uses the newest usable controversy assessment of the window (S21-G15). Usable: the key `usable` of the owner is true and the judgments can be read, also with the outcome `not_assessable`. Finished: a status other than `in_progress`. Newest is the latest `recorded_at`, then the greatest ID.
   - A usable assessment gives `value` and `numerator` as the number of distinct native posts that the model read, `denominator` as the number of distinct native posts of the window, `support_ids` as its input observation IDs, and the `bound` of AC5.
   - With no usable assessment, the newest finished one gives `assessment_id`, its stored `method_version` (null when it cannot be read) and the reason: `method_version_unsupported` for an unregistered or unreadable stored version, if not `assessment_not_usable`. With no finished assessment the reason is `not_assessed` and both fields are null.
   - The null rule of AC5 for a row with status `unavailable` or `missing` applies to each metric (AC7).
   - `comparison.state` is `not_assessed`. A null point changes no row status and removes no evidence link.
7. **AC7 — Series registration.** (S21 §Owners; S21-A05; S21-Q3)
   - `MonitoringHistory.register(method_key, version, read_points, *, unit)` adds one series. `read_points(moment, topic, window_ids)` returns `{window_id: registered point}` for windows of one page. Each key is one of the given IDs. A window that the result leaves out has the point reason `not_assessed`. This null point has `assessment_id` null and `comparison` `not_assessed`.
   - `method_key` matches `[a-z][a-z0-9_]{0,79}`. `version` matches `[a-z0-9][a-z0-9.-]{0,79}`. `unit` is `posts`, `likes` or `percent`. A bad argument or a registered key raises `ValueError` at registration. `posts` and `controversy_inputs` are registered keys. `matched_age_likes` accepts only the unit `likes`, and `coded_negative_share` only `percent`. (S21-G21)
   - A series that raises an exception, that returns a value that is not a dict, or that returns a key that is not one of the given IDs gives 200, and each window of the page has a null point with `point_unreadable`. Other metrics do not change. The history owner calls a series in a savepoint and rolls it back after a failure, so nothing is written. A lost database connection stays 503. (S21-G20)
   - For each metric, a row with status `unavailable` or `missing` gives a null point with the reason of the row, and no value, comparison outcome or support ID of the series. A support ID that is not a member of the window is cut. (S21-G21)
   - `matched_age_likes` and `coded_negative_share` have state `unavailable`, `version` null and reason `method_not_installed` until a series with that key is registered. MR10 for such a metric is 200 with the interval rows and `point` null.
   - A registered point is valid when it obeys each rule. If not, it becomes `value` null with `point_unreadable`. The other points stay, and the savepoint of the series rolls back, so nothing that the series wrote stays. (S21-R1-C4)
     - It has exactly the keys of the definition, and `unit` is the registered unit.
     - `value` is null or a number (not a boolean) that is 0 or more and finite as a 64-bit float. For the unit `posts` it is an integer.
     - With a value, `bound` is `exact` or `lower_bound` and `reason` is null. With null, `reason` is one of `POINT_REASONS` and the other fields are as in the definition of `point`.
     - `numerator` and `denominator` are integers from 0 to 2^53 - 1, and the numerator is not greater than the denominator. `numerator` can be null only for the unit `likes`.
     - `measurement_age_seconds` is null or a finite number that is 0 or more. `support_ids` has at most 200 canonical UUIDs. `assessment_id` and `baseline_window_id` are null or canonical UUIDs.
     - `comparison` has its four keys, a state of `COMPARISON_STATES`, and an `outcome` that is null or a string of at most 80 characters.
   - A registered series appears in the selector, chart, summary and table with its own unit, denominator and support. No client module changes. Only catalog entries give its name; without an entry, the name is the unknown-code text with the key.
8. **AC8 — Damage.** (AT §Shared contract; S21 §Invariants)
   - Each stored JSON value that MR10 decodes (settings, coverage, acquisition, policy, method, judgments, capture body) can be damaged in one row, and MR10 stays 200. The damaged window has status `unavailable` and reason `window_unreadable`, or the point reason of its method. The rows that pin the damaged revision or name the damaged policy follow the same rules. The other rows are unchanged. (S21-G6)
   - A damaged value makes a window unreadable only when one of the three owner flags of the definition is false. A value in `coverage`, `acquisition` or a capture `body` that `window_readable` accepts follows the class rule of the installed owner: the row is `partial`, or it does not change for a body metric. The damage of an assessment method is in `method.version`. (S21-D2 on E132)
   - A member time (`captured_at`, `published_at` or `imported_at` of a member capture) that is not finite also makes `window_readable` false. The window then has status `unavailable` and reason `window_unreadable`. (E172)
   - A cadence that is not usable gives no due end for its activation and `joins_previous` false. A window end that is not finite gives no row. A row with `interval_start` null shows the unreadable text as its start in the table. (S21-G5, S21-G8)
9. **AC9 — Lifecycle.** (S21 §Failure; S21-A04, S21-A06; PROP-27)
   - After a withdrawal, a revoked, expired or changed policy or a retention end, the next MR10 gives no value, count or support ID that depends on the lost input. The rows, their times and the other values stay.
   - A chart, summary, table, accessible name, legend or notice of the screen shows no value of a page entry after the entry ends. The proof is the sentinel search of E91. A value element is an element with the attribute `data-history-value`.
10. **AC10 — Chart.** (S21 §UI, §Invariants; S21-A01, S21-A02; R2-STREAM; UD-07)
    - The topic view of M1 has one new panel, `stream`, directly after `polling-state` and its attempts. It holds, in this order, the heading, the metric selector, the size selector, the state or notice, the inline SVG chart, the legend, the page controls, the summary and the table disclosure.
    - One pure function `chartRows(data)` gives each row its texts, marker, value and flags. The chart, the summary, the table and the accessible names read only its result.
    - Geometry (`viewBox` `0 0 720 240`): the plot is x 56–704 and y 16–192. x is proportional to UTC time over the x range, which is the earliest `interval_start` to the latest `interval_end` of the rows with a start. A row with `interval_start` null has no marker. When no row has a start, the panel shows a text in place of the chart. A point is at its `interval_end`. y is proportional from 0 to the greatest tick. The status lane is at y 208. Each coordinate is rounded to one decimal (`Math.round(v * 10) / 10`). (S21-G5)
    - y ticks: the smallest step of 1, 2 or 5 times a power of 10, at least 1, that gives at most 6 ticks from 0 to the first multiple at or above the greatest value. A greatest value of 0 gives the ticks 0 and 1. When that last multiple is not finite, it is not a tick, and the top of the scale is the greatest value. (S21-G23) No value gives no tick and a text. The unit is a label of the axis.
    - x ticks: the smallest step of 1, 3, 6, 12 hours, 1, 7, 30, 90, 365 or 3,650 days that gives at most 6 labels at multiples from the UTC epoch. When no multiple is in the range, or when 3,650 days gives more than 6 labels, the labels are the start and the end time of the range (S21-G24). A label is `HH:mm`; the date `YYYY-MM-DD` is below the first label and below each label with another date. The axis has the text "UTC".
    - A line joins two consecutive loaded rows only when both have a value and the newer has `joins_previous` true. No line crosses a missing, not scheduled, unavailable, unloaded or nonadjacent interval. No value is interpolated.
    - Markers have different shapes: exact value, exact zero, lower bound, no value, missing, not scheduled. The legend names each shape that the page holds. The points are drawn from the oldest to the newest, so the newest is on top. The click target of a point is its marker element. (S21-G25)
    - The SVG has the role `group` and an accessible name. Each text of the SVG (axis unit, "UTC", status lane, legend, "Latest", "Selected"), each `<title>` and `<desc>`, each accessible name and the text for no row come from the catalog in EN and KO. (S21-G29)
    - The data attributes of the elements in the panel start with `data-history`, except `data-value`, which is the shared S20 convention, and the shared S20 marker `data-monitoring-panel` on the outer element. (S21-GF6, S21-GF6b) They do not use `data-window-row`, `data-monitoring-state` or `data-monitoring-note`, and no control of the panel has `data-action="retry"`.
    - The latest window has the text "Latest" and a `#E6002A` marker with a dashed outline. The selected window has the text "Selected" and an `#F4ABAF` band from its start to its end. Both show when one window is latest and selected.
    - The only colours are `#E6002A`, `#F4ABAF`, `#3E3A39` and `#FFFFFF`. No inline style, script, image, animation or library is used.
11. **AC11 — Values in text.** (S21 §UI, §Invariants; S21-A01, S21-A05; UD-03)
    - An exact value shows as the number with its unit. An exact 0 of `posts` also shows "zero eligible observations in this bounded sample". A lower bound shows "at least N". Null shows the text of its reason and never a number or a dash alone. A measurement age shows as "at most" with the age text. Each number, time and age has the form of the definitions.
    - The table has one row for each interval row with the same text as the chart: start, end, count of intervals, status, reason, value, numerator and denominator, sample kind, receipt time as "not later than", comparison state, and the "Latest" and "Selected" marks.
    - The panel and the summary show the ten result items of AT §Shared contract: decision (comparison state or no comparison), population (distinct X posts), market coverage (unknown), source coverage (row status and sample kind), time window, metric version with the definition text of the metric and the method version, evidence (number of support IDs and the evidence control), uncertainty (bound), freshness (receipt time and measurement age) and limits.
    - The panel states that the chart shows bounded query samples and that market coverage is unknown. It states the loaded range and, with `next_cursor`, that older intervals are not loaded.
    - Each producer value of `HISTORY_STATUSES`, `HISTORY_REASONS`, `POINT_REASONS`, `COMPARISON_STATES`, `VOLUME_OUTCOMES`, the two `sample_kind` values, metric keys, units, versions, bounds and metric states has an EN and a KO catalog text. `interval_count` shows as a number of intervals. A null `interval_count` or `activation_id` shows the text of `monitoring.value.none`. (S21-G19) Null, an unreadable value, a wrong type and an unknown code each have a catalog text.
    - A language change changes texts only. It starts no read and keeps the metric, size, page, selection, focus and open table.
12. **AC12 — Selection and summary.** (S21 §UI, §Failure; S21-A02; R2-STREAM)
    - A row with a window is selectable. A row with no window is not selectable and is not a button.
    - To select a window sets the installed key `?window=<window_id>` and pushes one history entry. The installed inspector kind `monitoring_window` shows its evidence. MR10 is not read again.
    - The summary shows the selected window under the heading "Selected interval". With no selection it shows the latest window under "Latest interval". When that window is not in the loaded page, or is a window of another topic, the summary shows only the text that it is not in the loaded range and the control that opens its evidence. The chart then has no band. (S21-G26)
    - The summary shows the value, numerator, denominator, number of support IDs, sample facts, comparison state and, with a saved assessment, a control that selects it (`?assessment=<method>:<id>`). This control ends the window selection (S20 rule of `nav.select`), and the summary then shows the latest window. It shows no comparison number.
    - Selecting an older window does not move the "Latest" mark or text.
13. **AC13 — State facts of the client reducer.** (S21 §Owners, §Failure; S21-Q4)
    - New pure module `monitoring-history.mjs` exports `initialHistory`, `reduceHistory(state, event)`, `offers(state)`, `readKey(state)`, `chartRows` and `chartLayout`. It uses no DOM, clock or request.
    - Facts, with each start and each end:

      | Fact | Starts or changes | Ends |
      |---|---|---|
      | HF1 metric | topic opened (`posts`); metric chosen; refused read with no cursor (`posts`) | topic left |
      | HF2 size | topic opened (12); size chosen (6, 12 or 24) | topic left |
      | HF3 cursor | "Older" with the shown `next_cursor` | "Newest"; metric or size chosen; refused read; topic left |
      | HF4 page entry | an answer of the current read key | another read key; withheld, expired or invalid metadata; a refused read; another failed read with no lease; topic left; screen closed |
      | HF5 selection | address with one valid `window` key | address without it, with an `assessment` key (also together with a `window` key), or of another view |
      | HF6 focus row | page shown (latest selectable row, else the newest selectable row); arrow, Home, End, focus, click or selection of a row | page with no such row (then as at the start); page entry ended |
      | HF7 restart notice | a refused read with a cursor | the next metric, size, "Older" or "Newest" event; topic left |
      | HF8 open table | the disclosure opened | the disclosure closed; topic left |

    - A refused read is a 400 answer of the current read key. The failure rules (S21-G27):

      | Failed answer of the current read key | Entry with a lease | No lease |
      |---|---|---|
      | FR1: 400, cursor set | the entry ends; the cursor is cleared; one read of the newest page; the notice shows | the same |
      | FR2: 400, no cursor, metric other than `posts` | the entry ends; the metric is `posts`; one read | the same |
      | FR3: 400, no cursor, metric `posts` | the entry ends; the failure state with a retry | the same |
      | FR4: 401, 403, 404, 429, 5xx or no answer | the entry stays to its deadline; no failure text | the failure state with a retry |

      No value shows beside a failure text.
    - An answer of another read key changes nothing.
    - `offers(state)` gives the enabled controls: metric and size always while a topic is open; "Older" only with a shown `next_cursor`; "Newest" only with a cursor; selection only for a loaded row with a window; retry only in a failure state. An event of a control that is not offered changes nothing.
14. **AC14 — Freshness.** (S21 §UI; S21-A06; AT §Shared contract)
    - The panel opens one view of the shared freshness controller with the key `monitoring-history:<topic>:<metric>:<size>:<cursor>`. It has no other timer and no other read. The chart, the summary and the table have the lease of that one entry.
    - The selected evidence keeps its own view and lease (`monitoring-window:<id>:<cursor>`, S20). The end of one lease does not change the values of the other.
    - An accepted M1 command starts no extra read of MR10; the timer, the focus event and the navigation event do.
15. **AC15 — Keyboard and focus.** (S21 §UI; R2-STREAM; UD-07)
    - The chart has one tab stop, the focus row. On a chart point: ArrowLeft and ArrowRight go to the next older and newer selectable row, Home and End to the oldest and the newest, Enter and Space select. Shift does not change the effect of these six keys. A key with Ctrl, Meta or Alt, a key during IME composition, a repeated Enter or Space and each other key do nothing, and their default action is not stopped. (S21-G28)
    - A pointer click on a selectable point sets the focus row and selects the window. A click on a marker with no window, the band, a line or an axis does nothing. (S21-G28)
    - These keys have an effect only when the focus is on a chart point. A field, a button, the disclosure and a table button keep their native keys.
    - Each point is a button for assistive technology with an accessible name (time, status, value text, "Latest", "Selected") and `aria-pressed`.
    - A new render keeps the focus on the same row or control. When it no longer exists, the focus goes to the panel heading. A render never takes the focus from outside the panel.
    - The table disclosure has one ordinary button for each selectable row. Every fact and every selection of the chart is also in the table.
16. **AC16 — Model checker.** (S21 §Owners; AC13)
    - `tests/client/monitoring-history-check.mjs` explores the reducer against a model server with two metrics, three pages, a second writer, a policy change and a lost answer. Its oracle computes HF1 to HF8, the read key, the effects and the control table from the events and AC13. It does not read the reducer state.
    - The rules are each start and each end of HF1 to HF8, FR1 to FR4, the rule for an answer of another read key and each control of `offers`. Each rule has one positive oracle and one named mutation that the checker finds. An exemption names an AC of this contract.
    - The run writes the number of states and transitions, the depth, the seconds and the controls offered per reached state: for each class of state, one line for each distinct set of offered controls with the number of reached states that have it, and the total per control. (S21-R1-C2)
17. **AC17 — Composition, compatibility and documents.** (S21 §Data, §UI)
    - S21 replaces no legacy route. This is a deviation from S21 §UI and S21-A06, which remove the legacy form routes that the screen replaces. The window page `/monitoring/windows/{id}` and the two alert pages `/monitoring/alerts/{id}` and `/monitoring/semantic-alerts/{id}` stay until S22 for their forms. The installed routes stay, and MR10 is the only new route. (S21-G30)
    - `docs/monitoring.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/data-model.md`, `docs/roadmap.md`, `docs/user-guide.md`, `docs/client-review-checklist.md` and the named `AGENTS.md` files describe the installed behavior. The rows E103 to E109 are the full check of this item. The table count stays 98 (S21-D3). `docs/monitoring.md` says in one sentence that a blocking attempt stops later ends until a new activation (S21-G3).
    - Each S21 edit of a document or an `AGENTS.md` file starts from its text at the S20 final head and keeps the sentences that `tests/test_s20_docs.py` checks (S21-D2):
      - `docs/user-guide.md`: the name **Market monitoring**, and the paragraph on the window list and the capture list with one page of 25 by default.
      - `docs/local-review.md`: `M1_REASONS` with 53 codes, the MC4 mapping sentence, the MR2 row with `blocking_attempt`, the sentence with the count of each M1 read, and the sentence that **Assess volume** on a kept page opens the topic view.
      - `docs/monitoring.md` and the `AGENTS.md` files of `recent`, `alerts` and `semantic`: `RecentMonitoring.snapshot(connection)` as the composition interface. `alerts` and `semantic` do not name `read_window_in_transaction`.
    - The human checklist of S21 has the state "not run", names one existing Node test for each step, and is not a gate.

## Edge-case table

Times without a date are of the UTC day of H1. "H1" as input means MR10 of H1 for `posts`.

| Row | Catalog class | Input (concrete) | Expected output (exact value, error code or "unchanged") | AC |
|---|---|---|---|---|
| E01 | S21-A01, C8.1 | H1, made with `activate`, `run_due`, `deactivate` | the eight rows of the H1 table; `latest_window_id` is the 12:00 window; `loaded_from` 05:00; `loaded_to` 13:00; `next_cursor` null; `sample_kind` as the definition of H1 | AC1, AC2 |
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
| E14 | S21-A04 | Withdraw one of the 10 posts of the 08:00 window of H1 | row 6: `unavailable`, `support_unavailable`, `value` null, `support_ids` `[]`; the other seven rows unchanged; the text "at least 10" is in no element, attribute or accessible name of the panel; each value element of row 6 has the reason text | AC9 |
| E15 | S21-A04 | The selected window is the withdrawn one | the summary shows the reason text; the inspector shows the S20 withdrawn state | AC9, AC12 |
| E16 | S21-A05, C8.6 | Register the stub `stub_metric`, unit `percent`, numerator 1, denominator 4, value 25 for one window, with no catalog entry | the selector has the unknown-code text with `stub_metric`; chart, table and summary show 25 percent, 1 of 4 and its support count; no client file changes | AC7 |
| E17 | S21-A05 | Register `matched_age_likes` with a stub series | the item stays in position 2 with state `available`, its version and reason null | AC7 |
| E18 | S21-A05 | MR10 `metric=coded_negative_share` with no series | 200; eight rows of H1; each `point` null; the chart shows the text of `method_not_installed` and no y tick | AC7, AC10 |
| E19 | S21-A05 | Saturated live window with 10 posts | `bound` `lower_bound`, row `collected`; lower-bound marker; "at least 10" in the chart, table and summary | AC5, AC11 |
| E20 | S21-A06, C6.12 | Panel open; revoke the display right; the timer fires | the next answer has no value; chart, summary and table show the reason text; no page load; one MR10 read | AC9, AC14 |
| E21 | S21-A06 | As E20, but each later read fails as in FR4 | the values stay until the deadline of the last answer, then the failure state with a retry | AC9, AC14 |
| E22 | S21 §Invariants | Offline window with `collection_status` `complete` and 0 members | `value` 0, `bound` `exact`, `denominator` 0; the zero text | AC5, AC11 |
| E23 | S21 §Invariants | Live window with class `incomplete` and 0 members | `partial`, `value` 0, `lower_bound`; "at least 0"; no zero text and no zero marker | AC5, AC11 |
| E24 | S21 §Invariants | Offline window with `collection_status` `missing` | `missing`, `collection_missing`; `value` null; the window stays selectable | AC2, AC5 |
| E25 | S21 §Owners | Two captures of one native post in one window | `value` 1, `denominator` 2, two support IDs | AC5 |
| E26 | S21 §Owners | A usable controversy assessment of a window with 3 posts and 4 captures | `value` 3, `denominator` 3, four support IDs | AC6 |
| E27 | S21 §Owners | A blocked, then a failed controversy assessment, with no usable one | null, `assessment_not_usable` and the ID of the newest finished one for each | AC6 |
| E28 | S21 §Owners | An older usable and a newer usable assessment of one window with another configuration | the point has the ID of the newer one | AC5, AC6 |
| E29 | S21-Q1 | Enabled activation, cadence and window 60 minutes, `next_window_end` 10:00, no worker, read at 14:30 | one row 09:00–14:00, `missing`, `due_not_attempted`, `interval_count` 5; at 15:00:29 the count is 5; at 15:00:30 the count is 6 and the `interval_key` is the same | AC2 |
| E30 | S21-Q1 | Enabled activation, cadence 1 minute, `next_window_end` T, no worker, read at T plus 10,079 minutes and 30 seconds | one row with `interval_count` 10,080 | AC2 |
| E31 | S21-Q1 | Cadence and window 60 minutes; the last window ends 10:00; `next_window_end` 11:00; stop at 10:30; next activation at 14:00 with first end 15:00 and its window | no `missing` row; one gap row 10:30–14:00, `no_active_schedule` | AC2 |
| E32 | S21-Q1, C6.5 | The same data with `disabled_at` set to null with SQL (row of before S21) | no `missing` row; one gap row 10:00–14:00, `stop_time_not_recorded` | AC2 |
| E33 | C6.1 | `deactivate(key, actor)` and `deactivate(key, actor, activation_id=...)`, each two times with the clock moved between | the first call sets `disabled_at`; the second changes nothing; results as in S20 | AC2 |
| E34 | S21 §Owners | A manual window at the end of a due interval, inside a run of 5 | the window row and two run rows; the counts and the window give 5 | AC2 |
| E35 | S21 §Owners | A manual window with the same end as an `uncertain` attempt | one row, `window:<id>` | AC2 |
| E36 | S21 §Owners | Window 120 minutes, cadence 60 minutes, two adjacent windows | no gap row; `joins_previous` true for the newer | AC2 |
| E37 | S21 §Owners | Two windows one cadence apart, with topic versions 1 and 2 and window length equal to the cadence | `joins_previous` false; no line | AC2, AC10 |
| E38 | S21 §Owners | Adjacent rows 6 and 7 of H1 on different pages (`limit=6`) | row 6 has `joins_previous` true; no line starts at the edge of the page | AC2, AC10 |
| E39 | S21-G1, S21 §Owners | The attempt states `prepared`, `waiting`, `dispatched`, `uncertain`, `discarded`, each with no window | `missing` with `attempt_waiting`, `attempt_waiting`, `attempt_dispatched`, `attempt_uncertain`, `attempt_discarded`; no attempt reason or cost ID in MR10 | AC2 |
| E40 | S21 §Owners | A topic with no window, attempt or activation | 200; `intervals` `[]`; `loaded_from`, `loaded_to`, `latest_window_id`, `next_cursor` null; the empty text; no chart | AC1, AC10 |
| E41 | S21 §Owners | One row only | the chart shows the row; x from its start to its end; no division by zero | AC10 |
| E42 | S21 §Failure | An older window collected last (import order differs from end order) | `latest_window_id` is the window with the greatest end | AC3 |
| E43 | C2.1 | `from` 07:30, `to` 09:30 on H1 | rows 4, 5 and 6 of H1, not cut; `latest_window_id` is the 12:00 window | AC2, AC3 |
| E44 | C2.3 | H1 with and without `from` and `to` | each filtered row equals a row of the full result | AC2 |
| E45 | C2.4 | `limit` 0, 51, `+5`, `05`, empty | each 400 `invalid_request`, reason null; no owner call | AC4 |
| E46 | C2.4 | `limit` 1 and 50 | 200 | AC4 |
| E47 | C2.4, C3.10 | `from` with no offset; `from` equal to `to`; `from` later than `to`; `from` with 300,000 digits of fraction; `9999-12-31T23:59:59-05:00` | each 400 `invalid_request`, reason null; no owner call. For the value with 300,000 digits, the MR10 parser gives this result; through the router the answer is 400 `invalid_request` without the key `reason`, because the router refuses a target over 8,192 bytes before it finds a route (S26-G25, S21-D5) | AC4 |
| E48 | C3.10 | `from=2026-10-28T09:00:00%2B09:00` | 200; `from_time` is `2026-10-28T00:00:00+00:00` | AC1, AC4 |
| E49 | C2.5 | App with no controversy threshold and a saved controversy assessment | `controversy_inputs` stays `available` and its points stay | AC6 |
| E50 | C2.7 | `[review]` maximum display age 10 s; a member with a retention end 5 s after the checked time; then 60 s after | `display_valid_until` is the checked time plus 5 s; then plus 10 s | AC1 |
| E51 | C2.8 | 130 windows of one topic, each one cadence apart; follow MR10 with `limit=50` | 50, 50 and 30 window rows; each ID one time | AC3 |
| E52 | C2.8 | 105 attempts with no window, spread over 105 ends | each attempt occurs one time over all pages | AC2, AC3 |
| E53 | C2.9 | Feature pair: a topic edit while an activation is enabled, then 2 ends pass by more than 30 seconds | one `missing` run with count 2; the enabled activation row unchanged | AC2 |
| E54 | C2.9 | Feature pair: the runtime collects a window of the same policy while page 2 is open | page 2 keeps its rows and its cursor; `latest_window_id` changes | AC3 |
| E55 | C2.10 | 50 windows one cadence apart with 100 members each, `limit=50`; then a stub series with 200 support IDs for each | 200; at most 1,048,576 bytes; 50 rows; `loaded_from` is the start of row 50 | AC3 |
| E56 | C2.11 | Each `next_cursor` of E07 and E51; also when the window at the position has damaged `coverage` | the next page with 200 | AC3, AC8 |
| E57 | C2.11, S21 §Failure | The cursor of page 1 of E07 (position 11:00), then a withdrawal of one post of the 08:00 window | 400 `invalid_request`, `invalid_monitoring_cursor` | AC3 |
| E58 | S21 §Failure | The cursor of `posts` with `metric=controversy_inputs`; with another `from`; with another topic | each 400, `invalid_monitoring_cursor` | AC3 |
| E59 | C3.11 | Cursor position of 21 digits, of 4,300 digits, `Infinity`; read time of 21 digits; digest of 63 characters; two parts only; empty cursor; then position -1 with the digest that belongs to it | each one 400 `invalid_monitoring_cursor`; the last one 200 with `intervals` `[]` | AC3, AC4 |
| E60 | C3.5 | `metric` two times; key `metric_key`; `metric=` empty; `metric=unknown` | each 400 `invalid_request`, reason null | AC4 |
| E61 | C3.5 | Topic keys `A`, 81 characters, unknown | each 404 `monitoring_topic_not_found` | AC4 |
| E62 | C3.7 | SQL damage of one value at a time, with a new assessment for each value: revision `cadence_minutes`, `coverage.scanned_records`, `acquisition.elapsed_seconds`, `body.metrics.like_count` of one capture, policy `can_process`, assessment `method.version` and one `start` in `judgments`. Values: 5,000-digit integer, 4,300-digit integer, `10**400`, `1e400`, depth 10,000, depth 5,000, boolean, string in place of a number, the two times outside the UTC range. Also the member times `captured_at`, `published_at` and `imported_at` as `infinity` and `-infinity` (E172) | 200 for each; the result is that of the table "Damage values of E62"; the rows that pin the damaged revision or name the damaged policy as AC8 (S21-G6); every other row equal to the row before the damage | AC8 |
| E63 | C3.7 | The revision `cadence_minutes` as 0, `true`, `"60"`, 1441 and `10**13` | no due end of that activation; `joins_previous` false; `settings_readable` is false, thus each window that pins the revision is `unavailable`, `window_unreadable` | AC8 |
| E64 | C3.7 | `next_window_end` of an activation as `infinity` and `-infinity` | 200; no run row of that activation | AC8 |
| E65 | S21-G19, C5.1 | Each code of the new sets, the three `VOLUME_OUTCOMES`, the two `sample_kind` values and each metric key, unit, version and bound, in EN and KO | the catalog text at the chart, table and summary leaf; no code token in a visible text | AC11 |
| E66 | C5.2 | `status` `future_status`, `reason` a number, `value` a string, `point` a list | the unknown-code or unreadable text; no exception; no number drawn | AC11 |
| E67 | C5.5 | Class and bound of the 08:00 and 12:00 windows of H1 | equal to `live_page_sample` of the recent owner; no second rule in the history owner | AC5 |
| E68 | C5.6 | Every leaf of the MR10 data, with `interval_count` and `activation_id` null and not null | one kind in one display schema; each catalog key of S21 exists in EN and KO | AC11 |
| E69 | C6.1 | MR1 to MR9, MC1 to MC6 and `RecentPolling.read` over H1 before and after S21 | the same bodies and keys. "Before S21" means the S20 final head: MR2 has its key `blocking_attempt`, and `RecentPolling.read` has its S20 keys | AC17 |
| E70 | C6.2 | Two MR10 reads over H1 with no lost support | no row changes in any table | AC1 |
| E71 | C6.1 | Run `migrate` two times over a database of the S20 final head with stopped and enabled activations | one new nullable column; each old value unchanged; 98 tables | AC2, AC17 |
| E72 | C6.6 | Status paths: rows, no row, unavailable metric, all support lost | the same `data` keys in each | AC1, AC7 |
| E73 | C6.7 | Point `value` for a window against MR5 of the same window | the number of distinct `native_id` over all member pages | AC5 |
| E74 | C6.8 | Process clock 10 ms and 1 s behind the database clock, and 1 s ahead | governed with data; no exception | AC1 |
| E75 | C6.10 | `deactivate` and `run_due` at the same time (barrier) | one order; `disabled_at` is set one time; the read shows the collected window or the missed end, not both | AC2 |
| E76 | S21-G30, C6.11 | The routes and pages of the S20 final head | each one installed with the same answer; MR10 is the only added route; the window page and the two alert pages still have their forms; each **Assess volume** link of the window page, the two alert pages and the alert investigation page still opens `/monitoring/topics/{topic_key}` | AC17 |
| E77 | C6.13, HF1, HF3 | Page 2 open; choose another metric | cursor cleared; one read of the newest page of that metric; the old page is not shown | AC13 |
| E78 | C6.13, HF4 | Read of `posts` pending; choose `controversy_inputs`; the answers arrive in both orders | only the answer of the current key shows | AC13 |
| E79 | C6.13, HF3, HF7 | Page 2 open; a revalidation gives 400 | the page goes away; one read of the newest page; the notice shows; it goes away with the next choice of a control | AC13 |
| E80 | C6.13, HF1 | Metric `stub_metric` chosen; the server restarts without it and gives 400 | metric `posts`, one read; a second 400 gives the failure state with a retry and no loop | AC13 |
| E81 | C6.13, HF5 | Select A, select B, Back, Forward | after Back the band and the summary are of A, after Forward of B; MR10 is not read; "Latest" does not move | AC12, AC13 |
| E82 | C6.13, HF5 | `?window=` with an unknown ID, a malformed ID, and with `assessment` | unknown: the summary says not in the loaded range; malformed: no selection; both keys: the assessment is selected (S20 rule) | AC12, AC13 |
| E83 | C6.13, HF6 | The focus row leaves the page at a revalidation | the tab stop goes to the latest selectable row; the focus goes to the heading only when it was on the lost row | AC13, AC15 |
| E84 | C6.13, HF8 | Table open; a revalidation, a metric change, a language change | the table stays open | AC11, AC13 |
| E85 | C6.13 | Leave the topic with a read pending, then open another topic | the late answer changes nothing; metric `posts`, size 12, no cursor, no notice | AC13 |
| E86 | C6.13 | Each control event that `offers` does not give, in each reached state | the state is the same object; no effect | AC13, AC16 |
| E87 | C6.13 | Each mutation of AC16 | the checker names the broken rule | AC16 |
| E88 | C6.12 | A read of the shown key started before a policy change and arrived after it | the shared controller rule; the next revalidation removes the values; no older answer replaces a newer one | AC14 |
| E89 | C6.12 | Envelope of MR10 for each content state: governed, withheld, expired metadata, invalid metadata, error of FR4 with a lease, error of FR4 with no lease | shown; cleared; cleared; cleared; kept to the deadline; failure state | AC14 |
| E90 | C6.12 | The lease of MR10 ends while the inspector has a valid lease, and the reverse | only the values of the ended entry go away | AC14 |
| E91 | S21-A06, C6.12 | A stub point with the value 987654321 and one support ID shows; the entry ends as in E20; change the language; send click, focus and key events to each detached node. Search the document, the text and attributes of the detached nodes, the state of the reducer and of the controller as JSON, and each event that the handlers dispatch | no `987654321`, no `987,654,321` and no such support ID | AC9 |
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
| E104 | C4.1 | `docs/monitoring.md` | the interval rules, the 30-second delay, the sentence on a blocking attempt, the two metric definitions, the registration contract, `disabled_at` | AC17 |
| E105 | C4.1 | `docs/data-model.md` | `disabled_at` in the diagram and in the table row; the sentence on what changes in an activation names it; "all 98 installed tables" stays | AC17 |
| E106 | C4.2, C4.6 | The numbers 50, 12, 6, 24, 200 and 53 in the changed docs | equal to the constants of the code | AC17 |
| E107 | C4.4 | `git grep` for "no metric history projection" and for text that calls the monitoring history a target | each hit has the installed text, or it is a spec or planning snapshot that stays | AC17 |
| E108 | C4.5 | The documented `curl` line for MR10 and each checklist step | the line runs as written; each step names one existing Node test and has the state "not run" | AC17 |
| E109 | C4.8 | Docs sentences with "every", "all" or "never" on intervals | the docs say that values need retained and permitted captures, that a stop before S21 has no recorded time, and that a chart is not a census | AC17 |
| E110 | C8.1 | The client stub of MR10 | one recorded real answer of H1; a Python test makes it again and compares keys, list shapes and types | AC16, AC17 |
| E111 | C8.2 | Expected values of E01, E04, E99 and E157 | literals of this contract | AC2, AC10 |
| E112 | C8.3 | Each test over all rows, codes or markers | it also asserts that the set is not empty | AC11 |
| E113 | C8.4 | Near misses: `bound` always `exact`; zero text for each 0; line without `joins_previous`; latest by import time | one test fails for each | AC5, AC10, AC11 |
| E114 | AC7, S21-G21 | `register` with a bad key, a bad version, unit `usd`, a key that is registered, the key `posts`, the key `coded_negative_share` with unit `posts` | `ValueError`; the list of metrics is unchanged | AC7 |
| E115 | AC7 | Stub points: value -1, NaN, `true`, a wrong unit, numerator 5 of denominator 4, measurement age -1, 201 support IDs, a support ID that is not a UUID, an extra key, no key `comparison`, null with no reason, a list | each null with `point_unreadable`; a valid point in the same page stays | AC7 |
| E116 | AC7 | A stub that returns points for only 2 of 3 windows | the third is `not_assessed`; the two points stay | AC7 |
| E117 | AC1 | A policy that permits display but not process | rows `unavailable`; no value; MR5 keeps its own S20 rule | AC5, AC9 |
| E118 | AC1 | A reader who is not the monitoring operator | 200 with the same data | AC1 |
| E119 | AC4 | Database down | 503 `unavailable`, reason null; no connection text in the body | AC4 |
| E120 | PROP-15 | The panel and summary of H1 with no selection, for `posts` and for a stub with `measurement_age_seconds` 600 | each of the ten result items has one element with a catalog text; the stub shows "at most" 10 minutes | AC7, AC11 |
| E121 | AC14 | One MC4 accepted while the panel is open | one read of the topic (S20); no extra MR10 read before the timer | AC14 |
| E122 | AC1 | The clock of the owner gives 13:00:29 at its first call and one second more at each next call; enabled activation, cadence 60 minutes, `next_window_end` 13:00 | `checked_at` is 13:00:29; no row for the end 13:00 | AC1 |
| E123 | AC2, C2.8 | Enabled activation, cadence 1 minute, window 1 minute, `next_window_end` 2016-10-28T12:00Z set with SQL, read at 2026-10-28T12:00:30Z; the same topic with `next_window_end` 2026-10-28T12:00Z | one row with `interval_count` 5,258,881; one row with 1; the two reads send the same number of SQL statements | AC2 |
| E124 | S21-G1, C5.2 | An attempt with no window, state set with SQL to `collected`, `{}`, `x` and an empty text | 200; `missing`, `attempt_state_unreadable` for each; EN and KO text | AC2, AC11 |
| E125 | S21-G2 | Enabled activation, cadence and window 60 minutes, `next_window_end` 13:00; reads at 13:00:10, 13:00:29.999999 and 13:00:30 | no row; no row; one row 12:00–13:00, `missing`, `due_not_attempted` | AC2 |
| E126 | S21-G3 | Enabled activation, attempt 09:00 `uncertain`, no stop, read at 12:00:30 | the attempt row, then one row 09:00–12:00, `missing`, `due_not_attempted`, `interval_count` 3 | AC2 |
| E127 | S21-G4 | Cadence 60, window 30 minutes; live windows 06:00 and 07:00 of one topic version; enabled the whole time; then the same with no activation (manual windows) | rows 06:30–07:00 and 05:30–06:00 only, no gap row; `joins_previous` true for the newer; one line; the same for the manual windows | AC2, AC10 |
| E128 | S21-G4 | H1 with A stopped at 10:30 and B activated at 11:10 | row 3 is 10:30–11:00; the other seven rows equal; no row covers 10:00–10:30 | AC2 |
| E129 | S21-G5, C3.7 | An attempt row and a run row whose revision has `window_minutes` 0, `true`, `"60"`, `10**400`, `1e400`, `10**13`; one window of another revision | 200; `settings_readable` of the revision is false; both rows stay with `interval_start` null, no marker and the unreadable text as start; `loaded_from` is the start of the window; the x range is that of the window | AC2, AC8, AC10 |
| E130 | S21-G5, C3.7 | A topic with one enabled activation, cadence and window 60 minutes, `next_window_end` 0001-01-01T00:30Z, no window, read at 2026-10-28T13:30Z | 200; one row with `interval_start` null, `interval_end` 12:30, `interval_count` 17,757,997; `loaded_from` null; `loaded_to` 12:30; a text in place of the chart | AC2, AC8, AC10 |
| E131 | S21-G5, C3.7 | A window whose stored start is `-infinity` | 200; the window row stays with `interval_start` null; it is not in `loaded_from` | AC2, AC8 |
| E132 | S21-G6, C3.7 | The revision `cadence_minutes` as `1e400`; two adjacent windows, one attempt and one activation pin it; one window pins another revision | the two windows `unavailable`, `window_unreadable` (`window_readable` is true, `settings_readable` is false), `joins_previous` false; the attempt row stays; no due end; the other window unchanged | AC8 |
| E133 | S21-G7, C5.1 | A window with a withdrawn capture and damaged `coverage`; a window with a damaged policy `document`; a window with a capture `body` that has no text; a window with a revoked policy and damaged `coverage` | `support_unavailable`; `window_unreadable`; `window_unreadable`; `support_unavailable` | AC2, AC8 |
| E134 | S21-G8, C3.7 | `window_end` of the 12:00 window of H1 as `infinity`, then as `-infinity` | 200; no row with its ID; `latest_window_id` is the 08:00 window | AC3, AC8 |
| E135 | S21-G9, C3.7 | Stopped activation, `next_window_end` 10:00, cadence 60 minutes, read at 14:30, `disabled_at` as `infinity`, `-infinity`, and earlier than `activated_at` | 200; no due end for each | AC2, AC8 |
| E136 | S21-G9 | The same with `disabled_at` 16:00 (later than the read); then `enabled` true with `disabled_at` 11:00 | one run with `interval_count` 5 for each | AC2, AC8 |
| E137 | S21-G10, C6.1 | `RecentPolling.read` after a stop, over a topic with activations | the keys of an activation are those of the S20 final head; no `disabled_at` | AC2 |
| E138 | S21-G11, C2.9 | Page 1 of H1 (`limit=3`); `configure` the topic with another source policy; collect a window 13:00; import an offline window 04:00 of the new policy that does not permit display; follow `next_cursor` | 200; rows 4–6 of H1 | AC3 |
| E139 | S21-G11 | Page 1 of H1 (`limit=3`); withdraw a post that only the 12:00 window holds; follow `next_cursor` | 200; rows 4–6 of H1 | AC3 |
| E140 | S21-G11 | Page 1 of H1 (`limit=3`); revoke the policy of the 08:00 window; follow `next_cursor` | 400 `invalid_request`, `invalid_monitoring_cursor` | AC3 |
| E141 | S21-G12, C3.10 | A cursor made with `from=2026-10-28T06:00:00Z`; followed with `2026-10-28T15:00:00%2B09:00`, `20261028T060000Z` and `2026-10-28T06:00:00.0000009Z` | 200 with the same rows for each; `from_time` is `2026-10-28T06:00:00+00:00` for each | AC3, AC4 |
| E142 | S21-G13, C2.4 | H1 with `limit=4`, two pages; H1 with `limit=1`, the third page | page 2 has rows 5–8 and `next_cursor` null; the third page has the gap row only, with a cursor | AC3 |
| E143 | S21-G13, C6.6 | H1 with a cursor whose position is 05:00 and whose digest belongs to it | 200; `intervals` `[]`; `loaded_from`, `loaded_to`, `next_cursor` null; `latest_window_id` is the 12:00 window; the same `data` keys | AC1, AC3 |
| E144 | S21-G15, C5.1 | One controversy assessment with each status of `CONTROVERSY_STATUSES` other than `succeeded`, one at a time | `in_progress` gives `not_assessed` with `assessment_id` null; each other status gives `assessment_not_usable` with the ID | AC6 |
| E145 | S21-G14, C6.9 | `/topics/BAD/history?limit=0`; `/topics/unknown/history?cursor=bad`; unknown topic with a cursor of the right form; `limit=0&cursor=bad`; `metric=zzz&cursor=bad`; `from` later than `to` with `metric=zzz` | 404 `monitoring_topic_not_found`; 400 `invalid_monitoring_cursor`; 404 `monitoring_topic_not_found`; the last three 400 `invalid_request`, reason null, no owner call | AC4 |
| E146 | S21-G15 | A usable assessment, then a newer one with status `in_progress`; then the newer one ends as `invalid` | the point has the value and the ID of the usable one in both reads | AC6 |
| E147 | S21-G15 | A `succeeded` assessment with the outcome `not_assessable` (saturated window); an assessment whose judgments were purged and whose support is available again | the first gives its value; the second gives `assessment_not_usable` | AC6 |
| E148 | S21-G16 | E13, then a withdrawal of a post of the baseline window only; an assessment `not_assessable` with an unregistered stored version | `withheld`, `outcome` null, `baseline_window_id` null, `assessment_id` stays, for each; `value` stays | AC5 |
| E149 | S21-G16 | E13 with support | `not_assessable` with `assessment_id` and `baseline_window_id` | AC5 |
| E150 | S21-G17 | One topic version: an offline window 09:00 (`synthetic` true) and a live window 10:00, one cadence apart; then two windows of one `sample_kind` with different stored `route` | `joins_previous` false; no line; no gap row; the same for the second pair | AC2, AC10 |
| E151 | S21-G18, C5.5 | `synthetic` true, false and `"x"` in the stored acquisition; a row with no window | `synthetic_sample`, `live_page_sample`, the M1 unreadable value, null; the first two equal `sample_kind` of `monitoring_reads.py` | AC2, AC11 |
| E152 | S21-G20, C6.4 | A stub whose `read_points` raises `RuntimeError`, also after an SQL write and after an SQL error | 200; each point null with `point_unreadable`; no row of any table changes; `metric=posts` unchanged | AC7 |
| E153 | S21-G20 | A stub that returns null, a list and a text | 200; each point null with `point_unreadable`; `metric=posts` unchanged | AC7 |
| E154 | S21-G20 | A stub that returns three valid points and one with the key `x`; then one with the ID of a window outside the page | 200; each point null with `point_unreadable`; the outside window is not in the answer; `metric=posts` unchanged | AC7 |
| E155 | S21-G21, C8.6 | A stub gives 25 for a withdrawn window and for an offline window with `collection_status` `missing`; for a third window, two member IDs and one other UUID as support | `support_unavailable` and `collection_missing` with `value` null, `support_ids` `[]` and no outcome; the third point stays with the two member IDs | AC7, AC9 |
| E156 | S21-G22 | Windows that end 2026-11-01T05:30Z and 06:30Z; browser zone `Asia/Seoul`, then `America/New_York`; EN and KO | table, summary, accessible names and receipt times show `2026-11-01 05:30:00 (UTC)` and `2026-11-01 06:30:00 (UTC)` in each case | AC11 |
| E157 | S21-G23 | Greatest value 1.7e308; 1e-7; 1234567.891 | ticks 0, 5E307, 1E308, 1.5E308 with y 16 for the value; ticks 0, 1 with the marker of an exact value; ticks 0, 500,000, 1,000,000, 1,500,000; each coordinate finite | AC10 |
| E158 | S21-G23 | Number text of 0, 1e-7, 0.0005, 0.001, 25.5, 1234567.891, 999999999999999, 10**15, 1.7e308 in EN and KO | `0`, `1E-7`, `5E-4`, `0.001`, `25.5`, `1,234,567.891`, `999,999,999,999,999`, `1E15`, `1.7E308` | AC11 |
| E159 | S21-G23 | Measurement age of 0, 0.5, 59, 90, 3600, 86400 and 10**15 seconds in EN and KO | "at most" 0 seconds, 1 second, 59 seconds, 2 minutes, 1 hour, 1 day, 11,574,074,075 days; the KO text has the same numbers and units | AC11 |
| E160 | S21-G24 | One row 05:05–05:15; a page from the year 1 to 2026 | labels 05:05 and 05:15 with the date below 05:05; labels of the start and the end time only | AC10 |
| E161 | S21-G25 | `limit=50`: 48 windows one minute apart, one gap row, one window 40 days older | 49 point elements, the newest is the last one drawn; a click on it selects the newest window; 48 times ArrowLeft from it reaches the oldest; the table has 49 buttons | AC10, AC15 |
| E162 | S21-G25, S21-G28 | Click on the marker of the 07:00 window of H1; on the marker of row 5; on the band; on a line | the focus row and the selection are the 07:00 window; the other three change nothing | AC12, AC15 |
| E163 | S21-G26 | A window is selected; use the assessment control of the summary; then an address with both keys | the address has only `assessment`; no band; the summary shows the latest window; both keys: the assessment is selected | AC12, AC13 |
| E164 | S21-G26 | `?window=<ID of a window of another topic>`; then a loaded window is selected and "Older" removes it from the page | the text that it is not in the loaded range and the evidence control only; no band; no value; the same for the second case | AC12, AC13 |
| E165 | S21-G27 | An entry with a lease shows; the revalidation with no cursor gives 400 for `posts` | the entry ends; the failure state with a retry; no value in the panel; no second read | AC13, AC14 |
| E166 | S21-G27 | The first read gives 401, 403, 404, 429, 500, 503 and no answer, one at a time; then the same with a lease | no lease: the failure state with a retry and no value; with a lease: the values stay to the deadline with no failure text, then the failure state | AC13, AC14 |
| E167 | S21-G28 | Focus on a chart point: ArrowUp, ArrowDown, PageUp, PageDown, Tab, Shift+Tab, Escape, a letter; then Shift+ArrowLeft | no effect and the default action is not stopped; Shift+ArrowLeft moves as ArrowLeft | AC15 |
| E168 | S21-G29, C5.6 | The chart of H1 and the text for no row, in KO | each text, `<title>`, `<desc>` and accessible name of the SVG is a KO catalog text with numbers, times and `UTC`; no EN catalog text that differs from its KO text | AC10, AC11 |
| E169 | S21-G31, C4.7 | The scan of `tests/h3_registry_scan.py` over the three new client modules | no finding; `tools/registry_literal_exceptions.toml` is unchanged | AC17 |
| E170 | S21-G31 | The text of an activation row after `deactivate` | `disabled_at` is the last column; the text has `,f,` (`tests/test_s20_docs.py:303`) | AC2, AC17 |
| E171 | S21-G32, C6.5 | H1 with `disabled_at` of A set to null with SQL | rows 1, 2, 5, 6, 7 and 8 of H1 and one gap row 09:00–11:00, `stop_time_not_recorded`; no row 09:00–10:00 `missing` | AC2 |
| E172 | C3.7, S21-G7 | H1 with a usable controversy assessment of the 08:00 window. With SQL, one member of only that window gets `captured_at`, `published_at` or `imported_at` as `infinity`, then as `-infinity` (six cases). Then a second post of that window is withdrawn | 200 for each case; row 6: `unavailable`, `window_unreadable`, the same times and `joins_previous`; its point for `posts` and for `controversy_inputs`: `value` null, `support_ids` `[]`, reason `window_unreadable`; the other seven rows equal to H1; `latest_window_id` is the 12:00 window; no judgment is removed. After the withdrawal: `support_unavailable` | AC2, AC8 |

Damage values of E62 (S21-D2 on E132). The table names the owner flag that is false.

| Damaged value | 5,000 digits, depth 10,000, depth 5,000 | 4,300 digits, `10**400`, `1e400`, boolean, string, the two times |
|---|---|---|
| revision `cadence_minutes` | `window_readable` and `settings_readable` false: `unavailable`, `window_unreadable` | `settings_readable` false: `unavailable`, `window_unreadable` |
| `coverage.scanned_records`, `acquisition.elapsed_seconds` | `window_readable` false: `unavailable`, `window_unreadable` | no flag false; class `incomplete`: `partial`, `partial_collection`, `bound` `lower_bound` |
| `body.metrics.like_count` | `window_readable` false: `unavailable`, `window_unreadable` | no flag false: the row does not change |
| policy `can_process` | `policy_readable` false: `unavailable`, `window_unreadable` | the same; a boolean is a valid value and is not a damage |
| assessment `method.version` | the point of `controversy_inputs`: null, `method_version_unsupported`; the row does not change | the same |
| `judgments`, one `start` | the point of `controversy_inputs`: null, `assessment_not_usable`; the row does not change | the same |
| member times `infinity`, `-infinity` | `window_readable` false: `unavailable`, `window_unreadable` (E172) | |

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
- **Recent owner**: new `RecentSnapshot.window_spans(topic)` (window ID, version, start, end, cadence, sample flag, route) and `RecentSnapshot.history_frontier(topic, position, read_time)`. Read only.
- **Polling owner**: column `disabled_at`; both forms of `deactivate` write it; `read` leaves it out; new `RecentPolling.schedule(moment, topic)` (activations with `activated_at`, `disabled_at`, `enabled`, `next_window_end` and settings, and attempts, source-free). The history owner reads the installed constant `INDEXING_DELAY`.
- **Volume owner**: new `newest_for_windows(moment, window_ids)`, which returns the installed `assessment` document of the newest record of each detection window.
- **Controversy owner**: new `newest_for_windows(moment, window_ids)`, which returns for each window the installed `assessment` document of the newest usable record, or of the newest finished record when none is usable.
- **Registry**: `smi_monitoring/history/codes.py` holds the closed sets, with `attempt_state_unreadable`, and the two `sample_kind` values. `smi_monitoring` imports no code of `smi_review` (import contract I7).
- **Composition**: `smi_review/app.py` builds `MonitoringHistory` and adds `HistoryReads.routes()`; `smi_review/http.py` serves the three client modules.
- **M1 client**: `monitoring.mjs` puts the `stream` panel in the topic view and gives it the installed `nav`; `catalogs.mjs` gets the keys `monitoring.history*`; `review.css` gets the rules of the panel.
- **`/api/v1`**: MR10. No other route changes.
- **Tables**: one nullable column. No new table.
- **Docs**: the files of AC17. `AGENTS.md`: `smi_monitoring`, `smi_monitoring/recent`, `smi_monitoring/polling`, `smi_monitoring/alerts`, `smi_monitoring/semantic`, `smi_review`, `smi_review/static/client`.

## Out of scope

- The methods of S23 and S24, and each value of `matched_age_likes` and `coded_negative_share`.
- A retired page or a parity map. The English window, alert, investigation and promotion pages stay until S22 (S21-G30).
- A time limit for the code of a registered series.
- Fields for `from` and `to`, a metric or a page in the address, zoom and pan (S21-Q4).
- A copy or cache of a value, a backfill of `disabled_at`, and a change of collection, retention or permission.
- A model call, a source request, a live gate, a credential and a cost change.
- The human browser checklist run (S25 and S35).

## Risk flags

- **Migration/DDL**: yes. One nullable column, the last one, on `monitoring_poll_activations`. The installed-table count stays 98 (S21-D3).
- **Auth, secrets, credentials, live provider**: no.
- **Public `/api/v1` change**: yes. One new governed read.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/`, CI and agent configuration no. `tools/registry_literal_exceptions.toml` gets no entry: the new client modules have no string literal that equals a code of the API registry (E169). An entry is a new owner question. Protected: the seven `AGENTS.md` files above and the eleven entries of existing tests below (S21-Q5, S21-Q5b, S21-Q5c, S21-Q5d, S21-D4).
- **Owner behavior for other callers**: `deactivate` writes one more column. Its results and the keys of `RecentPolling.read` do not change (E33, E69, E137). `INDEXING_DELAY`, `run_due`, `window_lineage`, `validity`, `nav` and the assessment documents do not change. The new owner methods are read by the history owner only.
- **Spec deviation**: S21 replaces no legacy form route (AC17, S21-G30). The registration signature is that of S21-Q3 and not that of the spec.
- **Expected product diff size**: about 1,900 added lines in `src/`, about 3,400 lines of tests and fixtures, about 250 lines of docs. These numbers are estimates.

### Existing tests that S21 changes

| Test | Exact change |
|---|---|
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` | add `S21_ROUTES` with the MR10 route to the union and the count |
| `tests/test_graph_screen.py`, `STATIC_FILES` | add the three new client modules |
| `tests/test_task_reads_http.py:485-488` | count 7 → 8; add `smi_review/history_reads.py` |
| `tests/client/monitoring-harness.mjs` | add the MR10 route with the recorded answer to the stub routes |
| `tests/client/monitoring.test.mjs:55-64` | add the MR10 read to the exact list of reads; add `stream` after `attempts` in the exact list of panels |
| `tests/client/monitoring.test.mjs:469` | read count 8 → 9 |
| `tests/client/monitoring.test.mjs:571-572`, test `R13: an accepted or duplicate new-topic save makes exactly one MR2 read of the new key` (`:557-587`) | add the one MR10 read of `lip-tint` to the exact list of calls (S21-Q5b) |
| `tests/client/monitoring.test.mjs:141`, test `AC11: a control shows only with its action; without the operator role no form control is enabled` (`:137-149`) | keep the rule that each `input` and `select` is disabled for a reader without the operator role, except exactly the metric selector and the size selector of S21; add the assertion that a change of these two selectors sends no command and does not change the state of the topic form (S21-Q5c) |
| `tests/client/monitoring.test.mjs:354-380`, test `E107, E108: a revocation removes every governed value, and no language switch, page or late answer brings one back` | the revocation also changes the MR10 answer to the revoked one, with the real shape of MR10; the assertion that "at least 10" is in no element stays (S21-Q5d) |
| `tests/test_s20_monitoring_limits.py:203`, test `test_e64_the_application_starts_with_no_connection` | the count of routes that start with `/monitoring/` changes from 15 to 16, for MR10 (S21-D4) |
| `tests/test_s19_regression_docs.py:28`, `MONITORING_HEADINGS` | insert `## Interval history`, `### Interval rows`, `### Metrics and points`, `### Registration of a series`, `### Page position` after `## Accepted future X anomaly path` and before `## Gated periodic live recent X`; the exact comparison stays (S21-D4) |

No assertion becomes weaker.

Expected without change (read at the S20 final head):

| Test | Reach of S21 |
|---|---|
| `tests/test_s20_monitoring_routes.py`, `tests/test_s20_docs.py` | `MonitoringReads` keeps 15 routes, 9 shapes and 53 reasons; the documents of S20 keep their section, tables and pinned sentences (AC17, S21-D2) |
| `tests/test_s20_client_display.py`, `tests/client/monitoring-maps.mjs` | the S21 maps are in their own module |
| `tests/test_s20_client_values.py`, `tests/client/monitoring-parity.test.mjs` | the S20 recordings stay; MR10 has its own recording |
| `tests/test_s20_polling_owner.py`, `tests/test_s20_monitoring_commands.py`, `tests/test_s20_monitoring_limits.py` (except line 203, S21-D4), `tests/test_s20_monitoring_reads.py` | the results of `deactivate` stay; the test of a repeated stop (`test_s20_polling_owner.py:295-303`, `test_e76_a_late_pause_of_an_old_activation_leaves_the_new_one_enabled`) compares each activation row, and a repeated stop writes nothing |
| `tests/test_s19_live_windows.py:222-240` | the columns are equal before and after a repeated migration |
| `tests/test_graph_pages.py:1268`, `:1836`, `tests/test_conversation_docs.py:41` | 98 tables |
| `tests/test_h3_registry_golden.py`, `tests/test_h3_registries.py` | the covered registries keep their sets |
| `tests/test_graph_docs.py` | the pinned phrases and file set stay |
| `tests/test_s20_docs.py:303` | `disabled_at` is the last column; the row text keeps `,f,` (E170) |
| `tests/h3_registry_scan.py`, `tests/test_h3_registries.py` | the scan reads each client module; no new literal of the API registry and no new exception (E169) |
| `tests/test_live_recent.py`, `tests/test_operator_commands.py`, `tests/test_pilot_configuration.py:235-241`, `tests/test_h3_registries_db.py` | `RecentPolling.read` keeps its keys |
| `tests/test_runtime_acceptance.py`, `tests/test_runtime_monitoring.py`, `tests/test_verification_clock.py`, `tests/test_s19_live_windows.py:95` | `deactivate` keeps its results |
| `tests/test_s19_live_volume.py:435-448` | the history owner gets the owners as arguments and builds none; no new module has the text of a live-page version |
| `tests/test_s20_enablement.py:86-101`, `tests/test_workspace_inspector.py:912-922` | no stale phrase in the new modules and docs |
| `tests/test_decisions_commands.py:711-725`, `tests/test_discovery_rows.py:369-385`, `tests/test_task_parity.py:460-515`, `tests/test_task_callers.py:571` | these read each Python file of `src`; the new modules add no owner code literal, task writer or tool module |
| `tests/client/monitoring.test.mjs:87-114`, `:215-231` | the panel uses its own attributes (AC10) and shows no failure text for the stub answer; the read counts of `:215-231` come from the open reads |
| `tests/client/monitoring.test.mjs:67-85`, `:589-601` | the stub has no MR10 route for the topics `constructor`, `__proto__` and `lip-tint`, so the panel shows its failure state there; the tests find no `data-monitoring-state` and no `data-action="retry"` of the panel (AC10) |
| `tests/test_s20_registries.py`, `tests/test_s20_retirement.py`, `tests/client/monitoring-form.test.mjs` | S21 changes no runtime registry, kept page or form reducer |
| `tests/client/graph.test.mjs:683-699` | reads the graph rules of `review.css` only |

A needed edit of an existing test that is not in the first table is a new owner question.
