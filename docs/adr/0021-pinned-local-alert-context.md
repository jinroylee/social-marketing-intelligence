# Pin local KB context separately from recent alert evidence

Status: accepted

An alert investigation composes one of the two retained alert methods with one bounded literal query. The query runs over committed and permitted KB publications. The investigation pins the exact query result and the original dependencies on the recent window and its captures. Only new investigations can see new publications. This keeps the distinction between timely monitoring evidence (recent posts that market monitoring collects) and existing knowledge. It does not make every recent post a KB publication, and it does not give the investigation any acquisition authority.

The installed explanation uses a fixed deterministic template. The template puts the historical alert outcome next to the exact number of selected context members and an explicit empty-context gap. A literal topic match does not verify semantic relevance, entity equivalence, causation or the reason for a market event. This is a tradeoff. The design gives up fluent synthesis, and in return it gets a small local operation that a person can inspect, with no model and no external-search capability. Source facts and their independent dates and coverage stay in governed evidence panels, not in copied prose.

Every original recent dependency and every selected KB dependency governs the explanation. An observed loss of one of these items permanently withholds the whole explanation, but the safe lineage stays:

- the process, display or retention permission
- the source availability
- the derivation health
- the required published interpretation support.

A new selection acquires the public knowledge publication frontier before the alert and recent policy. Then it acquires the investigation and the query and source locks. This order matches the owner order of promotion. It prevents a recent-to-frontier cycle, and it keeps the query and publication effects atomic. The source locks stay held until the dependent local commit is complete. Saved reads need only the immutable query membership.

This is conservative: the explanation does not recover after the permission is restored. A new investigation is explicit new work. Reconciliation is synchronous on public reads and writes, and there is no guarantee of a background deletion. [ADR 0002](0002-pinned-support-current-policy.md) and [ADR 0020](0020-bounded-semantic-positions-full-input-policy.md) keep the lifecycle rules of their existing owners.

Amendment (semantic shift): the semantic shift is the third retained alert method. An alert investigation now composes one of three retained alert methods: volume, controversy and semantic shift. A semantic shift alert uses the same bounded literal query, the same pinned dependencies and the same lifecycle rules. See [ADR 0029](0029-jointly-coded-semantic-shift.md).
