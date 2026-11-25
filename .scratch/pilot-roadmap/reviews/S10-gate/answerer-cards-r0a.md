## S10-G3 — What counts as one "member"
Situation: a candidate keeps one stored row per (observation, interpretation). One observation can have two rows (author and interpretation). The existing evidence read allows at most 100 unique observations. Your rule S10-Q7: "at most 100 members".
Options: (a) member = one observation; total and cut count observations; (b) member = one stored support row; a cut at 100 can split an observation from its interpretation.
Proposal: orchestrator: (a), the owner read already counts observations.
Checked facts: src/smi_ingestion/support/reader.py:110 limits observations to 100.

## S10-G1 — Candidate with no support members
Situation: a marketer-known account with no post in the dataset is saved as a candidate with no dependencies. The two evidence reads reject zero ids (src/smi_ingestion/evidence_sets/reader.py:54, support/reader.py:145).
Options: (a) 200, source-free, view state "empty", stored judgments all unknown; (b) withheld; (c) governed with a campaign-only frontier.
Proposal: orchestrator: (a), nothing governed exists to protect.

## S10-G2 — Hidden members past the first 100
Situation: the stored candidate body is built from all members, but one read returns only 100. A withdrawn member past 100 would stay unseen, and its influence would stay in the body.
Options: (a) the owner checks validity of all members content-free; if any member past 100 is withdrawn, lost or expiring, the body is withheld; (b) withhold the body whenever the list is truncated; (c) skip the purge.
Proposal: orchestrator: (b), simple and fail-closed.

## S10-G4 — Support row without an assertion
Situation: a metrics-only observation is stored with no assertion id (nullable column).
Options: (a) member listed with assertion id null and no observed item; (b) observed item with null field and value; (c) member unavailable with a new reason.
Proposal: orchestrator: (a).

## S10-G5 — Member whose policy has expired or expires during the request
Situation: your rule says one withdrawn member gives "partial". The deadline of the whole view is the earliest expiry of the members.
Options: (a) an expired member counts as withdrawn (partial, reason source_policy_denied) and the deadline comes only from permitted members; (b) any expired member withholds the whole view.
Proposal: orchestrator: (a), same as a withdrawn member.

## S10-G6 — Several member states at once
Situation: a candidate can have withdrawn, superseded and cut-off members together.
Options: (a) one availability by this order: unavailable (all members blocked) > partial (some blocked) > review_required (only superseded) > available; the view shows the highest state and lists each member reason; (b) show every state as its own notice; (c) other: give the rule.
Proposal: orchestrator: (a).

## S10-G7 — Interpretation no longer supported
Situation: the knowledge store marks an interpretation as not supported while its source post stays permitted. The existing comparison read marks the whole candidate unavailable.
Options: (a) member unavailable with the existing reason superseded_review_required; (b) new reason code; (c) member available, derived item absent, body withheld.
Proposal: orchestrator: (a), no new code in the registry.

## S10-G8 — One synthetic member among real ones
Situation: the existing evidence read refuses a whole selection that contains a synthetic member. Your rule lists synthetic_evidence_excluded as a per-member reason.
Options: (a) whole envelope withheld with synthetic_evidence_excluded; (b) only that member unavailable, view partial.
Proposal: orchestrator: (a), same as the installed read.
