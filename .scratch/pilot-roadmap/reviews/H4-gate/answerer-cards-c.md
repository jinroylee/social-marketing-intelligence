## H4-R0-1 — How wide the generated inputs are
Situation: The gap check found rare characters where the code's result differs from what the catalog row names, or where the row does not say: CJK symbols that turn into Latin letters, emoji that turn into letters, invisible format and control characters, empty values in lists. Covers gaps G2, G3, G4, G5, G6, G7, G11.
Requirement: "One strategy for each applicable required row of catalog class C1, C2 and C3." (H4 spec, requirement 2)
Options:
  (a) Each strategy keeps to the class that its row names (for example printable ASCII, emoji without a letter form, Python whitespace) and the row states that limit; each rare character found gets one fixed-example row with the value the code gives now.
  (b) Wide alphabets; the tests pin whatever the code does for every character.
  (c) Wide alphabets; every difference is a product defect (known limit).
Proposal: coordinator (a): small library, stable tests, and the rare cases stay visible as fixed rows.
Earlier decision: H4-Q4 (found defects become known limits, no fix in H4).

## H4-R0-2 — Five results that may be product defects
Situation: (1) Adding text that starts with an accent mark to a search term matches more values, not fewer. (2) Excluding one word can turn a two-word alias into a new search term. (3) One configuration file gives a record limit of 100 to one code path and 10 to another. (4) A path check returns empty text, not False, for an empty path; both mean "refused". (5) The path check accepts case and accent-form variants that are the same file on a Mac disk.
Requirement: "adding a constraint never adds results" (catalog C2 row 3); "Partial configuration ...: the bound is not widened" (C2 row 5).
Options:
  (a) 1, 2, 3 and 5 are defects: known limits with backlog lines, and the generated tests exclude those inputs and say so; 4 is not a defect (the test checks "refused", not the exact False).
  (b) All five are defects.
  (c) other: give the list
Earlier decision: H4-Q4.
Checked facts:
  - contains('café','cafe') is False and contains('café','cafe' + U+0301) is True (smi_ingestion.retrieval.terms).
  - The default record limits are 100 (smi_ingestion/contracts.py:136) and 10 for the route (smi_tasks/contracts.py:25); settings.py:280-291 builds both.
  - tools.h1.git_inputs._path('') returns ''.
