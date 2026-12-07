# S12 review round 3 cards. Decide each. Short rules in ASD-STE100.

## S12-R3-C2 — A brief that obeys every field bound cannot be read back
Facts: contract AC8 says the exact brief read stays at or below 1 MiB with every bound at its maximum, and decision S12-Q3 says input is refused above a bound, never cut. A brief with every text field at its maximum, written in control characters (each costs 6 bytes in the reply), is accepted by the create command, and then the exact brief read answers HTTP 500. The read returns the criteria twice (in the document and in the executable profile).
(a) The create and revise commands also check the total: a brief whose exact read would pass 1 MiB is refused with 400 `invalid_request` and the reason `invalid_brief`; nothing is saved. No field bound changes.
(b) The exact brief read sends the criteria one time (like the comparison read), which changes its shape; no refusal.
(c) Both.
Proposal: (a). It matches S12-Q3, and a person never types 6-byte control characters on purpose.

## S12-R3-C10 — The command line prints a regeneration link that no longer opens
Facts: the old regenerate page is retired. The owner value `regeneration_href` still holds its old URL, because decision S12-Q11 keeps the owner assertions. The command line (`list-inbox`, `inspect-completion`) prints that value, and `docs/tasks.md` calls it a link. The screen builds the new URL from the event ID.
(a) Keep the owner value. Correct the docs: the value is non-null while an offer is open, and the offer screen is `/?view=offer&offer=EVENT_ID`.
(b) Also make the command line print an extra `offer_href` with the new URL.
Proposal: (a).
