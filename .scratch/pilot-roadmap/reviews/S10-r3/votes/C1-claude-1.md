# Vote on C1 (voter claude-1)

Vote: REAL
Severity: MINOR (behaviour divergence reproduces only on synthetic input; the AGENTS.md sentence is doc drift)
Own reproduction: yes (OUT/scratch-vote-C1-1/probe.py, managed wrapper, source_sha 10fd76ae929e)

Evidence:
- Expected: S10-r2-accepted.md SERIES RULE: "bind the date to the item's own subject with one shared rule (the repository
  already has one: `smi_review.quality.sources.published_at(member, subject_id)` ...); do not add one more derivation-level variant."
  `src/smi_ingestion/support/AGENTS.md:25` (new in range): "`subject_published_at(...)` in `dates.py` is the one rule for the source
  publication date of a subject ... else `None` (none, differing or non-text values ...)".
- Actual: `dates.py:9-22` (new) is text-only; `smi_review/quality/sources.py:16-24` (still used by `answer_findings` :45 and
  `query_sources` :70/:73) and `smi_knowledge/graph/store.py:156-161` `_support` (baseline code) return any value. Git grep: no
  caller of `subject_published_at` outside `smi_ingestion/support`; the other two rules do not call it.
- Own probe output (literal):
  text ingestion.subject_published_at= '2025-01-01T00:00:00+00:00' | quality.sources.published_at= '2025-01-01T00:00:00+00:00' | graph._support.source_published_at= '2025-01-01T00:00:00+00:00'
  int ingestion.subject_published_at= None | quality.sources.published_at= 12345 | graph._support.source_published_at= 12345
  obj ingestion.subject_published_at= None | quality.sources.published_at= {'d': '2025'} | graph._support.source_published_at= {'d': '2025'}
- So the repository has three subject-date rules that disagree on non-text values; the AGENTS.md "the one rule" sentence is false
  for the repository, and the correction added a variant contrary to the series rule wording (the text-only behaviour itself is
  required by constraint S10-R2-Q1 for the shown date, so the defect is the duplicate/drift, not the new rule's result).
- Real or synthetic: synthetic for the value divergence. Installed mappers write text dates (e.g. bright_data `_published_at`
  returns `str | None`); a non-text observed `published_at` needs a tampered row. The doc-drift part does not depend on input.
- Not a decided item: S10-decided.md lists no subject-date/rule-duplication issue (C2-C8 are links, nesting, tampered JSON,
  client bounds, unused code, owner fault mapping, api AGENTS.md envelope). New finding, not a re-report.
- Selection difference (quality reads selected member assertions vs inspector reading all derivation assertions): not probed by me.
- Possible alternative reading considered: "the one rule" scoped to the ingestion support module only. Rejected: the series rule
  asked for one shared repository rule, and the sentence carries no scope qualifier.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
