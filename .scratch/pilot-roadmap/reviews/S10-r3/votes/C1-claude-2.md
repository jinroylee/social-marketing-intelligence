# Vote on C1 (voter: claude-2)

**Vote:** REAL
**Severity:** MINOR (the behaviour differs only on synthetic input)
**own_repro:** true

## Evidence

- Requirement: `OUT/inputs/S10-r2-accepted.md:7` SERIES RULE says "bind the date to the item's own subject with one shared rule (the repository already has one: `smi_review.quality.sources.published_at(member, subject_id)` ...); do not add one more derivation-level variant." `src/smi_ingestion/support/AGENTS.md:25` says `subject_published_at` "is the one rule for the source publication date of a subject".
- Code at the review head: `src/smi_ingestion/support/dates.py:9-22` is new in the range (it is not in 8761748). The reader uses only this rule (`reader.py:20,:339`). `smi_review/quality/sources.py:16-24` (used at :45, :70, :73) and `smi_knowledge/graph/store.py:156-161` `_support` (used at :171, :199, :209, :238, :245) stay in place and do not call it. So the repository has three derivations of the same subject date, not one. The new rule also has a different contract: text-only (S10-R2-Q1), where the other two return any stored value.
- My probe (`OUT/scratch-vote-C1-2/probe.py`, run through the managed wrapper, source_sha 10fd76ae, run review-20261127160025-50283). Literal output:
  ```
  text dates.subject_published_at= '2025-01-01T00:00:00Z' | quality.published_at= '2025-01-01T00:00:00Z' | graph._support= '2025-01-01T00:00:00Z'
  int dates.subject_published_at= None | quality.published_at= 12345 | graph._support= 12345
  obj dates.subject_published_at= None | quality.published_at= {'d': 1} | graph._support= {'d': 1}
  null dates.subject_published_at= None | quality.published_at= None | graph._support= None
  ```
  So the same stored date gives null in the S10 inspector and the raw value in quality/answer sources and graph support.
- Real or synthetic: synthetic. The installed mappers write text dates (I checked the candidate's citations, for example `bright_data.py` `_published_at -> str | None`). A non-text value needs a damaged row. On real (text) input, all three rules agree, also on subject binding and on differing values (they give null). REVIEW.md: synthetic only means MINOR at most.
- Why it is REAL and not only a style point: the SERIES RULE asked for one shared rule. The correction added a new rule and did not make the existing ones call it (or the reverse). The AGENTS.md sentence is a durable invariant that is not true of the repository, so a later change can trust it and miss the other two rules. The text-only contract (S10-R2-Q1) gives a reason why the new rule is stricter. But that does not stop the other rules from delegating to it, and it does not make "the one rule" accurate.
- Not a PRODUCT DECISION: the accepted SERIES RULE settles the intent ("one shared rule").
- Decided list: not a duplicate. S10-decided.md (G2, M1, G16, G18, R2-C2..C8) has no item about the date rule's uniqueness or its non-text divergence. S10-R2-C1 is the parent finding that this correction fixes; C1 is about how the fix was done, which is new evidence.
- Fix (not binding): make `quality.sources.published_at` and `graph.store._support` call `subject_published_at` (this also brings S10-R2-Q1 to those paths). Or change the AGENTS.md sentence to name the other rules and say how they differ.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
