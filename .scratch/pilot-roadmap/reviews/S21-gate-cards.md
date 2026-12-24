# S21 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S21: "Plot current and selected monitoring windows without fabricated data". A marketer sees the stream over time in the monitoring screen M1, recognizes the latest interval and inspects an older selected interval's own support. Deliver bounded history pages, a metric selector, a current/latest highlight, independent selected-window shading, evidence links and a keyboard/table alternative. Never draw a value that no governed read holds: missing, zero, latest and lower-bound points have precise rules.

Requirement text (spec): "On-read projection and SVG chart with precise missing/zero/latest/lower-bound semantics and a given registration signature." "Render engagement/shift as unavailable until S23/S24 register." Already decided: W02 accepted (owner decision D8); the protected-file and existing-test edits that the contract lists are allowed by the coordinator.

**S21-Q1 — When a topic stops, do we record the time?** Today, "the worker missed this interval" and "the topic was paused" look equal after a pause.
- (a) Add one nullable time, `disabled_at`, to the activation. It holds no person. Older stops have no time, and the chart says so.
- (b) No schema change. After a pause, each interval with no attempt shows "not scheduled", also when the worker missed it.
- Recommendation: (a). The spec permits metadata only for this case. S20-Q4 left columns for later and did not record a person; (a) keeps that.

**S21-Q2 — What does "controversy input count" count?**
- (a) The distinct posts that the model read in the newest usable assessment, out of the distinct posts of the window. It is a count of input and not a finding.
- (b) The posts with a concern or a counterposition. This is nearer to a finding.
- Recommendation: (a).

**S21-Q3 — The registration contract for S23 and S24.** The spec writes `read_points(topic, from, to, cursor)`. Then each method has its own pages, and its points can disagree with the intervals of the chart.
- (a) `read_points(moment, topic, window_ids)`: the history owner makes the page, and the method gives a point for each window under the same lock and clock.
- (b) The signature of the spec. The history owner joins two sets of pages.
- Recommendation: (a). Specs 23 and 24 then use this signature.

**S21-Q4 — Which history controls does the screen have?** The design shows "last six" and "last four" windows as an example.
- (a) Metric, 6, 12 or 24 intervals for each page (default 12), Older and Newest. The time range `from` and `to` is only in the API.
- (b) As (a), and two time fields in the screen.
- (c) Only 4 and 6 intervals, as in the design.
- Recommendation: (a).

**S21-Q6 — A partial window.** Some records of the collection could not be used.
- (a) Show the count as "at least N" with the status "partial".
- (b) Show no count.
- Recommendation: (a). The count is a true lower bound, and the status is visible.
