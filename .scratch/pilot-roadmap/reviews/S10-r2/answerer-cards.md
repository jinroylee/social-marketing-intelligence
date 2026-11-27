## S10-R2-Q1 — A post date that is stored as something other than text
Situation: Each shown post now carries the publication date of its own post. A stored date value is normally text such as "2025-01-01T00:00:00+00:00". A damaged or unusual value can be a number, a list or an object.
Requirement: "A null date stays null; it is never replaced with another date." (AC4 Separate dates)
Options:
  (a) A stored date that is not text is shown as no date (null); only text dates are shown.
  (b) Any stored value is shown as it is stored.
  (c) other: give the rule
Proposal: Implementor (a): a very long number cannot even be read by the database driver, and a non-text value is not a usable date.
Earlier decision: S10-R2-C1 instruction: the date is the stored value of the item's own post, otherwise null.
Checked facts:
  - smi_review/quality/sources.py:16-24 (the existing per-post date rule) returns the stored value without a type check.
