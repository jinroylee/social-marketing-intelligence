# S23 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S23: "Detect supported engagement changes with comparable measurement ages". A marketer sees an engagement spike that compares the median likes of posts measured at comparable ages in a detection window and a baseline window. Decided rules (do not reopen): median statistic; like_count only; per-post age band; configuration from `[monitoring.engagement]`; reasons reuse the volume codes plus `engagement_definition_unconfigured`; the history uses the installed point reasons. Each card is a gap that the examiner found. Pick an option (or one short rule). The recommendation is the proposal.

## S23-G20 — Which limitations does a read show when support is lost and the digest differs?
Options: (a) `source_support_unavailable` only: `assessment_input_changed` is added only when support is available; (b) both codes; (c) `assessment_input_changed` only.
Recommendation: (a). Lost support is the cause; the changed digest is its effect. State the order in AC6 and add a row with both faults.

## S23-G21 — Which assessment does a history point and `newest_for_windows` name when several exist?
Options: (a) the newest by `recorded_at`, then ID, whatever its pinned definition; the point shows its `comparison` and the pinned `method_version`; (b) only an assessment whose pinned definition equals the configured one; others give `not_assessed`.
Recommendation: (b). The point value uses the current definition, so a comparison under another definition is a false pair. Add a row for equal `recorded_at` (tie by ID, stated) and one for a changed definition.

## S23-G22 — Which window-alone limitations give a history value, and what is the `bound`?
Options: (a) a point has a value only for a window with no window-level limitation of AC3 (collection incomplete or saturated, support, unknown time, capability, tolerance above cadence, `withhold` with missing, sample below minimum); else `assessment_not_usable`; `bound` is always `exact`; (b) saturated and incomplete windows give a value with `lower_bound`.
Recommendation: (a). A median of a cut sample has no bound direction. List the window-level codes in AC10.

## S23-G24 — What does the runtime store when the engagement step is refused or fails?
Options: (a) as volume: the item failure is `runtime_item_failed` (or the owner `EvidenceError` code if it is in `STORED_REASONS`); add the engagement refusal codes that have an owner code to `STORED_REASONS`; (b) add a named code for `StateUnreadable` for both components.
Recommendation: (a). Change E83 to "component state `failing` with `runtime_item_failed`; the volume step ran", list `CALL_RULES` sites and the failed-set in AC8, and register `monitoring_assessment_limit`-type codes

## S23-G32 — What exact sentences does an engagement notification carry?
Options: (a) fix four English sentences (V1 matched age, live young age, synthetic, support lost) with the median as `3` or `2.5` and put them in the contract and the tests; (b) show only a code and render text on the page.
Recommendation: (a). It keeps parity with the installed `_message`. Name the number format (G11).

## S23-G34 — What are the ten statement items for an engagement assessment?
Options: (a) keep the ten keys; give `population` the code `distinct_x_posts_in_age_band`, `evidence` the sample counts of both windows, `freshness` the `age_basis`, `source_coverage` as installed; (b) a new key set for engagement.
Recommendation: (a). The client keeps one statement layout. List code and data per item in the contract and add them to AC13.
