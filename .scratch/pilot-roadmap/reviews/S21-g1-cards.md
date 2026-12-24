# S21 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S21: "Plot current and selected monitoring windows without fabricated data". A marketer sees the stream over time in the monitoring screen M1, recognizes the latest interval and inspects an older selected interval's own support. Deliver bounded history pages, a metric selector, a current/latest highlight, independent selected-window shading, evidence links and a keyboard/table alternative. Never draw a value that no governed read holds: missing, zero, latest and lower-bound points have precise rules.

Decided rules (do not reopen): see the plan-gate decisions: a pause may record a nullable `disabled_at` time (no person); the controversy input count is the number of distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window; the registration signature is `read_points(moment, topic, window_ids)`; the screen has a metric selector, 6, 12 or 24 intervals per page (default 12), Older and Newest; a partial window shows "at least N" with the status "partial". W02 is accepted. Every drawn value comes from a governed read; every producer value shows in EN and KO; a damaged stored value shows as unreadable, never a 503.
Each card below is a gap that the contract examiner found. Decide: pick an option (or one short rule). The proposal is the recommended option unless you see a requirement that it misses.

## S21-G1 — (attempt state `prepared` and unknown states) `prepared` is written first and kept after a crash; `run_due` retries it and `waiting` alike.
Options: (a) `prepared` and `waiting` give `missing/attempt_waiting`; any other or unreadable state gives `missing` with a new reason `attempt_state_unreadable`; (b) drop attempts in other states.
Recommend (a): the closed reason set stays honest and one new code needs EN and KO text and a registry row.

## S21-G2 — (due end inside the indexing delay) 
Options: (a) bound = read time (the contract); (b) bound = read time minus the owner `INDEXING_DELAY` (30 s); (c) (b) plus one worker poll interval.
Recommend (b): a worker may not start earlier, so an interval is not missed before it can run. Import the constant from the polling owner.

## S21-G3 — (due ends behind a blocking attempt) 
Options: (a) keep `due_not_attempted` and say in docs that a blocking attempt stops later ends until a new activation; (b) new reason `due_blocked`; (c) no row after a blocking attempt.
Recommend (a) with one E row and one docs sentence: it matches the pinned H1 table and invents no code; "not attempted" is true.

## S21-G4 — (window shorter than cadence) 
Options: (a) `not_scheduled` gap only for time with no enabled activation (needs the activation spans); (b) new reason `between_windows`; (c) windows of one version one cadence apart count as adjacent, no gap row.
Recommend (c) plus (a) for time with no enabled activation, and one E row; `joins_previous` and the gap row then agree.

## S21-G5 — (start of a row with no usable window length) 
Options: (a) `interval_start` null, row kept, excluded from `loaded_from` and x; (b) start = end; (c) drop the row.
Recommend (a): keeps the fact "an attempt or miss happened" and the table shows the unreadable text; a window row keeps its stored start.

## S21-G7 — (reason precedence) 
Options: (a) `support_unavailable` first; (b) `window_unreadable` first.
Recommend (a): it is a current permission fact (S20 rule: an unreadable document is no proof of a lost source, so the lost source must stay visible).

## S21-G11 — (frontier and new policies) 
Options: (a) the frontier covers only the windows and captures older than the cursor position; (b) keep the definition and accept a restart when a new policy appears; (c) hash policies only for the first page.
Recommend (a): it satisfies AC3 ("a new window does not refuse the cursor") for every cause and keeps withdrawal refusal (E57) for rows still to be read.

## S21-G15 — (controversy statuses) 
Options: (a) newest assessment of any status; map `in_progress` to `not_assessed`, other non-usable statuses to `assessment_not_usable`; (b) newest finished assessment (status other than `in_progress`).
Recommend (b): a running re-run must not hide a valid older value; only `in_progress` is skipped, and only-`in_progress` gives `not_assessed`.

## S21-G16 — (comparison precedence and ids) 
Options: (a) `withheld` wins over stored `not_assessable`; `withheld` keeps `assessment_id`, sets `baseline_window_id` null; `not_assessable` keeps both ids; (b) stored `not_assessable` wins.
Recommend (a): lost support removes derived facts (spec §Failure) and the id lets the inspector show the S20 withdrawn state.

## S21-G17 — (line across incomparable acquisitions) 
Options: (a) no line unless both rows have the same `sample_kind` (and route); (b) keep the contract rule.
Recommend (a): the spec says do not pool native metrics; one more `joins_previous` condition and one E row.

## S21-G18 — (`sample_kind` values) 
Options: (a) S20 values (`synthetic_sample`, `live_page_sample`, null for no window) with a catalog text each; (b) the four owner classes.
Recommend (a): same word, same set as S20; the lower-bound facts are already in `status` and `bound`.

## S21-G20 — (a series that raises or returns a bad shape) 
Options: (a) 200 with `point_unreadable` for every page window of that metric, other metrics unchanged, nothing written; (b) 503 `unavailable`.
Recommend (a): AC8 and AT §Shared contract keep reads at 200; add one E row per failure kind (raise, non-dict, foreign keys).

## S21-G24 — (no x label in a short range) 
Options: (a) add the start and the end time as labels when no step multiple is in range; (b) show no label (the contract).
Recommend (a): a chart without a time label breaks the "axis units" rule of spec §UI.

## S21-G25 — (overlapping markers) 
Options: (a) newest point on top, every point also reachable by keyboard and table; (b) hit areas split between neighbours.
Recommend (a): no new geometry; add one E row that names the click target and one with 50 rows one minute apart.

## S21-G26 — (selection edge cases) 
Options: (a) keep the S20 `nav` rule: an assessment selection ends the window selection, a foreign or unloaded window shows only the "not in the loaded range" fact and the evidence control; document it; (b) keep `window` in the assessment address.
Recommend (a) (no change to S20 `nav`); fix HF5 text so E82 and AC13 agree (both keys: assessment), and add rows for the foreign-topic window and a selected window off the page (no band).

## S21-G30 — (legacy routes) 
Options: (a) contract says "none replaced" and records the spec deviation; (b) name each legacy window or alert form route the panel replaces, remove it after parity tests, migrate its tests.
Recommend (a) only if the owner confirms that no installed route is replaced before S22; else (b). Write the decision in the contract either way.

## S21-G32 — (stuck `next_window_end` and unrecorded stop) 
Options: (a) a stopped activation with `disabled_at` NULL marks a gap `stop_time_not_recorded` when its `next_window_end` is inside the closed gap (start included); (b) the contract wording.
Recommend (a): the attempt row ends at the gap start, and history cannot tell stop time there.
