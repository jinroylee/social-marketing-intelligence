DONE
role: ANSWERER
generation: not given in the ticket
dispatch_id: not given in the ticket (task M2-gate-a-ans)

Outcome: 9 cards decided (M2-Q1, Q2, Q3b, Q4, Q6, Q7, Q9, Q10, Q11). No ESCALATE, no QUESTION.
- 8 cards: option (a) as recommended.
- M2-Q11: option (b) for the model mark and also for the endpoint. The plan author recommended (a) for the endpoint, so the plan needs a change.

Points that add to the option text:
- M2-Q3b: the documents tell the operator to use the exact dated model name and to check the bounds and weights. An alias name fails after the call, and the reservation stays.
- M2-Q11: the stored endpoint address has no credential part.

Points that no card asks (not decided):
- Does the product accept an endpoint that is not `https`? The key would go in clear text.
- Does the product refuse an endpoint address that contains a user name, a password or a query? Readiness shows the address (M2-Q4, M2-Q10).
- A saved result of the same window is returned after a change of the model or the endpoint (the limit in M2-Q11). M2-Q11 (b) makes the origin visible, but it does not start a new run. If this behaviour stays, state it in the operator document and at sign-off.

Report path: .scratch/pilot-roadmap/answers/M2-gate-a-ans-decisions.md
Files written: the report above and this result file.
Head SHA: not read (the ticket permits no commands).
