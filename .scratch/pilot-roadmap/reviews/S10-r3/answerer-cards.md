## S10-R3-Q1 — A very long text stored as a post's publication date
Situation: Text that the review screens show is cut at 2,000 characters in the detail and inspector views; dates, IDs and codes are never cut. A post's date is shown when its stored value is text (S10-R2-Q1). A damaged row, or the test-data (synthetic) importers, can store any text as a date, for example 9,000 characters. Today that text is shown in full and is not marked as cut.
Requirement: "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads" (contract, Excerpt bound)
Options:
  (a) Keep today's rule: a text in a date key is a date and is never cut; the 1 MiB response limit (known limit S10-M1) stays the only bound. No change.
  (b) A date text longer than 2,000 characters is shown as no date (null) and is not marked as cut; dates stay "never cut".
  (c) A date text longer than 2,000 characters is cut to 2,000 and marked as cut, like other text.
  (d) other: give the rule
Proposal: Validator and one voter: product decision; the Validator gives instructions for (b) and (c). The other voter: not a defect (option a). Round 3 is the last round, so a change chosen here becomes a recorded known issue for a later ticket, not a correction now.
Earlier decision: S10-R2-Q1: a shown post's date is its stored value only when that value is text; any other value is shown as null. S10-R2-C2 (known issue): an over-long source link becomes null, not cut.
Checked facts:
  - src/smi_review/workspace.py:41 never cuts a key that ends in `_at`.
  - The installed real importers check or normalize the date; the synthetic importer stores it as given (src/smi_ingestion/adapters/json_fixture.py:53).
  - Other `*_at` values on these screens are database timestamps, not stored text.
