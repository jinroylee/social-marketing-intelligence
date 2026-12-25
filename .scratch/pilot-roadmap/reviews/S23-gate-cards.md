# S23 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S23: "Detect supported engagement changes with comparable measurement ages". A marketer sees an engagement spike that compares native metric values (likes) of posts that were measured at comparable ages in a detection window and a baseline window, instead of a volume proxy. Method, age tolerance, minimum sample and significance policy are configured and versioned. Already decided: protected-file and existing-test edits that the contract lists are allowed by the coordinator. Answer each question with the letter and one line of reason; say if you want another option.

## S23-Q1 — Statistic and decision rule.
- A (recommended): median of the configured metric over the distinct posts in the age band of each window; `significant_change` when detection ≥ baseline + `minimum_increase` and detection ≥ `minimum_ratio` × baseline (integer comparisons on 2× medians); else `no_change`.
- B: mean of the metric (sensitive to one viral post).
- C: the share of posts above a configured metric value.
Recommended: A.


## S23-Q2 — Metric set.
- A (recommended): `like_count` only in this version (the definition still names platform `x`, native name `like_count` and unit `likes`). The history series is the declared `matched_age_likes`.
- B: any of `like_count`, `repost_count`, `reply_count` (not `view_count`: the live route does not map it), one per definition; the history series only for likes.
Recommended: A.


## S23-Q3 — Comparability rule of measurement age.
- A (recommended): per post. A post counts when |age − `reference_age_seconds`| ≤ `age_tolerance_seconds`. Both windows use the same band.
- B: per window. The median ages of the two windows differ by at most the tolerance; all posts count.
Recommended: A.


## S23-Q3b — The tolerance bound "bounded by cadence and indexing delay" (S23 §Scope).
- A (recommended): an assessment check. When `age_tolerance_seconds` > topic `cadence_minutes` × 60 + `indexing_delay_seconds` (configured) for either window, the result is not assessable with `age_tolerance_exceeds_cadence`.
- B: a configuration check only against fixed bounds (no topic value).
Recommended: A.


## S23-Q4 — Significance policy.
- A (recommended): `configured_threshold_signal` (no statistical test), as the volume method; the uncertainty text says that a sample comparison does not establish population growth.
- B: a permutation test with a configured alpha.
Recommended: A.


## S23-Q5 — Saturated windows under the live-page version.
- A (recommended): a saturated detection or baseline window is not assessable with `collection_saturated`.
- B: follow the volume rule (a saturated detection may cross).
Recommended: A.


## S23-Q6 — Missing-value policy values.
- A (recommended): `exclude` (the post is out of the sample; `missing` counts it) or `withhold` (any missing value in the band makes the window not assessable with `metric_value_missing`). The key is required; no default.
- B: only `withhold`.
Recommendation: A, as the spec lists a "missing-value policy" in the definition.


## S23-Q7 — Measurement time when the capability is absent.
- A (recommended): v1 needs `metric_measured_at` on each member of both windows; any null gives `measurement_time_unknown` (not assessable). The live-page version uses `metrics_retrieved_at` for a `complete_sample` live window and the v1 rule for a `not_live` window. The configured metric must be in the S11 capability `metrics` of the window route when the route is in the registry; else `metric_capability_absent`.
- B: v1 excludes the posts with no measurement time and counts them.
Recommended: A.


## S23-Q8 — Where the engagement alert opens, and M2.
- A (recommended): the notification links to `/monitoring/engagement-assessments/{assessment_id}` (the M1 detail view with both windows); M2 (investigation) stays at two methods.
- B: a new M2 alert view `/monitoring/engagement-alerts/{alert_id}` with investigations; needs a context schema change (`alert_kind`), a new M2 not-found reason (M2_REASONS 17 → 18) and S22 test edits.
Recommended: A.


## S23-Q9 — Where the definition comes from.
- A (recommended): constructor configuration from `[monitoring.engagement]`; the pinned method document holds it.
- B: a call argument as the spec's proposed signature; the M1 command and the runtime still take it from configuration.
Recommended: A.


## S23-Q10 — Refusal reasons of MC7 and MR8 engagement.
- A (recommended): reuse `monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit` and `monitoring_detection_request_limit`; add `engagement_definition_unconfigured` (M1_REASONS 54).
- B: four new engagement codes plus the unconfigured code (M1_REASONS 58).
Recommended: A.


## S23-Q11 — Runtime order.
- A (recommended): the engagement step runs for each new complete supported window after the volume step, with the previous window as baseline, as volume does; a refusal is recorded as the component state and does not stop the volume step.
- B: a separate schedule for engagement.
Recommended: A.


## S23-Q12 — The history point of a window that does not meet the sample rule (below the minimum sample in the band, saturated, incomplete, or a measurement time unknown).
- A (recommended): value null with the installed point reason `assessment_not_usable`; no new point reason (the S21 closed set `POINT_REASONS` stays).
- B: a new point reason per cause (`sample_below_minimum`, `measurement_time_unknown`), which changes `POINT_REASONS`, the S21 client maps and their pinned tests.
Recommended: A.
