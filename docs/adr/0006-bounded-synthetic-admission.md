# Reserve one bounded synthetic dispatch under the scope lock

Status: accepted

The offline accounting owner already keeps these records:

- The immutable configuration of scope, rate, currency and period.
- The measured synthetic amounts.
- The append-only declared commitments.
- The explicit unknown coverage.

A bounded simulated operation must get one authoritative allowance before dispatch. This rule also applies when tasks or independent operation adapters compete on different connections or processes. A successful retry must not grant one more invocation against an existing reservation.

Serialize each decision and each relevant ledger write on the configured scope row. To calculate the available ceiling, subtract these amounts across the full scope:

- All measured usage.
- All unresolved declared commitments.
- All dispatched bounded reservations.

Unresolved unknown coverage or meter-failure coverage blocks more metered dispatch. Commit one reservation that is bound to the operation before the simulated I/O. A successful bounded settlement atomically appends one usage measurement and marks that reservation as settled. An operation that is settled or already dispatched never calls its transport again. Independent actual reports stay truthful and serialized, also when they show spend above the ceiling.

Task composition opens a persistent operator route binding again and injects the public attribution resolver. The admission and settlement transactions join the same task ownership session that the task, source and publication effects use. Accounting keeps no task dependency and does no reads of foreign tables. Campaign tasks and exact approved-assistant tasks both use this collector boundary. (A campaign is a time-limited marketing promotion of a brand or product. In this system, a campaign is an internal planning record. See [the glossary](../../GLOSSARY.md).) Thus, both kinds of task keep their authority and resource limits. Forecast-only bindings keep their request, record and byte bounds independently.

A database transaction that stays open across transport I/O makes locks last longer. It also still leaves ambiguous remote outcomes after process loss. A check followed by an unfenced reservation on a different task session allows stale effects. An automatic release of a reservation on timeout or retry authorizes one more possible charge. Instead, a failed or lost response conservatively keeps its commitment and pauses that operation. The system cannot blindly fetch a settled result again, also when the result was lost before ingestion. Independent usage does not retire declarations. [Final-evidence reconciliation](0007-final-cost-evidence-and-meter-recovery.md) resolves liabilities that are explicitly named and keeps their audit entries. It keeps this one-use dispatch rule.

This decision enforces the allowance only for the trusted, bounded fake service contract. It does not enable commercial providers. It does not give exactly-once billing on the provider side. It does not promise zero overshoot for delayed or unbounded charges. Pure local fixture reads that are not bound keep their existing workflow. When an operator configures the route, the route gives the shared controlled simulation for each later worker invocation. Costs and task progress show exact reasons for refusal or pause. They show synthetic monetary control separately from human approval and from the current source permission.
