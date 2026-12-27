# Decide live X window comparability and receipt-time semantics

Issue: W02
Labels: wayfinder:grilling
Parent: [Route from the installed system to the approved intelligence workspace](000-product-map.md)
Assignee: product owner.
Status: resolved. The product owner accepted the three rules on 2026-12-02 (decision D8). The scope is the two live-page method versions below and the live-page versions that S23 and S24 define. See [the owner record](../../.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md).
Blockers: none among decision issues.
Blocks: none (no build or validation spec). Informs [Make live X windows comparable](../specs/19-monitoring-depth-and-timing.md), [engagement anomalies](../specs/23-engagement-anomalies.md) and [semantic shift](../specs/24-semantic-shift.md); its state is recorded by [monitoring readiness](../specs/32-monitoring-readiness.md). S24 defines no version that uses the three rules, because its method uses no metric. [The monitoring workspace](../specs/20-monitoring-workspace.md) owns the product change that selects the live-page method versions after an acceptance.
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

## Amendment (accepted on 2026-12-02)

Status of this section: accepted by the product owner on 2026-12-02 (decision D8, [the owner record](../../.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md)) and applied by S20. S19 wrote this text as a draft that was not accepted at that time. S20 applied it to the two ADRs and to `docs/monitoring.md` in the change that enables the method versions.

Scope: the three rules apply only to the new method versions `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`, and to the live-page method versions that [engagement anomalies](../specs/23-engagement-anomalies.md) and [semantic shift](../specs/24-semantic-shift.md) define. Those two specs name their versions when they define them. S24 defines no version that uses the three rules, because its method uses no metric: the semantic shift versions read no metric, receipt time or measurement time. The installed `distinct-post-volume-v1` and `bounded-quality-controversy-v1` behavior and their history stay unchanged.

Enablement: [the monitoring workspace](../specs/20-monitoring-workspace.md) selects the live-page method versions in the review application and in the local runtime. The default of an omitted argument stays version 1.

The three rules:

1. The recorded receipt time of a live page (`metrics_retrieved_at`) is an upper bound on the capture time and on the metric measurement time. It gives an upper bound only. It is not a capture time, a measurement time or a source timestamp, and it is not proof of freshness. The request duration (`retrieval_bound_seconds`) is not a lower bound on either time.
2. An unsaturated single page (no `next_token`) is a complete sample of the recent-search results of the provider for the literal query. Market coverage stays unknown.
3. A saturated window (a `next_token` is present) supports only a lower-bound crossing claim. A saturated baseline, or a saturated result that does not cross the threshold, is not assessable with the limitation `collection_saturated`.

Text of [ADR 0019](../../docs/adr/0019-source-free-quantitative-alert-history.md), as a new last paragraph:

> Amendment (W02): the separate method version `distinct-post-volume-live-page-v1` also accepts official recent-search pages that the shared `live_page_sample` rule classifies as complete or saturated samples. A complete sample gives an exact count. A saturated detection gives a lower-bound count that can support only a threshold crossing; a saturated baseline or a saturated non-crossing is not assessable with `collection_saturated`. Market coverage stays unknown. `distinct-post-volume-v1` and its history are unchanged.

Text of [ADR 0023](../../docs/adr/0023-bounded-recent-x-poll-authority.md), as a new last paragraph:

> Amendment (W02): the one-page rule stays. A remaining page is still a limitation, never a pagination loop. Window reads project the stored `pagination_remaining` as `collection_saturated`, and the stored receipt time as `metrics_retrieved_at`, an upper bound on capture and metric measurement time only. The live-page method versions use these projections through the shared sample rule. No receipt time is presented as a capture time, a source timestamp or freshness.

Text of [docs/monitoring.md](../../docs/monitoring.md), in place of the sentences that said that the live-page versions are not enabled:

> Decision W02 is accepted. The review application and the local runtime construct the volume and controversy owners with `distinct-post-volume-live-page-v1` and `bounded-quality-controversy-live-page-v1`. Assessments that already exist keep their pinned method version and outcome.

## Comments

Round 1 charted this issue as a question about metric time that blocked engagement. Round 2 made the issue wider and removed its blocker status. No human answer is recorded.

On 2026-12-02 the owner decided (C3 in [the compliance-cleanup record](003-compliance-cleanup-2026-12-02.md)) that the drafted scope also names the live-page method versions of S23 and S24, and that S20 owns the enablement change. At that time this text stayed a draft.

On 2026-12-02 the owner also decided (D8) to accept W02 when S20 is planned. S20 records the acceptance and enables the versions.
