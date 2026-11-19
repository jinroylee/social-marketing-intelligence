DONE

Task: S19-ans-gate — plan gate for the S19 contract (monitoring depth and timing).
Outcome: succeeded. VERDICT: APPROVED WITH CHANGES.
Head SHA (control checkout, unchanged by me): b9416a259e04b9ebf0ae420e877ae188488370d7. Implementor entry head per plan notes: f8323afef14f0878572968c48439bf750d40a67a.
Report: .scratch/pilot-roadmap/answers/S19-plan-gate.md (new file; nothing committed).

## Counts

- AC changes: 5 (AC2, AC5, AC8, AC9, AC13). ACs removed: 0.
- Rows changed: 3 (R7, R37, R66). Rows added: 8 (R67–R74). Rows removed: 0.
- Decisions: 9 (Q1–Q8 plus one additional decision on offline windows under the live-page versions).
- Neutral constraints: 16.
- Escalations: 0.

## Decisions in one line each

- Q1 — Option C. W02 stays open; I do not accept it for the human. Build per the contract, no enablement, no ADR edit.
- Q2 — Option A. Selection only by the trusted `method_version` constructor argument; no product path reaches it (R69).
- Q3 — Option A. Withdrawn, unassessable, record-limit or withheld records give `incomplete`; only `pagination_remaining: true` is saturation. A locally filtered record does not make a page incomplete (R67).
- Q4 — Option A. One model call on a saturated window; non-crossing is `succeeded` / `not_assessable` / `collection_saturated`, never `no_signal`; judgments retained (R71).
- Q5 — Option A. v1 `limitations` unchanged; saturation is visible as the window field.
- Q6 — Option A. Builder at `tests/live_x_support.py`.
- Q7 — Option A for the value, with a changed meaning. `retrieval_bound_seconds` is the request duration; receipt time is an upper bound only. The proposed "no earlier than about" documentation sentence is removed (AC2, R72).
- Q8 — Option A with two changes. "more results remained" becomes "more provider results were not collected" (R37, R66). An offline synthetic pair under the live-page volume version keeps the "Synthetic sample" message (R7).
- Additional — the live-page versions apply the v1 rule to offline windows, and sample-kind wording follows the stored `acquisition.synthetic` value. The proposed design would have announced a synthetic fixture as a live X sample.

## Notes for the coordinator

- W02 is still an open human decision (asked 2026-11-07). It is not a new escalation and S19 does not need the answer. After S19, live alerts still cannot fire in the product until the human accepts W02 and a separate enablement change is made.
- R68 requires the sample rule to be shown on windows saved through the real `RecentPolling.run_due` path with simulated HTTP (lessons ANSWER-003, ANSWER-004).
- New `tests/` files need the exact human guard approval before the green record (existing rule).
- The CONSTRAINTS section (1–16) is neutral and ready to copy to the review side.

## Files modified

- .scratch/pilot-roadmap/answers/S19-plan-gate.md (new)
- .scratch/pilot-roadmap/dispatch/S19-ans-gate.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool or docs file edited. No database or provider call. No `.env` or credential file opened. No `orca` command run. Nothing committed.
