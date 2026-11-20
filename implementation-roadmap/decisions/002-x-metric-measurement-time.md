# Decide live X window comparability and receipt-time semantics

Issue: W02
Labels: wayfinder:grilling
Parent: [Route from the installed system to the approved intelligence workspace](000-product-map.md)
Assignee: unassigned. No resolution is claimed by planning.
Status: open, actual human direction pending. Ask at plan start.
Blockers: none among decision issues.
Blocks: none (no build or validation spec). Informs [Make live X windows comparable](../specs/19-monitoring-depth-and-timing.md), [engagement anomalies](../specs/23-engagement-anomalies.md) and [semantic shift](../specs/24-semantic-shift.md); its state is recorded by [monitoring readiness](../specs/32-monitoring-readiness.md).
External evidence: the X row of [the live probes](../specs/05-live-feasibility-probes.md) and the amendment text drafted by the monitoring-depth spec.

## Question

The installed live X route stores each window as `partial`, with unknown capture times and unknown metric-measurement times. The installed volume method and controversy method accept only `complete` windows (ADR 0019, ADR 0020, `docs/monitoring.md`). Thus, no live alert can fire. These questions apply to live X windows:

1. Can the recorded response receipt time be the upper bound of the capture time and of the metric measurement time?
2. Can an unsaturated single page (no `next_token`) count as a complete sample of the recent-search results of the provider for the literal query? Market coverage (the part of all relevant posts in the target market that the sample contains) stays unknown in this case.
3. Can a saturated window support only lower-bound crossing claims? In this case, the system reports a saturated baseline or a saturated non-crossing result as not assessable.

In each question, "can" asks if the product permits the rule. If the product accepts these rules, they amend ADR 0019, ADR 0023 and `docs/monitoring.md` through new method rules that have separate versions. The installed v1 behavior and history stay the same.

Recommended default: accept all three as an amendment with a narrow scope. If the product rejects them, these results apply:

- Live windows stay not assessable.
- There are no live alerts and no live engagement. Engagement is the set of viewer actions on posts, for example likes, replies and reposts. See [the glossary](../../GLOSSARY.md).
- Monitoring readiness records `blocked_by_decision`.

The build continues in both cases. The recommendation is not consent.

## Evidence and assets

- [Monitoring contract](../../docs/monitoring.md), [ADR 0019](../../docs/adr/0019-source-free-quantitative-alert-history.md) and [ADR 0023](../../docs/adr/0023-bounded-recent-x-poll-authority.md).
- [Round-2 review](../../.scratch/product-design-2026-11/history/spec-review/round-2/review.md) R2-F01 and [validation](../../.scratch/product-design-2026-11/history/spec-review/round-2/validation.md) decision table 4e.

## Comments

Round 1 charted this issue as a question about metric time that blocked engagement. Round 2 made the issue wider and removed its blocker status. No human answer is recorded.
