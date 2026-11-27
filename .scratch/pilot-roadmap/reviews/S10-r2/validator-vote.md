# S10 review round 2 — Validator vote (blind third voter)

role: validator · generation: 7adb3178cf924717b7664e3fce5e580b · dispatch_id: S10-r2-validate
Source: managed validator worktree at pinned `e081f2949d5caa8818834ded06928eaac106ff09` (product files = review head `88dc5235a2a9`).
Inputs read: candidates.md, cand/C1-C8, inputs/* (spec, contract, constraints, decided, summaries, r1-accepted, check record, suite log), harness REVIEW.md and templates/voter.md. Not opened: any vote, hunt, plan-gate, result or probe file next to candidates.md, or any isolated path.

Own probes (written outside the worktree, in the session scratchpad):
- `probe/test_validator_probe.py`, run `validator-20261127105636-5130`: `dbtest_lock.sh --managed validator -- env PYTHONPATH=tests VPROBE_OUT=<probe> uv run --locked pytest -c pyproject.toml -p conftest <probe>/test_validator_probe.py -q -s -p no:cacheprovider` → `7 passed` (the probes print; they do not assert).
- `probe/test_validator_probe2.py` (which fields the fixture support rows cite), same wrapper → `2 passed`.
- `node probe/c5_client.mjs <tree>/src/smi_review/static/client/api.mjs probe/c5_bodies.json` (real `createApi`, fed with the real detail responses).

Check record note (not a finding): `inputs/S10-r1-fix-check-record.json` has `exit_code: 1` with `stages: not_run` (3.7 s). `inputs/S10-full-suite.log` ends `4783 passed in 3542.57s`. The ticket says the expected PROTECTED_CHANGE / TEST_CHANGE diagnostics exist, and it forbids a rerun, so I did not rerun the suite. The coordinator must confirm that exit 1 comes only from those expected guard diagnostics.

Summary: REAL 7 (C1 MAJOR; C2, C3, C4, C5, C7, C8 MINOR); NOT REAL 1 (C6); PRODUCT DECISION 0.
Votes: C1 REAL MAJOR · C2 REAL MINOR · C3 REAL MINOR · C4 REAL MINOR · C5 REAL MINOR · C6 NOT REAL · C7 REAL MINOR · C8 REAL MINOR.
Root causes: C3, C4 and C5 have one root cause (the stored JSON on the S10 routes has no single readable rule). They get one class instruction (below C5). The other candidates have one root cause each.

---

## C1 — REAL, MAJOR (own_repro = true)

Evidence. This is the full public path with no SQL-installed candidate. `current_campaign(stack)`, then one observation saved with `EvidenceStore.save` and mapped with `CanonicalWriter.apply`, in the shape that `tiktok_web.py:425-442` and the snapshot mapper emit: an account entity, then two content posts, each with `author_account`, `caption` and `published_at`. Then `KnowledgePublications.publish(IngestedEvidence.select_run(...))`, `prepare_current_comparison` and `GET /api/v1/evidence/candidates/{id}`:
```
C1 support rows of candidate (prepare_current_comparison, no SQL install): 2
C1 status 200 governed availability available
C1 item field=author_account ... shown_published_at=2025-01-01T00:00:00+00:00 own_post_published_at=2025-01-01T00:00:00+00:00 OK
C1 item field=author_account ... shown_published_at=2025-01-01T00:00:00+00:00 own_post_published_at=2026-06-06T00:00:00+00:00 WRONG
C1b item field=author_account ... shown_published_at=2025-01-01T00:00:00+00:00 own_post_published_at=None WRONG
```
(C1b: post B's `published_at` is `not_returned`. The item still shows post A's date in place of null.)
- Cause: `src/smi_ingestion/support/reader.py:330-333` takes the first observed `published_at` of the whole derivation (`ORDER BY id LIMIT 1`, with no entity condition). `src/smi_campaigns/reads.py:398` copies it to every item.
- The repository's own rule binds a date to its subject: `src/smi_review/quality/sources.py:16-24` (`published_at(member, subject_id)`) and `tests/test_graph.py:308` (`test_graph_publication_dates_belong_to_exact_content_subject_in_multi_post_observation`).
- Severity: MAJOR. AC4 "Separate dates" fails: "A null date stays null; it is never replaced with another date" (also S10-R1-C1: "The date must not come from another date"). The input is reachable in this repository: the installed TikTok web profile and Bright Data posts mappers put several posts in one observation, and current-knowledge comparisons take any published observation (`prepare_current_comparison`, which my probe used). It is not a BLOCKER, because the AC4 rows as written (R111) pass. Case C1b fails on every run; case C1 fails one item of two in any assertion-UUID order.

CORRECTION INSTRUCTION (C1)
- Behaviour (binding: AC4 `observed`, AC4 Separate dates, S10-R1-C1):
  - For each returned `available` member, each `observed` item has `published_at` equal to the stored value of the `published_at` field assertion with `state: "observed"` of the item's own subject, in the member's derivation. The item's own subject is the `entity_id` of the item's assertion (`subject_id` in the `IngestedEvidence.read` assertions).
  - When that subject has no such assertion, the value is null, also when a sibling subject of the same observation has one. This applies in both comparison modes.
  - Non-binding: when one subject has several observed `published_at` values that differ, give null, as `smi_review.quality.sources.published_at` does.
- Layers:
  - (1) `IngestedEvidence.read(..., published_at=True)` in `src/smi_ingestion/support/reader.py` replaces the derivation-level `LIMIT 1` query with a per-subject value, read under the same purpose check. Non-binding shape: put `published_at` on each returned assertion entry, only with the keyword. Output without the keyword stays unchanged for every existing caller.
  - (2) `src/smi_campaigns/reads.py:_values` uses the date of the item's own subject.
  - (3) Same change: the docstring of `reader.py:249-253`, `docs/local-review.md:527`, the contract AC4 `observed` sentence ("that observation's" becomes "the item's subject's") and R111 plus a new row.
- Failing test first: `tests/test_workspace_inspector.py::test_multi_post_observation_items_carry_their_own_post_published_at`, parametrized `both_dated` and `second_not_returned`.
  - Input: `current_campaign(stack)`, then one observation with entities `ExternalKey('test','public','account','multi-account')` (field `handle`) and posts `post-a` and `post-b`. Each post has `author_account` (the account dict), `caption` and `published_at` (`2025-01-01T00:00:00+00:00` and `2026-06-06T00:00:00+00:00`). In case 2, post-b's `published_at` is `not_returned` with value None. Publish it with `KnowledgePublications.publish(IngestedEvidence(db).select_run(run_id, HUMAN), WORKER, ...)`, call `prepare(store, campaign)`, and inspect the candidate whose support holds that observation.
  - Expected: each item's `published_at` is the observed date of its assertion's own entity. The post-a item is `2025-01-01T00:00:00+00:00`. The post-b item is `2026-06-06T00:00:00+00:00` in case 1 and null in case 2.
  - Control: `test_real_candidate_observed_items_carry_stored_published_at` (frozen and current) passes unchanged. Its fixture support cites only content-entity assertions, and the current case adds the date on the cited entity.
- Scope: `IngestedEvidence.read` (keyword path only) and `_values`. Do not change support rows, `build_comparison`, historical membership or the other callers of `IngestedEvidence.read`.

## C2 — REAL, MINOR (own_repro = true)

Evidence. A real path: `EvidenceStore.save` with a 2,121-character `SourceReference`, then publish, `prepare_current_comparison` and the inspector:
```
C2 stored len 2121 returned len 2000 equal False truncated_fields ['source_reference']
```
- The client hides a cut link (`workspace.mjs:291`), so no broken link renders. The API envelope still carries a URL that differs from the stored one.
- Severity: MINOR. AC4 Source links fails: "`source_reference` is the stored reference when it is … http or https …; otherwise null". A cut URL is neither of these. The input is reachable but rare (a real URL longer than 2,000 characters).
- This does not disagree with S10-M1: returning null satisfies both M1 (no value over the bound) and AC4 (stored reference or null).

CORRECTION INSTRUCTION (C2)
- Behaviour (binding: AC4 Source links with S10-M1): the inspector's `source_reference` is the exact stored reference or null. A reference longer than `DETAIL_EXCERPT` (2,000 code points) is null, so the excerpt never cuts it, and `truncated_fields` never lists `source_reference`.
- Layer: `src/smi_review/workspace.py:source_link`, or its use in `ReviewWorkspace.evidence` (non-binding). In the same change, update `docs/local-review.md` (the Source links sentence) and contract AC4 Source links.
- Failing test first: new rows in `tests/test_workspace_inspector.py::test_source_link_validation`, or a new `test_source_link_over_excerpt_bound_is_null`.
  - Input: `'https://example.test/' + 'a'*1979` (2,000 code points), which stays the same; and `'https://example.test/' + 'a'*1980` (2,001), which gives `None`.
  - HTTP case: a member whose observation was saved with a 2,121-character reference.
  - Expected: `source_reference` is null, and `'source_reference'` is not in that item's `truncated_fields`.
- Scope: the S10 `source_link` only. `views.source_link` (legacy) and the client stay unchanged.

## C3 — REAL, MINOR (own_repro = true) — class C3/C4/C5

Evidence: `candidate_with_support`, then SQL `UPDATE field_assertions SET value=<'['*d + ']'*d>` on one support assertion:
```
C3 observed value depth 20 status 200 governed None
C3 observed value depth 40 status 200 governed None
C3 observed value depth 900 status 200 governed None
C3 observed value depth 1200 status 503 source_free unavailable
```
- Cause: the recursive `_json_value` in `src/smi_ingestion/support/reader.py:23-33`, which `IngestedEvidence.read` reaches through `reads._values`. This loader existed at the baseline; the S10 route that reaches it is new.
- Depth 40 gives 200 with the 40-level value returned. That is also over the 32-level bound of R116.
- Severity: MINOR. S10-G15 fails: "A stored item that cannot be read is returned as unreadable … and the rest of the result stays". R116 says "stored values deeper than 32 levels are unreadable". The input is synthetic only (an SQL tamper; no writer stores this value), so MINOR at most.

## C4 — REAL, MINOR (own_repro = true) — class C3/C4/C5

Evidence (SQL tampers through `app.api.handle`):
```
C4 manifest {} index 503 source_free inspector 503 source_free unavailable
C4 manifest "x" index 503 source_free inspector 503 source_free unavailable
C4 manifest {"expected_posts": "120", "expected_accounts": 1} index 200 source_free inspector 200 withheld None
C4 control with interpretation 200
C4 profile list status 503 source_free unavailable
C4 profile string status 503 source_free unavailable
C4 profile criteria depth 3000 status 200 governed None profile chars 6075
```
- Severity: MINOR. These rows fail:
  - AC1: index 200;
  - S10-G27 and S10-R1-C4: "a frozen dataset whose count differs from its manifest gives a withheld envelope with the unavailable reason";
  - S10-G15: "the rest of the result stays";
  - R116: "stored values deeper than 32 levels are unreadable".
- The input is synthetic only (SQL tamper).

## C5 — REAL, MINOR (own_repro = true) — class C3/C4/C5

Evidence. The server detail read is `campaign_briefs.executable_profile = {"extra": <29 nested lists>}` or `{"extra": 1<400 zeros>}`:
```
C5 server depth30 status 200 brief unreadable [None]
C5 server int401 status 200 brief unreadable [None]
C5 client control kind read error null briefs 1
C5 client depth30 kind error error {"code":"unavailable",...,"next_action":"retry-read"} briefs null
C5 client int401 kind error error {"code":"unavailable",...,"next_action":"retry-read"} briefs null
```
- The server bound (`STORED_DEPTH = 32` inside the stored value, `reads.py:30,43-51`) is not the client bound (`api.mjs` `boundedJson`: the whole envelope at most 32 levels, and every number finite).
- Severity: MINOR. AC3 and S10-G15 fail: "a brief whose stored document or profile cannot be read … has exactly id, version and unreadable" and "the rest of the result stays". The whole detail (briefs, comparisons, candidates) is lost in place of one unreadable brief. The input is synthetic only.

CORRECTION INSTRUCTION (class C3 + C4 + C5; one root cause; series rule for S10-R1-C6: change the method, add no variant)
- Root cause: the S10 routes read stored JSON through several loaders. These are the driver-decoded `evidence_sets.manifest`, the recursive `_json_value` of ingestion, `CampaignStore.read_interpretation`, and `reads._decode`. They have different bounds, and some have no bound. The R1 fix guarded only `reads._decode`.
- Behaviour (binding: S10-G15, AC1, AC3, AC4, R116, S10-G27, S10-R1-C4, and the API transport bounds "depth 32" in `src/smi_review/api/AGENTS.md`):
  - Every stored JSON value that an S10 route (`GET /api/v1/campaigns`, `/campaigns/{id}`, `/evidence/candidates/{id}`) inspects or returns goes through one readable rule. Use one shared decoder, or one total boundary that applies the same rule to every such value. Do not add per-column variants.
  - A refused value never raises. It becomes the unreadable result of its own item, and the rest of the read stays.
  - The rule refuses: text that does not decode; nesting deeper than the bound; and any number that is not a finite IEEE double.
  - The bound is such that every value the server reports as readable is accepted by `createApi` (`api.mjs` `boundedJson`), counted as the client counts it (the whole envelope at most 32 levels).
  - Non-binding: lower `STORED_DEPTH` to 32 minus the deepest envelope position of a stored value, and document that number at `docs/local-review.md:532`.
- Layers (every instance):
  - (a) `field_assertions.value` read by `IngestedEvidence.read` for the inspector (C3). The binding part: 200, no value of that assertion is returned, and the other members and items are unchanged. The item shape is not in the contract (AC9 has no code for an unreadable observed value). It needs a contract row; non-binding: the item without `value` and with an `unreadable` code that is added to the AC9 map.
  - (b) `evidence_sets.manifest` in `EvidenceSetReader.check_dataset` (`evidence_sets/reader.py:79-82`). A manifest whose `expected_posts` is not a non-negative integer (missing key, wrong type, not an object, undecodable) raises `evidence_set_incomplete`, which gives withheld `{selection:{kind,candidate_id}, reason:"unavailable"}`, for candidates with and without members.
  - (c) The index `dataset_count` (`workspace.py:177`, `list_sets`) must not depend on manifest contents. Non-binding: a content-free count port on `EvidenceSetReader`. `list_sets` output for valid rows stays unchanged.
  - (d) `reads.read_candidate_evidence` (`reads.py:352-355`) reads only the interpretation's `executable_profile`, through the shared rule (campaign-owner SQL in `smi_campaigns` is allowed). It must not call `read_interpretation`, which decodes the document, configuration and usage that the inspector does not show. A profile that is not an object with a list `criteria`, or that is refused, gives an unreadable `criteria_profile` (shape non-binding), and the rest stays.
  - (e) `campaign_briefs.executable_profile` and document keys in the index and detail (C5), through the same rule.
- Failing test first: `tests/test_workspace_inspector.py::test_every_stored_json_value_on_s10_routes_follows_one_readable_rule`, parametrized by (column, tamper):
  - `field_assertions.value` at depth 1,200 on a support assertion of `candidate_with_support`: 200 governed, that assertion's value absent, the other items unchanged;
  - `evidence_sets.manifest` `{}`, `"x"` and `[1]`: index 200 with `dataset_count` 1; the inspector (with members, and the zero-member shape of `zero_member_candidate`) gives 200 withheld `{selection:{kind:"comparison_candidate",candidate_id}, reason:"unavailable"}`;
  - interpretation `executable_profile` `[1]`, `"x"` and `{"criteria": <3,000 levels>}`: 200, no 3,000-level value in the response, and `human` and `members` unchanged;
  - brief `executable_profile` `{"extra": 1<400 zeros>}` and `{"extra": <29 levels>}`: detail 200 with that brief `{id, version, unreadable:"campaign_brief_unreadable"}`;
  - plus a node test in `tests/client/` that feeds these HTTP responses to `createApi` and expects `kind: "read"`;
  - controls: observed value depth 20, 200 shown; manifest `expected_posts: "120"`, withheld unavailable (unchanged); fixture reads unchanged; `test_deeply_nested_stored_document_is_unreadable_not_503` still passes.
- Scope: the S10 routes and the loaders they call. For valid stored values, legacy callers' outputs stay unchanged. Do not change the router's generic fallback. Synthetic-only input, so all three are MINOR: under v2.1 4.2 they become known issues unless the tally says otherwise.

## C6 — NOT REAL (own_repro = true)

Evidence: `git grep -n "candidate_body_unreadable\|CANDIDATE_BODY_UNREADABLE" -- src tests docs` gives only `docs/local-review.md:531`, `reads.py:39` (the definition), `catalogs.mjs:98,217`, `workspace.mjs:39` and `tests/test_workspace_inspector.py:907`. So the claim of fact is correct: no response carries the string.
- The requirement does not ask for that string in a response:
  - AC4 defines the body case only as the field `body_state` with the value `unreadable` (the parenthesis names its code), and the AC4 `data` field list has no key for a body code.
  - AC9 "Body notices" maps `body_state` to `inspector.body.<body_state>`.
  - AC9 "Member reasons" requires each code to have one entry in the finite client map, and that entry exists.
  - The user sees the correct text: `inspector.body.unreadable` = "The saved candidate assessment cannot be read." (`catalogs.mjs:89`), the same as the code text (`:98`).
- No reader gets a wrong value. The unused constant is a code-quality nit.
CORRECTION INSTRUCTION (if accepted): a docs-only change. `docs/local-review.md:531` and contract AC4 and AC9 state that the body case is signalled only by `body_state: "unreadable"`, and that `candidate_body_unreadable` is the client-map name of that case, not a response value. Non-binding: remove the unused `CANDIDATE_BODY_UNREADABLE` constant. Keep the client map entry (AC9). There is no product test; verify with the `git grep` above.

## C7 — REAL, MINOR (own_repro = true)

Evidence. The mapping, and one HTTP state built with SQL: delete the `evidence_set_members` row of the candidate's first observation, and lower `expected_posts` by 1 so that `check_dataset` passes:
```
C7 map ingested_support_not_found -> 404 not_found
C7 map evidence_set_member_not_found -> 404 not_found
C7 map evidence_set_not_found -> 404 not_found
C7 map knowledge_interpretation_not_found -> 404 not_found
C7 map invalid_interpretation_selection -> 503 unavailable
C7 http existing candidate, member row removed: status 404 not_found
```
- Severity: MINOR. AC4 Errors fails: "A missing or foreign-workspace candidate gives 404 `not_found`". Here the candidate exists, and the client shows `inspector.notFound` and replaces a stale view. The input is synthetic only (deleted owner rows), so MINOR at most.

CORRECTION INSTRUCTION (C7)
- Behaviour (binding: AC2 and AC4 Errors): `src/smi_review/workspace.py:_owner_fault` gives 404 `not_found` only for the exact codes `campaign_not_found` and `comparison_candidate_not_found` (raised at `reads.py:143,149,261,270`). `PREFERENCE_CONFLICT` stays 409. Every other owner code gives the installed fallback: 503 `unavailable`, retry `same-read`.
- Failing test first: `tests/test_workspace_inspector.py::test_owner_integrity_codes_are_unavailable_not_not_found`.
  - Input: `candidate_with_support`; SQL deletes the first observation's `evidence_set_members` row and sets the manifest `expected_posts` to the count minus 1.
  - Expected: 503 `unavailable` with retry kind `same-read`.
  - Unit rows: `_owner_fault(EvidenceError(c))` for `ingested_support_not_found`, `evidence_set_member_not_found`, `evidence_set_not_found`, `knowledge_interpretation_not_found`, `knowledge_query_member_not_found`, `knowledge_query_result_not_found` and `criteria_interpretation_not_found` gives 503.
  - Controls: the two exact codes give 404; preference conflict gives 409.
- Scope: `_owner_fault` only.

## C8 — REAL, MINOR (own_repro = true)

Evidence:
- `src/smi_review/api/AGENTS.md:13` says "a withheld envelope carries only `selection {kind, candidate_id}` and the closed `reason`".
- `reads.py:303` adds `exclusion` and `reads.py:322` adds `availability` and `members`, as contract AC7 "Withheld envelope" requires and as `docs/local-review.md:534` states.
- The binding constraints require the extra key: S10-G8 ("withheld as a whole with the synthetic-evidence-excluded reason"). S10-G9 and S10-G11 restrict only `reason` and `selection`; neither says "only two keys".
- So the AC14 sentence disagrees with AC7 and S10-G8, and the code follows the constraints. No product intent is open, because the constraints settle it.
- Severity: MINOR. This is doc drift that misstates behaviour, on real input (R40 and R47).

CORRECTION INSTRUCTION (C8)
- Behaviour (binding: AC7, S10-G8, S10-G9, S10-G11): amend the AC14 `src/smi_review/api/AGENTS.md` sentence and the file (its `CLAUDE.md` is a symlink to it, so edit one file). The new sentence: a withheld envelope carries `selection {kind, candidate_id}`, the closed `reason` (`restricted` or `unavailable`), and only the content-free keys of AC7 (`availability` and `members` with IDs, availability and reason when every returned member is blocked; `exclusion` for a synthetic selection). It never carries an account key, an origin or a source value.
- Test: none (docs). Verify with `git grep -n "carries only" -- src/smi_review/api/AGENTS.md`, which must give nothing. The doc test at `tests/test_workspace_inspector.py` (AC14 names) must still pass.
- Scope: that one sentence, and contract AC14. The code stays unchanged. This is a PROTECTED_CHANGE path; the owner approves it at sign-off.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"none","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
