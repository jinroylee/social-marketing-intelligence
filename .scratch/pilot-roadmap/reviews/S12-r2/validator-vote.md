# S12 round 2 — Validator vote (blind third voter)

Activation: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/713c875817824846a4c97370d3fd1bed/tree`; `git rev-parse HEAD` = `9ad03c9e63efad5312d2faa0f943820d946a6233` (= pinned SHA); `git branch --show-current` = empty (detached HEAD). Product files = code head 6cc9225.

My own probes (written in this OUT directory, run only through `dbtest_lock.sh --managed validator`):
- `probes/v_probe_budgets.py` (C1, C2, C5) — run `validator-20261208015532-68025`, 2 passed (probe tests print, they do not assert).
- `probes/v_probe_interpretation.py` (C3) — run `validator-20261208015817-70378`, 3 passed.
- `probes/v_probe_loaders.py` (C4) — run `validator-20261208015913-71012`, 1 passed.
- `probes/v_product_ids.mjs` (C6) — `node` directly, no database.
Logs: `/Users/makinarocks/smi-h2/outputs/validator/713c875817824846a4c97370d3fd1bed/runs/<run_id>/stdout.log`. I did not rerun the full suite: the staged record and log (5970 passed at 6cc9225) are not contradicted.

Root-cause grouping: C1, C2 and C3 are one class. The 1 MiB response bound of R9/R13/R14 is proven for one fixture shape (AC6 "all 4-byte characters", 50 human criteria, short dates). It is not enforced for everything R1/R2/R3 admit. One correction instruction (CI-BUDGET) covers all three. C4 and C5 are siblings of the round 1 stored-value class (C6), but they have different layers, so they get separate instructions.

---

## C1 — Long publication dates make R9/R13/R14 return `response_too_large`

**Vote: REAL — MINOR** (own_repro=true)

Evidence (run `validator-20261208015532-68025`; build_f12 large=19, real R1/R4/R5, no SQL):
```text
C-date1040000 R1 200 request_bytes 1040745 None          # minimal W1 + publication_from with 1,040,000 fractional digits
C-date1040000 R5 200 generated   (23 selected)
C-date1040000 R9 200 1042619 None
C-date1040000 R13?limit=1 200 1045019 None
C-date1040000 R14?limit=1 500 374 response_too_large
C-date1040000 R13 500 374 response_too_large            # default 20
C-date1040000 R14 500 374 response_too_large
C-date1040000 R13?limit=23 500 374 response_too_large
C-date1040000 R14?limit=23 500 374 response_too_large
# Threshold with the AC6 worst criteria (50 x 4-byte, real candidates):
A-emoji (normal dates)  R14?limit=23 200 870845   R13?limit=23 200 800904   R9 200 450942
B-emoji+date40000       R14?limit=23 200 910869   (each digit adds 1 byte, once)
```
Cause: `src/smi_review/workspace.py:36` exempts the four date keys from the cut (decided S12-R1-C67). `check_brief` (`src/smi_review/decisions/commands.py:80-104`) has no length bound for `publication_from`/`publication_to`. The date reaches `result_statement.time_window` (`src/smi_campaigns/reads.py:1025`), which is outside the paged list, so a smaller `limit` cannot help.

Severity: MINOR, because the input is real but rare. It is reachable through the public R1 API (no tamper), but it needs about 180,000 or more fractional-second digits, even with the AC6 worst criteria. The contract states its byte guarantees for bounded inputs: AC6 says "the largest valid input (50 criteria, each `id` of 100 … `label` and `value` of 500 code points …)", and AC8 says "With every bound at its maximum, the R9 response is at most 1,048,576 bytes". AC8 gives dates no bound. The S12-Q3 "always stays at or below 1 MiB" sentence is about brief *lists*. I do not apply the partial-correction rule. This is not the C8 paging defect (it fails at `limit=1`). It comes from the C7 date exemption (accepted MINOR) together with the missing write bound, which round 1 marked non-binding.

Correction: **CI-BUDGET** (below), date layer.

## C2 — U+0001 criteria (6-byte JSON escapes) make R14 default/max and R13 max pages exceed 1 MiB

**Vote: REAL — MAJOR** (own_repro=true)

Evidence (same run; 50 criteria, each `id` 98×U+0001+2 digits, `label`/`value` 500×U+0001; real R1/R4/R5):
```text
D-control R1 200 request_bytes 333716 None
D-control R5 200 generated   (selected_count 23)
D-control R9 200 668542 None
D-control R13?limit=1 200 372664    D-control R14?limit=1 200 382690
D-control R13 200 1031162           D-control R14 500 374 response_too_large      # default 20
D-control R13?limit=23 500 374 response_too_large
D-control R14?limit=23 500 374 response_too_large
Control A-emoji (contract fixture, 4-byte): R14 default 200 788109; R14 limit 23 200 870845
```
`json_response` (`src/smi_review/api/contracts.py:234-239`) serialises with `ensure_ascii=False`, so a C0 control character costs 6 bytes, more than the contract's 4-byte "worst" character. AC8 does not forbid it (R1 accepted it; tabs, by contrast, were refused by the owner: `D2-tab R1 400 invalid_brief.criterion`).

Severity: MAJOR under the partial-correction rule (REVIEW.md, checkpoint 10 theme A). Round 1 C8 (MAJOR) was accepted with the binding S12-R1-C8 "selected items come in pages (1 to 23, default 20 …) so that each page stays at or below 1 MiB" and S12-G2 "with the largest valid input, each page must stay at or below 1 MiB". This input is within the AC6 bounds counted in code points (50 criteria, 100/500/500), it is admitted by public R1 (real, not synthetic), and the R14 default page still fails. The AC5/AC6 parenthesis "all 4-byte characters" names the wrong worst case; it does not narrow the binding sentence. Note for the tally: the input is very unusual, so a MINOR reading is possible if the partial rule is held not to apply.

Correction: **CI-BUDGET**, page layer.

## C3 — A selected additive interpretation on top of the AC6 worst brief makes R13/R14 pages exceed 1 MiB

**Vote: REAL — MAJOR** (own_repro=true)

Evidence (run `validator-20261208015817-70378`; 50 AC6-worst human criteria (4-byte); simulated Responses transport from `tests/test_criteria_interpretation.configured` with route `max_output_tokens=10000` (the owner maximum for simulation, `src/smi_campaigns/responses/__init__.py:62`), `max_response_bytes=400000`; R3, R4 and R5 with the interpretation ID):
```text
moderate-5x(id12,text60)  R3 200 succeeded; R14?limit=23 200 890063; R13?limit=23 200 819582
twenty-20x(id40,text200)  R3 200 succeeded; R14?limit=23 200 966313; R13?limit=23 200 894452
max-20x(id500,text500)    R3 200 succeeded; R4 200; R5 200 generated
max-20x(id500,text500)    R13?limit=1 200 301012   R14?limit=1 200 310324
max-20x(id500,text500)    R13 200 1014611          R14 500 374 response_too_large    # default 20
max-20x(id500,text500)    R13?limit=23 500 374 response_too_large
max-20x(id500,text500)    R14?limit=23 500 374 response_too_large
```
The owner admits 1-20 additions, each value ≤ 500 code points, with IDs re-namespaced to `generated:<interpretation_id>:<id>` (`src/smi_campaigns/interpretation/__init__.py:38-53`). So the pinned profile can hold 70 criteria with IDs up to about 547 code points. The fixed limits `COMPARISON_PAGE_LIMIT = SHORTLIST_PAGE_LIMIT = 23` (`src/smi_campaigns/reads.py:712-713`) were sized for 50 criteria of 100-code-point IDs. The curation dialog prefill `readAllSelected` (`src/smi_review/static/client/decision-results.mjs:41-50`) always asks for `limit=23`, so it cannot open such a shortlist.

Severity: MAJOR. The same partial-correction rule as C2 applies: C8's binding S12-R1-C8/S12-G2 sentence fails at the R14 default page on real input. The documented path is AC1 (explicit interpretation selection with R4/R5), and the model output is within the installed owner's validated bounds. The documented simulation configuration (`docs/development.md`, `[routes.model]` with configured `criteria`) can produce it from a file. The 1 MiB promise in `docs/local-review.md:85` ("A worst page of 23 items stays at or below 1 MiB") is also wrong for this input.

Correction: **CI-BUDGET**, page layer (generated criteria).

### CORRECTION INSTRUCTION CI-BUDGET (covers C1, C2, C3; one root cause)

Template rule: the class (R14 page over 1 MiB) was accepted in round 1 (C8) in the same files. Three siblings remain, so the fix must change the method. Fixing the next fixture variant is not enough.

- **Behaviour to reach (binding):** for every brief that R1/R2 admit and every profile that R3 can make selectable, R9, R13 and R14 never return `response_too_large`. Every R13/R14 page (any `limit` 1-23, default 20, any `cursor`) is HTTP 200 and at most 1,048,576 bytes. The union of the pages holds each item exactly once, in rank/position order. Sources: S12-G2 and S12-R1-C8 ("each page stays at or below 1 MiB"), AC5 and AC6 (page bound), AC8 (R9 ≤ 1,048,576 bytes), AC16 (reopen), and S12-R1-C67 (dates returned unchanged, never cut). The `limit` range 1-23, the default 20, the cursor domain (0-99) and the response keys stay as they are.
- **Method (binding as a method; the exact numbers are non-binding):** use one total byte boundary in two layers, not a bigger fixture.
  1. *Write layer (C1):* `check_brief` (`src/smi_review/decisions/commands.py`) refuses a `publication_from` or `publication_to` longer than a fixed code-point bound, with 400 `invalid_request` and the existing reason `invalid_brief_window` (it is already in `faults.BRIEF_REASONS` and in the EN/KO catalogs, so `REASONS` does not change). The bound must accept the E80 date (3,026 code points) unchanged. 4,096 is suggested (non-binding). It never cuts a date. This adds a sentence to AC8 and to `docs/local-review.md`, so the lead must confirm the number with the contract owner.
  2. *Page layer (C2, C3):* R13 and R14 fill each page item by item. They stop before the next item would make the serialised response (the same `json.dumps(..., ensure_ascii=False, separators=(',', ':'))` that `json_response` uses, against `MAX_BYTES`) larger than 1,048,576 bytes. `limit` is then a maximum. When a page stops early, `next_cursor` is the rank index/position of its last item and is not null. The measurement is taken on the composed envelope in `src/smi_review/decisions/governed.py` (`Governed.comparison` / `Governed.shortlist`). The owner page reads (`read_comparison_page`, `read_shortlist_view` in `src/smi_campaigns/reads.py`) keep their `after`/`limit` interface. Recommended (non-binding): retry with a smaller `limit`, or trim the composed list and recompute `next_cursor`. The header (criteria, statement, coverage) plus one item must always fit. Check that against the worst admitted profile: 70 criteria, IDs about 547 code points, labels/values 500, 6 bytes per code point, and dates at the new bound. The client needs no change: it already follows `next_cursor` (`readAllSelected`, shortlist screen paging). AC5 and AC6 must say "a page holds at most `limit` items, and fewer when the next item would pass 1,048,576 bytes". `docs/local-review.md:85` must drop "A worst page of 23 items stays at or below 1 MiB" or restate it. The contract owner confirms the text.
- **Failing regression tests to commit first** (in `tests/test_decisions_governed_bounds.py`; helpers `build_f12`, `start`, `compare`, `recommend`, `all_selected`, `all_candidates`, `MIB`, `raw_get`):
  1. `test_r13_r14_pages_fit_for_six_byte_criteria`. Input: `build_f12(stack, tmp_path, large=19)`. R1 with 50 optional `brand_mention` criteria, `id` = `'\u0001'*98 + f'{i:02d}'`, `label`/`value` = `'\u0001'*500` (value `BRAND_B1` for i=0). Then R4 and R5 deterministic (23 selected). Expected: R13 and R14 at `limit=1`, no limit and `limit=23` are each 200 and ≤ MIB, and following `next_cursor` gives all 23 items once, in order. Today: R14 default → 500.
  2. `test_r13_r14_pages_fit_with_a_maximal_selected_interpretation`. Input: the same fixture with 50 AC6-worst emoji criteria. Use a simulated interpretation (`configured(...)` with the route at `max_output_tokens=10000`) that returns 20 criteria with `id` 500 × `'z'` (distinct prefixes) and `label`/`value` 500 × `'z'`. Then R3, R4 and R5 with that `interpretation_id`. Expected: the same as test 1. Today: R14 default → 500.
  3. `tests/test_decisions_commands.py::test_r1_refuses_an_overlong_publication_date`. Input: R1 with W1 and `publication_from` = `'2025-01-01T00:00:00.' + '1'*1_040_000 + '+00:00'`, and separately `publication_to` the same. Expected: 400 `invalid_request`, reason `invalid_brief_window`, `counts` unchanged. Control: the E80 3,000-digit date gives 200, and R9 returns it unchanged.
  4. Theme-B test for one input outside the listed kinds: the C2 control-character criteria **and** the 20-addition interpretation made of the same 6-byte character **and** both dates at the new bound, together. Expected: every R13/R14 page is 200 and ≤ MIB, the union is complete, and R9 is 200 and ≤ MIB.
- **Scope limits:** `check_brief` (date bound only); the R13/R14 page composition in `governed.py` (and the owner page reads only if the boundary needs them); the AC5/AC6/AC8 text and `docs/local-review.md`. Do not change stored rows, the cut rules or the `_EXEMPT` set (S12-R1-C67), the `limit` range/default or the cursor domain (S12-R1-C8), R5/R6 semantics, the interpretation owner's validation, `REASONS` or the client. E14, E69 and E78 must still pass unchanged.

---

## C4 — Native JSON owner loaders reached by R13/R14/R15 turn an undecodable stored value into 503

**Vote: REAL — MINOR** (own_repro=true; synthetic input)

Evidence (run `validator-20261208015913-71012`; F12, R1/R4/R5; whole column set to a 5,000-digit integer, then restored):
```text
baseline R13 (200, None) R14 (200, None)
tamper knowledge_query_results.unknowns rows 2 R13 (503, 'unavailable') R14 (503, 'unavailable')
tamper knowledge_query_results.coverage rows 2 R13 (503, 'unavailable') R14 (503, 'unavailable')
tamper source_observations.coverage rows 4 R13 (503, 'unavailable') R14 (503, 'unavailable')
tamper knowledge_assertions.value rows 4 R13 (503, 'unavailable') R14 (503, 'unavailable')
tamper comparison_drafts.coverage rows 2 R13 (200, None) R14 (200, None)     # campaign column decoded from text: control
restored R13 (200, None) R14 (200, None)
```
These four columns confirm the class. I did not repeat the other 18 columns or R15; for those I rely on the hunter's inventory. AC5 says "Stored values (all S12 reads): a read decodes each stored JSON value with the installed loader rule … (`_decode`) … The read then returns 200". The owner readers (`KnowledgeQueries`, ingestion support reader and the others listed in the candidate) use psycopg's native json/jsonb loader. That loader raises `ValueError` above 4,300 digits, `owner_call` does not map it, and so the read becomes 503.

Severity: MINOR. AC5 fails, but only after an SQL tamper: no producer writes such a value, so the input is synthetic, and synthetic input is MINOR at most. The loader defect is PRE-EXISTING in S04-S10 owners (those files are unchanged in 5460afe..6cc9225). S12 newly exposes it through R13/R14/R15.

### CORRECTION INSTRUCTION C4
- **Behaviour to reach (binding, AC5 stored-value rule; E24 shape):** R9-R17 return 200 when any stored JSON value that they reach through any owner cannot be decoded (more than 4,300 digits) or nests deeper than 32. The affected value becomes `{"state": "unreadable", "code": <code>}`, other values stay unchanged, and nothing is written.
- **Method (binding as a method, theme B: 22 sibling columns):** use one decoding boundary, not a per-column patch. Every JSON column that an S12 read reaches is decoded by one loader that applies the `_decode` rule (`src/smi_campaigns/reads.py:54`) and returns one unreadable marker instead of raising. The owner code that receives the marker treats it as an unreadable value. Recommended (non-binding): register json/jsonb loaders once in the shared connection factory (`smi_ingestion.db.Database`) for the S12 read connections, or select these columns `::text` and decode them with `decode_stored`. Unreadable codes beyond E24 are non-binding and need AC14 EN/KO catalog keys.
- **Failing regression test to commit first:** `tests/test_decisions_governed.py::test_e79_owner_native_json_columns_are_unreadable_not_503`. Input: F12-tiktok with one completion and R8. One column at a time (then restore), set each of the 22 columns that the candidate lists to a 5,000-digit integer. Then read R13, R14 and R15. Expected: each 200, never 503; the affected value is the unreadable marker; other `data` keys equal the untampered read. Theme-B input outside the listed kind: `knowledge_query_results.unknowns` = 33 nested arrays (the native loader accepts this, `_decode` refuses it). Expected: 200, with the value unreadable (not emitted literally).
- **Scope limits:** read paths only; no schema or stored-data change. The loader defect belongs to the S04-S10 owners (pre-existing). A change to their readers needs explicit owner approval. Without it, the lead records C4 as a known issue. Do not change write paths or the existing S10 inspector behaviour beyond the marker.

---

## C5 — Wrong-type nested criterion fields in a stored executable profile stay readable

**Vote: REAL — MINOR** (own_repro=true; synthetic input)

Evidence (run `validator-20261208015532-68025`, `test_validator_nested_profile_tamper`; `jsonb_set(executable_profile,'{criteria,0,<key>}',v)` on brief B, one value after another):
```text
tamper value true                    R13 200 True              R14 200 True              R9 200 True
tamper operator 42                   R13 200 42                R14 200 42                R9 200 42
tamper importance 9007199254740992   R13 200 9007199254740992  R14 200 9007199254740992  R9 200 9007199254740992
tamper unknown_handling [1]          R13 200 [1]               R14 200 [1]               R9 200 [1]
```
`_readable_profile` (`src/smi_campaigns/reads.py:436-438`) checks only `id`, `label` and `kind` as strings and `required` as a bool. AC5 says the value is unreadable "when a key has the wrong type". So R9 `executable_profile` and R13/R14 `data.criteria` should be `{state: unreadable, code: campaign_brief_unreadable}`. I also confirmed R9, an extra instance that the candidate does not list, and `unknown_handling`, a fourth key.

Severity: MINOR. AC5 fails, but only after an SQL tamper: no writer stores these types (`structured_profile` and interpretation `_interpret` write strings/bools), so the input is synthetic.

### CORRECTION INSTRUCTION C5
- **Behaviour to reach (binding, AC5 "a key has the wrong type"; E24 code `campaign_brief_unreadable`):** a stored brief or interpretation executable profile in which any criterion key has a type other than the one its writer stores is unreadable as a whole. Then R9 `data.executable_profile`, R12 `generated_criteria`, and R13/R14 `data.criteria` are `{"state": "unreadable", "code": "campaign_brief_unreadable"}`, and other keys stay unchanged.
- **Method (binding as a method, because the class was accepted in round 1 in this file):** replace the ad-hoc checks with one stored-profile parser, a single key → type table taken from the writers (`structured_profile` in `src/smi_campaigns/comparison.py:18`, `_interpret` in `src/smi_campaigns/interpretation/__init__.py`). It covers `id`, `label`, `kind`, `operator`, `unknown_handling`, `importance` and `basis` as str, `value` as str or null, and `required` as bool. Each key that is present must match; the keys that the writers always store must be present. All three call sites of `_readable_profile` (`reads.py:657`, `:704`, `:904`) use this parser. Enum membership checks are non-binding. Legacy null profiles stay `null`.
- **Failing regression test to commit first:** `tests/test_decisions_governed.py::test_e79_profile_criterion_leaf_of_a_wrong_type_is_unreadable`. Input: F12, R1, R4 and R5 deterministic. For each of (`value`, `true`), (`operator`, `42`), (`importance`, `9007199254740992`) and the outside-list input (`unknown_handling`, `[1]`): `jsonb_set` on `criteria,0`, read R9, R13 and R14, then restore. Expected: the unreadable marker in R9 `executable_profile` and in R13/R14 `data.criteria`, with the other `data` keys equal to the untampered read. Control: `value` = `null` stays readable.
- **Scope limits:** the profile readability parser in `src/smi_campaigns/reads.py` only. No writer or stored-row change, and no new unreadable code.

---

## C6 — Revising a brief in the client splits and trims saved product IDs that contain a comma, newline or surrounding space

**Vote: REAL — MINOR** (own_repro=true)

Evidence (`node probes/v_product_ids.mjs`, which imports the shipped `decision-briefs.mjs` and runs `briefDocument(briefDraft(doc))`):
```text
{"before":["launch,2026"],"after":["launch","2026"],"unchanged":false}
{"before":["launch\n2026"],"after":["launch","2026"],"unchanged":false}
{"before":[" launch-2026 "],"after":["launch-2026"],"unchanged":false}
{"before":["p1-lumen-serum","p2-velvet-balm"],"after":["p1-lumen-serum","p2-velvet-balm"],"unchanged":true}
```
`briefDraft` joins with `', '` (`src/smi_review/static/client/decision-briefs.mjs:46`), and `briefDocument` splits on `[,\n]` and trims (`:26`, `:62`). The catalog owner requires only a non-blank ID (`src/smi_knowledge/catalog.py:43-44`), and AC8 checks only length and membership, so such IDs can be registered and saved. The `briefDraft` doc comment says "every text value stays unchanged". AC15 parity: the legacy form sent each exact catalog ID (checkbox per product). A revise that does not touch the product field must send the saved product scope unchanged (AC13 revise).

Severity: MINOR, because the input is real but rare (catalog IDs with commas, newlines or edge spaces are unusual, but the owner and the API accept them). The result is a refusal (`brief_product_scope_invalid`) or a silently changed product scope.

### CORRECTION INSTRUCTION C6
- **Behaviour to reach (binding, AC13 revise and AC15 parity):** opening the revise form from an R9 document and submitting it without editing the product field sends `product_ids` exactly as saved (same strings, same order). Recommended (non-binding): keep `product_ids` as a list of exact IDs in the draft (one entry or checkbox per ID), or send the saved list unchanged unless the person edited the field. The platforms splitter has the same pattern but is pre-existing legacy behaviour, so a change there is non-binding.
- **Failing regression test to commit first:** `tests/client/decisions.test.mjs`, test "revise keeps saved product IDs exactly". Input: `briefDraft` of documents with `product_ids` `['launch,2026']`, `['launch\n2026']` and `[' launch-2026 ']`, then `briefDocument` of the unedited draft. Expected: `product_ids` deep-equal to the input. Control: `['p1-lumen-serum','p2-velvet-balm']` is unchanged, and an edited field still splits as the help text says.
- **Scope limits:** `src/smi_review/static/client/decision-briefs.mjs` (draft and document helpers and the product field), plus the AC14 catalog keys only if new field text is added. No server, API or bound change.

---

## C7 — Contract AC2 contradicts itself on R7 as a request-conflict receiver

**Vote: REAL — MINOR** (own_repro=true; contract/doc drift). **The candidate names the wrong bullet.**

Evidence: the staged contract AC2 lines 86-87. Bullet 6 lists "R6, R7 `shortlist_request_conflict`". Bullet 7 says "R7 records no request ID: its body is `{}` … R7 is never the holder or the target of a request conflict". The code and tests side with **bullet 6**:
- `src/smi_review/decisions/commands.py:329-338`: `parse_admit` takes the four-key envelope (`request_id`, `target`, `expected_head`, `payload`; only the payload must be `{}`), and `admit` calls `self._own_request(command['request_id'], 'shortlist_request_conflict', frozenset(), None)`. So R7 holds nothing but is refused when another command holds the ID.
- `tests/test_decisions_request_identity.py:160-166` `test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict` asserts 409 `shortlist_request_conflict` for R7.
- `docs/local-review.md:97` also lists "R6 and R7 `shortlist_request_conflict`", which is consistent with the code.

So "its body is `{}`" and "never … the target" in bullet 7 are wrong. Bullet 6 is right. The decided rule S12-R1-C2 ("R7 records no request ID … a reused request ID is refused only against commands that save a request record") is about the *holder* and is met.

Severity: MINOR (contract text drift that misstates behaviour; there is no code defect).

### CORRECTION INSTRUCTION C7
- **Behaviour to reach (binding, S12-R1-C2):** AC2 bullet 7 reads: "R7 records no request ID and saves no request record, so it is never the holder of a request conflict. Its body has the four command keys with `payload` `{}`. An R7 whose `request_id` another command holds gives 409 `conflict`, reason `shortlist_request_conflict` (bullet 6)." Keep bullet 6 unchanged. Do **not** remove R7 from bullet 6: that would contradict the installed code, the GF1 test and `docs/local-review.md:97`.
- **Failing regression test to commit first:** none new. The existing `tests/test_decisions_request_identity.py::test_gf1_r7_with_a_request_id_of_a_shortlist_is_a_shortlist_request_conflict` already pins the behaviour. If the docs tests use a phrase list, add a check that the AC2/docs text does not say "R7 is never … the target".
- **Scope limits:** contract text (`S12-contract.md` AC2 bullet 7) only. No code, test or `docs/local-review.md` change.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
