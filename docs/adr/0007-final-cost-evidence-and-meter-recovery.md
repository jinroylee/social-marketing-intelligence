# Reconcile named cost portions and recover meter health separately

Status: accepted

Delayed synthetic billing must reduce the correct outstanding liability. It must not erase the original declaration, the uncertainty or the dispatch evidence. The accounting owner records an immutable final-evidence reconciliation. The reconciliation contains these items:

- The names of its exact operation-bound reservation identities, entry identities, or both.
- One final usage measurement.
- A source-free report attestation from a human operator.

The scope lock serializes this settlement with admissions and with independent ledger writes. The system can allocate a final bill one time only. A changed report or an overlapping settlement causes a conflict before the system creates one more charge. The system can link existing equal usage and keep its recorder. Actual measurements keep their original rate, currency and period, also when the result is more than an advertised bound or a configured ceiling.

A release on timeout mistakes an ambiguous outcome for free work. A replacement of declarations in place loses the reason why an allowance was consumed before. An additive application of each late report counts one final bill two times. Instead, we keep the audit entries and derive the active commitments and uncertainty from explicit resolutions. A confirmed failure without a charge requires a final zero measurement. A failure status alone cannot release a bound. No automatic expiration policy or bounded write-off policy is installed. The synthetic evidence of the trusted operator is an assertion. It is not an independent verification of commercial billing.

A failed expected meter has two different obligations:

- Account for the affected cost.
- Show that future metering is healthy.

Final usage can settle the first obligation while the full scope stays blocked. A separate human recovery record identifies failures that are already reconciled, and it contains an explicit health-check attestation. The system clears only those failures. These actions cannot replace recovery: an increase of a ceiling, the receipt of known usage, or a change of the status of a task. If a final report disproves its dispatch bound, the report records its own expected-meter failure. That same report resolves the cost, and the health still requires recovery. New or unnamed failures still block work. The scope classification stays immutable. It does not fall back to forecasts.

Accounting resolution never restores a transient response and never grants one more dispatch. Reconciled reservations stay settled. The original owned callbacks use equal final units again and reject conflicting units. Task ownership sessions still fence their local commits. Publication recovery still requires its existing ownership receipt and source lineage. A task can stay in the waiting state after the accounting is final. These items each need their own explicit contract: the verification of live-provider evidence, provider-side idempotency, response recovery and any future bounded policy. [The accounting contract](../costs.md#final-synthetic-reconciliation-and-meter-recovery) describes the installed operations and the visible limits of lag and enforcement.
