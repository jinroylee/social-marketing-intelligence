# S10 review round 3: candidates (merged; no votes in this file)

Review head 10fd76ae929e (code head a7c72cdafca2). Range: `git diff 88dc5235a2a9 a7c72cdafca2 -- src tests tools docs pyproject.toml implementation-roadmap`. Ticket baseline: 8761748e0490.
Sources: verify-r2.md (S10-R2-C1: FIXED, so no candidate comes from the verify step), hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md.
PRE-EXISTING was checked with `git show 8761748e049098b66ea1279e871ea9cefd6d027e:<path>`:
- reader.py:169 has "Read only exact selected IDs" and no `published_at` keyword.
- reader.py:209 decodes `f.value`.
- `dates.py`, `smi_review/workspace.py` and `reads.py:_values` are absent.
- `quality/sources.py:16-24`, `graph/store.py:156-161` and `knowledge/store.py:398,:464` are present.

| ID | Lens(es) | Tag | Proposed severity | Main file:line | Input | PRE-EXISTING |
|---|---|---|---|---|---|---|
| C1 | L1, L4 | spec-intent / registry-drift / doc-drift | MINOR | src/smi_ingestion/support/AGENTS.md:25; dates.py:9-22 vs quality/sources.py:16-24 | synthetic (divergence) | no (other rules' instances: yes) |
| C2 | L1, L3, L4 | test-gap / test-drift | MINOR | tests/test_workspace_inspector.py:1211-1214, :927-930/:958 | real | no |
| C3 | L2, L3 | hostile-input / composition-order | MINOR | src/smi_ingestion/support/reader.py:295-304 | synthetic | yes (reader decode); no (inspector route). Related to decided S10-R2-C4, with new evidence: R126 input, field_assertions.value |
| C4 | L2 | hostile-input / text-unicode | MINOR (possible PRODUCT DECISION) | src/smi_review/workspace.py:28-42; reads.py:398 | synthetic probe; real path claimed through synthetic-fixture adapters | no |
| C5 | L4 | doc-drift | MINOR | src/smi_ingestion/support/reader.py:248; AGENTS.md:5,:25; docs/evidence-sets.md:9-12 | real | no |

Dropped or merged: none dropped. S10-R3-L1-1 and L4-2 were merged into C1. L1-2, L3-2 and L4-3 were merged into C2. L2-2 and L3-1 were merged into C3. No hunter reported a guard diagnostic beyond the expected ones.

---

# C1 — A second subject-date rule that disagrees with the existing ones; AGENTS.md calls the new rule "the one rule"

- Lenses: L1 (S10-R3-L1-1), L4 (S10-R3-L4-2). Verify note in verify-r2.md, section "Notes".
- Class tag: spec-intent (series rule of S10-R2-C1), registry-drift / doc-drift
- Proposed severity: MINOR (the divergence reproduces only on synthetic input: every installed mapper stores a text date)
- PRE-EXISTING: no. `dates.py` and the AGENTS.md:25 sentence are new in the range. The other rules are at baseline 8761748 (`smi_review/quality/sources.py:16-24`, `smi_knowledge/graph/store.py:156-161`, `smi_knowledge/store.py:398,:464`), so those instances are pre-existing.
- file:line (review head): `src/smi_ingestion/support/dates.py:9-22` (new rule); `src/smi_ingestion/support/AGENTS.md:25` (the claim); `src/smi_review/quality/sources.py:16-24` (existing rule, still used at :45, :70, :73 by `answer_findings` and `query_sources`); `src/smi_knowledge/graph/store.py:156-161` (`_support`, `source_published_at`).
- Expected:
  - OUT/inputs/S10-r2-accepted.md, SERIES RULE: "bind the date to the item's own subject with one shared rule (the repository already has one: `smi_review.quality.sources.published_at(member, subject_id)`, and `tests/test_graph.py:308`); do not add one more derivation-level variant."
  - `src/smi_ingestion/support/AGENTS.md:25`: "`subject_published_at(assertions, subject_id)` in `dates.py` is the one rule for the source publication date of a subject".
  - Constraint S10-R2-Q1: a non-text stored value is shown as null.
- Actual: the correction adds a new rule, `smi_ingestion.support.subject_published_at`, which returns text only. The existing `smi_review.quality.sources.published_at` and `smi_knowledge.graph.store._support` are still in use. For a non-text observed value they return the value unchanged. So one stored date gives `None` in the inspector and `12345` in the quality and answer sources. The quality rule reads only the member's selected assertions, but the inspector path reads every `published_at` assertion of the subject in the derivation, so the two can also differ on selection (not probed). The AGENTS.md "one rule" sentence is therefore not true for the repository.
- Reproductions (verbatim):
  - L1 (`OUT/scratch-L1/probe/rules_probe.py`, through the managed wrapper at source 10fd76a):
    ```
    number quality.sources.published_at= 12345 subject_published_at= None
    list quality.sources.published_at= ['2025-01-01'] subject_published_at= None
    text quality.sources.published_at= '2025-01-01T00:00:00+00:00' subject_published_at= '2025-01-01T00:00:00+00:00'
    ```
  - L4 (`OUT/scratch-L4/test_probe_l4.py`), input `[{'subject_id': 's', 'field': 'published_at', 'state': 'observed', 'value': 12345}]`:
    ```
    [rules] subject_published_at -> None | smi_review.quality.sources.published_at -> 12345
    ```
- Real or synthetic input: synthetic for the divergence. The installed mappers write text dates: `tiktok_web.py:442`, `bright_data.py:557` (`_published_at` returns `str | None`), `tiktok_keyword/__init__.py:178,241` (requires `isinstance(create_time, str)`), `evidence_sets/snapshot.py:171`. A non-text value needs a tampered row.
- All instances:
  - In the range: `dates.py:9-22` together with the `AGENTS.md:25` claim.
  - Divergent rules left in place: `smi_review/quality/sources.py:16-24`, `smi_knowledge/graph/store.py:156-161`.
  - Pre-existing and outside the range (same date class, member-level first observed `published_at` with no subject binding, not shown by the S10 inspector because `reads.py:_values` does not copy interpretation `published_at`): `smi_knowledge/store.py:398`, `:464`. The verifier also lists the legacy HTML `src/smi_review/views.py:342`.
- Suggested fixes from the hunters (not binding): make `smi_review.quality.sources.published_at` call `subject_published_at`, or change the AGENTS.md sentence to name both rules and how they differ.

---

# C2 — The R124/R125 "account items null" check is vacuous, and the R111 test checks the superseded observation-level rule

- Lenses: L1 (S10-R3-L1-2), L3 (S10-R3-L3-2), L4 (S10-R3-L4-3). The verifier noted the same gap in verify-r2.md, bullet 1 "Gap in the named test".
- Class tag: test-gap / test-drift (scope f: tests that could pass on wrong code)
- Proposed severity: MINOR. The product code is correct on these inputs; only the test coverage is missing. The subject binding of the posts is still covered by `test_multi_post_observation_items_carry_their_own_post_published_at` and `test_subject_published_at_binds_the_date_to_one_subject_and_text_only`.
- PRE-EXISTING: no. Both tests are new in S10: line 1214 in this range, and line 958 in round 1.
- file:line (review head): `tests/test_workspace_inspector.py:1211-1214` (`assert by_entity.get('multi-account', {'null'}) == {'null'}`); `tests/test_workspace_inspector.py:927-930` (helper `stored_published_at`) and `:958` (its use in `test_real_candidate_observed_items_carry_stored_published_at`).
- Expected:
  - Contract R124 and R125: "account items null".
  - AC4 `observed`: null when the item's subject has no such assertion, "also when a sibling subject of the same observation has one".
  - R111 (round 2 text): "each `observed` item of that member has `published_at` equal to the stored value of its own subject".
- Actual:
  - (a) The R124 fixture's candidate support cites only the `author_account` assertions of post-a and post-b, so the response has no account item and the `.get(..., {'null'})` default always passes. In case `second_not_returned`, post-b still has a `published_at` assertion (state `not_returned`), so no test has a subject with no `published_at` assertion next to a dated sibling. A wrong rule that borrows a sibling's date for a subject with no date passes all 10 S10 date tests.
  - (b) The R111 helper `stored_published_at(db, observation_id)` returns the first observed `published_at` of the whole derivation by `f.id`, with no `entity_id` filter. That is the superseded observation-level rule, not the item's own subject. The member-level code of round 1 passes this test. On a multi-post observation the helper returns post-b's date, so the check would fail a correct post-a item.
- Reproductions (verbatim):
  - L1, support rows of the test candidate (`OUT/scratch-L1/probe/test_probe_l1.py::test_p4_support_rows`):
    `P4 support [('post-b', False, 'author_account'), ('post-a', False, 'author_account')]`
  - L1, mutant (`OUT/scratch-L1/probe/l1_mutant.py` replaces `smi_ingestion.support.reader.subject_published_at` with a sibling-borrowing rule): `... -- uv run --locked sh -c "PYTHONPATH=<probe dir> python -m pytest -p no:cacheprovider -p l1_mutant -q tests/test_workspace_inspector.py -k 'multi_post or published_at'"` gives `10 passed, 140 deselected`.
  - L1, the same observation with one added support row on the account `handle` assertion (`OUT/scratch-L1/probe/test_probe_account.py`, synthetic SQL insert):
    - real code: `[('multi-account', 'handle', None), ('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', None)]`
    - mutant: `[('multi-account', 'handle', '2025-01-01T00:00:00+00:00'), ...]`
  - L3 (`OUT/scratch-L3/test_probe_l3.py::test_p1_items`):
    ```
    P1 support [('post-b', None), ('post-a', None)]
    P1 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00')]
    ```
  - L4 (`OUT/scratch-L4/test_probe_l4.py`):
    ```
    [multi] support rows: [{"field": "author_account", "native_id": "post-a"}, {"field": "author_account", "native_id": "post-b"}]
    [multi] item author_account post-a 2025-01-01T00:00:00+00:00
    [multi] item author_account post-b 2026-06-06T00:00:00+00:00
    [multi] observation-level helper stored_published_at = 2026-06-06T00:00:00+00:00
    ```
- Real or synthetic input: real. The test fixtures are in the tree. Only the mutant's account-item demonstration uses a synthetic support row. A real account item could come from an interpretation support row on an account-subject assertion, or from the current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`); no hunter built that path.
- All instances: `tests/test_workspace_inspector.py:1211-1214` (R124, R125 and R126 parametrizations of the same test); `tests/test_workspace_inspector.py:927-930, 958` (R111, frozen and current).

---

# C3 — A selected `published_at` assertion (or any selected assertion) whose stored value is a 5,000-digit integer gives 503 for the whole inspector read

- Lenses: L2 (S10-R3-L2-2), L3 (S10-R3-L3-1)
- Class tag: hostile-input (huge integers), composition-order (one stored row is read twice and only one read is guarded)
- Proposed severity: MINOR (synthetic input)
- PRE-EXISTING: yes for the reader decode. The unguarded `f.value` decode is in `IngestedEvidence.read` at 8761748 (`src/smi_ingestion/support/reader.py:209`). No for the inspector result: the S10 inspector route (`smi_campaigns/reads.py:_values`, `smi_review/workspace.py`) and R126 do not exist at 8761748.
- Decided-list relation: the same root class as the decided known issue S10-R2-C4 (tampered stored JSON read through driver-decoding loaders gives 503) and S10-R2-C3. New evidence given by the hunters:
  - C4 names only `evidence_sets.manifest` and the interpretation `executable_profile`. This instance is `field_assertions.value`.
  - The input is the exact R126 input (a 5,000-digit integer), on the path that fixture M2 and R111 name (a support row with a `published_at` assertion).
  - R126 says "nothing raises at the driver decode", and the R124-R126 tests cannot detect this case.
- file:line (review head): `src/smi_ingestion/support/reader.py:295-304` (the selected-entries query decodes `f.value` through the driver), compared with `src/smi_ingestion/support/reader.py:332-339` (the new date query, guarded by `jsonb_typeof`). Caller: `src/smi_campaigns/reads.py:374-376`. Error map: `src/smi_review/workspace.py:194-196`.
- Expected:
  - Contract R126: "post-b stored `published_at` value set with SQL to `12345`, a list, an object, and a 5,000-digit integer → 200; post-b items null; post-a items `2025-01-01T00:00:00+00:00`; nothing raises at the driver decode".
  - S10-R2-Q1: a non-text stored date is shown as null.
  - Contract fixture M2: "one support row with a `published_at` assertion". The current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`) can also nominate the date assertion.
  - S10-G15 (L3 cites it): a stored item that cannot be read is returned as unreadable, and the rest of the result stays.
- Actual: when the `published_at` assertion is itself a returned item, the 5,000-digit value fails the driver decode in the selected-entries query. The whole read then gives 503 `unavailable`, so post-a's values and all other members are lost too. The 4,300-digit and `12345` controls return 200 with `published_at` null. The same failure happens for any selected assertion (for example `author_account`). An unselected value of the same size does not fail.
- Reproductions (verbatim):
  - L2 (`OUT/scratch-L2/probe_l2.py -k p7`, synthetic SQL: the post-b support row is pointed at post-b's `published_at` assertion, then that value is set):
    ```
    P7 5 200 governed [... ('post-b', 'published_at', None, 12345, None)]
    P7 4300 200 governed [... ('post-b', 'published_at', None, 1111…, None)]
    P7 5000 503 source_free {... 'error': {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'}}
    ```
    `-k p1`: `P1 support rows [('author_account', 'post-a'), ('author_account', 'post-b')]` (the R126 test candidate never selects a date item).
  - L3 (`OUT/scratch-L3/test_probe_l3.py::test_p2_selected_published_at_huge`, `test_p3_unselected_huge_caption_vs_selected`):
    ```
    P2 control 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', '2026-06-06T00:00:00+00:00')]
    P2 int5000 503 {"api_version": 1, "kind": "error", ... "error": {"code": "unavailable", "phase":
    P2 int4300 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00'), ('post-b', 'published_at', None)]
    P3 unselected caption 5000 200
    P3 selected author 5000 503 {"api_version": 1, "kind": "error", ... "error": {"code": "unavailable", "phase":
    ```
- Real or synthetic input: synthetic. Only SQL can store a 5,000-digit integer, because `json.loads` in the fixture importers refuses more than 4,300 digits. A support row that cites a `published_at` assertion is a real shape (fixture M2, current-mode fallback), but the probes made it with SQL.
- All instances: every selected `field_assertions.value` read through `reader.py:295-304`, for every `IngestedEvidence.read` caller. The R126 case is the selected `published_at` row. The covered date query at :332-339 does not fail.

---

# C4 — A long stored `published_at` text skips the 2,000-character excerpt bound in the inspector read

- Lens: L2 (S10-R3-L2-1). L1 and L3 each noted in their "no finding" probes that `*_at` keys are never cut, and judged it decided: L1 by S10-M1, L3 by the contract Definitions and `docs/local-review.md:521`.
- Class tag: hostile-input (very large input), text-unicode
- Proposed severity: MINOR. The input is real only through the synthetic-fixture adapters with `?synthetic=true`. The hunter flags a possible PRODUCT DECISION: is a non-date text stored in a date key a "date"?
- PRE-EXISTING: no. The S10 inspector route and `smi_review/workspace.py` do not exist at 8761748. The behaviour was already there before the correction range (at 88dc523, `reads.py:398` copied a member-level date that was also exempt). The correction keeps it and now repeats it for each subject.
- file:line (review head): `src/smi_review/workspace.py:28-42` (`_text_key` exempts every key that ends in `_at`); `src/smi_campaigns/reads.py:398` (`'published_at': item['published_at']`); `src/smi_ingestion/support/reader.py:333-339` (decodes any JSON string as the date).
- Expected:
  - Contract Definitions, "Excerpt bound": "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads", and the holding object gets `truncated_fields`.
  - `docs/local-review.md:521`.
  - S10-R2-Q1 makes the shown date the stored value "only when that value is text". So any stored source text now passes through the `published_at` key.
- Actual:
  - The stored `published_at` text comes back uncut, with no `truncated_fields`, on every observed item of that subject.
  - When the date assertion is itself a returned item, `value` is cut to 2,000 with `truncated_fields: ["value"]`, but `published_at` carries the full text.
- Reproductions (verbatim; `OUT/scratch-L2/probe_l2.py`, synthetic SQL tamper of one stored value):
  - `-k p2`: post-a `published_at` set to `'2025-01-01T00:00:00+00:00 ' + '가'*9000` (9,026 code points):
    `P2 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00 가가가…len=9026', {...}, None), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00', {...}, None)]` (the last tuple entry is `truncated_fields`).
  - `-k p8`: the support row nominates post-a's `published_at` assertion, stored value `'2025年1月1日 ' + 'x'*2990` (3,000 code points):
    `P8 200 stored 3000 value 2000 published_at 3000 truncated_fields ['value'] equal_prefix True`
- Real or synthetic input: the probe used SQL. The hunter says a real path exists through the synthetic-fixture adapters, which store the source text without a check: `src/smi_ingestion/adapters/json_fixture.py:53` (`post.get("published_at")`) and `src/smi_ingestion/adapters/html_fixture.py:73` (the `data-published-at` attribute). The inspector shows synthetic evidence with `?synthetic=true` (`reads.py:258-301`). The non-synthetic adapters check or normalize the time (`snapshot.py:95`, `tiktok_keyword/__init__.py:178-180`, `bright_data.py:401`, `tiktok_web.py:441`).
- All instances: `published_at` is the only S10 `_at` key whose value is unchecked source text. `captured_at`, `source_as_of`, `ingested_at` and `derived_at` are TIMESTAMPTZ columns formatted by `_json_value`.
- Client: `api.mjs` `boundedJson` has no string-length check, and `workspace.mjs:269` renders the date as text, so the client does not break.

---

# C5 — Interface docs still describe `IngestedEvidence.read` as an exact-ID read, but the keyword path returns values from assertions that were not selected

- Lens: L4 (S10-R3-L4-1)
- Class tag: doc-drift
- Proposed severity: MINOR (doc drift that misstates behaviour; the behaviour itself is allowed by the contract)
- PRE-EXISTING: no. At 8761748 there is no `published_at` keyword, so the exact-ID text was true. The keyword was added in S10 (093622d) and rewritten in this range.
- file:line (review head): `src/smi_ingestion/support/reader.py:248` (docstring summary "Read only exact selected IDs; ..."); `src/smi_ingestion/support/AGENTS.md:5` ("Read pinned IDs"); `src/smi_ingestion/support/AGENTS.md:25` ("adds that date to each returned assertion entry by its `subject_id`", with no mention that the date assertion does not have to be selected); `docs/evidence-sets.md:9-12` ("reads ... by exact IDs"; "`read` validates the explicit `SupportReference` membership ... It returns the support that the process or display policy filters"). Code: `src/smi_ingestion/support/reader.py:333-339`.
- Expected: the contract AC4 permits the date to come from "the item's subject's `published_at` field assertion ... in the member's derivation", so the behaviour is allowed. But the public-interface docs must state it, and they state an exact-ID read (REVIEW.md: "Docs, ADRs, AGENTS.md or ERD that state behaviour the code no longer has").
- Actual: with `published_at=True`, `reader.py:334-339` reads `field_assertions` of the nominated derivation by `entity_id` and `field='published_at'`, with no filter on `reference.assertion_ids`, and returns those stored values on the selected entries. The summary line, AGENTS.md:5 and docs/evidence-sets.md still describe an exact-ID read.
- Reproduction (verbatim; `OUT/scratch-L4/test_probe_l4.py -k unselected`, real input through the documented `KnowledgePublications.publish` path with the test helper `multi_post_observation`; the frozen fixture shows the same):
  ```
  [unselected] selected ids ('188654c8-f66f-46a3-b5ee-8bb1be66c54f',) published_at assertion ids ['a0c1eed7-786e-4581-8adf-1db84ae49874', 'ce17371c-fe64-47bc-a892-b930dd73a6e4']
  [unselected] returned [('188654c8-f66f-46a3-b5ee-8bb1be66c54f', 'caption', '2025-01-01T00:00:00+00:00')]
  [frozen] support rows: author_account / caption of 7549049550934166804 only; item caption 7549049550934166804 2025-09-12T04:07:52+00:00
  ```
  A reference that holds only the post-a caption returns a value from a `published_at` assertion that is not in `assertion_ids`.
- Real or synthetic input: real.
- All instances: the four doc locations above.

---

