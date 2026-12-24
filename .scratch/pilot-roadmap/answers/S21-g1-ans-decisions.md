# S21-g1 decisions (Answerer)

## S21-G1
DECISION: a
RULE: An attempt in state `prepared` or `waiting` gives `missing/attempt_waiting`, and any other, contradictory (for example `collected` with no window) or unreadable state gives `missing` with the new reason `attempt_state_unreadable`, which has EN and KO text and a registry row.
WHY: The reason set stays closed and honest, and a crash after the insert reads like the retry that it is.

## S21-G2
DECISION: b
RULE: An end is due only when it is at or before the read time minus the polling owner's `INDEXING_DELAY`, and the history reads that constant from the polling owner.
WHY: An interval is not missed before a worker is allowed to run it.

## S21-G3
DECISION: a
RULE: Ends behind a blocking attempt keep `due_not_attempted`, one E row covers this case, and the docs say in one sentence that a blocking attempt stops later ends until a new activation.
WHY: "Not attempted" is true, and it matches the pinned H1 table with no new code.

## S21-G4
DECISION: c, plus a
RULE: Windows of one topic version one cadence apart are adjacent with no gap row, a `not_scheduled` gap covers only time with no enabled activation, and one E row covers a window shorter than its cadence.
WHY: The chart must not say "not scheduled" while the schedule ran, and `joins_previous` and the gap rows then agree.

## S21-G5
DECISION: a
RULE: A row with no usable window length keeps its row with `interval_start` null and the unreadable text in the table, and it is not part of `loaded_from` or the x axis, while a window row keeps its stored start.
WHY: The fact that an attempt or a miss happened stays visible, and nothing is drawn from an invented start.

## S21-G7
DECISION: a
RULE: When both apply, `support_unavailable` wins over `window_unreadable`.
WHY: A lost source is a current permission fact and must stay visible.

## S21-G11
DECISION: a
RULE: The history frontier covers only the windows and captures older than the cursor position, so a new window or policy never refuses the cursor, and a withdrawal in rows still to be read still refuses it.
WHY: AC3 holds for every cause, and the withdrawal refusal stays.

## S21-G15
DECISION: newest usable assessment (keeps S21-Q2)
RULE: The controversy point uses the newest usable assessment; with no usable assessment it gives `assessment_not_usable` from the newest finished one, and with only `in_progress` or no assessment it gives `not_assessed`.
WHY: S21-Q2 decided "newest usable", and a running or failed re-run must not hide a valid older value.

## S21-G16
DECISION: a
RULE: `withheld` wins over a stored `not_assessable`, `withheld` keeps `assessment_id` and sets `baseline_window_id` null, and `not_assessable` keeps both IDs.
WHY: Lost support removes derived facts, and the ID lets the inspector show the withdrawn state.

## S21-G17
DECISION: a
RULE: Two rows join with a line only when they also have the same `sample_kind` and acquisition route, and one E row covers a synthetic window next to a live page window.
WHY: The spec says never to pool native metrics.

## S21-G18
DECISION: a
RULE: `sample_kind` takes the S20 values `synthetic_sample` and `live_page_sample`, or null for a row with no window, each with an EN and a KO catalog text.
WHY: Same word, same set as S20; the lower-bound facts are already in `status` and `bound`.

## S21-G20
DECISION: a
RULE: A series that raises or returns a bad shape gives a 200 with `point_unreadable` for every page window of that metric, other metrics do not change, nothing is written, and one E row covers each failure kind (raise, non-dict, foreign keys).
WHY: Reads stay at 200, and one bad method never breaks the whole chart.

## S21-G24
DECISION: a
RULE: When no step multiple is in the range, the x axis labels the start and the end time.
WHY: A chart with no time label breaks the "axis units" rule.

## S21-G25
DECISION: a
RULE: The newest point is drawn on top and takes a pointer click, every point is reachable by keyboard and table, and E rows name the click target and cover 50 rows one minute apart.
WHY: No new geometry, and no point is out of reach.

## S21-G26
DECISION: a
RULE: The S20 `nav` rule stays (an assessment selection ends the window selection, and both keys select the assessment), a foreign-topic or unloaded window shows only the "not in the loaded range" fact and the evidence control with no band, and HF5 text agrees with E82 and AC13.
WHY: No change to S20 `nav`, and every edge case has one stated result.

## S21-G30
DECISION: a (owner confirms: no installed route is replaced before S22)
RULE: The contract says that S21 replaces no legacy route, records this as a spec deviation, and states that the window page and the two alert pages stay until S22 for their forms.
WHY: S20-Q2 keeps those pages until S22, and the S21 panel hosts none of their forms.

## S21-G32
DECISION: a
RULE: A stopped activation with `disabled_at` NULL marks a gap `stop_time_not_recorded` when its `next_window_end` is inside the closed gap, the start included.
WHY: The attempt row ends at the gap start, and history cannot tell the stop time there.
