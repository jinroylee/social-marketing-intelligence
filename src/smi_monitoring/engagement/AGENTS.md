# Matched-age native engagement history

Own `EngagementAlerts`, `EngagementDefinition`, the engagement assessments, their request receipts and the retained alert and local notification of each assessment (S23). This owner compares the median native likes of distinct X posts in one age band between a baseline window and a detection window. Read [the engagement contract](../../../docs/monitoring.md#matched-age-native-engagement), [the S23 contract](../../../.scratch/pilot-roadmap/contracts/S23-contract.md) and [the volume guidance](../alerts/AGENTS.md) before you change the sample, the decision, a request rule or a read.

Modules:

- `method.py` is pure. It holds the versions (`V1`, `LIVE_PAGE`, `METHOD_VERSIONS`, `PRODUCT_METHOD_VERSION`), `EngagementDefinition`, `invalid_field` (the one value rule of the definition), `method_document`, `stored_version`, `stored_definition`, `number` (the number form), `engagement_damaged` (the one damage rule of this owner), `window_sample`, `window_limitations`, `window_result` and `evaluate`.
- `store.py` does the I/O. It holds `EngagementAlerts`, the four notification sentences, `message` and `history_comparison`.
- `codes.py` is the registry: `ENGAGEMENT_LIMITATIONS`, `WINDOW_LIMITATIONS`, `ENGAGEMENT_ASSESS_REFUSAL_CODES` and `ENGAGEMENT_CODES`. It takes each reused string from the volume registry and from the recent registry. Use its constants.
- `schema.sql` adds three tables: `monitoring_engagement_assessments`, `monitoring_engagement_requests` and `monitoring_engagement_alerts`. `MonitoringStore.migrate` calls `EngagementAlerts.migrate`.

Interface:

- `EngagementAlerts(recent, *, definition=None, clock=None, method_version=<omitted>, automations=frozenset())`. An omitted version gives `V1`. Another value, `None` included, raises `unsupported_engagement_method_version`. `definition` None makes the owner unconfigured. Only trusted composition gives `automations`.
- `assess` and `assess_with_disposition` save one assessment. The checks run in the order of the volume owner: actor, definition, request ID and window IDs, workspace lock, the read of both windows with purpose `process`, the saved request, the saved pair, engagement damage (`StateUnreadable`), the assessment limit, the insert, the request limit and the request row. The result is the `assessment` document, also for `duplicate`.
- `requested(request_ids, actor)` gives the request IDs that have an assessment. The runtime uses it.
- `accepts_assessment(moment)`, `assessment(moment, id)`, `page(moment, ...)`, `newest_for_windows(moment, window_ids)` and `points(moment, topic, window_ids)` read inside a recent snapshot of the caller. `points` is the `read_points` of the history series `matched_age_likes`.
- `alert_assessment(connection, alert_id)`, `read_alert(alert_id, actor, *, connection=None)` and `notifications(actor)` read the alerts. A notification has `kind` `engagement` and a link to `/monitoring/engagement-assessments/<assessment_id>`.

Invariants:

- Native post identity is the exact `native_id` string. `0000123` and `123` are two posts. Do not remove leading zeros. Do not compare numbers.
- One native post gives at most one sample member: its chosen capture. The chosen capture is the in-band capture with a body and the newest measurement time, then the smallest `capture_id`, then the smallest observation UUID, in code-point order. `support_ids` are observation UUIDs, sorted in code-point order. A `capture_id` is never a support ID.
- The measurement time is `metric_measured_at`. Under `LIVE_PAGE`, a `complete_sample` live window uses its `metrics_retrieved_at`, which is an upper bound, and the comparison gets the label `young_age`. The age is an integer count of microseconds. The offset of a stored time and the time zone of the session do not change it.
- Only the key `like_count` in `body.metrics` gives a value. Do not read `missing_fields`.
- The comparability rule of a pair is `smi_monitoring.alerts.store.comparability`. Call it through the module. Do not copy it.
- The damage rule is `engagement_damaged`: `window_damaged` of the recent owner, a cadence that is not an integer from 1 to 1,440, a `route` that is not a string or a `synthetic` value that is not a boolean. Damage is not a limitation. `assess` raises `StateUnreadable` and writes no row. A read gives a null comparison and does not fail.
- The tables keep no metric value, text, author or native ID. A read calculates the comparison again from the current windows. Lost support gives only `source_support_unavailable`. A changed input digest gives `assessment_input_changed` only when support is available.
- Only `significant_change` adds an alert row and a notification ID, in the same transaction as the assessment. The workspace lock of the recent owner orders two calls for one pair; the second call gives `duplicate`.
- A database with no engagement table gives empty reads and the not-found refusals. A read runs no DDL.
- A median, an increase, a ratio and a median age are a JSON integer when the value is whole, else a float.

Antipatterns: a copy of the comparability rule or of the damage rule; a sample that has two captures of one post; a numeric compare of native IDs; a stored metric value or text; a comparison from a window with damage or with lost support; a read that creates a table; `int`, `sorted` or the statistic on a stored text value; a method version, metric or threshold that a form or a payload gives.

S29 adds the two event ports `event_refs(actor, before=None, limit=...)` and `event_item(event_id, actor)` for the inbox. They call the shared functions of `../alert_events.py`; `event_refs` reads identity and time only, and `event_item` reads the assessment of the alert at one moment of the recent owner. The detection, the rows and `notifications(actor)` of this owner stay unchanged.
