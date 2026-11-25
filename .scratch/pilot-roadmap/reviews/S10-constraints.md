# S10 constraints (neutral; binding decisions of the plan gate)

- S10-L: Run S10 in the full lane.
- S10-Q1: A selection that the inspector opens is one comparison candidate, for frozen and for current-knowledge comparisons, and the client treats the selection id as an opaque value.
- S10-Q2: Retire only the old home page; the old campaign, comparison and shortlist pages stay unchanged.
- S10-Q3: Save one locale preference for each local actor through one new table and one command, and let a locale in the URL override it for that page only.
- S10-Q4: The campaign detail shows only source-free parts, and governed content is reachable only through the inspector.
- S10-Q5: Each owner returns an opaque digest of the current content-free state of the exact inputs as the frontier, the checked time is the owner's database time, and no table is added for the frontier.
- S10-Q6: The index accepts a limit from 1 to 100 with a default of 25 and pages with an opaque cursor over created time and id.
- S10-Q7: One inspector read returns at most 100 members with the exact total and a truncated flag.
- S10-Q8: The index also returns source-free counts of datasets and catalogs.
- S10-Q8b: The screen shows the "Load your evidence first" guidance when the dataset count or the catalog count is zero (this replaces the "when both are zero" wording of S10-Q8).
