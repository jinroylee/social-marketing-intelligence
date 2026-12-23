# Owner acceptance of W02 (2026-12-02)

- Decided by: the product owner.
- Date: 2026-12-02.
- Decision: D8, "Accept W02 when S20 is planned" ([checkpoint 10](OWNER-2026-12-02-checkpoint-10.md)). S20 is planned, so the acceptance is in force. The coordinator recorded it as S20-Q1.
- Decision file: [W02](../../../implementation-roadmap/decisions/002-x-metric-measurement-time.md).

## Scope

The acceptance applies to these method versions:

- `distinct-post-volume-live-page-v1`, in the review application and in the local runtime.
- `bounded-quality-controversy-live-page-v1`, in the review application. The local runtime has no controversy component.
- The live-page method versions that S23 and S24 define.

The default of an omitted `method_version` argument stays version 1. Assessments that already exist keep their pinned method version and outcome. The acceptance gives no live gate, credential, source permission or cost limit.

## The three rules

1. The receipt time of a live page is only an upper bound on the capture time and on the metric measurement time.
2. A page with no next token is a complete sample of the provider's results for the literal query. Market coverage stays unknown.
3. A saturated window supports only a lower-bound crossing claim. A saturated baseline and a saturated non-crossing stay not assessable.
