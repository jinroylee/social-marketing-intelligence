# S10 review round 3: claude votes

Two fresh blind voters for each candidate (claude-1 and claude-2; Agent tool, general-purpose, no inherited context). Each voter saw only its own candidate text (OUT/cand/C<n>.md), the staged inputs, REVIEW.md and harness/templates/voter.md. Every voter reproduced the claim itself (own_repro=true). Each vote is copied verbatim below from OUT/votes/C<n>-claude-<k>.md.

---

## C1 / claude-1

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

---

## C1 / claude-2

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

---

## C2 / claude-1

# Vote on C2 (voter claude-1)

**Vote:** REAL
**Severity:** MINOR (test gap / test drift; the product code is correct on every input I ran)
**Input:** real. The fixtures are in the tree (`multi_post_observation`, `candidate_with_support`). No synthetic row was needed for my reproduction.
**Decided list:** not the same as any item in OUT/inputs/S10-decided.md (the S10-R2-C2..C8 items and the known limits do not cover the tests for R111/R124/R125).

**Evidence.** I reproduced this myself at review head 10fd76ae (code a7c72cd), through the managed wrapper. The probes are pytest plugins in OUT/scratch-vote-C2-1/.
- (a) The R124/R125 check that "account items are null" is vacuous. `c2v1_log.py` prints the entries that `IngestedEvidence.read(..., published_at=True)` returns. It runs on `-k 'multi_post and (both_dated or second_not_returned)'`:
  ```
  C2V1 member d7e7...  entries=[('author_account', '2025-01-01T00:00:00+00:00'), ('author_account', '2026-06-06T00:00:00+00:00')]
  C2V1 member 4062...  entries=[('author_account', '2025-01-01T00:00:00+00:00'), ('author_account', None)]
  2 passed, 148 deselected
  ```
  No `handle` (account) entry is read. So `by_entity.get('multi-account', {'null'}) == {'null'}` (tests/test_workspace_inspector.py:1214) always takes its default value.
- In the mutant `c2v1_mutant.py`, a subject that has no `published_at` row borrows the observed text date of a sibling subject. With this mutant, `-k 'multi_post or published_at'` gives `10 passed, 140 deselected`. The S10 date tests therefore cannot detect the "also when a sibling subject of the same observation has one" clause of AC4 for a subject that has no date row.
- (b) The R111 helper `stored_published_at(db, observation_id)` (lines 927-930) has no `entity_id` filter. This is the observation-level rule that the contract replaced. In the mutant `c2v1_obsrule.py`, the reader date is "first observed text `published_at` of the derivation, any subject". The same selection gives `6 failed, 4 passed`. All 6 failures are `test_multi_post_observation_items_carry_their_own_post_published_at[*]`. Both `test_real_candidate_observed_items_carry_stored_published_at[frozen|current]` pass. So the R111 test does not check the contract text "its own subject", and only the R124-R126 test catches the superseded rule. This agrees with the candidate's statement that the subject binding of the posts is still covered.
- Requirement: contract R124 and R125 say "account items null". AC4 says "null when that subject has no such assertion, also when a sibling subject of the same observation has one". R111 says "equal to the stored value of its own subject".
- Why MINOR and not MAJOR: no wrong result is returned on any reachable input. The defect is that the tests can pass on wrong code (an account-subject item that borrows a date). REVIEW.md gives no higher severity for a test gap when the code is correct.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 / claude-2

# Vote C2 (claude-2)

Vote: REAL. Severity: MINOR (test gap; the product code is correct on every input I tried). own_repro: true.

Requirement: contract R124/R125 "account items null"; AC4 `observed.published_at` "null when that subject has no such assertion, also when a sibling subject of the same observation has one"; R111 "equal to the stored value of its own subject".

Evidence (probes in scratch-vote-C2-2/, run through dbtest_lock.sh --managed review, source_sha 10fd76ae):
- test_vote_c2.py::test_v_support_and_items, real code, on the R124/R125 fixture `multi_post_observation`:
  `V observed support [('post-a', 'author_account'), ('post-b', 'author_account')]`
  `V observed has_account_item False` / `V not_returned has_account_item False`
  So `by_entity.get('multi-account', {'null'}) == {'null'}` (tests/test_workspace_inspector.py:1214) always passes on its default; it checks nothing.
- Own mutant v2_mutant.py (different from L1's: a subject with no published_at assertion of any state takes the last observed sibling date), patched into `smi_ingestion.support.reader.subject_published_at`:
  `pytest -p v2_mutant tests/test_workspace_inspector.py -k 'multi_post or published_at'` -> `10 passed, 140 deselected`
  Mutant is live (same fixture + one synthetic support row on the account `handle` assertion):
  mutant: `A rule wrong 200 [('multi-account', 'handle', '2025-01-01T00:00:00+00:00'), ...]`
  real:   `A rule subject_published_at 200 [('multi-account', 'handle', None), ...]`
  The unit test test_subject_published_at_binds_... covers the rule itself, but no end-to-end test covers the reader wiring for a dateless subject next to a dated sibling.
- (b) R111 helper `stored_published_at(db, observation_id)` (lines 927-930) has no entity filter and orders by uuid `f.id`: on the multi-post observation it returned `2025-01-01T00:00:00+00:00` in my run (the hunter saw post-b's date), so it is an observation-level, order-dependent value. It is correct for the R111 fixtures only because they have one dated subject; it cannot detect a member-level/observation-level regression. Confirmed as claimed.

Input: the test fixtures are real (in the tree); the demonstration that a wrong rule yields a dated account item uses a synthetic support row. Either way this is a coverage gap with correct product code: MINOR.
Decided list: not the same as any item in S10-decided.md (R2-C2..C8, G2/M1/G16/G18 are unrelated).

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-1

# Vote on C3: voter claude-1

**Vote:** REAL
**Severity:** MINOR (synthetic input only)
**Own reproduction:** yes. Probe `OUT/scratch-vote-C3-1/test_vote_c3.py`, run through the managed review wrapper (`pytest -q -s -c pyproject.toml --rootdir .`). Result: 3 passed, output below.

## Evidence (my own run at source 10fd76ae, code head a7c72cda)
```
V1 selected ['post-a:author_account', 'post-b:author_account']
V1 author 4300 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00')]
V1 author 5000 503 {"api_version": 1, "kind": "error", ... "content_state": "source_free", ...
V2 control 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', '2026-06-06T00:00:00+00:00')]
V2 12345 200 governed [... ('post-b', 'published_at', None)]
V2 int4300 200 governed [... ('post-b', 'published_at', None)]
V2 int5000 503 {"api_version": 1, "kind": "error", ... "content_state": "source_free", ...
V3 unselected date 5000 200 governed [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', None)]
```
- What happens: the selected-entries query (`src/smi_ingestion/support/reader.py:295-299`) decodes `f.value` through the driver. A stored integer longer than Python's 4,300-digit limit raises there, and `_owner_fault` (`src/smi_review/workspace.py:150-155`) turns the error into 503 for the whole inspector read. post-a's values and every other member are lost. The new date query (`:332-339`, guarded by `jsonb_typeof`) does not fail (V3).
- Requirement it breaks: S10-G15 ("a stored item that cannot be read is returned as unreadable ... the rest of the result stays") and the intent of R126 / S10-R2-Q1 (a non-text stored `published_at` is shown as null and "nothing raises at the driver decode"). V2 is the R126 input on a date assertion that is itself selected. Fixture M2 ("one support row with a `published_at` assertion") and the current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`) make that support shape reachable.
- What does not break: the literal R126 row (post-b's date not selected) returns 200 (V3). The R126 tests pass correctly, but they do not cover the selected-date shape.

## Real or synthetic input
Synthetic. Only SQL can store a 5,000-digit JSON integer (the importers' `json.loads` refuses it). The support shape is real, but my probe made it by SQL too (V2 repoints the support row). Under REVIEW.md this makes the finding MINOR at most.

## Pre-existing
The unguarded decode of `f.value` was already at baseline 8761748 (`reader.py:209`), so V1 (a huge selected `author_account`) is PRE-EXISTING in the reader. The inspector route that exposes it (`smi_campaigns/reads.py`) is new in S10.

## Relation to the decided list
Same root class as the decided known issue S10-R2-C4 (tampered stored JSON read through a driver-decoding loader gives 503 for the whole read). The column is new (`field_assertions.value`, where C4 names `evidence_sets.manifest` and `executable_profile`), and so is the tie to the exact R126 input. That is new evidence for a new instance, not a re-report of the same item. I would record it as an extra instance of C4: MINOR, fix with the same `jsonb_typeof` / decode guard, or return the item as unreadable.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-2

# Vote on C3 (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input). own_repro: true.

Evidence (my own probe: OUT/scratch-vote-C3-2/test_vote_c3.py, run through dbtest_lock.sh --managed review at source_sha 10fd76ae; fixture = `multi_post_observation` (R124 setup); values set with SQL):
```
V support ['post-b', 'post-a']                       # R124 support rows cite author_account only
V sel-pub control 200 2 [('post-a','author_account','2025-01-01T00:00:00+00:00'), ('post-b','published_at','2026-06-06T00:00:00+00:00')]
V sel-pub 5    200 2 [... ('post-b','published_at',None)]
V sel-pub 4300 200 2 [... ('post-b','published_at',None)]
V sel-pub 4301 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read"}
V sel-pub 5000 503 {"code": "unavailable", ...}
V unsel-pub 5000 (R126) 200 2 [('post-a','author_account','2025-01-01T00:00:00+00:00'), ('post-b','author_account',None)]
V sel-author 5000 503 {"code": "unavailable", ...}
```
- Cause confirmed by reading: `reader.py:295-304` selects `f.value` and the driver decodes it (Python int-digit limit 4,300); only the new date query (`:332-339`) is guarded by `jsonb_typeof`. One unreadable selected value makes `IngestedEvidence.read` raise, so the whole inspector read is 503 and every other member's values are lost. This is contrary to S10-G15 ("the rest of the result stays").
- R126 taken literally ("As R124", where the support rows cite `author_account`) passes. My `unsel-pub 5000` line shows this. So the defect is not a literal R126 failure. It is the same R126 input on a support row that cites the `published_at` assertion. That row shape is real (fixture M2; the current-mode fallback `comparison.py:102-105` takes `assertion_ids[0]`), but my probe made it with SQL.
- Real or synthetic: synthetic. Only SQL can store an integer with more than 4,300 digits. The importers' `json.loads` refuses it. REVIEW.md: synthetic input is MINOR at most.
- PRE-EXISTING: the unguarded `f.value` decode is at baseline 8761748 (`reader.py:209`). The S10 inspector route that turns it into a whole-read 503 is new.
- Decided-list relation: it is in the same class as S10-R2-C3 (a deep observed value gives 503 through the same reader) and S10-R2-C4 (tampered stored JSON through driver-decoding loaders gives 503), but it is not identical to either. C3 is about recursion depth in `_json_value`. C4 names `evidence_sets.manifest` and `executable_profile`. This is a different column (`field_assertions.value`) and a different mechanism (the driver decodes a huge integer). The new evidence is small: the input is the R126 input. I recommend recording it with the S10-R2-C3/C4 known issues and not as a separate correction.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 / claude-1

# Vote on C4 (voter claude-1)

Vote: PRODUCT DECISION
Severity (if judged REAL): MINOR

Evidence:
- My probe is OUT/scratch-vote-C4-1/test_vote_c4.py. It does not use SQL tamper. It writes post-a's `published_at` through `CanonicalWriter` (the `multi_post_observation` fixture with `POST_A_DATE` = `'2025-01-01T00:00:00+00:00 ' + 'z'*4000`, 4,026 code points) and reads the inspector at the review head (run review-20261127160109-54173). Literal output:
  `STATUS 200 governed`
  `ITEM post-b author_account published_at_len 25 value_len dict truncated_fields None`
  `ITEM post-a author_account published_at_len 4026 value_len dict truncated_fields None`
  So the behaviour reproduces: the text is not cut at 2,000 and the item has no `truncated_fields`.
- Code: `src/smi_review/workspace.py` `_text_key` exempts every key that ends in `_at`, by key/path only, not by content.
- Reading A (as implemented, NOT REAL): the contract Definitions say "The rule depends on the path", and they exempt a "date". `docs/local-review.md` says "dates are never cut". AC4 makes `published_at` "the stored value". S10-R2-Q1 (binding) shows any stored text as the date. If the date were cut, the API would return a date that differs from the stored one. That is the defect class of S10-R2-C2 for links, whose agreed fix is null, not a cut. So `published_at` is a date path, and it is exempt whatever its text is.
- Reading B (REAL): the parenthetical exempts only a JSON string that *is* a date. S10-G13 (binding) says "Results are byte-bounded: each text value is cut at a fixed excerpt length". A 4,026-character non-date string is source text, so it must be cut and listed in `truncated_fields`, or it must be given as null.
- The spec, the contract and the constraints do not say which reading applies to non-date text in a date key. S10-R2-Q1 settles only text versus non-text, not length or format. The owner must decide.
- Real or synthetic: real but rare. The writer path is reachable through the registered `fixture-json` adapter (`src/smi_ingestion/adapters/registry.py:32`; `json_fixture.py:53` stores `post.get("published_at")` without a check) and through `html_fixture.py:73`. Both are synthetic-evidence imports, and the inspector shows them only with `?synthetic=true`. The non-synthetic adapters normalize the time. The harm is bounded: the client renders the text as text, and S10-M1 (decided) is the fallback above 1 MiB. If REAL, the severity is MINOR.
- Decided list: this is not a duplicate. S10-M1 is about the 1 MiB limit, and S10-R2-C2 is about cut links. No decided item covers an uncut date key.

{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C4 / claude-2

# Vote on C4 (voter claude-2)

Vote: NOT REAL. Severity: MINOR (if the owner reads it otherwise, it is still MINOR at most because the input is synthetic only).

Evidence (my own reproduction at the review head 10fd76a / code a7c72cd, probe `OUT/scratch-vote-C4-2/probe_c4.py`, run through dbtest_lock.sh --managed review):
```
UNIT 2500 2000 ['caption_like']
.N 2001 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 2001, None)]
.N 5000 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 5000, None)]
.N 600000 200 [('post-a', 'author_account', 25, None), ('post-b', 'author_account', 600000, None)]
4 passed in 2.58s
```
(tuples are subject, field, len(published_at), truncated_fields). The behaviour is as the candidate says: `_text_key` (`src/smi_review/workspace.py:39-42`) exempts every `*_at` key, so a long stored `published_at` text comes back uncut, with no `truncated_fields`.

Why this is not a defect:
- Contract Definitions, Excerpt bound: the cut applies to a "JSON string that is not an ID, code, enum value or date", and "The rule depends on the path, not only on the key". AC4 names the key itself as a date: items carry "the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and `derived_at`". So the `published_at` path is a date path and is exempt by the contract.
- AC4 and S10-R2-Q1 (a binding constraint) define that date as the stored text value, with no date-format check; only non-text gives null. The contract therefore accepts any stored text as the date. Cutting it would also change the shown date, which the "Separate dates" rule (a date is never replaced) works against.
- `docs/local-review.md:521` says the same: "Identities, codes, enum values and dates are never cut".
- The byte-bound purpose of S10-G13 still holds: a response over 1 MiB after the cut gives `response_too_large`, which is the decided known limit S10-M1. The 600,000-character case stays under 1 MiB and returns 200; a larger one hits M1.
- A different reading ("a non-date text inside a date key is source text and must be cut") is possible, but the contract wording above settles it. If the owner wants that reading, it is a contract change, not a code defect.

Input: synthetic only. The probe used SQL tamper. The only write path without a check is the synthetic fixture adapters (`json_fixture.py:53`, `html_fixture.py:73`), shown only with `?synthetic=true`; the real adapters check or normalize the time. Per REVIEW.md this is MINOR at most.

Decided list: not the same as a decided item. It is close to S10-M1 (an oversize response is the known limit) and is the same pattern as S10-R2-C2 (a long stored reference), but neither covers the `published_at` exemption, so there is no duplicate to cite.

{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C5 / claude-1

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

---

## C5 / claude-2

# Vote C5 (voter claude-2)

Vote: NOT REAL
Severity (if it were real): MINOR
Input: real (documented publish path via test helper `multi_post_observation`). Not the same as any item in S10-decided.md (R2-C8 is a different AGENTS.md sentence).

## Evidence
Own probe `OUT/scratch-vote-C5-2/test_vote_c5.py` (through dbtest_lock.sh --managed review), literal output:
```
all [('caption', 'post-a'), ('published_at', 'post-b'), ('handle', 'multi-account'), ('published_at', 'post-a'), ('author_account', 'post-b'), ('author_account', 'post-a'), ('caption', 'post-b')]
selected ('1edf88ef-52b6-4a51-950b-2445858903e2',)
on  [('1edf88ef-52b6-4a51-950b-2445858903e2', 'caption', '2025-01-01T00:00:00+00:00')]
off [('1edf88ef-52b6-4a51-950b-2445858903e2', 'caption', '<absent>')]
```
So the mechanics are as claimed: the date comes from a `published_at` assertion that is not in `assertion_ids`. But no doc says that this cannot happen, so there is no drift:
- Contract AC4 requires this source: "the stored value of the item's subject's `published_at` field assertion with `state: "observed"` in the member's derivation". It does not say "selected" (the candidate agrees).
- The same `read` docstring (reader.py:250-255), right after the summary line, says: "each returned assertion entry ... also carries `published_at`: the date of that entry's own subject in the nominated derivation, by `subject_published_at`". That is the subject-level, derivation-wide read that the code does.
- support/AGENTS.md:25 says the same: the date is "the common observed text value of that subject's `published_at` assertions", added "by its `subject_id`". docs/local-review.md:527 says "the stored text value of that subject's `published_at` field assertions ... in the member's derivation".
- "Read only exact selected IDs" / "Read pinned IDs" / docs/evidence-sets.md "by exact IDs" are about which entries the read returns and validates. The returned entries are still exactly the selected IDs (output `on` has one entry, the selected caption). The date is an attribute of that entry's subject. It is not an extra returned entry and it does not replace a selected value.
- REVIEW.md doc drift = "state behaviour the code no longer has". None of the cited sentences states that the date comes only from selected assertions. A wording that is clearer is possible, but that is polish, not a misstatement.

{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```
