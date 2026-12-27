# Separate timely X monitoring from full KB publication

Status: accepted; bounded offline collection and configured quantitative alerts implemented; one provisional semantic controversy method implemented; one provisional semantic shift method implemented; selected promotion implemented

X anomaly detection uses bounded, recent monitoring observations. It does not need full ontology ingestion of each post. The shared KB stays authoritative for KB queries, campaign recommendations and assistant answers. (A campaign is a time-limited marketing promotion of a brand or product. In this system, a campaign is an internal planning record. See [the glossary](../../GLOSSARY.md).) The monitoring evidence collection is authoritative only for its scoped recent detection windows and for alert support.

Keep the necessary source evidence, the method and baseline versions, the times, the coverage and the policy dependencies, so that alerts stay inspectable. Promote useful observations selectively through the normal pipeline for KB ingestion and publication. An anomaly investigation reads existing KB context. It cannot start more external searches.

The trade-off is a separate, bounded evidence lifecycle and consistency boundary. In return, detection is timely and inexpensive. Retention and withdrawal must govern both the monitoring observations and the copied alert explanations. Snapshot investigations still need prepared knowledge and frozen evidence.

The current implementation status is as follows:

- The separate recent owner now implements bounded local fixture topics, windows and captures without full KB publication.
- One configured volume assessment is now implemented.
- Source-free retained alert lineage and local-notification lineage are now implemented.
- One bounded provisional quality-controversy method is implemented through [ADR 0020](0020-bounded-semantic-positions-full-input-policy.md).
- Bounded existing-KB context is implemented through [ADR 0021](0021-pinned-local-alert-context.md).
- Selected promotion is implemented through [ADR 0022](0022-promoted-source-lifecycle-inheritance.md).
- Gated periodic official X recent-search software is implemented through [ADR 0023](0023-bounded-recent-x-poll-authority.md). Actual live readiness is not verified.
- One provisional semantic shift method with a comparable baseline is implemented through [ADR 0029](0029-jointly-coded-semantic-shift.md). Richer explanation stays future work.

[ADR 0019](0019-source-free-quantitative-alert-history.md) records why the system derives numerical comparison bodies only from the original windows that are currently governed. The original native and capture identity lives longer than fixture labels and local import time. Thus, a re-import cannot reconstruct purged support or create freshness. Source-free window lineage survives the deletion of the copied body. This trades a finite audit capacity for honest retries and policy history. See [the installed contract](../monitoring.md#bounded-offline-recent-x-evidence).
