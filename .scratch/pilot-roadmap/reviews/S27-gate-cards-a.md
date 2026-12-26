# S27 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S27: "Plan finite field-capability acquisition steps and stop honestly". A task plans finite broad-plus-detail steps over declared route capability, reuses eligible evidence and stops with a visible reason. It replaces the legacy nickname planner. Already decided: the existing-test and protected-file edits that the contract lists are allowed by the coordinator (S27-Q0). Answer each question with the letter and one line of reason; say if you want another option.

## S27-Q1 — Storage of the plan
- (a) Three task-owned tables: plans, steps, decisions.
- (b) One JSONB document on `acquisition_tasks`, as today.
- (c) Two tables, with the decisions as a list in the step.
- Recommendation: (a). The spec asks for plan revisions, steps and decisions as task-owned data. A decision row with the key (plan, step, state) makes a replay write nothing.

## S27-Q2 — The member `supplementation` of `AcquisitionTasks.read` and TR2
- (a) Replace it with `plan`. An old document reads through the plan with the state `legacy`.
- (b) Keep it beside `plan` as a projection.
- (c) Keep it for old tasks only.
- Recommendation: (a). The spec says to migrate the callers and to keep no permanent compatibility layer. The cost is the test entries T1 to T9.

## S27-Q3 — The information value and the stop rule
- (a) Keep the operator points and the minimum of the pinned policy. The marginal value is the points when the field is missing and the broad evidence is new, else 0. The broad step has no number, because a human approved it.
- (b) Add a formula of value for each unit of cost, with a new threshold that the owner gives.
- (c) Give a number to each field and route in the configuration.
- Recommendation: (a). It adds no threshold. The defaults 1 and 1 are the installed values of `SupplementationPolicy`, not new ones. For (b) and (c) the owner must give the numbers.

## S27-Q4 — The classes of the stop reasons
The spec names seven classes. A known failure of the source (HTTP 500, a wrong profile, a failed snapshot) fits none of them.
- (a) Add an eighth class `source_failed`, and use the table of AC4.
- (b) Put a known failure in `response_unknown`.
- (c) Give a known failure no class.
- Recommendation: (a). With (b) the screen says "unknown" for a known result. The table also puts missing credentials and disabled live discovery in `capability_unavailable`, and missing human authorizations in `policy_denied`. Correct the table if another class is better.

## S27-Q5 — A supported field with a stale or unknown capture time
The spec says that unknown captures prevent reuse. The installed policy stops with `field_already_supported` at each age, and a live profile capture never has a known time.
- (a) Fill only: the step stops, `reusable` is false, and the class is `low_marginal_value`. Only a fresh capture gives `sufficient_fresh`.
- (b) A new policy version fetches again when the capture is stale.
- (c) Fetch again when the capture is stale or unknown.
- Recommendation: (a). With (c) each task pays for the same profile again, because the capture time stays unknown. (b) is a new policy and can come later.

## S27-Q6 — The identity of the avoidance across routes
- (a) Exact platform, namespace, kind, native ID and field, over the bounded knowledge search, the 100 newest earlier tasks with the same target and the current run. An equal number in another namespace is counted and shown, and never reused.
- (b) As (a), and also a human confirmation that two namespaces are one account.
- Recommendation: (a). This is the installed match with a visible record. The broad step keeps its `DiscoveryHistory` identity (route and exact query).

## S27-Q7 — Expansion rules for broad candidates
The spec permits candidates only inside approved finite query and subject expansion rules. The installed approval holds one query.
- (a) S27 adds no expansion rule. Each other query, subject, target or limit needs a new proposal and a human approval.
- (b) Add a list of approved extra queries to `EnrichmentProposal`, the form and the digest.
- Recommendation: (a). It meets S27-A02 with no change of the approval documents.

## S27-Q8 — How an agent proposes a step
- (a) The Python method `check_steps` only. The successor goes through the installed `save_proposal` or the tool `enrichment.propose`.
- (b) Also a read-only agent tool `plan.check`.
- (c) Also a control on the scope review screen A1.
- Recommendation: (a). The spec makes the A1 linkage conditional. A tool adds a schema, a route decision and more test pins, and no installed agent flow needs it.

## S27-Q9 — A failed payload save of the detail response
As read, an `OSError` there ends the whole task `failed`, and the broad evidence does not publish. The spec says that useful primary evidence publishes despite a detail failure.
- (a) The detail step stops with `evidence_not_saved`, and the broad evidence publishes as `partial_update`.
- (b) Keep the failure of the whole task.
- Recommendation: (a). The D6 rule for R2-C1 (advance, then raise again) stays for each broad save.
