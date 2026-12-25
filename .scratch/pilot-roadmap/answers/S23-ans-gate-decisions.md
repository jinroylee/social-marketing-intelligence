# S23 plan-gate decisions (Answerer)
## S23-Q1
DECISION: A
RULE: The statistic is the median of the configured metric over the distinct posts in the age band of each window, and the result is `significant_change` when detection ≥ baseline + `minimum_increase` and detection ≥ `minimum_ratio` × baseline (integer comparisons on 2× medians), else `no_change`.
WHY: A median is robust to one viral post and easy to explain.
## S23-Q2
DECISION: A
RULE: This version supports only `like_count` (platform `x`, native name `like_count`, unit `likes`), and the history series is `matched_age_likes`.
WHY: The smallest metric set that meets the spec; more metrics can come in a later version.
## S23-Q3
DECISION: A
RULE: A post counts when |age − `reference_age_seconds`| ≤ `age_tolerance_seconds`, and both windows use the same band.
WHY: Each counted post is comparable by itself, not only on average.
## S23-Q3b
DECISION: A
RULE: When `age_tolerance_seconds` is greater than the topic `cadence_minutes` × 60 + the configured `indexing_delay_seconds` for either window, the result is not assessable with `age_tolerance_exceeds_cadence`.
WHY: The bound depends on the topic cadence, so only the assessment can check it.
## S23-Q4
DECISION: A
RULE: The significance policy is `configured_threshold_signal` with no statistical test, and the uncertainty text says that a sample comparison does not establish population growth.
WHY: Same policy as the volume method, and the text keeps the claim honest.
## S23-Q5
DECISION: A
RULE: A saturated detection or baseline window is not assessable with `collection_saturated`.
WHY: A median of a cut sample is not comparable, unlike a lower-bound count.
## S23-Q6
DECISION: A
RULE: The missing-value policy key is required with no default and takes `exclude` (the post leaves the sample and `missing` counts it) or `withhold` (any missing value in the band gives `metric_value_missing`, not assessable).
WHY: The spec lists a missing-value policy in the definition, and no silent default hides the choice.
## S23-Q7
DECISION: A
RULE: v1 needs `metric_measured_at` on each member of both windows (a null gives `measurement_time_unknown`), the live-page version uses `metrics_retrieved_at` for a `complete_sample` live window and the v1 rule for a `not_live` window, and a metric absent from the S11 capability `metrics` of a registered route gives `metric_capability_absent`.
WHY: An age is never computed from an unknown measurement time.
## S23-Q8
DECISION: A
RULE: The engagement notification links to `/monitoring/engagement-assessments/{assessment_id}` (the M1 detail view with both windows), and M2 stays at two methods.
WHY: The user sees both windows with no schema change, no new M2 reason and no S22 test edits.
## S23-Q9
DECISION: A
RULE: The definition comes from the constructor configuration `[monitoring.engagement]`, and the pinned method document holds it.
WHY: The definition is configured and versioned in one place.
## S23-Q10
DECISION: A
RULE: MC7 and MR8 reuse `monitoring_assessment_not_found`, `detection_request_conflict`, `monitoring_assessment_limit` and `monitoring_detection_request_limit`, and add only `engagement_definition_unconfigured` (M1_REASONS 54).
WHY: The same cause keeps the same code for the user.
## S23-Q11
DECISION: A
RULE: The engagement step runs for each new complete supported window after the volume step with the previous window as baseline, and a refusal is recorded as the component state and does not stop the volume step.
WHY: One schedule, and an engagement fault never blocks volume.
## S23-Q12
DECISION: A
RULE: The history point of a window that does not meet the sample rule has value null with the point reason `assessment_not_usable`, and `POINT_REASONS` does not change.
WHY: The S21 closed set stays, and the assessment detail shows the cause.
