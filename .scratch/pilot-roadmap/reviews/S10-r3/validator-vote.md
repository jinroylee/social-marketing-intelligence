# S10 round 3 — Validator vote (blind third voter)

role: validator · generation: 92aea6f2640e4a90a89180c4a616f0c0 · dispatch_id: S10-r3-validate

## Activation
```
pwd                       /Users/makinarocks/smi-h2/sources/validator/92aea6f2640e4a90a89180c4a616f0c0/tree
git rev-parse HEAD        10fd76ae929e74e30a295440094d2d58a1a29c64   (= pinned SHA)
git branch --show-current (empty: detached HEAD)
```
Product files equal a7c72cd. I did not rerun the full suite. `S10-full-suite.log` shows `4791 passed`. The check record has `exit_code 1` with stages `not_run`. That agrees with the expected guard diagnostics (PROTECTED_CHANGE on AGENTS.md, TEST_CHANGE/ASSERTION_CHANGE at tests/test_review.py:384/:394), so the record is not contradicted.

## How I reproduced
I wrote my own probes outside the tree, in `<scratchpad>/vprobe/test_vprobe.py` (fixtures `stack` from `tests/conftest.py`, helpers `multi_post_observation`, `entity_of`, `inspect`, `sql`, `stored_published_at` from `tests/test_workspace_inspector.py`). I ran them through `dbtest_lock.sh --managed validator -- uv run --locked python -m pytest -c <tree>/pyproject.toml --rootdir <tree> -q -s <probe>` (run validator-20261127160824-66789: `6 passed`). For C2 I also wrote a mutant plugin `vmutant.py`. It replaces `smi_ingestion.support.reader.subject_published_at` with a rule that gives a subject with no `published_at` assertion a sibling's observed text date (run validator-20261127160842-67239). The literal output is quoted under each candidate.

---

## C1 — A second subject-date rule; AGENTS.md:25 calls it "the one rule"
**Vote: REAL · MINOR · own_repro=true**

Evidence (probe `test_vprobe_c1_rules`, the same one-assertion input for each rule):
```
C1 number subject_published_at= None quality.sources.published_at= 12345
C1 list subject_published_at= None quality.sources.published_at= ['2025-01-01']
C1 object subject_published_at= None quality.sources.published_at= {'at': 'x'}
C1 text subject_published_at= '2025-01-01T00:00:00+00:00' quality.sources.published_at= '2025-01-01T00:00:00+00:00'
```
- `src/smi_ingestion/support/AGENTS.md:25` says: "`subject_published_at(...)` in `dates.py` is the one rule for the source publication date of a subject". Two other rules remain in use: `smi_review/quality/sources.py:16-24` (`answer_findings` :45, `query_sources` :70/:73) and `smi_knowledge/graph/store.py:156-161` (`_support`). Both return a non-text value unchanged. The round 2 SERIES RULE asked for "one shared rule … do not add one more … variant".
- Placing the rule in `smi_ingestion` is the correct owner, because `smi_ingestion` must not import `smi_review`. The defect is the claim that it is the only rule, plus the rules that do not delegate to it.
- Input: for the installed non-synthetic mappers it is synthetic (they store text). The synthetic-fixture adapter `src/smi_ingestion/adapters/json_fixture.py:53` stores any truthy `published_at` JSON value as `observed` (for example a number), so the divergence can also come from a synthetic fixture file, shown with `synthetic=true`. That path is rare and development-only.
- Severity: REVIEW.md MINOR, "doc drift that misstates behaviour" (AGENTS.md:25 "the one rule"). No AC fails: AC4 requires that the inspector use `smi_ingestion.support.subject_published_at`, and it does. S10-R2-Q1 ("A shown post's date is its stored value only when that value is text") binds the S10 inspector.

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding, from AC4 and the SERIES RULE): no document may claim a single date rule while other rules exist. Change `src/smi_ingestion/support/AGENTS.md:25` so that it scopes `subject_published_at` to `IngestedEvidence.read(..., published_at=True)` and the S10 inspector (AC4). The sentence must also say that `smi_review.quality.sources.published_at` and `smi_knowledge.graph.store._support` keep their own subject-bound rule, which returns a non-text value unchanged.
- Non-binding, and it needs a product decision that S10-R2-Q1 also applies to answer, query-source and graph support dates: make the subject-bound branch of `smi_review.quality.sources.published_at` and the date of `smi_knowledge.graph.store._support` call `smi_ingestion.support.subject_published_at`. Keep the `subject_id is None` single-subject fallback of `published_at(member)`. This changes existing callers on non-text input, so it is outside S10 scope without that decision.
- Failing test first (binding variant): `tests/test_workspace_inspector.py::test_support_agents_md_scopes_the_subject_date_rule`. Input: the text of `src/smi_ingestion/support/AGENTS.md`. Expected: it does not contain "is the one rule for the source publication date of a subject", and it names `smi_review.quality.sources.published_at`. (Non-binding variant: `tests/test_graph.py` or a quality test `test_subject_dates_use_subject_published_at`. Input: `{'assertions': [{'subject_id': 's', 'field': 'published_at', 'state': 'observed', 'value': 12345}]}`. Expected: `smi_review.quality.sources.published_at(member, 's') is None`.)
- Scope: docs only for the binding variant. Do not change `dates.py`, `reader.py` or `reads.py`. Edit AGENTS.md and its CLAUDE.md symlink pair as one source.

---

## C2 — The R124/R125 "account items null" check is vacuous; the R111 helper uses the observation-level rule
**Vote: REAL · MINOR · own_repro=true**

Evidence:
```
C2 support [('post-a', 'author_account'), ('post-b', 'author_account')]
C2 items 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00', None), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00', None)]
C2 R111 helper stored_published_at(observation)= 2026-06-06T00:00:00+00:00
real   C2 account-row 200 [('multi-account', 'handle', None, None), ('post-a', ...'2025-01-01T00:00:00+00:00'...), ('post-b', ...'2026-06-06T00:00:00+00:00'...)]
mutant: 11 passed, 145 deselected   (10 repository tests -k 'multi_post or published_at' + my probe)
mutant C2 account-row 200 [('multi-account', 'handle', '2026-06-06T00:00:00+00:00', None), ...]
```
- (a) The fixture has no account item, so `by_entity.get('multi-account', {'null'}) == {'null'}` (`tests/test_workspace_inspector.py:1214`) always passes. A rule that borrows a sibling's date for a subject with no `published_at` assertion passes every S10 date test. On an account item it gives post-b's date, which breaks AC4: "null when that subject has no such assertion, also when a sibling subject of the same observation has one". An account item is a reachable shape: an interpretation support row on an account assertion, or the current-mode fallback `member['assertion_ids'][0]` (`src/smi_campaigns/comparison.py:102-105`).
- (b) `stored_published_at(db, observation_id)` (`:927-930`, used at `:958`) returns the first observed date of the whole observation. That is the superseded rule. On the multi-post observation it returns post-b's date (above), which would fail a correct post-a item. It passes only because the R111 fixtures cite one dated subject.
- Severity: REVIEW.md "Tests that pass because they assert the implementation's own reading instead of the spec". The product output is correct on every input I probed, so this is MINOR (a coverage gap for the R124/R125 "account items null" clause). The fixtures are real tree inputs.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding, R124, R125 and R111): the tests must fail on a rule that gives a subject without a date assertion a sibling's date, and must check each item against its own subject.
- Failing test first: `tests/test_workspace_inspector.py::test_multi_post_account_item_has_null_published_at`, parametrized `both_dated` and `second_not_returned`. Input: `multi_post_observation(stack, ...)`, then add a `comparison_support(candidate_id, observation_id, source_assertion_id)` row for the account's `handle` assertion, then `inspect(app, candidate_id)`. Expected: `by_entity['multi-account'] == {'null'}` (no default), post-a `2025-01-01T00:00:00+00:00`, post-b as in R124/R125. Show that it fails under the `vmutant` shape (a sibling-borrowing replacement of `smi_ingestion.support.reader.subject_published_at`) and passes on a7c72cd.
- Add a new subject-bound helper, for example `stored_subject_published_at(db, assertion_id)`: the observed `published_at` of the entity of that assertion in its derivation, or None when values differ or any is non-text. Add a new test `test_observed_items_published_at_matches_their_own_subject` (frozen, current and the multi-post observation) that uses it. Non-binding: prefer new tests to editing `stored_published_at` and the existing test, to avoid new TEST_CHANGE diagnostics.
- Scope: tests only. No change to `src/`.

---

## C3 — A selected assertion whose stored value is a 5,000-digit integer gives 503 for the whole inspector read
**Vote: REAL · MINOR · own_repro=true**

Evidence (post-b's support row repointed with SQL to post-b's `published_at` assertion, the fixture M2 shape):
```
C3 unselected-date 5000 200 [('post-a', 'author_account', '2025-01-01T00:00:00+00:00', None), ('post-b', 'author_account', None, None)]
C3 support after SQL [('post-a', 'author_account'), ('post-b', 'published_at')]
C3 selected-date 5 200 governed [... ('post-b', 'published_at', None, None)]
C3 selected-date 4300 200 governed [... ('post-b', 'published_at', None, None)]
C3 selected-date 5000 503 source_free {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read"}
```
- The guarded date query (`reader.py:334-338`, `jsonb_typeof`) does not fail. The selected-entries query (`reader.py:295-300`) decodes `f.value` through the driver. A 5,000-digit integer goes over Python's int-string limit, the read raises, and the router gives 503. Post-a and every other member are lost. That breaks R126 ("200 … nothing raises at the driver decode") and S10-G15 ("the rest of the result stays").
- This is the same root class as the decided known issue S10-R2-C4 (driver-decoding loaders on tampered JSON), and the decode at `reader.py` is pre-existing (8761748:209). The new evidence is that this is the R126 input on the documented M2 shape (a support row that cites a `published_at` assertion). R126's own fixture never selects the date assertion, so its test cannot detect this case.
- Severity: MINOR. Only SQL can store a value over 4,300 digits (the importers' `json.loads` refuses it), so the input is synthetic. The row named is R126.

**CORRECTION INSTRUCTION (C3; covers the C3 class, the S10-R2-C4 root at `field_assertions.value`)**
- Behaviour (binding, R126 and S10-G15): an inspector read whose selected assertion has a stored value that the driver cannot decode returns 200. The other items of that member, the other members and the post-a dates are unchanged, and the post-b `published_at` is null. Nothing raises in `IngestedEvidence.read`. Layers: (1) `src/smi_ingestion/support/reader.py:295-300` reads `f.value` without the driver decode (for example `f.value::text`, then a guarded decode per row that catches `ValueError` and `RecursionError`); (2) `src/smi_campaigns/reads.py:_values` passes the item through; (3) the contract R126 or a new row, plus `docs/local-review.md`, state the shape.
- Non-binding, needs an Answerer decision: the shape of the unreadable item. S10-G15 suggests `{observation_id, assertion_id, field, unreadable: "<code>"}` with no value. That needs a new unreadable code, so it also changes R26 ("the three unreadable codes") and the client map. The alternative is `value: null` with the stored `state`, which hides the defect. Do not choose this without a decision.
- Failing test first: `tests/test_workspace_inspector.py::test_selected_assertion_with_huge_integer_keeps_the_inspector_read`, parametrized `published_at` and `author_account`. Input: `multi_post_observation(stack, 'observed')`. For `published_at`, use SQL to repoint post-b's `comparison_support` row to post-b's `published_at` assertion. Then set that assertion's value to the jsonb literal `'1' * 5000`. Expected: 200 `governed`, post-a items `2025-01-01T00:00:00+00:00`, the post-b item present with `published_at` null in the decided unreadable shape. Control: 4,300 digits gives 200 (as today).
- Scope: the decode in `IngestedEvidence.read` only. R128 still holds: decodable output and output without the keyword stay byte-for-byte unchanged for every existing caller. Do not touch `evidence_sets.manifest` or `executable_profile` (the remaining S10-R2-C4 instances) or the depth issue S10-R2-C3 unless the same guard covers them without other changes.

---

## C4 — Long `published_at` text skips the 2,000-character excerpt bound
**Vote: PRODUCT DECISION · MINOR (if accepted) · own_repro=true**

Evidence (post-a stored `published_at` set to `'2025-01-01 ' + '가'*2989`, 3,000 code points):
```
C4 200 [('post-a', 'author_account', '<len=3000>', None), ('post-b', 'author_account', '2026-06-06T00:00:00+00:00', None)]
```
(The last field is `truncated_fields`: absent.) `src/smi_review/workspace.py:42` exempts every `*_at` key.
- Reading A (code is correct): S10-R2-Q1 says that a shown date "is its stored value only when that value is text", so any stored text is the date. The Definitions excerpt bound exempts "date" values, and the 1 MiB `response_too_large` is a decided known limit (S10-M1).
- Reading B (defect): the bound covers "every source and human text value (JSON string that is not an ID, code, enum value or date)", and a 3,000-character text is not a date. So it must be cut with `truncated_fields`, or nulled like the S10-R2-C2 fix for links.
- The constraints settle the type (text vs non-text) but not over-bound text in a date key. The input needs SQL or the synthetic-fixture adapters (`json_fixture.py:53`, `html_fixture.py:73`) with `synthetic=true`, so MINOR at most.

**CORRECTION INSTRUCTION (C4; only if the Answerer takes reading B)**
- Behaviour: an observed item's `published_at` text longer than `DETAIL_EXCERPT` (2,000 code points) is either (B1) null, never listed in `truncated_fields`, which keeps the "dates are never cut" rule, or (B2) cut to 2,000 with `"published_at"` in the item's `truncated_fields`. The decision picks one. Apply it in `src/smi_campaigns/reads.py:_values` or `src/smi_review/workspace.py:excerpt`/`_text_key`, and update the contract Definitions and `docs/local-review.md:521`/`:527`.
- Failing test first: `tests/test_workspace_inspector.py::test_inspector_bounds_long_published_at_text`. Input: `multi_post_observation(stack, 'observed')`, then post-a `published_at` set to the text `'2025-01-01 ' + '가'*2989`. Expected: the B1 or B2 result on every post-a item; post-b unchanged; a 2,000-code-point date text unchanged (boundary control).
- Scope: the `published_at` key of observed items only. Other `*_at` keys are TIMESTAMPTZ values formatted by `_json_value`. Do not change `subject_published_at`.

---

## C5 — Interface docs still describe `IngestedEvidence.read` as an exact-ID read
**Vote: REAL · MINOR · own_repro=true**

Evidence (a reference that selects only post-a's `caption`):
```
C5 selected ['58bbeed3-…'] published_at assertion ids ['1398a943-…', '7f1cb610-…']
C5 returned [('58bbeed3-…', 'caption', '2025-01-01T00:00:00+00:00')]
```
- With `published_at=True`, `reader.py:334-338` reads `published_at` assertions that are not in `reference.assertion_ids`. AC4 permits this ("the item's subject's `published_at` field assertion … in the member's derivation"). But the docstring summary at `reader.py:248` still says "Read only exact selected IDs", and so do `docs/evidence-sets.md:9-12` ("reads … by exact IDs"; "`read` validates the explicit `SupportReference` membership"). AGENTS.md:5 ("Read pinned IDs") and :25 do not say that the date assertion need not be selected.
- Severity: MINOR, REVIEW.md "doc drift that misstates behaviour". The input is real: a published current-knowledge observation read through `KnowledgePublications.publish`/`IngestedEvidence`.

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding, REVIEW.md doc rule and AC4): the docstring summary at `src/smi_ingestion/support/reader.py:248`, `src/smi_ingestion/support/AGENTS.md` (:5 and :25) and `docs/evidence-sets.md:9-12` must state the following. With `published_at=True`, the read also reads the observed `published_at` field assertions of the returned entries' subjects in the nominated derivation, under the same purpose check, also when those assertions are not in `assertion_ids`. Without the keyword the read stays exact-ID. You can make this edit together with the C1 sentence at AGENTS.md:25, but the two have different root causes.
- Failing test first: `tests/test_workspace_inspector.py::test_published_at_keyword_reads_the_subject_date_outside_selected_ids`. Input: `multi_post_observation(stack, 'observed')`, a `SupportReference` with only post-a's `caption` assertion id, and `IngestedEvidence(store.db).read((reference,), HUMAN, published_at=True)`. Expected: the entry's `published_at == '2025-01-01T00:00:00+00:00'` (this locks the documented behaviour), and `docs/evidence-sets.md` contains `published_at=True`. This test passes on the code and fails on the docs today.
- Scope: docs and docstring only. No behaviour change.

---

Summary: REAL 4 (C1, C2, C3, C5; all MINOR), PRODUCT DECISION 1 (C4, MINOR if accepted), NOT REAL 0. No candidate is MAJOR or BLOCKER, so under v2.1 4.4 none needs a correction this round. All five become known issues if accepted. The correction instructions above are given for that record.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
