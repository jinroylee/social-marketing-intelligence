# S12 review round 3 — Validator vote (blind third voter)

Role: validator. Generation: af3dcbc55e014af7b05ae3cd2dcc414d. Dispatch: S12-r3-validate.
Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/af3dcbc55e014af7b05ae3cd2dcc414d/tree; `git rev-parse HEAD` = 22a2a4ba4227bb1be3d6a37a37e7d15ab0a7d6f6 (= pinned SHA; product files equal 42079b9); `git branch --show-current` = (empty: detached HEAD).

Own probes: `/private/tmp/claude-501/s/694259684130/scratchpad/test_validator_r3_probe.py` (my own fixtures; I did not open any hunter probe). Database runs used only the managed wrapper: `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed validator -- uv run --locked env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests pytest -q -s -p no:cacheprovider -p conftest --rootdir . -c pyproject.toml <probe>`. Runs: `validator-20261208053211-51508` (10 passed; C1–C6, C9, C11), `validator-20261208053256-52069` (C7 and C8 with corrected inputs; 2 passed), `validator-20261208053433-52901` (C10: the existing test `tests/test_decisions_retirement.py::test_ac15_inbox_planning_and_task_pages_link_to_the_new_screens`, 1 passed). Logs: `/Users/makinarocks/smi-h2/outputs/validator/af3dcbc55e014af7b05ae3cd2dcc414d/runs/<run_id>/stdout.log`. I did not rerun the full suite. The check record for 42079b9 (valid, stops at the guard) and the run log (5973 passed) are not contradicted by anything here.

Severity scale (REVIEW.md): BLOCKER = an AC fails, data loss, secret exposure or the check fails; MAJOR = wrong result on a reachable input that the spec or contract covers; MINOR = wrong result on a rare reachable input, or doc drift; synthetic-only input is MINOR at most. Earlier rounds rated "a page of an S12 read is above 1 MiB on a real but deliberately extreme input" as MAJOR (R2 C2/C3). I use the same calibration so the rounds stay consistent.

Summary: REAL 10 (MAJOR 4: C1, C2, C4, C5; MINOR 6: C3, C6, C7, C8, C9, C11), PRODUCT DECISION 1 (C10), NOT REAL 0.
Root causes: C1 and C7(c) share one root (an unbounded stored selection list on R14). C2, C3 and C9 are one class (a source-free S12 read with no byte rule), but they need different fixes, so each has its own instruction. The others are independent.

---

## C1 — REAL, MAJOR (PARTIAL of the accepted MAJOR R2 C2; binding S12-R2-C2)
Evidence (own repro, run validator-20261208053211-51508). Steps: F12, R1 W1, R5 deterministic, then R6 on the generated revision. The R6 selection is one available item whose `support_ids` is the item's real IDs repeated 18,000 times, with `acknowledged_unknowns` = `full_gaps(item)` and `confirmed: true`:
```
C1 R6 payload bytes 720439 status 200 {'status': 'confirmed', 'shortlist_id': 'ff7dc6c9-…', 'version': 2} None
C1 R14 ?limit=1 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
C1 R14 (default) 500 374 {'code': 'response_too_large', …}
C1 control R14 limit=1 200 8480        (same item, no repeated IDs)
```
Code: `Selection.from_document` (`src/smi_campaigns/contracts.py:144-150`) and `save_shortlist` (`src/smi_campaigns/store.py:759-760`) check only set inclusion. Line 781-784 stores `list(selection.support_ids)` and `list(selection.acknowledged_unknowns)` with the repeats, but the request digest at 721-723 removes them. R14 (`reads.py:1157-1170`) echoes `support_ids` and emits one evidence claim for each entry. `_fitted` (`governed.py:117-136`) always keeps the first item, so the response is above the cap and `json_response` raises.
Severity sentence: the input is a real, reachable public R6 request below the 1 MiB request cap, with only valid IDs, and it fails S12-R2-C2 "with the largest valid input, one item and the page header must always fit within 1 MiB" and AC5 "Each page, at each `limit` and `cursor`, is HTTP 200 and at most 1,048,576 bytes" for every page of the revision. Because the same binding sentence still fails after the round-2 correction, this is MAJOR under the partial-correction rule. The browser removes repeated IDs (a `Set`), so only an API client reaches it. That is why I do not rate it BLOCKER.

**CORRECTION INSTRUCTION C1 (covers C1 and C7(c) on the real path)**
- Behaviour to reach (binding: S12-R2-C2, AC5, AC16). No R6 request that the API accepts can make an R14 page above 1,048,576 bytes. Every R14 page of every revision that R6 saves is HTTP 200 at every `limit` 1–23 and `cursor`. With no repeats, `support_ids` is bounded by the candidate's evidence IDs and `acknowledged_unknowns` by the candidate's unknown list, so refusing repeats is enough to bound both lists.
- Method (binding as a method; reason text non-binding): the R6 parser in `src/smi_review/decisions/commands.py` (the curation parser at lines 303-306, before `owner_call(Selection.from_document, …)`) refuses a selection whose `support_ids` or `acknowledged_unknowns` holds the same string more than once. The result is 400 `invalid_request` with the existing reason `invalid_selection` (already in `faults.INVALID_REASONS` and `REASON_TEXT`), before any owner call, and no row is saved. Add one sentence to AC1 R6 and to `docs/local-review.md`; the contract owner confirms it. Do not change `save_shortlist`, the stored rows or the digest (curation semantics stay; AGENTS of `smi_campaigns`).
- Failing regression test to commit first: `tests/test_decisions_commands.py::test_r6_refuses_repeated_support_ids_and_unknowns`. Input: F12, R1 W1, R5 deterministic, one available R14 item. Send R6 with `support_ids = item.support_ids * 2` (a), and separately with `acknowledged_unknowns = full_gaps(item) + full_gaps(item)[:1]` (b), both with `confirmed: true` and `expected_head` 1. Expected for each: 400, `error.code == 'invalid_request'`, `error.reason == 'invalid_selection'`, `snapshot(db)` unchanged. Control: the same item without repeats gives 200 `confirmed`, and R14 `?limit=1` gives 200 ≤ MIB. A second test, `tests/test_decisions_governed_bounds.py::test_r14_fits_after_the_largest_accepted_r6`: the 720 KB repeated payload above is now 400. The largest accepted R6 (every available item, each with its full `support_ids` and `full_gaps`, a 2,000-code-point `\u0001` reason) gives 200 ≤ MIB on every R14 page.
- Scope limits: R6 parser only, plus the AC1/doc sentence. No change to `_fitted`, the `limit` range, the cursor domain, `REASONS`, the client, stored rows or the owner. Revisions that already hold repeats (none exist outside this probe) stay a known limit. A non-binding option is for R14 to drop repeated `support_ids` on read.

## C2 — REAL, MAJOR
Evidence (own repro). K15 is registered (emoji catalog, brand and product IDs, so catalog membership holds). Every free-text bound is at its maximum in U+0001: objective, target_market, 4 context values, original_input 20,000, 10 platforms, 50 criteria with id 98+2, label 500 and value 500, and 100 known accounts at 100 per field:
```
C2 R1 body bytes 778605 status 200 None
C2 R9 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
C2 control E15 R9 200 730221   (the same bounds in 4-byte 😀: passes)
```
Code: `History.brief` (`src/smi_review/decisions/history.py:68-78`) returns `document` plus `executable_profile`, and the profile repeats all criteria (`comparison.py:18-24`). R1 and R2 have no total byte rule (`check_brief`, `commands.py:73-106`).
Severity sentence: AC8 says "With every bound at its maximum, the R9 response is at most 1,048,576 bytes", and S12-Q3 says "bound any other brief list so that an exact brief read always stays at or below 1 MiB". Both fail on a real public R1 that obeys every AC8 bound, and the interpretation screen then cannot open the brief (AC13, AC16). U+0001 text is deliberate rather than typical, so this is MAJOR, the same as R2 C2.

**CORRECTION INSTRUCTION C2**
- Behaviour to reach (binding: AC8 last bullet, S12-Q3, AC16). For every brief that R1 or R2 admit, R9 is 200 and at most 1,048,576 bytes, and `document` (including `original_input`) comes back unchanged and uncut (S12-X1). The API never cuts brief input (S12-Q3).
- Method (binding: write layer, as S12-Q3 directs; the number and reason are non-binding and the contract owner confirms them). `check_brief` (`src/smi_review/decisions/commands.py`) adds one total bound after the per-field bounds and before the owner call. It refuses a brief whose worst R9 `data` would not fit `read_data_budget` (`src/smi_review/api/contracts.py`). Measure with `encoded` (the one response serialization): document plus the same criteria list a second time, plus the other R9 keys at their maximum. The refusal is 400 `invalid_request` with the existing reason `invalid_brief` (in `faults.BRIEF_REASONS`), and no row is saved. The E15 brief (😀) must stay admitted. Add the sentence "a brief whose exact read would be larger than 1 MiB gives 400 `invalid_brief`" to AC8 and to `docs/local-review.md` "Decision limits". Alternative (non-binding; it changes the AC8 R9 shape and needs a contract change): R9 sends the criteria one time, as R13 and R14 do.
- Failing regression test to commit first: `tests/test_decisions_commands.py::test_r1_and_r2_keep_every_admitted_brief_readable_in_r9`. Input: `register_catalog(db, k15_catalog())`, then `worst_brief()` with every free-text value in `'\x01'` (the C2 input above), sent as R1, and separately as R2 on an F12 campaign. Expected: either 400 `invalid_request`, reason `invalid_brief`, `snapshot` unchanged, or 200 followed by R9 200 with ≤ MIB raw bytes. It is never a 500. Control: `worst_brief()` (😀) gives R1 200 and R9 200 ≤ MIB with every value unchanged (E15 unchanged).
- Scope limits: `check_brief`, the AC8 text and the docs. Do not change the per-field bounds, R9 keys, the cut rule, `original_input` handling, `REASONS` or stored rows. C3 and C9 are separate reads with separate instructions.

## C3 — REAL, MINOR
Evidence (own repro): R1 then 49 R2 of `fixture.brief(objective='\x01'*2000, target_market='\x01'*2000)`:
```
C3 R10 ?limit=43 200 1041808 (43, '8')
C3 R10 ?limit=44 500 374 {'code': 'response_too_large', …}
C3 R10 ?limit=50 500 374 {'code': 'response_too_large', …}
C3 R10 ?limit=50&cursor=50 500 374 {'code': 'response_too_large', …}
```
The default page of 20 is 200. `History.briefs` (`history.py:80-85`) and `brief_page` (`reads.py:538-563`) have no byte rule.
Severity sentence: AC8 "`limit` is 1–50" (and `docs/local-review.md:133`) fails only when an API client sends an explicit `limit` of 44 or more on a campaign with at least 44 brief versions at the maximum 6-byte text. The browser uses 20, so this is a rare reachable input and MINOR.

**CORRECTION INSTRUCTION C3 (if accepted; under the round-3 rule a MINOR becomes a known issue)**
- Behaviour to reach (binding: AC8 R10 `limit` 1–50, S12-Q4). Every R10 page at `limit` 1–50 is 200 and ≤ 1,048,576 bytes, and following `next_cursor` gives every version once, newest first.
- Method (non-binding; S12-R2-C2 binds only R13/R14): use the same stop-before-the-cap rule in `History.briefs`, with `encoded` and `read_data_budget`. When a page stops early, `next_cursor` is the version of its last item. State it in AC8.
- Test: `tests/test_decisions_history.py::test_r10_page_of_fifty_six_byte_versions_fits` (create it if the file is missing). Input: the C3 input above. Expected: `limit` 43, 44, 50 and `50&cursor=50` are each 200 and ≤ MIB, the walk at `limit=50` returns 50 versions once, and E04 still holds.
- Scope: R10 executor and its doc and contract line only. R11 and R17 items are bounded and small.

## C4 — REAL, MAJOR
Evidence (own repro, DB part). R1 `worst_brief()` (E15), then R2 `worst_brief()`:
```
C4 S10 detail after R1 (200, 658271) after R2 (500, 360, {'code': 'response_too_large', …}) R9 [200, 200] R9 current_brief_version 2
```
Client (code read; I did not run a Node probe): `readHeads` (`src/smi_review/static/client/decision-ui.mjs:177-183`) reads `GET /api/v1/campaigns/{id}`. Edit-brief (`decision-briefs.mjs:191-203`): when `loadHeads` gets the error, `first` is null, the function returns, and no form is built. Recommend (`decision-briefs.mjs:472-479`): `expectedHead` is `null` when `heads.kind !== 'heads'`. Curation (`decision-results.mjs:251`, `:300`): `expectedHead: heads?.kind === 'heads' ? … : null`. The S12 reads already carry the heads (R9 `current_brief_version`, R14 `current_shortlist_version` at `reads.py:1205`).
Severity sentence: after the contract's own E15 brief is saved twice through public R1/R2, AC13 (the brief form revise, recommend action and curation dialog) fails on a real, reachable input. The edit form never opens, and R5/R6 can only be sent with a null head, which is refused. The S10 1 MiB limit is pre-existing and documented, but the S12 screens' dependence on it is new. So this is MAJOR, not PRE-EXISTING.

**CORRECTION INSTRUCTION C4**
- Behaviour to reach (binding: AC13 brief form create/revise, recommend action, curation dialog; AC2/AC13 "A 409 shows the current heads … a reload button reads the current state"; AC16). The S12 screens get the heads and the current brief ID only from bounded S12 reads, so a campaign whose S10 detail is above 1 MiB can still be revised, recommended and curated.
- Method (binding: client only; the exact reads are non-binding). `readHeads` in `decision-ui.mjs` keeps its result shape `{kind: 'heads', brief_version, shortlist_version, current_brief_id}`. It builds it from `GET /campaigns/{id}/briefs?limit=1` (R10, newest item: `brief_id`, `version`) and `GET /campaigns/{id}/shortlists?limit=1` (R11, newest `version`, or 0 when the list is empty). No server change and no S10 change (S12-Q4: "do not change the S10 overview").
- Failing regression test to commit first: `tests/client/decisions.test.mjs` → `readHeads uses the S12 history reads, not the S10 campaign read`. Input: a stub API whose `/campaigns/{id}` read returns the `response_too_large` error envelope, and whose R10 and R11 return one item each (versions 2 and 0). Expected: the edit-brief screen builds the form, and the recommend submit sends `expected_head {brief_version: 2, shortlist_version: 0}`, not null. Also add one DB integration test in `tests/test_decisions_governed_bounds.py` or the HTTP client test: after R1 and R2 of `worst_brief()`, R10 `?limit=1` and R11 `?limit=1` are 200 and give the heads.
- Scope limits: `readHeads` and, only if needed, its three callers. Do not change S10, the server routes, the 409 behaviour or the draft-keeping rule.

## C5 — REAL, MAJOR
Evidence (own repro). Steps: SnapshotImporter `examples/curated/jp-kbeauty-tiktok-2026-10-05`, register `examples/catalogs/beauty-v1.json`, R1 `examples/campaigns/hero-cushion-brief.json` with 100 distinct tiktok known accounts, then the kept frozen-route owner calls (`app.knowledge.prepare` and `app.campaigns.prepare_comparison` with `app.worker`, as `app.py:565-567`). Then walk R13 by `next_cursor`:
```
C5 R13 first 200 candidate_count 117
C5 limit=20: read=117 stop=end
C5 limit=10: read=110 stop=('109', 400, {'code': 'invalid_request', … 'reason': None})
C5 limit=1: read=101 stop=('100', 400, {'code': 'invalid_request', … 'reason': None})
```
Code: frozen `build_comparison` (`src/smi_campaigns/comparison.py:39-40`) adds one candidate per known account plus every dataset author, and the 100 cap applies only `if current_knowledge` (line 62). R13 emits `next_cursor = page[-1]['position']` (`reads.py:1085`) but parses only `0|[1-9][0-9]?` (`governed.py:40`).
Severity sentence: AC6 says "the union of the pages holds each item exactly once" and "`cursor` … an integer from 0 to 99". Both fail on a real input that S12-Q1 keeps (the frozen form opens its result in the comparison screen): an in-tree dataset plus the documented maximum of 100 known accounts. R13 refuses its own cursor. MAJOR. The docs claim "A comparison has at most 100 candidates" (`docs/local-review.md:134`, `docs/campaigns.md:365`), which is also wrong for this path.

**CORRECTION INSTRUCTION C5**
- Behaviour to reach (binding: AC6 union and cursor rule, S12-Q1, S12-R2-C2). For every comparison that R4 or the kept frozen route saves, every `next_cursor` that R13 returns is accepted by R13 at every `limit` 1–23, and the walk returns each candidate once, in position order.
- Method: a product choice between two readings that the constraints do not settle. (a) Cap the frozen path at 100 candidates. This changes legacy frozen comparison behaviour, which `src/smi_campaigns/AGENTS.md` says to preserve. (b) Recommended (non-binding): keep the owner unchanged and widen the R13 cursor domain to the comparison's real positions. `_POSITION` in `governed.py` accepts a decimal up to a stated maximum; the contract owner sets it, for example the maximum frozen count. The `_fitted` header sizing in `governed.py:127`, which uses `'99'` as the largest cursor string, is changed to the new largest value. AC6 (lines 121, 123), E30 and both docs change "at most 100 candidates" to "a current-knowledge comparison has at most 100 candidates" and state the frozen bound. Either way, R14 rank cursors stay 0–99 (S12 shortlists come from current-knowledge comparisons).
- Failing regression test to commit first: `tests/test_decisions_governed_bounds.py::test_r13_frozen_comparison_over_100_candidates_walks_completely`. Input: the C5 setup above (117 candidates). Expected: walks at `limit` 1, 10, 20 and 23 are each all 200, with positions 0..116 once, in order. Under (a), instead `candidate_count == 100` and `candidate_limit_reached` is true. Control: the E69 current-knowledge 100-candidate walk is unchanged.
- Scope limits: R13 parser and fit (b), or the frozen owner (a), plus AC6/E30 and the two doc lines. No change to R14, the `limit` range or the current-knowledge path.

## C6 — REAL, MINOR
Evidence (own repro; bodies sent with JSON `\ud83d`, `\udc00`, `\u0000` escapes):
```
C6 R1 objective lone_high 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} unchanged
C6 R1 objective nul 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} unchanged
C6 R1 objective control 200 None changed
C6 R6 reason lone_low 503 {… 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
C6 R6 reason nul 503 {… 'retry_kind': 'same-read', …}
```
Cause: `_digest` (`store.py:30-31`, `ensure_ascii=False … .encode()`) raises `UnicodeEncodeError`, which the router maps to 503 `unknown-external-response` (`router.py:143-146`). NUL reaches PostgreSQL as a `DataError`.
Severity sentence: AC8 "The API checks the whole brief document before an owner call" and the `src/smi_review/AGENTS.md` parser rule fail. The client is told the outcome is uncertain (`inspect`) when nothing was written. Only a hand-written API client reaches it (no row, no data loss), so this is a rare reachable input and MINOR.

**CORRECTION INSTRUCTION C6 (if accepted; MINOR becomes a known issue under the round-3 rule)**
- Behaviour (binding: AC8 parser rule, AC3 refusal mapping). The R1 and R2 brief, and the R6 selection `reason`, with any string that holds U+0000 or an unpaired surrogate give 400 `invalid_request` before an owner call, with no row: R1/R2 reason `invalid_brief.<field>` (existing `BRIEF_REASONS`), R6 reason `invalid_selection`. Non-binding: check all strings of the S12 command body at once in the parser.
- Test: `tests/test_decisions_commands.py::test_commands_refuse_nul_and_lone_surrogates`, using the C6 inputs above. Expected: 400 with those reasons and `snapshot` unchanged. Control: U+0001 gives 200.
- Scope: `check_brief` and the R6 parser; no change to `_digest` or the router mapping.

## C7 — REAL, MINOR (synthetic: SQL tamper only)
Evidence (own repro): `UPDATE shortlist_selections SET acknowledged_unknowns = (jsonb list of 40,000 strings of 35 characters)`:
```
C7 untampered R14 limit=1 200 10177
C7 tampered acknowledged_unknowns R14 limit=1 500 374 {'code': 'response_too_large', …}
```
(A first attempt with 40,000 short strings stayed 200 at 519,070 bytes.)
Severity sentence: the AC5 stored-value rule ("unreadable when the loader cannot decode it, … nests deeper than 32, or a key has the wrong type") does not cover an oversized but well-formed list, and the value cannot be produced without SQL once C1 is fixed. So it is synthetic and MINOR at most. Its real-path instance (c) is C1.

**CORRECTION INSTRUCTION C7 (if accepted)**: same root as C1 for (c). For the rest, non-binding: R14/R13 treat a stored list longer than its owner bound (selection lists longer than the candidate's evidence/unknowns; candidate body lists over the member bound) as `{"state":"unreadable","code":<existing code>}` (`shortlist_unreadable` / `candidate_body_unreadable`). Test `test_r13_r14_oversized_stored_lists_are_unreadable`: the three C7 tamper shapes give 200 with the unreadable value and ≤ MIB. Scope: the `_readable_*` loaders in `reads.py`; no new code.

## C8 — REAL, MINOR (PRE-EXISTING; rare provider output, simulated in my probe)
Evidence (own repro; simulated Responses route returns one criterion whose `label` holds U+0000; brief with `original_input`):
```
C8 'Glow \x00 routine' R3 first 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
C8 'Glow \x00 routine' R3 retry-new-id 503 {…}
C8 'Glow \x00 routine' rows [('in_progress', None), ('in_progress', None)]
C8 'Glow \x01 routine' R3 first 200 {'status': 'succeeded', …}   (control)
```
Code: the validation at `src/smi_campaigns/interpretation/__init__.py:45` checks type and length only; the outcome `UPDATE` at `store.py:231-235` is outside the failure handling. The base has the same lines (pre-existing); S12 R3 makes it reachable from the new screen.
Severity sentence: AC4 R3 statuses, and spec "§Failure and recovery: model/configuration/usage failure is visible", fail only for provider output with U+0000 or a lone surrogate. That is a rare external input, and each attempt stays `in_progress` after a metered call, so this is MINOR.

**CORRECTION INSTRUCTION C8 (if accepted)**: the interpretation owner's validation refuses generated `id`/`label`/`value` holding U+0000 or an unpaired surrogate, so the attempt ends `invalid` with `model_output_invalid_or_unsupported` (binding: AC4 status list; the reason is the existing owner code). Test `tests/test_criteria_interpretation.py::test_generated_nul_or_lone_surrogate_ends_invalid`: the simulated route returns the C8 label. Expected: R3 200 `invalid`, the row is `invalid`, one usage entry, and R17 shows `invalid`. Scope: `interpretation/__init__.py` validation only.

## C9 — REAL, MINOR (real growth; synthetic 500)
Evidence (own repro): F12-tiktok `completed_offer`, then one interpretation set to succeeded, then 10,000 SQL copies:
```
C9 R15 base 200 690 0
C9 R15 one succeeded 200 799 1
C9 R15 10,001 succeeded (SQL copies) 500 374 {'code': 'response_too_large', …}
```
Code: `offer_context` (`reads.py:661-683`) has no `LIMIT`; `History.offer` (`history.py:112-123`) serializes all of them.
Severity sentence: the R15 row (contract line 45) and `docs/local-review.md` "1 MiB" fail only after about 10,000 succeeded metered interpretations of one brief, which only SQL reaches in practice. So it is synthetic and MINOR.

**CORRECTION INSTRUCTION C9 (if accepted)**, non-binding: R15 lists at most the 20 newest succeeded interpretations, with a count and a truncated flag, as S12-G3 does for R9, and links R17 for the rest. Contract R15 row update. Test: the C9 SQL setup gives R15 200 ≤ MIB with 20 items and count 10,001.

## C10 — PRODUCT DECISION (MINOR if accepted)
Evidence (own repro): the existing test `test_ac15_inbox_planning_and_task_pages_link_to_the_new_screens` passes (run validator-20261208053433-52901). It asserts both `request(…, '/inbox/{event_id}/regenerate')[0] == 404` and `owner['regeneration_href'] == f'/inbox/{event_id}/regenerate'`. `smi-ingest list-inbox` / `inspect-completion` print `inbox.list` / `inbox.read` unchanged (`src/smi_ingestion/cli.py:252-258`), so the CLI prints a URL that returns 404.
Two readings. (1) After S12-Q11 ("the owner assertions stay") and `src/smi_review/AGENTS.md` ("`regeneration_href` stays an owner value; views build the offer screen URL from the event ID"), the value is an owner gate, not a link, and the CLI output is accepted. (2) `docs/tasks.md:456` ("The inbox also returns source-free links … and an offer for explicit regeneration") presents it as a usable link, so a dead URL is a behaviour change or doc drift (MINOR). Choosing between them means changing either an owner value that the owner explicitly kept, or the documented CLI projection. That is product intent.
**CORRECTION INSTRUCTION C10 (if reading 2 is chosen)**: keep the owner value (S12-Q11). Correct `docs/tasks.md` and `docs/user-guide.md` to say that `regeneration_href` is non-null while an offer is open and that the offer screen is `/?view=offer&offer=EVENT_ID`. Optionally (non-binding), the CLI adds `offer_href` beside it. Test: `tests/test_decisions_docs.py` asserts the new doc sentence. Scope: docs (and the CLI projection if chosen); no owner change.

## C11 — REAL, MINOR (synthetic: SQL tamper of `comparison_candidates.account_key`)
Evidence (own repro): `UPDATE comparison_candidates SET account_key='"x"'` gives `C11 R13 200 {'state': 'unreadable', 'code': 'candidate_identity_unreadable'}`. The client has no entry for it. `UNREADABLE_TEXT` (`decision-text.mjs:64-71`) has six codes. `catalogs.mjs` has only `inspector.code.candidate_identity_unreadable` (lines 98 and 489), with no `decisions.unreadable.*` key. `decision-results.mjs:195` and `:355` interpolate `key.platform · key.namespace · key.native_id`, which gives "undefined · undefined · undefined".
Severity sentence: AC14 ("a `decisions.*` key for … each unreadable code") and AC13 (screens render the unreadable text) fail for a code that R13/R14 emit. Only SQL tampering produces the value, so it is synthetic and MINOR.
**CORRECTION INSTRUCTION C11 (if accepted)**: add `candidate_identity_unreadable` to `UNREADABLE_TEXT` and EN/KO `decisions.unreadable.candidate_identity_unreadable`. At `decision-results.mjs:195` and `:355`, render the unreadable text when `isUnreadable(key)`. Add the column to the E24 list. Test: `tests/client/decisions.test.mjs`, where an R13 and an R14 item with `account_key {state:'unreadable', code:'candidate_identity_unreadable'}` render the mapped text and no "undefined". `node tools/check_client.mjs` passes. Scope: client map, catalogs, two render lines, and the E24 text.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
