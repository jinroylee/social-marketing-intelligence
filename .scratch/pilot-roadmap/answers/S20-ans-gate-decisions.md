# S20 plan-gate decisions (Answerer)

## S20-Q2
DECISION: b
RULE: S20 retires the topic, capture and assessment pages and their five form routes after the parity tests pass, and keeps the window page and the two alert pages until S22 with links to them from M1.
WHY: Retire only what M1 replaces; the promotion and investigation forms still need a place until S22.

## S20-Q3
DECISION: a
RULE: An old same-activation version 1 pair gets one new assessment after enablement, and any alert from it shows the original window times.
WHY: The original times keep the history honest, and no stored start time or schema change is needed.

## S20-Q4
DECISION: a
RULE: Pause stays idempotent by activation ID and offline collection stays idempotent by topic and window end, with no table change and no record of the person who paused.
WHY: No requirement asks who paused; columns can come later if an audit needs them.

## S20-Q5
DECISION: a
RULE: Source policy and thresholds stay trusted operator work, and M1 shows them read-only.
WHY: The spec lists method, cadence, bounds and retention as M1 controls, not source policy or thresholds.

## S20-Q6
DECISION: a
RULE: M1 shows a read-only list of the newest 50 snapshot investigations with links to the existing pages.
WHY: The user can inspect snapshots now, and replacing those pages belongs with the forms in S22.

## S20-Q7
DECISION: a
RULE: The configured monitoring operator can activate and pause a topic in M1 after an explicit confirmation of the version and the first interval, and the worker gates, credentials and cost limits stay separate.
WHY: The spec's user outcome is explicit activation by the marketer in M1.

## S20-Q9
DECISION: a
RULE: S20 adds "at least" before each lower-bound count on the kept English alert pages.
WHY: Without it, those pages show a lower bound as an exact count after enablement.

## S20-Q10
DECISION: a
RULE: M1 refuses a resume on an interval that was already attempted with `monitoring_poll_interval_attempted` and suggests the next free boundary, and the CLI and Python calls do not change.
WHY: The user does not get a topic that stays blocked, and no pinned test changes.
