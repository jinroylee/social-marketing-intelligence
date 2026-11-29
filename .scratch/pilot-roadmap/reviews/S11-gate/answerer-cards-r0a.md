## S11-G1 — Order among candidates with unknown inputs
Situation: your rule S11-Q2 puts candidates with unknown inputs after all known ones. It does not say how they are ordered among themselves.
Options: (a) source order; (b) the same keys as known candidates (recency bucket, then engagement), with an unknown value after known values on each key, then source order.
Proposal: coordinator (a): simple and stable; unknown inputs give no real ranking basis.
Earlier decision: S11-Q2.

## S11-G6 — Task read before any selection is recorded
Situation: a new task with a selection policy is read while queued, while waiting for the provider, or after history decided to skip retrieval. No selection exists yet. Your rule S11-Q4 says rows without selection keys are "legacy unrecorded", which would mislabel a new task.
Options: (a) a separate state "not started" (zero ranked, no omissions) for tasks that have a policy but no selection yet; "legacy unrecorded" only for tasks admitted before S11; (b) "legacy unrecorded" for both.
Proposal: coordinator (a).
Earlier decision: S11-Q4.

## S11-G21 — Record that cannot be assessed but has a publication time
Situation: a record with a valid publication time but no caption is "unassessable" today. Your rule S11-Q2 orders it after known candidates.
Requirement: "Absent ranking inputs remain explicit unknowns."
Options: (a) record the inputs that are present (publication time, recency bucket) and list only the missing ones as unknown; the order is unchanged (after known candidates); (b) record all its rank inputs as unknown.
Proposal: coordinator (a): present facts are not hidden; absent ones stay explicit.
Earlier decision: S11-Q2.

## S11-G27 — Day buckets only?
Situation: your rule S11-Q2 says "operator-set day buckets". The draft contract accepts any bucket width from 1 second to 366 days.
Options: (a) the operator sets a whole number of days, 1 to 366; (b) any number of seconds in that range.
Proposal: coordinator (a): matches "day buckets" and is easier to state in docs.
Earlier decision: S11-Q2.

## S11-G17 — Candidates left after a failed run
Situation: a run can stop with a failure (for example, the fixture file changed between two reads), not at a limit. The omission reasons are a closed set: outside query scope, unknown selection input, not collected (run limit). The remaining candidates then have no reason.
Requirement: "Save selection basis and omission reasons."
Options: (a) add one reason "not collected (run failed)" for each remaining candidate; (b) record no omission for them; the run failure explains them.
Proposal: coordinator (a): every left-out candidate keeps a reason.
Earlier decision: none.
Checked facts: the fixture collector re-reads the file on each call and raises discovery_response_changed (src/smi_ingestion/adapters/keyword_fixture.py:80).
