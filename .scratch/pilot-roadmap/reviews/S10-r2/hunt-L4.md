# S10 round 2 — hunt L4 (contracts and drift)

Review head: code head `88dc5235a2a9` (in pinned coord head `e081f29`). Ticket base `8761748`.
Result: 3 candidates, all MINOR. No BLOCKER, no MAJOR.

## S10-R2-L4-1 — `candidate_body_unreadable` is a documented and client-mapped code that no response carries (MINOR)

- Class tag: registry-drift (C5.1) with doc-drift (C4.2). Severity: MINOR. Input: REAL (static; every stored body gives the same result).
- Location:
  - `src/smi_campaigns/reads.py:39` defines `CANDIDATE_BODY_UNREADABLE`; nothing references it.
  - `src/smi_campaigns/reads.py:339-340` gives only `body_state = 'unreadable'` for an unreadable body.
  - `src/smi_review/static/client/workspace.mjs:39` (`CODE_TEXT.candidate_body_unreadable`) and `catalogs.mjs:98`, `:217` (`inspector.code.candidate_body_unreadable`, EN and KO) are a consumer entry with no emitter.
  - `docs/local-review.md:531` states "`unreadable` (`candidate_body_unreadable`)".
- Expected: contract AC4 `body_state` ("`unreadable` (stored body cannot be read; code `candidate_body_unreadable`)"), AC9 Member reasons ("The unreadable codes are `campaign_brief_unreadable`, `candidate_body_unreadable` and `candidate_identity_unreadable`") and R96 ("Each unreadable code and the exclusion code emitted by its owner → the client shows its own catalog text"). The two other unreadable codes are emitted as `unreadable` values (`human.unreadable`, `selection.unreadable`, index and detail items).
- Actual: no S10 response holds the string `candidate_body_unreadable`. The body case is signalled only by `body_state: "unreadable"`, which the client maps through `BODY_TEXT.unreadable` (`inspector.body.unreadable`). The `inspector.code.candidate_body_unreadable` text can never be shown. The doc test `tests/test_workspace_inspector.py:907` only asserts that the string is present in `docs/local-review.md`, so it passes with no emitter.
- Reproduction:
  - `git grep -n "candidate_body_unreadable\|CANDIDATE_BODY_UNREADABLE" -- src tests docs` gives only: `docs/local-review.md:531`, `src/smi_campaigns/reads.py:39` (the definition), `catalogs.mjs:98`, `catalogs.mjs:217`, `workspace.mjs:39`, `tests/test_workspace_inspector.py:907`.
  - Probe `work-L4/probe_codes.py` (managed run `review-20261126221042-23500`) output: `CANDIDATE_BODY_UNREADABLE references in reads.py: 1` and `literal 'candidate_body_unreadable' occurrences in reads.py: 1`.
- All instances: this one code. The exclusion code and the other two unreadable codes have emitters.
- Note: no wrong value reaches a user; the drift is between the code list (docs, contract, client map) and the emitter.

## S10-R2-L4-2 — `_owner_fault` maps every owner code that ends in `not_found` to 404 `not_found` (MINOR, SYNTHETIC)

- Class tag: registry-drift (C5.2, unknown code at the consumer). Severity: MINOR. Input: SYNTHETIC (needs a support row whose observation, derivation, dataset member or interpretation no longer resolves; no documented path deletes these rows).
- Location: `src/smi_review/workspace.py:150-151` (`if error.code.endswith('not_found')`).
- Expected: contract AC4 Errors: "A missing or foreign-workspace candidate gives 404 `not_found`." Other owner failures are not a missing selection; the fallback of `_owner_fault` for them is 503 `unavailable` with retry kind `same-read`.
- Actual: the suffix match also turns the internal integrity codes of the composed owner reads into 404: `ingested_support_not_found` (`support/reader.py:212`), `evidence_set_member_not_found` (`evidence_sets/reader.py:104`), `evidence_set_not_found` (`:79`), `knowledge_interpretation_not_found` (`queries/store.py:238`), `knowledge_query_member_not_found` (`:213`) and `knowledge_query_result_not_found` (`:205`). For an existing candidate the client then shows `inspector.notFound` ("This evidence selection was not found") and, per `workspace.mjs:255-256`, replaces a `stale` view with not-found.
- Reproduction: `work-L4/probe_codes.py` through the managed wrapper, literal output:
  ```
  comparison_candidate_not_found -> 404 not_found
  ingested_support_not_found -> 404 not_found
  evidence_set_member_not_found -> 404 not_found
  knowledge_interpretation_not_found -> 404 not_found
  knowledge_query_member_not_found -> 404 not_found
  evidence_set_not_found -> 404 not_found
  invalid_interpretation_selection -> 503 unavailable
  ```
- All instances: the one suffix rule; the six owner codes above reach it from `read_candidate_evidence`. `campaign_not_found` and `comparison_candidate_not_found` are the two intended codes.
- Limit of this evidence: I did not build a database state that raises these codes through HTTP; the probe shows the mapping only.

## S10-R2-L4-3 — `src/smi_review/api/AGENTS.md` says a withheld envelope carries only `selection` and `reason`; the code also returns `availability`, `members` and `exclusion` (MINOR, low confidence)

- Class tag: doc-drift (C4.1). Severity: MINOR. Input: REAL (R40 and R47 inputs).
- Location: `src/smi_review/api/AGENTS.md`, S10 paragraph ("a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason` (`restricted` or `unavailable`)") against `src/smi_campaigns/reads.py:303` (`exclusion=SYNTHETIC_EVIDENCE_EXCLUDED`) and `:322` (`availability='unavailable', members=members`).
- Expected: contract AC7 Withheld envelope lists `availability` and `members` (every member blocked) and `exclusion` (synthetic) as keys of the withheld `data`; `docs/local-review.md:534` states the same.
- Actual: the AGENTS.md sentence states "only" the two keys. It is the sentence that AC14 prescribes, so the contract disagrees with itself (AC14 against AC7); the code follows AC7.
- Reproduction: `git grep -n "carries only" -- src/smi_review/api/AGENTS.md` gives the sentence; `git grep -n "_withheld(candidate_id" -- src/smi_campaigns/reads.py` gives lines 303, 305 and 322 with the extra fields. Tests R40/R47 (`tests/test_workspace_inspector.py`, in the 4783-pass run) assert the extra keys.
- Why low confidence: the wording is contract-mandated (AC14). Treat it as a QUESTION if the owner wants the AC14 sentence kept verbatim.

## Checked and not reported

- `docs/data-model.md` says 86 installed tables; the SQL has 90 `CREATE TABLE` names. The 4 undocumented tables (`knowledge_query_pages`, `runtime_component_states`, `runtime_instances`, `runtime_maintenance_runs`) are PRE-EXISTING (base: 89 in SQL, 85 in the doc). S10 added its one table to both.
- Contract AC6 and R6 name the key `inspector.body.truncated`; the code and AC9 use `inspector.body.withheld_truncated`. This is a contract wording inconsistency, not a code defect.
- Member reasons, body states, view states, availability values, `source_mode` values, the observed `state` names (schema CHECK `observed, not_returned, unavailable, removed`), judgment states (`comparison.py` emits only `satisfied`, `not_satisfied_on_evidence`, `unknown`) and the withheld reasons agree between emitters, client maps, catalogs (EN/KO) and `docs/local-review.md`.
- `KnowledgeQueries.validity`, now read before the ingestion validity (round 1 C3), raises no `synthetic_evidence_excluded`, so moving it outside the `try` did not lose a withheld outcome.
- AC14 statements for `docs/architecture.md`, `docs/campaigns.md`, the ERD and the seven AGENTS.md files are present; R121 phrases are absent.

## Probes run

1. `git diff a44155c19661 88dc5235a2a9` and `git diff 8761748 88dc5235a2a9` for `src/smi_campaigns/reads.py`, `src/smi_ingestion`, `src/smi_knowledge/queries/store.py`, `src/smi_campaigns/store.py`, `src/smi_review` (workspace, contracts, router, app, views, preferences, client modules), docs and AGENTS.md (read in full or as diff).
2. `git grep` for each code literal: `candidate_body_unreadable`, `source_policy_denied`, `superseded_review_required`, `source_policy_unreadable`, `inspector.body.*truncated`, `database_unavailable`, `allowed_actions` names, `_not_found'` in the three owner readers, judgment and field-assertion state names.
3. Table count: `CREATE TABLE` names in `src/**/*.sql` at base and head against the dictionary rows of `docs/data-model.md` (`work-L4/sql-tables.txt`, `work-L4/doc-tables.txt`).
4. `work-L4/probe_codes.py` through the managed wrapper (run `review-20261126221042-23500`, exit 0): `_owner_fault` mapping and the reference count of `CANDIDATE_BODY_UNREADABLE`.

Not done: no HTTP or database reproduction, no client (node) test run, and no line-by-line check of the test files for rows R1–R123; this hunt covered the code lists, public shapes and docs of the lens.
