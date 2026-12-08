# S12 parity cards. Decide each. Short rules in ASD-STE100.
Context: ticket S12 retired the old campaign pages. Its contract says retirement happens only after parity: the new screens show the same fields and actions. Three old facts have no read in the new design.

## S12-P1 — The default catalog on the new-campaign form
Facts: the old form filled the configured default catalog (else the first one), offered the catalog choices, and showed setup guidance when there was none. The new form starts empty.
(a) A new small read gives the default catalog and the catalog IDs; the form fills the default and shows the setup text when there is none.
(b) Add the default to an existing index read; this changes one more old test that you have not approved.
(c) Add it to the startup (bootstrap) read.
Proposal: (a).

## S12-P2 — The list of comparisons of a campaign
Facts: the old campaign page listed every comparison with a link. The new screens have no list; a comparison is reachable only right after it is made, or from a shortlist.
(a) A new paged read of a campaign's comparisons, newest first, linked from the campaign screen.
(b) Drop the list on purpose and record it.
Proposal: (a).

## S12-P3 — The history of ranking assessments
Facts: the old page listed every ranking assessment (status, reason, configuration, cost link, saved result). A failed or running assessment with no saved shortlist is now visible nowhere.
(a) Add them to the new read of S12-P2 as a second list, capped, with a count and a "truncated" flag.
(b) A separate read.
(c) Drop on purpose and record it.
Proposal: (a).
