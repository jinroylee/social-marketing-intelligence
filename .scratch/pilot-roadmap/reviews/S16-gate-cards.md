# S16 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S16: "Configure scheduled discovery and see route and runtime health". One D1 screen for an operator: up to ten scheduled keywords, the shared daily allowance (default 50 unique eligible new posts a day across the scheduled keywords), activation as a recorded command, route capability and readiness (installed, access-unknown, permission-denied, configuration-blocked and activated stay separate), selection basis, and runtime health (last tick, per-component health, next due). Trend shows as unknown. The legacy /schedules form is retired after parity tests.

Requirement text:
- "Saving settings grants no live authority; activation is an explicit recorded operator command. Configuration edits never alter an existing occurrence's scope or accounting day."
- "Stale edits conflict and preserve input. A stopped runtime shows stale health rather than last-known-good as current."
- Commands take an expected version and a request ID. Reads and commands use the shared adapter contract and the shared freshness utility. The screen needs EN and KO texts.
- No business tables. Legacy schedule views and routes are removed after parity tests. S16-A06: a source-dependent view must be checked for unsafe source text.

## S16-Q1 — Save settings and activation
(a) One command saves settings and is always offline. While the schedule is live it is refused. A second command only changes the mode (live or offline) with an explicit confirmation. To edit a live schedule: deactivate, save, activate.
(b) One command with a `mode` field, as the legacy form (a save can end or start live activation).
(c) Save keeps the current mode and pins the route authority again (a save then gives live authority when the route changed).
Recommendation: (a).

## S16-Q2 — Manual tick ("Acknowledge due tasks")
(a) Keep a human operator tick command on the screen. (b) Drop it; the operator uses the runtime. Recommendation: (a) (parity, and servers without the runtime need it).

## S16-Q3 — Request identity storage
(a) Two nullable columns for request ID and digest and a partial unique index on the existing schedule configuration table. (b) No storage (a replay after success gets a version conflict, never "duplicate"). (c) A new request table (the spec says "no business tables"). Recommendation: (a).

## S16-Q4 — Document size bound
(a) The save command refuses a document above 262,144 encoded bytes; a larger stored document reads as "unreadable". (b) Exact fit check of the read at its longest. (c) No bound; the read cuts the document to "unreadable". Recommendation: (a).

## S16-Q5 — Source-dependent view (S16-A06)
(a) The task lineage inspector opened from an occurrence is the source-dependent view; the unsafe-text check runs on it. (b) Record A06 as not applicable. (c) Add governed task capture values to the new read. Recommendation: (a).

## S16-Q6 — Unsaved edits on leave
(a) The browser asks for confirmation when the form has unsaved edits. (b) No prompt. Recommendation: (a).

## S16-Q7 — Damaged stored values
(a) The three owner reads give field-level "unreadable" values, so one damaged field does not hide the rest. (b) The adapter catches an owner failure and answers one "unreadable" for the whole panel. Recommendation: (a).

## S16-Q8 — Keyword editor
(a) Keyword rows (key, query, subject IDs one per line), no add control at 10. (b) The legacy JSON text area. Recommendation: (a).

## S16-Q9 — Counts beyond the owner caps
(a) The owner read adds an occurrence count and a configuration count; the new read reports truncated flags. (b) Show the newest 100 occurrences with a fixed note and no count. Recommendation: (a).

## S16-Q10 — Existing test edits
Rule as in S15-Q10: only route calls, the text source and stated counts change; owner assertions stay; no assertion becomes weaker; one parity test for each retired page that compares every label, heading, field, control and empty state. Recommendation: approve this rule for the listed test lines.

## S16-Q11 — Text that cannot be stored (NUL or lone surrogate in a body string)
(a) The error reason stays empty, as the S12 and S14 routes do. (b) Map it to `invalid_keyword_schedule`. Recommendation: (a).

## S16-Q12 — Health of a stopped or stale runtime
(a) Show each component value as "last recorded" and no next due time. (b) Hide the components of a non-running instance. Recommendation: (a).

## S16-Q13 — Address
(a) `GET /schedules` serves the new screen; the legacy POST routes are retired (404). (b) A new address `/discovery`; `/schedules` gives 404. Recommendation: (a).
