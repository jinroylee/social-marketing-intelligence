# Use the receipt time of a live page as an upper bound

Status: accepted on 2026-12-02 by the product owner, for the live-page method versions.

## Context

The live X route stores one page of recent-search results for each window. The response has no capture time and no metric measurement time, and a page can have more results behind it. The first volume and controversy methods accept only windows with a complete collection. Thus no live window could give an alert.

## Decision

Three rules apply to a live window:

1. The recorded receipt time of a live page (`metrics_retrieved_at`) is an upper bound on the capture time and on the metric measurement time. It gives an upper bound only. It is not a capture time, a measurement time or a source timestamp, and it is not proof of freshness. The request duration (`retrieval_bound_seconds`) is not a lower bound on either time.
2. An unsaturated single page (no `next_token`) is a complete sample of the recent-search results of the provider for the literal query. Market coverage stays unknown.
3. A saturated window (a `next_token` is present) supports only a lower-bound crossing claim. A saturated baseline, or a saturated result that does not cross the threshold, is not assessable with the limitation `collection_saturated`.

The rules apply to these method versions:

- `distinct-post-volume-live-page-v1`
- `bounded-quality-controversy-live-page-v1`
- `matched-age-engagement-live-page-v1`

The semantic shift versions read no metric, receipt time or measurement time. Thus they do not use the rules.

The review application and the local runtime select the live-page versions. An omitted `method_version` argument still selects version 1. The version 1 methods, their results and their history stay unchanged. This decision amends [ADR 0019](0019-source-free-quantitative-alert-history.md) and [ADR 0023](0023-bounded-recent-x-poll-authority.md). The [monitoring contract](../monitoring.md) gives the installed behavior.

## Consequences

- A live window can give an alert. The alert describes a sample of one page, not the market.
- A live engagement result is a young-age result: the posts are at most the stated age, and possibly younger.
- A saturated window stays not assessable, except for a crossing that the lower bound already proves. More pages would change the bounded request of ADR 0023.
- Live operation still needs its own authorization, credentials and cost limits.
