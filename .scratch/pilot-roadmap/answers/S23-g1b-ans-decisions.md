# S23-g1b decisions (Answerer)

## S23-G20
DECISION: a
RULE: When support is lost the read shows only `source_support_unavailable`, `assessment_input_changed` shows only when support is available, AC6 states this order and one row covers both faults.
WHY: Lost support is the cause, and the changed digest is only its effect.

## S23-G21
DECISION: b
RULE: A history point and `newest_for_windows` name only the newest assessment (by `recorded_at`, then ID) whose pinned definition equals the configured one, else `not_assessed`, and rows cover an equal `recorded_at` and a changed definition.
WHY: A comparison under another definition beside a value under the current one is a false pair.

## S23-G22
DECISION: a
RULE: A point has a value only for a window with no window-level limitation of AC3, else `assessment_not_usable`, `bound` is always `exact`, and AC10 lists the window-level codes.
WHY: A median of a cut sample has no bound direction; this agrees with S23-Q5 and S23-Q12.

## S23-G24
DECISION: a
RULE: A refused or failed engagement step stores `runtime_item_failed`, or the owner code when it is in `STORED_REASONS`, the engagement refusal codes that have an owner code join `STORED_REASONS`, and E83 reads "component state `failing` with `runtime_item_failed`; the volume step ran".
WHY: Same as volume, and an engagement fault never hides that the volume step ran.

## S23-G32
DECISION: a
RULE: An engagement notification carries one of four fixed English sentences (v1 matched age, live young age, synthetic, support lost) with the median written as in S23-G11 (`3` or `2.5`), and the contract and tests name each sentence.
WHY: Parity with the installed volume `_message`; a move of both notifications to EN and KO catalog text belongs in one later change.

## S23-G34
DECISION: a
RULE: An engagement assessment keeps the ten statement keys, with `population` code `distinct_x_posts_in_age_band`, `evidence` the sample counts of both windows, `freshness` the `age_basis` and `source_coverage` as installed, and the contract and AC13 list code and data per item.
WHY: The client keeps one statement layout.
