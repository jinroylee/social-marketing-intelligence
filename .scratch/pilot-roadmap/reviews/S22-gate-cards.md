# S22 plan-gate cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S22: "Investigate alerts with existing KB context and promote selected evidence". A marketer starts from an alert and window selected in the monitoring screen M1, investigates it with the existing knowledge base context, and promotes selected evidence into the knowledge base in the new screen M2. The old window page (promotion form) and the two alert pages (investigation form), kept by S20 until S22, are replaced by M2 once parity tests pass.

Requirement text: "Retire the legacy English-only form routes and views this screen replaces once parity tests pass." Already decided: protected-file and existing-test edits that the contract lists are allowed by the coordinator.

## S22-Q1 — Which English pages retire, and what do the old addresses do?

The ticket names the window page and the two alert pages. The saved investigation page and the promotion result page show the results of their forms.

- A: Retire all five pages. The five addresses stay and open the new screen. Old links from the inbox and bookmarks work.
- B: Retire the three form pages only. The two result pages stay in English. The marketer then goes from a Korean screen to an English result.
- C: Retire all five pages and give 404 for the old addresses. The inbox links need a change.

Recommendation: A.

###
