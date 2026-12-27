# Monitoring interval history

Own `MonitoringHistory`: the bounded read of one topic as interval rows with one metric (S21, `GET /api/v1/monitoring/topics/{topic_key}/history`). Read [the interval rules](../../../docs/monitoring.md#interval-history) before you change a row, a gap, a due end or a point.

This owner holds no SQL and stores nothing. The caller gives it the four installed owners (`RecentMonitoring`, `RecentPolling`, `QuantitativeAlerts`, `SemanticAlerts`); it builds none of them. One read uses one `RecentSnapshot`, thus one clock value and one workspace lock, and it takes `validity()` after it read every point.

Modules:

- `intervals.py` is pure. `timeline` makes the rows from window spans, activations and attempts. It gives a row a start only from a usable window length, and it gives one gap row only between two known rows.
- `store.py` composes the owners. `_sample` classifies one window with the rules of the recent owner (`live_page_sample`, `window_readable`, `policy_readable`, `settings_readable`). `valid_point` is the one check of a registered point.
- `codes.py` is the registry: `HISTORY_STATUSES`, `HISTORY_REASONS`, `POINT_REASONS`, `COMPARISON_STATES` and the sets of units, bounds, metric states and sample kinds. Use its constants. `smi_review` maps the codes; this package imports no code of `smi_review`.

`register(method_key, version, read_points, unit=...)` adds one series at composition time. `read_points(moment, topic, window_ids)` gets only the window IDs of the page and returns one point, without `method_version`, for each window that it can assess; this owner adds the registered version (S21-R1-C7). It does no external I/O. It runs in a savepoint: an error or a result of another shape gives `point_unreadable` for its windows, and nothing that it wrote stays. A point that `valid_point` refuses gives `point_unreadable` for its window only: the other points stay, and nothing that the series wrote stays (S21-R1-C4). A lost database connection goes on to the caller.

The installed registered series is `matched_age_likes` (S23): `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.engagement`, the unit `likes` and `read_points = EngagementAlerts.points`, only when the engagement owner is configured. Otherwise it stays `unavailable` with `method_not_installed`. `coded_negative_share` has no method. This owner does not import the engagement owner, and `POINT_REASONS` does not change.

S24 adds the registered series `coded_negative_share`: `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.semantic.shift`, the unit `percent` and `read_points = SemanticShift.points`, only when a shift definition is configured. Otherwise it stays `unavailable` with `method_not_installed`. A point comes from the newest usable assessment of the window as detection window with the version and definition of the owner (a newer purged one wins), and it has the detection negative share, the negative posts as `numerator` and the resolved posts as `denominator`. A model route that is None does not remove the series. This owner calls no shift rule and imports no shift module.

Invariants:

- Lost support has priority over a document that cannot be read. A window in one of these two states has no value, no count and no support ID.
- A cursor holds a digest of its scope and of the history frontier. A changed policy, a removed capture body or another scope makes it invalid.
- A stop that was recorded before S21 has no `disabled_at`. Do not calculate a stop time for it.
- A due end is a time at which polling was due. It does not show that the source had a post.

Antipatterns: SQL or a table name here; a second sample rule; a value for an interval that has no window; a stored copy of a value; a call to a model or a source; a producer sentence in place of a code; a live-page method version as a literal.
