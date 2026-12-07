# S12 review round 3: candidates (merged; no votes)

Review head: worktree 22a2a4ba (code equals 42079b91db47). Ticket base: 5460afeec3b5c26901d48767cdc8d208e706d04f. Correction range: 6cc9225..42079b9. Full range: 5460afe..42079b9.
Sources: OUT/verify-r2.md (verify step: C2 PARTIAL, C3 FIXED), OUT/hunt-L1.md, hunt-L2.md, hunt-L3.md, hunt-L4.md. Probe files are under OUT/probes/ (OUT = the directory of this file).
Baseline check: for each candidate the lead ran `git show 5460afe:<path>` (base route list `src/smi_review/workspace.py:289-295` has only the S10/S17 reads and `POST /preferences/locale`; `src/smi_review/decisions/` does not exist at the base), and the hunters' own base checks are cited.
Decided list: none of these is on S12-decided.md. Where a candidate touches a decided item, the new evidence is stated.
Round 3 rule: only MAJOR and BLOCKER findings are corrected; an accepted MINOR becomes a known issue.

| ID | Lens(es) | Tag | Proposed severity | Input | PRE-EXISTING |
|---|---|---|---|---|---|
| C1 | verify (PARTIAL of R2 C2) | spec-intent / hostile-input | MAJOR | REAL | no |
| C2 | L1 | spec-intent, test-gap | MAJOR | REAL | no |
| C3 | L1, L3 | composition-order, spec-intent | MINOR | REAL | no |
| C4 | L1 | spec-intent, behaviour-change | MAJOR | REAL | no (the S10 size limit it depends on is pre-existing and documented) |
| C5 | L4 | registry-drift, doc-drift | MAJOR | REAL | no |
| C6 | L2 | text-unicode, hostile-input | MINOR | REAL (rare, API only) | no |
| C7 | L2 | hostile-input | MINOR | SYNTHETIC | no |
| C8 | L2 | hostile-input, text-unicode | MINOR | rare provider output (synthetic in the probe) | yes |
| C9 | L3 | composition-order | MINOR | REAL path, SYNTHETIC 500 | no |
| C10 | L3 | behaviour-change | MINOR | REAL | no (value unchanged since base; the route it names was retired by S12) |
| C11 | L4 | registry-drift | MINOR | SYNTHETIC | no |

Counts: 11 candidates. By proposed severity: MAJOR 4 (C1, C2, C4, C5), MINOR 7. By input: REAL 7 (C1-C6, C10; C6 rare), SYNTHETIC or synthetic trigger 4 (C7, C8, C9 (real growth path, synthetic 500), C11). PRE-EXISTING: 1 (C8).

---

## C1: R14 is 500 `response_too_large` at every `limit` for a curated revision whose R6 request repeats valid `support_ids` or gap codes
- Lens: verify step (PARTIAL of the accepted MAJOR R2 C2 / binding S12-R2-C2). Related synthetic instance: C7 (c).
- Tag: spec-intent / hostile-input. Proposed severity: MAJOR. Input: REAL. PRE-EXISTING: no. At the base the owner already stored the lists as sent (`git show 5460afe:src/smi_campaigns/store.py` lines 765-766 set inclusion, 791 `list(selection.support_ids)`), but the R6 JSON route, the R14 read and its 1 MiB bound are new in S12.
- File:line: `src/smi_campaigns/store.py:759-760`, `:765` (set-inclusion checks only), `:781-784` (stores `list(selection.support_ids)` and `list(selection.acknowledged_unknowns)` with duplicates; the request digest at `:721-723` removes duplicates, the stored row does not); `src/smi_campaigns/reads.py:1157-1170` (R14 returns each entry, and one full evidence claim for each `support_ids` entry); `src/smi_review/decisions/governed.py:129-133` (`_fitted` always holds the first item); `src/smi_review/api/contracts.py:257-258` (500).
- Expected: S12-R2-C2 (constraints): "with the largest valid input, one item and the page header must always fit within 1 MiB". AC5 (contract line 116): "Each page, at each `limit` and `cursor`, is HTTP 200 and at most 1,048,576 bytes". R2-accepted C2 behaviour: "R9, R13 and R14 never return `response_too_large`". AC16 (reopen).
- Actual: R6 returns 200 `confirmed` (version 2). Every R14 read of the new revision is 500 `response_too_large` (374 bytes) at `limit=1` and at the default. The browser shortlist screen shows the error, and the curation dialog (`readAllSelected`) cannot seed from this revision.
- Reproduction (verbatim from OUT/verify-r2.md): F12 (`build_f12`); R1 default brief; R5 `deterministic`; take one available R14 selected item `item` with `support_ids` (1 ID); R6 with `selections: [{candidate_id, reason: 'Fits the brief', support_ids: item.support_ids * 18000, acknowledged_unknowns: full_gaps(item)}]`, `confirmed: true`, `expected_head` 1 (payload 720,317 bytes) → `confirmed`; `GET /api/v1/shortlists/{new}?limit=1` → 500. Second form: 50 \u0001 criteria (`_control_criteria()`, `large=19`), R5, R6 with `acknowledged_unknowns` = the gap list plus the non-criterion gaps repeated (payload 899,887 bytes) → R14 `limit=1` 500.
  Probe: `OUT/probes/verify/test_probe_r14_requested_lists.py`. Command (from the tree): `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --rootdir . <OUT>/probes/verify/test_probe_r14_requested_lists.py`. Literal output (excerpt):
  ```
  PROBE R6 support duplicates: request payload bytes 720317 receipt {'status': 'confirmed', 'shortlist_id': '658fd4cc-4f78-4d5c-bd6d-a5b8c3a6dc04', 'version': 2}
  PROBE support-dup R14?limit=1: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  PROBE support-dup R14(default): status=500 bytes=374 detail={'code': 'response_too_large', ...}
  PROBE R6 acknowledged duplicates (six-byte criteria): request payload bytes 899887 receipt {'status': 'confirmed', ...}
  PROBE ack-dup-six-byte R14?limit=1: status=500 bytes=374 detail={'code': 'response_too_large', ...}
  ```
- Real/synthetic: REAL: one human R6 request through the documented public route (`docs/local-review.md:70`, `:240`; contract line 61), below the 1 MiB request cap, with only valid support IDs and gap codes; no SQL. The browser client removes duplicates (`supportChoices` uses a `Set`), so the path is the API.
- All instances: R14 selected item `support_ids`, `evidence` (one claim per `support_ids` entry), `acknowledged_unknowns`; every R14 page that holds the item; the curation dialog seed; AC16 reopen of that revision.

## C2: R9 is 500 `response_too_large` for a brief that R1 admits with every AC8 bound at its maximum in 6-byte text
- Lens: L1. Tag: spec-intent, test-gap. Proposed severity: MAJOR. Input: REAL. PRE-EXISTING: no (R9 and `src/smi_review/decisions/history.py` do not exist at the base).
- New evidence against the decided list: R2-C1 (known issue) is long publication dates; this input has no dates. The round 2 fix changed only R13/R14.
- File:line: `src/smi_review/decisions/history.py:68-78` (R9 returns `document` and `executable_profile`; the human profile repeats all 50 criteria: `src/smi_campaigns/comparison.py:18-24`); `src/smi_campaigns/reads.py` `read_brief`. No size rule for R9.
- Expected: AC8 "With every bound at its maximum, the R9 response is at most 1,048,576 bytes"; S12-Q3 "bound any other brief list so that an exact brief read always stays at or below 1 MiB"; AC16 (reopen); R2-accepted C2 behaviour "for every brief that R1/R2 admit ... R9 ... never return `response_too_large`".
- Actual: R1 accepts the brief (body 722,412 bytes, 200). R9 is HTTP 500 `response_too_large`; R9 `data` alone is about 1,058,596 bytes because the 50 criteria come twice. E15 tests only 4-byte emoji (714,616 bytes of `data`). The interpretation screen loads R9 first (`src/smi_review/static/client/decision-briefs.mjs:479`), so it shows only the error and builds no R3/R4/R5 action.
- Reproduction: `OUT/probes/L1/test_l1_sizes.py::test_l1_r9_of_an_admitted_six_byte_worst_brief` (managed wrapper, `-c pyproject.toml --rootdir .`; run `review-20261208045245-346`). Literal output:
  `R1 body bytes 722412 R1 status 200; R9 status 500 R9 bytes 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`
  Pure estimate: `OUT/probes/L1/estimate_sizes.py` → `u0001 R1 body 720915 R9 data 1058596 R10 data limit=50 1211131 cap 1048576` (`emoji ... R9 data 714616`).
- Real/synthetic: REAL (public R1 with free text of U+0001, which the round 2 tests already treat as admitted input; JSON writes it as 6 bytes).
- All instances: R9 (`document` + `executable_profile`). R12, R11, R17 stay below the cap (hunter estimate). R10: see C3.

## C3: R10 brief history at a valid `limit` 44-50 is 500 `response_too_large`
- Lenses: L1 (S12-R3-L1-2), L3 (S12-R3-L3-1); merged duplicates. Tag: composition-order, spec-intent. Proposed severity: MINOR (the lead proposes; the default page of 20 fits, and only an explicit API `limit` of 44-50 fails). Input: REAL. PRE-EXISTING: no (`history.py` absent at the base).
- File:line: `src/smi_review/decisions/history.py:80-85` (`History.briefs`); `src/smi_campaigns/reads.py:538-563` (`brief_page`, `LIMIT limit+1`, no byte rule); `src/smi_review/api/contracts.py:254-259` (`json_response` raises `response_too_large`).
- Expected: contract AC8 (line 140) "R10 and R11 page by version, newest first. `limit` is 1–50, default 20"; contract E04 "R10 `limit=50` → 200"; `docs/local-review.md:133` "History pages (R10, R11 and R17): `limit` is from 1 to 50, default 20".
- Actual: `limit=43` is 200 with 1,041,808 bytes; `limit` 44-50 is 500 `response_too_large`; the page does not stop early and gives no `next_cursor`.
- Reproduction (L3): `OUT/probes/L3/test_l3_r10_page_size.py`, command form `dbtest_lock.sh --managed review -- uv run --locked env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests pytest -q -p no:cacheprovider -p conftest -s <probe>`. Input: public R1, then 49 public R2, each `objective` and `target_market` of 2,000 × U+0001. Literal output:
  ```
  PROBE R10 (default): status=200 bytes=484705 detail=(20, '31')
  PROBE R10?limit=40: status=200 bytes=969145 detail=(40, '11')
  PROBE R10?limit=43: status=200 bytes=1041808 detail=(43, '8')
  PROBE R10?limit=44: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  PROBE R10?limit=50: status=500 bytes=374 detail={'code': 'response_too_large', ...}
  PROBE R10?limit=50&cursor=50: status=500 bytes=374 detail={'code': 'response_too_large', ...}
  ```
  Reproduction (L1): `OUT/probes/L1/test_l1_sizes.py::test_l1_r10_page_of_fifty_six_byte_brief_versions` → `R10 by limit {20: (200, 484705, None), 40: (200, 969145, None), 43: (200, 1041808, None), 50: (500, 374, 'response_too_large')}`
- Real/synthetic: REAL (public R1/R2 inside the AC8 bounds). The browser history pane (`decision-briefs.mjs:283`) uses the default 20.
- All instances: R10. R11 and R17 items are small at `limit` 50 (L3 checked).

## C4: the S12 screens read the heads from the unbounded S10 detail, so after two E15 briefs the edit form does not open and R5/R6 are sent with `expected_head: null`
- Lens: L1 (S12-R3-L1-3). Tag: spec-intent, behaviour-change. Proposed severity: MAJOR. Input: REAL. PRE-EXISTING: no. The S10 detail size limit is pre-existing and documented (`git show 5460afe:docs/local-review.md` line 532: "A response that is still over 1 MiB after the cut fails with `response_too_large`. This is a known limit."); the S12 client's dependence on it is new.
- File:line: `src/smi_review/static/client/decision-ui.mjs:177-183` (`readHeads` reads `GET /api/v1/campaigns/{id}`, which returns every brief version with its document and profile: `src/smi_campaigns/reads.py:134-180`). Callers: `decision-briefs.mjs:192` (edit-brief form), `decision-briefs.mjs:426,472,479` (R5 heads), `decision-results.mjs:251,300` (R6 heads).
- Expected: AC13 (brief form create and revise, recommend action, curation dialog); AC2/AC13 "A 409 shows the current heads ... a reload button reads the current state"; spec §Failure and recovery; AC15 parity for the retired `GET /campaigns/{id}/edit`. The S12 reads already carry the heads (R9 `current_brief_version`, R14 `current_shortlist_version`, R15 both).
- Actual: after R1 and one R2 of `worst_brief()`, `GET /api/v1/campaigns/{id}` is 500 `response_too_large` while R9 of both briefs is 200. The edit-brief screen shows only the error and no form; the recommend action sends `expected_head: null` (R5 refuses it with 400 `invalid_request`); the curation dialog sends `expectedHead: null` for R6 the same way.
- Reproduction:
  - DB: `OUT/probes/L1/test_l1_sizes.py::test_l1_s10_heads_read_after_two_e15_worst_briefs` → `S10 detail after R1 (200, 658271) after R2 (500, 360, {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}) R9 statuses [200, 200]`
  - Client: `node --test OUT/probes/L1/heads_probe.test.mjs` (from the source tree) → `edit-brief: objective input present = false ; submit present = false ; error = response_too_large` and `recommend: POST count = 1 ; expected_head sent = null`.
- Real/synthetic: REAL (the contract's own E15 brief through public R1 then R2). A campaign with many moderate brief versions reaches the same state.
- All instances: edit-brief form, R5 recommend action, R6 curation dialog (every caller of `readHeads`).

## C5: a frozen-dataset comparison can hold more than 100 candidates; R13 then returns a `next_cursor` above 99 that R13 itself refuses with 400
- Lens: L4 (S12-R3-L4-1). Tag: registry-drift, doc-drift. Proposed severity: MAJOR. Input: REAL. PRE-EXISTING: no (the current-knowledge-only 100 cap at `comparison.py:62` is the same at the base, but R13, `read_comparison_page`, `MAX_POSITION` and the 0-99 cursor parser are new in S12).
- File:line: `src/smi_campaigns/comparison.py:39-40,62` (frozen path: one `marketer_known` candidate per known account plus every dataset author; the cap applies only `if current_knowledge`); `src/smi_campaigns/store.py:337` (`enumerate(candidates)` positions); `src/smi_campaigns/reads.py:714` (`MAX_POSITION = 99`), `:1085` (`next_after = page[-1]['position']`); `src/smi_review/decisions/governed.py:40` (`_POSITION = r'0|[1-9][0-9]?'`), `:127` (`_fitted` header sized with `'next_cursor': '99'`) and the R13 `_fitted` cursor; client `decision-results.mjs:234,239`.
- Expected: contract AC6 (line 121) "one candidate page of one comparison (100 candidates at most) ... the union of the pages holds each item exactly once"; AC6 (line 123) "`cursor` ... an integer from 0 to 99"; S12-Q1 (the frozen form opens its result in the new comparison screen); `docs/user-guide.md:455`; `docs/local-review.md:134` and `docs/campaigns.md:365` "A comparison has at most 100 candidates."
- Actual: the comparison has 116 candidates; at `limit=10` R13 returns `next_cursor` "109" and refuses it with 400; at `limit=1` it returns "100" and refuses it. At the default 20 the in-tree input still reads all 116 (cursors 19..99); 121 or more candidates (or an S12-R2-C2 early stop that moves cursors) break the browser comparison screen.
- Reproduction: `OUT/probes/L4/test_l4_frozen_positions.py`. R1 (public API) with `examples/campaigns/hero-cushion-brief.json` and 100 known accounts; the kept frozen route's owner calls (`app.knowledge.prepare(DATASET, ..., app.worker)` + `app.campaigns.prepare_comparison(..., app.worker)`, as `app.py:565-567`) on `examples/curated/jp-kbeauty-tiktok-2026-10-05`; R13 through `Api.get`, following `next_cursor`. Command: `dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -p conftest --rootdir . -c pyproject.toml OUT/probes/L4/test_l4_frozen_positions.py` (run review-20261208050120-7757). Literal output:
  ```
  R13 first page 200 23 22
  coverage.candidate_count 116
  limit=20: candidates read=116; stop=end
  limit=10: candidates read=110; stop=[('109', 400, {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None})]
  limit=1: candidates read=101; stop=[('100', 400, {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None})]
  1 passed
  ```
- Real/synthetic: REAL (R1 at the documented 100 known accounts, the kept frozen route, the in-tree curated dataset; `SnapshotImporter` sets no member cap, `evidence_sets/store.py:60-61`).
- All instances: `reads.py:714`, `:1085`; `governed.py:40`, `:127` and the R13 cursor lambda; `docs/local-review.md:134`; `docs/campaigns.md:365`; contract AC6 lines 121, 123; E30. R14 is not affected on the S12 path.

## C6: brief and curation text with a lone surrogate or U+0000 gives 503 `unavailable` instead of a 400 refusal
- Lens: L2 (S12-R3-L2-1). Tag: text-unicode, hostile-input. Proposed severity: MINOR. Input: REAL but rare (any JSON client of `/api/v1`; `JSON.stringify` writes a lone surrogate as `"\ud83d"`; the S12 browser form does not produce it). PRE-EXISTING: no (the JSON command routes R1, R2, R6 are new; the owner `_digest` at `src/smi_campaigns/store.py:30-31` is unchanged since the base).
- File:line: `src/smi_review/decisions/commands.py:73-106` (`check_brief` checks only lengths); `src/smi_campaigns/store.py:31` (`_digest`: `json.dumps(..., ensure_ascii=False).encode()` raises `UnicodeEncodeError`); `commands.py:54-61` (`owner_call` does not catch it); `src/smi_review/api/router.py:143` (maps to 503 `unknown-external-response`); NUL → `psycopg.DataError` → 503 `same-read`.
- Expected: AC8 "The API checks the whole brief document before an owner call"; `src/smi_review/AGENTS.md` "Parsers validate every path ID, query key and body field before an owner call"; AC3: 503 `unavailable` is `same-read` with reason null for "a database error", not `unknown-external-response`/`inspect`.
- Actual (probe `OUT/probes/L2/test_l2_hostile_text.py`, literal output):
  ```
  R1 objective        lone_high_surrogate  -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} changed=[]
  R1 objective        nul                  -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} changed=[]
  R1 objective        control_control      -> 200 None changed=['campaign_briefs', 'campaigns']
  R1 criterion_label  lone_high_surrogate  -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect' ...}
  R1 original_input   lone_low_surrogate   -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect' ...}
  R2 objective lone_high_surrogate  -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
  R2 objective nul                  -> 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  R6 reason lone_low_surrogate   -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
  R6 reason nul                  -> 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  R6 reason control_control      -> 200 {'status': 'confirmed', ...}
  ```
  DB command form: `dbtest_lock.sh --managed review -- ... PYTHONPATH=<tree>/tests ... pytest -q -s -p no:cacheprovider -c pyproject.toml --rootdir . -p conftest <probe>`.
- Real/synthetic: REAL but rare (API client). No row is written.
- All instances: R1, R2 (every brief string, since `_digest` covers the whole document), R6 selection `reason`; lone high or low surrogate and U+0000.

## C7: an oversized but well-shaped stored list makes R13/R14 return 500 `response_too_large` (stored values untrusted)
- Lens: L2 (S12-R3-L2-2). Tag: hostile-input. Proposed severity: MINOR. Input: SYNTHETIC (SQL tamper only; through real routes the lists are bounded, except the R6 path in C1). PRE-EXISTING: no (R13/R14 new).
- New evidence against the decided list: R2-C4 is native JSON loaders that give 503 on an undecodable value; here the shape is readable and only the size is large.
- File:line: `src/smi_review/decisions/governed.py:117-136` (`_fitted` keeps one item even when it alone passes the budget; the header is not guarded); loaders `_readable_candidate_body`, `_readable_coverage_assessment`, `_readable_codes` (`src/smi_campaigns/reads.py`) accept any list length.
- Expected: theme C (owner approval 2026-12-02) and catalog C3.7: a broken stored value becomes unreadable and nothing raises; E23/E24: R14 200, "no 500".
- Actual (probe `OUT/probes/L2/test_l2_oversized_tamper.py`; each value a list of 40,000 strings, about 1.2 MB):
  ```
  untampered                         GET comparisons                  -> 200      7957B governed
  (a) candidate[0].observations big  GET comparisons                  -> 500       374B source_free response_too_large
  (a) candidate[0].observations big  GET comparisons cursor=0         -> 200      6919B governed
  (b) coverage_assessment ids big    GET shortlists                   -> 500       374B source_free response_too_large
  (b) coverage_assessment ids big    GET shortlists  limit=1          -> 500       374B source_free response_too_large
  (c) selection.acknowledged big     GET shortlists                   -> 500       374B source_free response_too_large
  (c) selection.acknowledged big     GET shortlists  limit=1          -> 500       374B source_free response_too_large
  ```
- All instances: (a) `comparison_candidates.body.observations` (R13 page holding it); (b) `shortlist_revisions.coverage_assessment.inputs.candidate_ids` (R14 header, every page); (c) `shortlist_selections.acknowledged_unknowns` (R14 pages holding the item); likewise any other unbounded list in a candidate body (`unknowns`, `source_dates`, judgment `support_ids`).

## C8: a model interpretation whose generated text PostgreSQL cannot store stays `in_progress` forever after a metered call
- Lens: L2 (S12-R3-L2-3). Tag: hostile-input, text-unicode. Proposed severity: MINOR. Input: rare external provider output; SYNTHETIC in the probe (simulated route). PRE-EXISTING: yes (hunter checked `git show 5460afe:src/smi_campaigns/store.py` line 233, the same final `UPDATE`, and `interpretation/__init__.py:45` the same validation; base `src/smi_review/app.py:693` legacy form reached it). S12 makes it reachable through R3.
- File:line: `src/smi_campaigns/interpretation/__init__.py:45` (type and length only; accepts U+0000 and lone surrogates); `src/smi_campaigns/store.py:231-235` (outcome `UPDATE` with `Jsonb(executable_profile)` outside the `try`).
- Expected: spec §Failure and recovery "Model/configuration/usage failure is visible"; AC4 R3 statuses: model output that cannot be stored ends `invalid` (`model_output_invalid_or_unsupported`).
- Actual (probe `OUT/probes/L2/test_l2_model_text.py`, literal output):
  ```
  'Glow \x00 routine'      R3 first         -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  'Glow \x00 routine'      R3 retry-new-id  -> 503 {... 'same-read' ...}
  'Glow \x00 routine'      R3 replay-same-id -> 200 {'status': 'duplicate', 'interpretation_id': 'b7b0aa4b-...', 'reason': None}
  'Glow \x00 routine'      interpretation rows: [('in_progress', None), ('in_progress', None)]
  'Glow \x00 routine'      cost operations (entry kinds): ['usage', 'usage']
  'Glow \x00 routine'      model calls: 2
  'Glow \x00 routine'      R17 -> 200 [('in_progress', None), ('in_progress', None)]
  'Glow \ud83d routine'    (same five results)
  'Glow \x01 routine'      R3 first -> 200 {'status': 'succeeded', ...}   (control)
  ```
- All instances: generated criterion `label`; the same check covers `id` and `value`.

## C9: the R15 offer read lists every succeeded interpretation and every regeneration action with no cap
- Lens: L3 (S12-R3-L3-2). Tag: composition-order. Proposed severity: MINOR. Input: REAL path (linear growth measured), SYNTHETIC 500 (SQL copies). PRE-EXISTING: no (`offer_context` and R15 are new).
- File:line: `src/smi_campaigns/reads.py:661-683` (`offer_context`, no `LIMIT`); `src/smi_review/decisions/history.py:112-123` (`History.offer` serializes all `interpretations` and `actions`); `src/smi_tasks/campaigns/__init__.py:140-148` (actions, no `LIMIT`).
- Expected: contract R15 row (line 45) lists the keys; `docs/local-review.md:709` "Requests and responses have a limit of 1 MiB"; the offer screen is the only way to accept regeneration (A07).
- Actual: R15 grows by about 105 bytes per succeeded interpretation; at 10,001 it is 500 `response_too_large`.
- Reproduction: `OUT/probes/L3/test_l3_r15_interpretations.py`.
  - Real path, `L3_R15_COUNT=300`: `PROBE R15 after 300 R3 calls (49.7s): status=200 bytes=33689 interpretations=300`.
  - SYNTHETIC, `-k synthetic` (one real R3, then 10,000 SQL copies): `PROBE R15 synthetic 10,001 succeeded: status=500 bytes=374 error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`.
- All instances: R15 `data.campaign.interpretations`; R15 `data.actions` (about 3,000 blocked R8 accepts, read only, not probed).

## C10: `smi-ingest list-inbox` and `inspect-completion` print `regeneration_href` as `/inbox/<id>/regenerate`, a route S12 retired (404)
- Lens: L3 (S12-R3-L3-3). Tag: behaviour-change. Proposed severity: MINOR. Input: REAL (documented CLI: `docs/user-guide.md:307-308`, `docs/tasks.md:456-457`; `src/smi_ingestion/cli.py:252-258`). PRE-EXISTING: no as a defect; the value is unchanged since the base (`src/smi_tasks/notifications/store.py:90`), but at the base the route served the offer.
- Relation to decided items: S12-Q11 says the owner assertions stay; `tests/test_decisions_retirement.py:117` asserts the old value ("the owner value stays unchanged"). The decided list does not cover the CLI output.
- File:line: `src/smi_tasks/notifications/store.py:90`; `src/smi_ingestion/cli.py:252-258`; `src/smi_tasks/assistant/__init__.py:130`.
- Expected: AC15 retires the legacy routes and keeps working links; `src/smi_review/AGENTS.md:31` "views build the offer screen URL from the event ID".
- Actual / reproduction: `OUT/probes/L3/test_l3_inbox_href.py` → `PROBE regeneration_href='/inbox/0c986289-1ac9-42ba-84fb-122ed11891f4/regenerate' GET status=404`.
- All instances: CLI `list-inbox`, `inspect-completion`; `AssistantEnrichment.read` completion object. The HTML inbox detail and R15 use the value only as a gate.

## C11: R13/R14 emit the unreadable code `candidate_identity_unreadable` for `account_key`, which has no client text or EN/KO key; the client prints "undefined · undefined · undefined"
- Lens: L4 (S12-R3-L4-2). Tag: registry-drift. Proposed severity: MINOR. Input: SYNTHETIC (SQL tamper of `comparison_candidates.account_key`). PRE-EXISTING: no (the `account_key` decode in the R13/R14 owner read is new; `reads.py:334` is the pre-existing S10 inspector path).
- File:line: `src/smi_campaigns/reads.py:899`; `src/smi_review/static/client/decision-text.mjs:64` (`UNREADABLE_TEXT`, six codes); `catalogs.mjs` (no `decisions.unreadable.candidate_identity_unreadable`); `decision-results.mjs:195`, `:355`.
- Expected: contract AC5 stored-value rule; AC14 (a `decisions.*` key for each unreadable code, one finite client map); AC13 (screens render the unreadable text); `docs/local-review.md:84`.
- Actual / reproduction: `sh OUT/probes/L4/unreadable_codes.sh` (from the tree):
  ```
  == emitters (reads.py) ==
  src/smi_campaigns/reads.py:899:        account, _ = decode_stored(row['account_key'], _readable_account, CANDIDATE_IDENTITY_UNREADABLE)
  == client map keys ==
    shortlist_unreadable / comparison_unreadable / candidate_body_unreadable / campaign_brief_unreadable / ranking_assessment_unreadable / campaign_regeneration_unreadable
  == catalog keys ==
  0
  == account_key rendering ==
  195:      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
  355:      if (key) entry.add(entry.value('span', `${key.platform} · ${key.namespace} · ${key.native_id}`, {'data-field': 'account_key'}));
  ```
- All instances: R13 candidate `account_key` (`decision-results.mjs:195`), R14 selected `account_key` (`:355`); contract E24 list omits this column.
