# Finite acquisition plans

Own the plan of one keyword task: `acquisition_plans`, `acquisition_plan_steps` and `acquisition_plan_decisions`, the closed codes and the one rule that gives a stop class. The public interface is `AcquisitionPlan` (`prepare`, `execute_next`, `complete`, `evidence_not_saved`, `fail`, `read`, `check_steps`). Read [the contract](../../../docs/tasks.md#acquisition-plans) and [ADR 0028](../../../docs/adr/0028-finite-acquisition-plans.md) before you change a step, a reason or a read.

- `codes.py` holds the closed sets and `stop_class`. Take the codes of other owners from their registries. A new stop reason needs a class here in the same change, a text in the client catalog and a row in the contract.
- `store.py` holds all SQL of the three tables, the legal moves and the tolerant reads. No other module writes these tables.
- `__init__.py` holds the execution: it composes the discovery decision, `IngestedEvidence`, `KnowledgeQueries`, `KnowledgePublications` and the deferred cost admission through their public ports.

Rules:

- Write only on the connection of `TaskExecution.transaction`. No transaction spans a request. A decision row and the state of its step commit together.
- The approved scope is the authority. A plan, a saved `selected` state and the status `authorized` permit no request. Read the support, the installed detail kinds, the gates and the cost binding again before each dispatch.
- A step moves only forward. A repeat of a move writes nothing. Never send a request again that has a dispatch record.
- Compare identities as exact strings. A URL, a handle or an equal number in another namespace is not a match.
- Store IDs, codes, counts and times. Do not store source wording, nickname values, provider handles or amounts of money.
- The value estimate comes from the operator. Do not call it a measurement.
- Do not write `acquisition_tasks.supplementation`. Read it only for tasks that have no acquisition plan.
- A read never raises for a damaged stored value. Mark the smallest member.
- The detail step collects the one kind of the pinned policy (S28). `_field_support` in `__init__.py` counts what the response gave; `store.py` writes `field_support` with `field_state` and reads it with the names of the version in `estimate.policy_version`, the saved `bounds.records` and the unsupported names of its route. An old step without it reads `legacy_unrecorded`. Do not backfill it.
- Send, admit and commit the saved `bounds.records`. Do not calculate the record bound again after `selected`.
- `earlier_unknown` is a calculated read of the 100 newest earlier tasks. Do not store it, and do not put it in the avoidance object.
- Let the owner decide what is readable. `check_steps` accepts a stored scope only when the admission validators accept it. A plan read shows saved support only when the support owner has each ID of its references. Do not write a second rule for these values here.
- Do not import `smi_tasks.store`, `worker`, `progress`, `status` or `lineage`. `smi_tasks.schedules` does not import this package.

Antipatterns: a second class rule in a reader or a screen, a step that a form or an assistant supplies, a retry loop, a fallback route, a lock that joins tasks of different approvals, an `UPDATE` of a decision row.
