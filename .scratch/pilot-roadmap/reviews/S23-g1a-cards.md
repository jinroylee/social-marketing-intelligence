# S23 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S23: "Detect supported engagement changes with comparable measurement ages". A marketer sees an engagement spike that compares the median likes of posts measured at comparable ages in a detection window and a baseline window. Decided rules (do not reopen): median statistic; like_count only; per-post age band; configuration from `[monitoring.engagement]`; reasons reuse the volume codes plus `engagement_definition_unconfigured`; the history uses the installed point reasons. Each card is a gap that the examiner found. Pick an option (or one short rule). The recommendation is the proposal.

## S23-G2 — What orders `support_ids` and settles a tie between two captures of one native post?
Options: (a) sort by `(capture_id, observation UUID)` in code-point order, tie by the UUID; (b) sort by observation UUID only, tie by UUID; (c) as the DB `ORDER BY` returns.
Recommendation: (a) for the tie rule of the contract (smallest `capture_id`, then UUID) and (b) for the `support_ids` list order, both in Python code-point order. The list is a set of UUIDs for the history point (G1)

## S23-G11 — What is the JSON type of a median, an `increase` and a `ratio`, and how does MR8 read them?
Options: (a) integer when the mean is whole, else a float; MR8 gets a number reader for these keys; (b) always a float; (c) text with a fixed decimal.
Recommendation: (a). It keeps `3` equal to the E1 literal and `2.5` equal to E4. Add one reader (finite number from 0 to 10^15 for values, any finite number for `increase`) so MR8 never marks a true half value unread

## S23-G14 — How does one native post with several captures count?
Options: (a) one post, one sample member (the newest in-band capture). `out_of_band` counts posts with no in-band capture. `missing` counts a post whose chosen capture has no value. Unknown time on any member of the window stays `measurement_time_unknown` (contract text); (b) same, but unknown time counts only for the chosen capture; (c) every capture is judged alone.
Recommendation: (a). It follows the contract text, avoids a post in both counts, and the unknown-time rule stays simple. Add three rows for the three inputs of G14.

## S23-G15 — Are `0000123` and `123` one post?
Options: (a) two posts (string identity, as the installed volume owner and the withdrawal table do); (b) one post by integer value.
Recommendation: (a). The source IDs have no leading zeros; keep the installed identity and state it in the contract and the AGENTS.md.

## S23-G18 — If display is denied but process and retain are allowed, does `assess` store an outcome?
Options: (a) as volume: `assess` reads with purpose `process`, stores the real outcome, and the read shows `current_support` `unavailable` (comparison null); (b) `assess` stores `not_assessable` with `source_support_unavailable`.
Recommendation: (a). It keeps one rule for both owners and the original decision stays. Change E37 to a pair of rows: process denied (b-result) and display denied only (a-result).

## S23-G19 — Which members decide `current_support`?
Options: (a) each member of each window (as `_supported` and `MonitoringHistory._sample`); (b) only counted captures.
Recommendation: (a). The owner reads every member already, and (b) cannot hold when the sample changes on a purge. Correct AC6 to say "a member of either window".

