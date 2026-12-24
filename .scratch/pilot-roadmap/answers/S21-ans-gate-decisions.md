# S21 plan-gate decisions (Answerer)

## S21-Q1
DECISION: a
RULE: A pause writes one nullable `disabled_at` time to the activation with no person, and the chart says "stop time not recorded" for an older stop with no time.
WHY: The chart must not show a missed interval as "not scheduled"; this keeps S20-Q4 (no person recorded).

## S21-Q2
DECISION: a
RULE: "Controversy input count" is the number of distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window, and the screen labels it as input, not as a finding.
WHY: A count of input is a fact the read holds; a count of concerns would read as a finding.

## S21-Q3
DECISION: a
RULE: The registration signature is `read_points(moment, topic, window_ids)`: the history owner makes the page and each method gives one point for each window under the same lock and clock, and specs 23 and 24 use this signature in place of `read_points(topic, from, to, cursor)`.
WHY: Method points can then never disagree with the chart intervals; S23 and S24 are not built yet, so the change costs least now.

## S21-Q4
DECISION: a
RULE: The screen gives a metric selector, 6, 12 or 24 intervals for each page (default 12), Older and Newest, and the time range `from` and `to` is only in the API.
WHY: The smallest set of controls that covers the design example and bounded pages.

## S21-Q6
DECISION: a
RULE: A partial window shows its count as "at least N" with the status "partial".
WHY: The count is a true lower bound, and it agrees with the "at least" labels of S20.
