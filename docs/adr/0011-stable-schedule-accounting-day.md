# Preserve schedule accounting days across configuration edits

Status: accepted

The query of a registered keyword can change. Also, the keyword can leave the schedule and return later. Its earlier due tasks and its resource consumption still belong to their original day. The configuration version is acquisition authority. It is not a new accounting identity. If the day key uses the version or the keyword text, routine edits silently reset the history. This also blocks the shared admission of new posts.

The local offline schedule fixes its IANA accounting timezone on the first configuration. Its day starts at local midnight. The system saves the exact UTC start and end on each occurrence and each task. One stable keyword key has at most one occurrence for each workspace and local date, independently of the configuration version. These rules apply to changes:

- A change of query, daily time, lookback or allowance creates an immutable successor configuration.
- Removal and re-registration keep the earlier occurrences.
- A new key identifies a different registration, and never a new accounting day.
- The daily consumption ledger must join workspace and day across all configuration and keyword versions. This includes edits to the recorded allowance.

The installed cadence acknowledges only the due work of the current local day. The system does not replay missed earlier dates. An explicit refusal stays the disposition for that keyword and day, also if the route configuration becomes better later. If a daily time occurs two times because of an overlap, the system uses the earlier instant. If a time does not exist, the system moves it forward by the offset gap. Stable day boundaries keep the actual 23-hour, 24-hour or 25-hour interval of the timezone. Worker execution uses its recorded immutable task scope and the existing fenced effects, independently of later schedule edits.

Timezone edits need a migration policy for accounting windows that overlap or are truncated, and for consumption that the system admitted before. A reset at each configuration or a replay of missed days creates new load and makes predictable bounded operation weaker. Instead, this initial route selects a fixed accounting identity and admission for the current day only. Timezone migration, automatic backfill and deployment of an external cron or daemon are outside this route. The configurable allowance initially records a target of 50 unique eligible new posts in total across at most ten registered keywords. Atomic enforcement of new posts now joins canonical effects as [ADR 0012](0012-atomic-scheduled-post-admission.md) describes. A schedule configuration alone never implies successful throughput. This accounting identity applies to default offline work and to [explicitly activated live schedules](0015-recorded-live-schedule-authority.md).
