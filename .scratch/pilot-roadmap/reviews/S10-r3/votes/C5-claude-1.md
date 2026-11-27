# Vote C5 (voter claude-1)

Vote: NOT REAL
Severity (if counted): MINOR
Input: real (documented `KnowledgePublications.publish` + `IngestedEvidence.read(..., published_at=True)` path). Not a decided item in S10-decided.md.

Evidence (≤25 lines):
- Own repro (OUT/scratch-vote-C5-1/test_vote_c5.py, through dbtest_lock.sh --managed review, source 10fd76a), with a reference that selects only post-a's caption:
  `[c5] selected ('c406c310-...',) post-a published_at assertion ids ['a8a63cfe-...']`
  `[c5] returned [('c406c310-...', 'caption', '2025-01-01T00:00:00+00:00')]`
  `[c5] date assertion in selection: False`
  So the behaviour is as described: the date comes from an unselected `published_at` assertion of the same subject in the nominated derivation.
- But the docs that describe this keyword already state that behaviour, so they do not misstate it:
  - reader.py:250-255 (same docstring): "each returned assertion entry ... also carries `published_at`: the date of that entry's own subject in the nominated derivation, by `subject_published_at`". This says derivation-wide by subject, not "from the selected IDs".
  - support/AGENTS.md:25: `subject_published_at` is "the common observed text value of that subject's `published_at` assertions"; `read(..., published_at=True)` "adds that date to each returned assertion entry by its `subject_id`".
  - docs/local-review.md:527: "the date of the item's own subject ... in the member's derivation".
  - Contract AC4 (S10-contract.md:72) requires exactly this ("the item's subject's `published_at` field assertion ... in the member's derivation"); the candidate agrees the behaviour is allowed.
- The cited general sentences remain true: "Read only exact selected IDs" / "Read pinned IDs" / "reads ... by exact IDs" / "validates the explicit `SupportReference` membership" describe how support is selected and validated. My repro shows read still returns only the selected assertion entries (one entry, the caption), and still raises `invalid_support_reference` on a wrong membership. No unselected assertion entry, ID, locator or field is returned; only a per-subject date attribute that the keyword docs define.
- docs/evidence-sets.md does not mention the keyword at all; an omission there is a doc-completeness wish, not a statement of behaviour the code no longer has (REVIEW.md "state behaviour the code no longer has").
- At most a wording tension between a one-line summary and the paragraph directly below it; that does not meet "doc drift that misstates behaviour".

{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
