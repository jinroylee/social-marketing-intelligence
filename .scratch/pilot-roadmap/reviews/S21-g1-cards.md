# S21 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S21: "Plot current and selected monitoring windows without fabricated data". A marketer sees the stream over time in the monitoring screen M1, recognizes the latest interval and inspects an older selected interval's own support. Deliver bounded history pages, a metric selector, a current/latest highlight, independent selected-window shading, evidence links and a keyboard/table alternative. Never draw a value that no governed read holds: missing, zero, latest and lower-bound points have precise rules.

Decided rules (do not reopen): see the plan-gate decisions: a pause may record a nullable `disabled_at` time (no person); the controversy input count is the number of distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window; the registration signature is `read_points(moment, topic, window_ids)`; the screen has a metric selector, 6, 12 or 24 intervals per page (default 12), Older and Newest; a partial window shows "at least N" with the status "partial". W02 is accepted. Every drawn value comes from a governed read; every producer value shows in EN and KO; a damaged stored value shows as unreadable, never a 503.
Each card below is a gap that the contract examiner found. Decide: pick an option (or one short rule). The proposal is the recommended option unless you see a requirement that it misses.

## Gap table

| Gap | Catalog class or 'new' | Concrete input | Expected output per spec (cite section) | Why reachable (≤15 words) |
|---|---|---|---|---|
| G1 | C5.1, C5.2 | Attempt rows with stored `state` `prepared` (worker stopped after the insert); `state` `collected` with `window_id` NULL; `state` `{}` or `"x"` set with SQL | Spec §Owners: status is one of the closed set; "unknown/missing is null". The contract table maps only `waiting`, `dispatched`, `uncertain`, `discarded`. Row status and reason for the other states are not settled (Q G1) | `polling/store.py:403` inserts `prepared` first; a crash leaves it; `run_due` may retry it |
| G2 | new | Enabled activation, cadence 60, `next_window_end` 12:00, read at 13:00:10 (before `run_due` may start, `INDEXING_DELAY` 30 s) | Spec §Owners: "missed versus unscheduled". The contract shows row 12:00–13:00 `missing/due_not_attempted` at the second the interval ends; the rule is not settled (Q G2) | `run_due` selects only `next_window_end <= now-30s` (`polling/store.py:340`); any early read hits it |
| G3 | new | Activation enabled; attempt at `next_window_end` is `uncertain`; no stop; read 3 cadences later. `_run` returns `_result(previous)` and never advances `next_window_end` (state `interval_blocked`) | Spec §Owners: missing vs unscheduled. The contract gives the later ends `missing/due_not_attempted` although no worker will ever attempt them (H1 row 4 is this case). Not settled (Q G3) | `ATTEMPTED` states block the activation; only a new activation clears it |
| G4 | new | Topic cadence 60, `window_minutes` 30; windows 06:00 (05:30–06:00) and 07:00 (06:30–07:00); activation enabled the whole time | Spec §Invariants: break lines at nonadjacent intervals; §Owners: `not_scheduled` only when unscheduled. Contract gap rule gives a `not_scheduled/no_active_schedule` row 06:00–06:30 while the schedule ran, and `joins_previous` rule ("one cadence apart") conflicts with the gap row between. Not settled (Q G4) | `recent/store.py:36` lets `window_minutes` 1–10080 differ freely from cadence 1–1440 |
| G5 | C3.7 | Revision document `window_minutes` = `0`, `true`, `"60"`, `10**400`, `1e400`, `10**13`; `cadence_minutes` `10**13`; activation `next_window_end` `0001-01-01T00:30:00Z` (end minus window overflows) | Spec §Invariants and AT §Shared contract: read stays 200; unreadable value gives null, never an exception. The contract (AC8, E63) covers only `cadence_minutes` and `next_window_end` infinities; the start of an attempt or run row with no usable window length is not settled (Q G5) | Start is "end minus window length" for every attempt and run row (Definitions) |
| G6 | C3.7 | SQL damage of a revision `document` (`cadence_minutes` = `1e400`) that two adjacent windows and one activation pin | AC8 says `joins_previous` false and no due end, so other rows change. E62 says "every other row equal to the row before the damage". The two rules conflict; per spec §Invariants (unreadable withholds derived facts) AC8 wins and E62 needs the named exception | One revision serves many windows and an activation |
| G7 | C5.1 | Window with a withdrawn capture and a damaged `coverage`; window with damaged policy `document`; capture `body` present but unreadable | Spec §Failure/§Invariants: withdrawal clears values. Contract: `unavailable` wins over other cases, but `support_unavailable` and `window_unreadable` are both `unavailable`; the winner is not settled (Q G7) | A withdrawal and a SQL-damaged document can hold for one window at once |
| G8 | C3.7 | `UPDATE monitoring_windows SET window_end='infinity'` (and `'-infinity'`) for one window | AC8: no row for that window. AC3: `latest_window_id` is the greatest `window_end`; the greatest value would be the id of a window with no row. Expected: the greatest finite end; never an id with no row | `recent/snapshot.py` already reads `Infinity` positions, so the value is stored-reachable |
| G9 | C3.7 | `disabled_at` = `infinity`, `-infinity`, earlier than `activated_at`, later than the read time; `enabled` true with `disabled_at` set | AC8 and AT §Shared contract: 200, no exception, no due end for an unreadable bound. Counting ends against an infinite bound or a stop time before activation is not in any row | New column read by a loader that E62 to E64 do not list |
| G10 | C6.1 | `RecentPolling.read(key, actor)` after `migrate` with the new column | AC2 and E69: same keys as before. Code at `polling/store.py:276-278` copies every column except `request_digest`, so `disabled_at` appears as a new key unless excluded | `SELECT *` plus a dict copy of all columns |
| G11 | C2.11, C2.9 | Page 1 of H1 (`limit=3`); `configure` the topic with another `source_policy_id`; collect a window (new policy P2); follow `next_cursor` | AC3: a new window does not refuse the cursor. Definition of the history frontier hashes each policy that "a window of the topic names", so P2 changes the frontier and the cursor gives 400 `invalid_monitoring_cursor`. E54 tests only a same-policy window (Q G11) | Topic edits change the policy; an operator can do it between two page reads |
| G12 | C3.10 | Cursor made for `from=2026-10-28T00:00:00Z`; same instant sent as `…T09:00:00+09:00`; `from=…00.1234567Z`; compact `20261028T090000Z` | AC3: the digest binds `from` and `to`; E48 echoes UTC. Expected: equal instants give one digest (bind the normalized echo), accepted spellings equal those of `instant()` (7 or more fraction digits are truncated), and the echo is the normalized value | `instant()` uses `datetime.fromisoformat`, which accepts these spellings within 64 characters |
| G13 | C2.4, C6.6 | H1 `limit=4` (8 rows); valid cursor whose position is older than the oldest row; `limit=1` on a page that holds one gap row | AC3: `next_cursor` null when no older row exists (page 2 of H1 has no cursor, no empty page 3). AC1: empty page has `intervals` `[]`, `loaded_from` and `loaded_to` null, `latest_window_id` still set; same `data` keys (E72) | Any row count that is a multiple of `limit`; any cursor after a purge of old rows |
| G14 | C2.4, C6.9 | `/topics/BAD/history?limit=0`; `/topics/unknown/history?cursor=bad`; unknown topic with a well-formed cursor; `from` later than `to` with `metric=zzz` | AC4: only the first failure in the stated order. Rows E45 to E61 test one failure each, so the order is not asserted | Any client can send two bad keys in one request |
| G15 | C5.1, C5.2 | Newest controversy assessment has status `in_progress`, `stale`, `incomplete`, `invalid`, `meter_failure`, `transport_uncertain`, or `succeeded` with outcome `not_assessable`; an older usable one exists; a usable one whose judgments were purged and support is back | AC6 names "blocked, failed or not usable" only; the point reason for each stored status and the choice between the newest and the newest usable assessment are not settled (Q G15) | `CONTROVERSY_STATUSES` has nine values; a re-run is `in_progress` for minutes |
| G16 | C5.1, C6.7 | Volume assessment with stored outcome `not_assessable` and the baseline capture withdrawn; stored outcome `not_assessable` with an unregistered version; point of a `withheld` or `not_assessable` comparison | AC5 lists the cases without precedence; the values of `assessment_id` and `baseline_window_id` for `withheld` and `not_assessable` are not stated (E12 states only `not_assessed`). Not settled (Q G16) | E13 then a withdrawal gives both facts at once |
| G17 | new | Topic version 1: offline fixture window 09:00 (`synthetic` true) and live page window 10:00, one cadence apart | Spec §Failure: "do not pool native metrics"; §Invariants: break lines at nonadjacent intervals. AC2 joins on topic version and cadence only, so the line joins a synthetic value to a live page value. Not settled (Q G17) | `topic_version` pins settings, not the acquisition route or `synthetic` flag |
| G18 | C5.1, C8.1 | H1 table column "sample kind" for a live window and an offline window | AC11 needs an EN and a KO text for each value. The interval key `sample_kind` has no value set (S20 `sample_kind` is `synthetic_sample`/`live_page_sample`; the owner class is `complete_sample`/`saturated_sample`/`incomplete`/`not_live`). Not settled (Q G18) | Every row with a window carries the key |
| G19 | C5.1, C5.6 | `comparison.outcome` `significant_change`, `no_change`, `not_assessable`; each `sample_kind` value; `interval_count`; row `activation_id` null | AC11 lists the producer sets that need catalog text and omits the three outcomes and the sample values. UD-03 and AT §Shared contract require text for every producer value in EN and KO; E65 and E68 must name them | Outcomes reach the summary and table (AC12 "comparison state") |
| G20 | C3.7, C6.4 | Stub `read_points` that raises `RuntimeError`; returns `None`, a list, or a dict with non-UUID keys; sleeps 30 s | Spec §Owners: registered method contract; AT §Shared contract: no 503 from a stored or foreign value. AC7 handles bad points only, not a bad return or an exception (Q G20) | A method of S23 or S24 can fail; the registry calls its code |
| G21 | C5.5, C8.6 | Stub returns `value` 25 for a window whose row is `unavailable` (withdrawn); stub `support_ids` that are not members of the window; `register('posts', …)`; `register('coded_negative_share', unit='posts')` | Spec §Failure: "withdrawal clears dependent values". AC5 nulls the point only for `posts`; the history owner must null any series point of an `unavailable` or `missing` row, and cut support IDs that are not window members. Registering a built-in key is `ValueError` | The stub knows nothing of permissions; E16, E114 and E115 never use a withdrawn window |
| G22 | new | Browser zone `Asia/Seoul`, then `America/New_York` on 2026-11-01 (DST end) with locale KO; table, summary, accessible names, "not later than" receipt time | Spec §UI "UTC intervals"; AC10 axis "UTC". Time texts outside the axis (table start/end, receipt time, accessible name) must be UTC and say so; E100 only tests axis labels | Any marketer outside UTC; `Intl` defaults to the browser zone |
| G23 | new | Stub values `1e-7` percent, `1.7e308`, `1234567.891`, `NaN`-free but huge counts; `measurement_age_seconds` 0, 59, 90, 3600, 86400, 10**15; locale KO | AC10: finite coordinates; ticks at most 6 (first multiple at or above 1.7e308 overflows to Infinity); AC11 "at most" age. The text form of numbers (decimals, grouping, exponent) and of an age in each language is not stated | Registered series may return any finite value; ages are free |
| G24 | new | Single row with start 05:05, end 05:15 (cadence 15, window 10); no hourly multiple in the range | AC10: x ticks are multiples of the step, at least 1 hour, so the axis shows zero labels (only "UTC"). Spec §UI requires axis units and UTC time. Not settled (Q G24) | Cadence 1 to 59 minutes with the E41 single-row page |
| G25 | new | Topic edited from cadence 1440 to 1; 50 window rows one minute apart inside a 40-day range | Spec §UI: proportional UTC spacing, selectable points. Markers closer than one marker width overlap; which point a pointer click selects is not stated (Q G25) | Irregular intervals are spec-required (S21-A01) |
| G26 | C6.13 | `?window=<id>&assessment=<method>:<id>` (both); click the summary assessment control while a window is selected; `?window=<id of a window of another topic>`; select a window, then "Older" until it leaves the page | AC13 HF5 ends on an "assessment key only" but E82 says both keys select the assessment. `nav.select` removes the `window` key, so the summary control ends the selection it serves. A foreign-topic window and a selected window off the page have no band or summary rule. Not settled (Q G26) | `monitoring.mjs:482-483` deletes both keys at each selection |
| G27 | C6.13 | Panel shows a `posts` page entry; the revalidation read returns 400 (no cursor), or 404, 401, 429 with no lease | AC13: 400 with no cursor "shows the failure state with a retry"; HF4 (page entry) lists no end for a refused read, and "failed read with no lease" has no row per status. Expected per spec §Failure: the entry ends, no value stays beside the failure text; one row per status class | HF4 end list does not name refused reads |
| G28 | C6.13 | Focus on a chart point: ArrowUp, ArrowDown, PageUp, PageDown, Tab, Shift+Tab, Escape, Shift+ArrowLeft; pointer click on a selectable point, on a non-selectable marker, on the band | AC15 gives the effect of nine keys. Expected per spec §UI (keyboard alternative): other keys have no effect and the default action is not stopped; Shift+Arrow is stated either as Arrow or as nothing; a click on a point sets the focus row (HF6) | "Every control and key per focus place" is not a table in AC15 |
| G29 | C5.6 | Language KO: SVG `<text>` "UTC", y-axis unit label, status-lane label, legend names, `<title>`/`<desc>`, chart role and accessible name, empty text | Spec §UI and AC11: every SVG text has an EN and a KO key. AC10 fixes the English words "Latest", "Selected", "UTC" and does not give the SVG element its own role, name or key text. No row renders the SVG in KO and scans its texts | Language change is a stated feature (AC11) |
| G30 | C6.11 | Spec S21-A06 and §UI: "retire the legacy English-only form routes and views this screen replaces once parity tests pass, migrating their tests". Contract AC17: "S21 retires no page, form or route" | Spec §UI. The contract drops the clause with no listed decision. Expected: the contract states which legacy routes the panel replaces (or "none") and the parity rows (C6.11) (Q G30) | Spec and contract conflict at acceptance S21-A06 |
| G31 | C4.7, C5.1 | New `monitoring-history*.mjs` modules use the literals `unavailable`, `missing`, `partial`, `invalid_monitoring_cursor`; `tests/h3_registry_scan.py:413` scans every `*.mjs` in the client folder; `tests/test_s20_docs.py:247` reads `',f,' in stored` from the activation row digest | H3 AC12 one-spelling rule fails a client literal that equals a registered code unless `tools/registry_literal_exceptions.toml` lists it (that file already lists `unavailable` for `monitoring.mjs`). The contract says `tools/` is not touched and lists the H3 tests as unchanged. Each hit needs a Risk flags line with its edit; the `test_s20_docs` row text needs a stated check after `disabled_at` | Existing exceptions are per file; new files have none |
| G32 | C6.5 | Pre-S21 stopped activation (`disabled_at` NULL) whose `next_window_end` equals the end of an `uncertain` attempt; a later activation starts 4 cadences after | Spec §Data: metadata only where history cannot tell missed from unscheduled. Contract: `stop_time_not_recorded` if `next_window_end` is "in the gap or at its end". Here it sits at the gap start (the attempt row ends there), so `no_active_schedule` would claim a known stop. Not settled (Q G32) | Stuck `next_window_end` after an attempt is the normal state after `uncertain` |

## Acceptance criteria and rows not testable as written

- AC1, first bullet ("every fact comes from that moment and its one clock value"). No observable output. Needs a seam: a clock that moves between owner calls, and an assertion on the one `checked_at`.
- AC2, last bullet and E30 ("the read builds no list of ends"). Internal. Observable form: a 10-year gap with cadence 1 minute returns in a bounded query count and time, and `interval_count` is exact.
- AC9, second bullet and E91 ("no closure and no detached element keeps it", "search all attributes and handlers of detached nodes"). A test cannot enumerate closures. Observable form: a sentinel value scanned in the document, the reducer state, the controller entry and the retained event handlers' arguments.
- E14 ("no "10" in the chart, table, summary or accessible names"). The substring "10" occurs in `10:00`, dates and tick labels. Use a unique sentinel value, or assert on value elements only.
- AC10 and E04 (`139.2`, `137`). No rounding rule for coordinates (`192 - 176*0.3` is not exactly 139.2 in floating point). Fix the format (for example one decimal) or compare with a tolerance.
- AC7 ("a point with a wrong key set"). The key set of a point that `read_points` returns is not listed. AC5 gives the MR10 point keys; the registered form (with `comparison` and `method_version`) is not stated.
- AC11 and E02 ("the table has the same text as the chart"). The text of `sample kind` has no value set (G18); duration and number text has no rule (G23).
- AC4 ("only the first failure is returned"). Not testable without multi-failure rows (G14).
- AC17 ("describe the installed behavior"). Open sentence; E103 to E109 name the checks. State that the E rows are the whole test.
- AC16 ("each rule has a named mutation"). Needs the list of rules to be the HF1 to HF8 table plus G27; as written the HF4 end list is incomplete.

## Questions of intent

**G1 (attempt state `prepared` and unknown states).** `prepared` is written first and kept after a crash; `run_due` retries it and `waiting` alike.
Options: (a) `prepared` and `waiting` give `missing/attempt_waiting`; any other or unreadable state gives `missing` with a new reason `attempt_state_unreadable`; (b) drop attempts in other states.
Recommend (a): the closed reason set stays honest and one new code needs EN and KO text and a registry row.

**G2 (due end inside the indexing delay).**
Options: (a) bound = read time (the contract); (b) bound = read time minus the owner `INDEXING_DELAY` (30 s); (c) (b) plus one worker poll interval.
Recommend (b): a worker may not start earlier, so an interval is not missed before it can run. Import the constant from the polling owner.

**G3 (due ends behind a blocking attempt).**
Options: (a) keep `due_not_attempted` and say in docs that a blocking attempt stops later ends until a new activation; (b) new reason `due_blocked`; (c) no row after a blocking attempt.
Recommend (a) with one E row and one docs sentence: it matches the pinned H1 table and invents no code; "not attempted" is true.

**G4 (window shorter than cadence).**
Options: (a) `not_scheduled` gap only for time with no enabled activation (needs the activation spans); (b) new reason `between_windows`; (c) windows of one version one cadence apart count as adjacent, no gap row.
Recommend (c) plus (a) for time with no enabled activation, and one E row; `joins_previous` and the gap row then agree.

**G5 (start of a row with no usable window length).**
Options: (a) `interval_start` null, row kept, excluded from `loaded_from` and x; (b) start = end; (c) drop the row.
Recommend (a): keeps the fact "an attempt or miss happened" and the table shows the unreadable text; a window row keeps its stored start.

**G7 (reason precedence).**
Options: (a) `support_unavailable` first; (b) `window_unreadable` first.
Recommend (a): it is a current permission fact (S20 rule: an unreadable document is no proof of a lost source, so the lost source must stay visible).

**G11 (frontier and new policies).**
Options: (a) the frontier covers only the windows and captures older than the cursor position; (b) keep the definition and accept a restart when a new policy appears; (c) hash policies only for the first page.
Recommend (a): it satisfies AC3 ("a new window does not refuse the cursor") for every cause and keeps withdrawal refusal (E57) for rows still to be read.

**G15 (controversy statuses).**
Options: (a) newest assessment of any status; map `in_progress` to `not_assessed`, other non-usable statuses to `assessment_not_usable`; (b) newest finished assessment (status other than `in_progress`).
Recommend (b): a running re-run must not hide a valid older value; only `in_progress` is skipped, and only-`in_progress` gives `not_assessed`.

**G16 (comparison precedence and ids).**
Options: (a) `withheld` wins over stored `not_assessable`; `withheld` keeps `assessment_id`, sets `baseline_window_id` null; `not_assessable` keeps both ids; (b) stored `not_assessable` wins.
Recommend (a): lost support removes derived facts (spec §Failure) and the id lets the inspector show the S20 withdrawn state.

**G17 (line across incomparable acquisitions).**
Options: (a) no line unless both rows have the same `sample_kind` (and route); (b) keep the contract rule.
Recommend (a): the spec says do not pool native metrics; one more `joins_previous` condition and one E row.

**G18 (`sample_kind` values).**
Options: (a) S20 values (`synthetic_sample`, `live_page_sample`, null for no window) with a catalog text each; (b) the four owner classes.
Recommend (a): same word, same set as S20; the lower-bound facts are already in `status` and `bound`.

**G20 (a series that raises or returns a bad shape).**
Options: (a) 200 with `point_unreadable` for every page window of that metric, other metrics unchanged, nothing written; (b) 503 `unavailable`.
Recommend (a): AC8 and AT §Shared contract keep reads at 200; add one E row per failure kind (raise, non-dict, foreign keys).

**G24 (no x label in a short range).**
Options: (a) add the start and the end time as labels when no step multiple is in range; (b) show no label (the contract).
Recommend (a): a chart without a time label breaks the "axis units" rule of spec §UI.

**G25 (overlapping markers).**
Options: (a) newest point on top, every point also reachable by keyboard and table; (b) hit areas split between neighbours.
Recommend (a): no new geometry; add one E row that names the click target and one with 50 rows one minute apart.

**G26 (selection edge cases).**
Options: (a) keep the S20 `nav` rule: an assessment selection ends the window selection, a foreign or unloaded window shows only the "not in the loaded range" fact and the evidence control; document it; (b) keep `window` in the assessment address.
Recommend (a) (no change to S20 `nav`); fix HF5 text so E82 and AC13 agree (both keys: assessment), and add rows for the foreign-topic window and a selected window off the page (no band).

**G30 (legacy routes).**
Options: (a) contract says "none replaced" and records the spec deviation; (b) name each legacy window or alert form route the panel replaces, remove it after parity tests, migrate its tests.
Recommend (a) only if the owner confirms that no installed route is replaced before S22; else (b). Write the decision in the contract either way.

**G32 (stuck `next_window_end` and unrecorded stop).**
Options: (a) a stopped activation with `disabled_at` NULL marks a gap `stop_time_not_recorded` when its `next_window_end` is inside the closed gap (start included); (b) the contract wording.
Recommend (a): the attempt row ends at the gap start, and history cannot tell stop time there.
