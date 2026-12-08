# S12 parity Answerer decisions

## S12-P1
DECISION: (a).
RULE: A new small read returns the default catalog (the configured default, else the first one) and the catalog IDs, and the new-campaign form fills the default, offers the other catalogs, and shows the setup guidance when no catalog exists.
WHY: Parity with the old form, and no old test or shared read changes.

## S12-P2
DECISION: (a).
RULE: A new paged read lists the comparisons of a campaign, newest first, with a link to each and the same page sizes as the other history reads (1 to 50, default 20), and the campaign screen links to it.
WHY: Parity: a person must be able to find every comparison again.

## S12-P3
DECISION: (a).
RULE: The S12-P2 read also lists the 20 newest ranking assessments, newest first, each with its status, reason, configuration, cost link and saved result, plus a count of all assessments and a "truncated" flag when it lists fewer.
WHY: Failed and running assessments become visible again; the same cap pattern as the other reads, and paging is easy to add later.
