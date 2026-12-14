# S14 review round 1 cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S14: a screen where a marketer reviews the exact scope of an enrichment before approval, in English and Korean. Earlier rule: no element text holds a raw code or JSON; every code has a text in both languages. The review screen must show the exact saved scope.

## S14-R1-C5 — The saved "purpose" text holds an internal gap code
Facts: for a journey that comes from an answer gap, the system writes the purpose itself as `Investigate assistant knowledge gap: <gap_code>`, for example `... : published_support_unavailable`. The purpose is part of the saved, immutable scope. All three screen views show it unchanged, so a Korean user sees an English sentence with an internal code. A purpose that a human wrote is free text.
(a) Display only: when the saved purpose is exactly the system template with a known gap code, the screen shows the gap text of the screen language with a localized label (for example "Assistant gap follow-up: <gap text>"). Any other purpose shows unchanged. The stored purpose does not change.
(b) Keep the screen text exactly as saved, because it is part of the exact scope.
(c) Change the system template to an English sentence without a code for new journeys.
Proposal: (a).
