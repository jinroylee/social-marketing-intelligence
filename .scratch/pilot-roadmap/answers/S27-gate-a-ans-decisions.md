# S27 plan-gate decisions, part A (Answerer)

## S27-Q1
DECISION: a
RULE: The plan is stored in three task-owned tables (plans, steps, decisions), and a decision row keyed by (plan, step, state) makes a replay write nothing.
WHY: The spec asks for plan revisions, steps and decisions as task-owned data.

## S27-Q2
DECISION: a
RULE: `plan` replaces the member `supplementation` of `AcquisitionTasks.read` and TR2, and an old document reads through the plan with the state `legacy`.
WHY: The spec asks to migrate the callers with no permanent compatibility layer.

## S27-Q3
DECISION: a
RULE: The stop rule keeps the operator points and the minimum of the pinned policy (installed defaults 1 and 1), the marginal value is the points when the field is missing and the broad evidence is new, else 0, and the human-approved broad step has no number.
WHY: No new threshold that the owner must invent.

## S27-Q4
DECISION: a
RULE: An eighth stop class `source_failed` holds known source failures, the AC4 table puts missing credentials and disabled live discovery in `capability_unavailable` and missing human authorizations in `policy_denied`, and the contract records the eighth class as an addition to the spec's seven.
WHY: The screen must never say "unknown" for a known result.

## S27-Q5
DECISION: a
RULE: A supported field with a stale or unknown capture time stops the step with `reusable` false and class `low_marginal_value`, and only a fresh capture gives `sufficient_fresh`.
WHY: A fetch again would still give an unknown time, so each task would pay for nothing; a refetch policy can come later.

## S27-Q6
DECISION: a
RULE: Avoidance matches exact platform, namespace, kind, native ID and field over the bounded knowledge search, the 100 newest earlier tasks with the same target and the current run, and an equal number in another namespace is counted and shown but never reused.
WHY: The installed match with a visible record, and no guess that two accounts are one.

## S27-Q7
DECISION: a
RULE: S27 adds no expansion rule, and each other query, subject, target or limit needs a new proposal and a human approval.
WHY: It meets S27-A02 with no change of the approval documents.

## S27-Q8
DECISION: a
RULE: An agent checks steps only through the Python method `check_steps`, and a successor goes through the installed `save_proposal` or the tool `enrichment.propose`.
WHY: No installed agent flow needs a new tool or an A1 control.

## S27-Q9
DECISION: a
RULE: A failed payload save of the detail response stops the detail step with `evidence_not_saved`, the broad evidence publishes as `partial_update`, and the D6 rule stays for each broad save.
WHY: The spec says useful primary evidence publishes despite a detail failure.
