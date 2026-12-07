# S12 review round 1 cards. Decide each. Short rules in ASD-STE100.

## S12-R1-C2 — Does a successful discovery-admission retry (R7) claim its request ID?
Facts: contract AC2 says one request ID names one command in the workspace, and it names R7. R7 admits discovery for one saved shortlist. Its stored row is keyed by the shortlist and has no request-ID column. The contract says no table is added or changed. In every state other than `not_recorded`, R7 changes nothing. Today: R7 with ID X succeeds, then R1 (create campaign) with the same X also succeeds.
(a) R7 is exempt: it records no request ID. Say so in AC2. A reused ID is refused only against commands that save a request record.
(b) Store the R7 request ID (a schema change) and refuse its reuse by other commands.
Proposal: (a). The ID only protects commands that create records.

## S12-R1-C3 — A governed read removes expired source text
Facts: AC5 says "The read writes nothing and performs no assessment". The installed retention design removes expired or withdrawn bodies and saved reasons on public reads (documented in docs/campaigns.md; the S10 inspector read does the same). So a GET of the new comparison or shortlist read after expiry updates rows in the campaign, knowledge and ingestion tables. Row counts stay the same.
(a) State in AC5: "writes nothing" means no new row and no assessment. The installed removal of expired or withdrawn content on reads is allowed and stays.
(b) Remove the removal from the S12 reads. Expired content then stays until another step removes it; no such step exists in S12.
Proposal: (a). Retention must act, and the behaviour is old and documented.

## S12-R1-C8 — The shortlist read cannot open a valid large shortlist
Facts: a brief with 50 criteria of 500-code-point labels and 16 selected creators gives HTTP 500 `response_too_large` on the shortlist read, because each selected item repeats every criterion label with its judgment. The comparison read already sends the criteria one time at the top and pages the candidates (at most 23 a page).
(a) The shortlist read does the same: criteria one time at the top, each judgment refers by criterion ID, and the selected items come in pages (1 to 23, default 20, rank order), so each page stays at or below 1 MiB.
(b) Keep one page, send criteria one time, and drop the support ID lists from the judgments.
Proposal: (a). It reuses the rule you already chose for the comparison (S12-G2).

## S12-R1-C67 — Two old-code issues that the new reads expose (both MINOR)
Facts: (1) a tampered stored value of 5,000 digits makes the interpretation read answer 503 instead of "unreadable" (synthetic input only). (2) A publication date with a very long fraction is cut by the exact brief read. Both root causes are older than this ticket, but the new reads are the ones that promise the right behaviour.
(a) Fix both in this ticket.
(b) Record both as known issues.
Proposal: (a). Both are small.
