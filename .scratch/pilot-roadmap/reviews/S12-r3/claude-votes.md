# S12 review round 3: Claude blind votes

Two fresh, independent voter subagents per candidate (claude-1, claude-2), each briefed with harness/templates/voter.md, the candidate section of candidates.md and the inputs; no voter saw another vote, the hunt files or the verify report. Every voter ran its own reproduction (own_repro=true for all 22). Full vote files: OUT/votes/C<n>-claude-<k>.md; voter probes: OUT/probes/vote-C<n>-claude-<k>/.

---

## C1 / claude-1

### C1 vote (claude-1)

Vote: REAL. Severity: MAJOR (a partial correction of the accepted MAJOR R2 C2: same binding sentence S12-R2-C2 / AC5 "Each page, at each `limit` and `cursor`, is HTTP 200 and at most 1,048,576 bytes" fails on real input through the documented R6 route).

Evidence (own reproduction, over the loopback HTTP server with its request-size check; probe OUT/probes/vote-C1-claude-1/test_vote_c1.py, run through dbtest_lock.sh --managed review, run review-20261208051449-20995):
```
VOTE base support_ids ['ae0ac820-...'] evidence bytes 841
VOTE R6 reps=1 payload_bytes=376 status=200 receipt={'status': 'confirmed', ..., 'version': 2}
VOTE   R14?limit=1 status=200 bytes=8976 detail=(1, 1)
VOTE R6 reps=2 payload_bytes=416 status=200 receipt={'status': 'confirmed', ..., 'version': 3}
VOTE   R14?limit=1 status=200 bytes=9857 detail=(1, 2)
VOTE R6 reps=16000 payload_bytes=640336 status=200 receipt={'status': 'confirmed', 'shortlist_id': 'eda0d259-...', 'version': 4}
VOTE   R14?limit=1 status=500 bytes=402 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', ...}
VOTE   R14(default) status=500 bytes=402 detail={'code': 'response_too_large', ...}
```
Code: `Selection.from_document` (src/smi_campaigns/contracts.py:144-150) and `parse_curate` (src/smi_review/decisions/commands.py:298-306) keep the lists as sent; `save_shortlist` checks only set inclusion (src/smi_campaigns/store.py:759-760, 765) and stores `list(selection.support_ids)` (:781-784), while its request digest uses `sorted(set(...))` (:721-723), so the owner itself treats the lists as sets. R14 emits one `support_ids` entry and one full evidence claim (841 bytes here) per stored entry (src/smi_campaigns/reads.py:1157-1170); `_fitted` (src/smi_review/decisions/governed.py:121-133) always keeps the first item, so the page exceeds 1 MiB and the transport gives 500.
Even at reps=2 R14 returns the same support ID twice with a repeated evidence claim (wrong shape, harmless size).
Real, not synthetic: one confirmed R6 below the 1 MiB request cap, every ID a valid support ID of the candidate, documented public route (contract line 61); the browser client deduplicates, so it is API-only. The resulting revision is the shortlist head and stays unreadable in R14 at every `limit`, so the curation screen cannot seed from it. Not on S12-decided.md (R2-C1 is about publication dates, not requested lists). PRE-EXISTING: the store behaviour is at 5460afe (store.py:729, 791) but the R6 JSON route, R14 and its 1 MiB page rule are new in S12.
Caveat: the contract's "largest valid input" sentence names profile bounds only; the unconditional per-page 200 sentence of AC5 still covers this, and either refusing or deduplicating the lists would satisfy it.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C1 / claude-2

### C1 vote (claude-2)

Vote: REAL. Severity: MAJOR (PARTIAL of the accepted MAJOR R2 C2, which binds S12-R2-C2; the input is real, not synthetic).

Evidence:
- Code at 22a2a4b (code = 42079b9): `Selection.from_document` (src/smi_campaigns/contracts.py:144-150) and `parse_curate` (src/smi_review/decisions/commands.py:298-306) do not bound or deduplicate the lists. `save_shortlist` checks only set inclusion (store.py:759-760, 765) and stores `list(selection.support_ids)` as sent (store.py:781-784). The request digest uses `sorted(set(...))` (store.py:721-723), but the stored row does not.
- R14 (reads.py:1157-1170) returns every stored `support_ids` entry and one full evidence claim for each entry. `_fitted` (governed.py:118-136) always keeps the first item, so a single item that is larger than 1 MiB gives `response_too_large`.
- Own repro over the loopback HTTP server (`served`, with the real length, Host and CSRF checks): F12, R1, R5, then R6 chained from the same source with one available item. Its support_ids are repeated `factor` times and every other value is valid.
  Probe: OUT/probes/vote-C1-claude-2/test_vote_c1_dup_support.py (run through dbtest_lock.sh --managed review). Literal output:
  ```
  VOTE base support_ids ['f836680c-...'] evidence claim bytes [839]
  VOTE factor=1 R6 request bytes=479 status=200 ... R14?limit=1 -> (200, 8480, {'held': 1, 'support_ids': 1, 'evidence': 1, ...})
  VOTE factor=2 R14?limit=1 -> (200, 9314, {'held': 1, 'support_ids': 2, 'evidence': 2, ...})
  VOTE factor=1000 R6 request bytes=40439 status=200 ... R14?limit=1 -> (200, 841646, {'held': 1, 'support_ids': 1000, 'evidence': 1000, ...})
  VOTE factor=18000 R6 request bytes=720439 status=200 receipt={'status': 'confirmed', ..., 'version': 5}
  VOTE factor=18000 R14?limit=1 -> (500, 374, {'code': 'response_too_large', ...})
  VOTE factor=18000 R14(default) -> (500, 374, {'code': 'response_too_large', ...})
  ```
  The response grows by about 834 bytes for each repeated ID. About 1,250 repeats (a request of about 50 KB, far below the request cap) push one item above 1 MiB.
- Requirements: S12-R2-C2 says "with the largest valid input, one item and the page header must always fit within 1 MiB". The accepted R2 C2 says "R9, R13 and R14 never return `response_too_large`". AC5 says each page at each `limit` is HTTP 200 and at most 1,048,576 bytes. The owner accepts the input as valid (`confirmed`).
- Real, not synthetic: R6 is a documented public route (docs/local-review.md:70, :240; contract line 61). No SQL tamper is needed. Only the browser client deduplicates. Under REVIEW.md, a partial correction that still fails the binding sentence on real input keeps MAJOR. S12-decided.md does not cover this case.
- Not PRE-EXISTING: R6 JSON, R14 and its 1 MiB bound are new in S12.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 / claude-1

### C2 vote (claude-1)

Vote: REAL. Severity: MAJOR.

Evidence:
- Requirement: contract AC8 brief bounds: "With every bound at its maximum, the R9 response is at most 1,048,576 bytes." S12-Q3: "bound any other brief list so that an exact brief read always stays at or below 1 MiB." R2-accepted C2 binding behaviour: "for every brief that R1/R2 admit ... R9, R13 and R14 never return `response_too_large`". AC6 itself names U+0001 (6 JSON bytes) as the largest valid text.
- Not in the decided list: R2-C1 is about long dates (none here). The round 2 fix changed only the R13/R14 page layer. The committed test `test_r13_r14_worst_admitted_profile_fits_one_item_and_the_header` reads R9 only with control criteria and small other fields.
- Own probe (independent construction: E15 `worst_brief()` with every free text changed from the emoji to U+0001, K15 catalog IDs kept):
  OUT/probes/vote-C2-claude-1/test_vote_c2_r9.py, run review-20261208051439-20401 (managed wrapper). Literal output:
    E15 emoji R9 200 730221
    criteria-only control R9 200 949821 None
    all-control R9 500 374 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  R1 returns 200 for all three briefs (`start` asserts 200), so the brief is admitted and stored, and its exact read then fails.
- Cause: `src/smi_review/decisions/history.py` R9 (`History.brief`) returns `document` and `executable_profile`. The profile (`structured_profile`, `src/smi_campaigns/comparison.py:18-24`) repeats all 50 criteria. R9 has no size rule, and R1 has no total-size check that keeps R9 below the cap.
- Real vs synthetic: real. A public R1 call produces it, and the contract (AC6) and the round 2 tests treat U+0001 text as admitted input.
- Severity: MAJOR. This is a wrong result (500 and no exact read; the interpretation screen loads R9 first) on a reachable input that the contract covers. It is also the R9 part of the binding round 2 C2 behaviour that the round 2 fix did not correct: PARTIAL of an accepted MAJOR, so it keeps MAJOR (REVIEW.md).

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C2 / claude-2

### C2 — voter claude-2

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Requirement: S12-contract.md:151 (AC8) "With every bound at its maximum, the R9 response is at most 1,048,576 bytes"; S12-Q3 "bound any other brief list so that an exact brief read always stays at or below 1 MiB"; S12-r2-accepted C2 behaviour to reach: "for every brief that R1/R2 admit ... R9, R13 and R14 never return `response_too_large`".
- Own probe (different from the hunter's: loopback HTTP via `served`, catalog K15 with 4-byte emoji IDs as in E15, free text in U+0002):
  `OUT/probes/vote-C2-claude-2/test_vote_c2_r9.py`, managed run review-20261208051637-25113. Literal output:
  e15 ('R1 req bytes', 503532, 'R1', 200, 'R9', 200, 'R9 bytes', 730221, 'data bytes', 729916, None)
  criteria ('R1 req bytes', 613332, 'R1', 200, 'R9', 200, 'R9 bytes', 949821, 'data bytes', 949516, None)
  all ('R1 req bytes', 737712, 'R1', 200, 'R9', 500, 'R9 bytes', 374, 'data bytes', 2, {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None})
- So R1 admits the brief (request 737,712 bytes, under the 1 MiB request limit, every AC8 bound respected) and R9 for that brief is 500 `response_too_large`. The criteria-only variant (the round 2 regression input kind) already uses 949,821 of the 1,048,576 bytes.
- Side note: U+001F is refused at R1 (`str.strip()` treats U+001C-U+001F as space, `src/smi_campaigns/contracts.py:24`), but U+0001-U+0008, U+000B, U+000E-U+001B are admitted and are JSON-escaped to 6 bytes, so the input class is real.
- Cause: R9 (`src/smi_review/decisions/history.py:68-78`) returns `document` and `executable_profile`, so the 50 criteria are written twice; there is no size rule for R9. E15 covers only 4-byte text.
- Real/synthetic: real. R1 is the public documented caller path, the round 2 tests in the tree (tests/test_decisions_governed_bounds.py) already send U+0001 criteria as admitted input, and round 2 accepted the same input class as MAJOR.
- Effect: the interpretation screen loads R9 first (`src/smi_review/static/client/decision-briefs.mjs:479`) and shows only the error for this brief; reopen (AC16) of this brief fails.
- Severity: MAJOR. Wrong result on a reachable input that the contract covers. It is also the R9 part of the round 2 accepted MAJOR C2 behaviour that was not corrected (REVIEW.md partial-correction rule keeps MAJOR). Not covered by S12-decided.md: R2-C1 is about long dates, and this input has no dates.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C3 / claude-1

### C3 vote (voter claude-1)

Vote: REAL. Severity: MINOR.

Evidence:
- Requirement: contract AC8 "R10 and R11 page by version ... `limit` is 1–50, default 20"; E04 "R10 `limit=50` → 200"; S12-Q4 (1 to 50); docs/local-review.md:132. AC8 brief bounds admit `objective` and `target_market` of 2,000 code points each, and the source-free cut is 2,000, so nothing is cut.
- Code: src/smi_campaigns/reads.py:538-563 `brief_page` returns up to `limit` items with no byte rule; src/smi_review/decisions/history.py:80-85 passes them on; src/smi_review/api/contracts.py:254-259 raises 500 `response_too_large` above 1,048,576 bytes (`encoded` uses ensure_ascii=False, so only C0 control characters are 6 bytes).
- Own probe: OUT/probes/vote-C3-claude-1/test_vote_c3_r10.py (public R1 then 49 public R2 via the API, both fields 2,000 x one char), run through dbtest_lock.sh --managed review. Literal output {limit: (status, bytes, items or code)}:
  VOTE-C3 u0001: {20: (200, 484705, 20), 43: (200, 1041808, 43), 44: (500, 374, 'response_too_large'), 50: (500, 374, 'response_too_large')}
  VOTE-C3 emoji: {20: (200, 324705, 20), 43: (200, 697808, 43), 44: (200, 714029, 44), 50: (200, 811356, 50)}
  VOTE-C3 hangul: {20: (200, 244705, 20), 43: (200, 525808, 43), 44: (200, 538029, 44), 50: (200, 611356, 50)}
- Reachable through the documented public API (R1/R2 admit U+0001), so not synthetic under REVIEW.md, and the 500 at a valid limit differs from AC8/E04.
- Severity MINOR (rare input): real UTF-8 text at 4 bytes per code point (emoji, the worst ordinary case) and Hangul fit at limit 50 (811,356 bytes). Only 2,000-character fields made of C0 control characters, sent with an explicit `limit` of 44 or more, fail. The browser history pane uses the default 20, which fits. Not on S12-decided.md; R2-C2 page rule covers R13/R14 only.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-2

### C3 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence:
- Requirement: contract AC8 (line 140) "R10 and R11 page by version, newest first. `limit` is 1–50, default 20"; E04 "R10 `limit=50` → 200"; docs/local-review.md:133. No R10 byte rule exists: the S12-R2-C2 stop-early rule covers comparison and shortlist pages only (AC5/AC6), so this is a new finding, not a PARTIAL of an accepted MAJOR, and it is not on S12-decided.md.
- Code: `src/smi_campaigns/reads.py:538-563` `brief_page` reads `LIMIT limit+1` with no byte budget; `src/smi_review/decisions/history.py:80-85` wraps it unchanged; `src/smi_review/api/contracts.py:254-259` `json_response` raises 500 `response_too_large` above MAX_BYTES.
- Own probe: OUT/probes/vote-C3-claude-2/test_vote_c3_r10.py (public R1 + 49 public R2, `objective` and `target_market` each 2,000 × char, AC8 bound). Run through dbtest_lock.sh --managed review (log runs/review-20261208051712-26539/stdout.log). Literal output:
  VOTE char=U+0001 R10(default): status=200 bytes=484705 detail=(20, '31')
  VOTE char=U+0001 R10?limit=43: status=200 bytes=1041808 detail=(43, '8')
  VOTE char=U+0001 R10?limit=44: status=500 bytes=374 detail=response_too_large
  VOTE char=U+0001 R10?limit=50: status=500 bytes=374 detail=response_too_large
  VOTE char=U+AC00 R10?limit=50: status=200 bytes=611356 detail=(50, None)
  VOTE char=U+1F600 R10?limit=50: status=200 bytes=811356 detail=(50, None)
  (U+001F is refused by R1 as invalid_brief.objective, so only the C0 controls that JSON writes as 6 bytes and that the owner keeps trigger it.)
- Reachability: public R1/R2 accept the input (REAL, not synthetic), but it needs >=44 brief versions whose objective and target_market are near 2,000 code points of C0 control characters, plus an explicit API `limit` of 44-50. The browser client uses the default 20, which fits; the worst Korean and emoji text fit at limit 50 (611,356 and 811,356 bytes). A smaller `limit` works around it.
- Severity: a valid request in the AC8 range gives 500 (with a misleading `configuration-required` retry kind) instead of a page, so the behaviour differs from AC8/E04. The input is rare (control-character text, many versions, explicit large limit) and no data is lost, so MINOR per REVIEW.md ("wrong result on a rare reachable input").

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 / claude-1

### C4 vote (claude-1)

Vote: REAL. Severity: MAJOR. own_repro: true (server side, own probe); client side checked by code reading and by running the hunter's node probe.

Evidence:
- `decision-ui.mjs:177-183` `readHeads` reads `GET /api/v1/campaigns/{id}` (S10 `read_campaign_overview`, `src/smi_campaigns/reads.py:134-180`). That read returns every brief version with its full `document` and `executable_profile`, and has no bound on the count of versions.
- Callers: edit-brief form `decision-briefs.mjs:191-205` (when `readHeads` fails, it shows only the error and never reads R9 or builds the form); R5 `decision-briefs.mjs:479,491` sends `expectedHead` null; R6 curation `decision-results.mjs:251,300` sends `expectedHead` null.
- Own probe `OUT/probes/vote-C4-claude-1/test_vote_c4.py` (through dbtest_lock.sh, 2 passed), literal output:
  `S10 detail v1 200 658271 | v2 500 360 response_too_large | R9 v2 200 730221 current_brief_version 2 | R5 head null -> 400 invalid_request`
  `moderate S10 detail sizes by version [62854, 125227, 187600, 249973] per-version delta 62373`
  So two E15 briefs (contract row E15, admitted by R1/R2) break the heads read. A moderate Korean brief (20 criteria of 200 `가`, original_input 5,000 `가`) reaches the limit after about 17 versions. R9 of the same brief is still 200 and has `current_brief_version`.
- Hunter's client probe (`node --test OUT/probes/L1/heads_probe.test.mjs`): `edit-brief: objective input present = false ; submit present = false ; error = response_too_large` and `recommend: POST count = 1 ; expected_head sent = null`.
- Requirement: AC13 requires the brief form to revise, the recommend action and the curation dialog to work. It also requires "A 409 shows the current heads ... a reload button reads the current state". AC15 requires parity with the removed `GET /campaigns/{id}/edit`.
- Not decided: "S10 overview list sizes (unchanged)" (out of scope) keeps the S10 read's own limit. It does not let the new S12 screens depend on that read. The S12 reads already carry the heads (R9 `current_brief_version`; R14/R15 heads).
- Severity: the input is real (an admitted brief through public R1/R2 routes, or ordinary revisions). The result is wrong for paths that the contract covers. These are not all inputs, so the severity is MAJOR and not BLOCKER.

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C4 / claude-2

### C4 vote (claude-2)

Vote: REAL. Severity: MINOR (rare reachable input).

Evidence:
- Code: `src/smi_review/static/client/decision-ui.mjs:177-183` `readHeads` reads only the S10 detail `GET /campaigns/{id}`. If that read fails, `decision-briefs.mjs:202` (`if (!first?.current_brief_id) return;`) never calls `start()`, so the edit-brief form does not open. `decision-briefs.mjs:470` and `decision-results.mjs:300` send `expectedHead: null` (R5 and R6 need integer heads).
- Own DB probe: `OUT/probes/vote-C4-claude-2/test_vote_c4_heads.py` (run through dbtest_lock.sh --managed review), literal output:
  - `S10 after R1 (200, 660735, None)` / `R2 status 200 None` / `S10 after R2 (500, 386, 'response_too_large')`
  - `R9 current (200, 732680, None)` / `R9 current_brief_version 2` / `R10 (200, 32758, None) R11 (200, 293, None)`
  - So after a second E15 brief, the S12 reads that carry the heads are 200, but the S10 read that the client uses is 500.
- Client (hunter's probe, I ran it again): `edit-brief: objective input present = false ; submit present = false ; error = response_too_large`; `recommend: POST count = 1 ; expected_head sent = null`.
- Base: legacy `GET /campaigns/{id}/edit` (`git show 5460afe:src/smi_review/app.py:484-488`) built the page in-process with no 1 MiB API cap. AC15 parity and AC13 (brief form revise, recommend action, curation dialog, "a reload button reads the current state") are therefore not kept for this campaign. This is a new S12 regression and is reachable through public R1 and R2 with the contract's own E15 brief.
- Why MINOR and not MAJOR: in my probe, normal briefs do not reach the limit quickly.
  - `W1 S10 size v1 (200, 2800) v6 (200, 14235) bytes per version 2287.0` means about 450 versions.
  - A W1 brief with a 20,000-code-point Korean `original_input`: `S10 first (200, 8862)`, still `200, 334536` at version 40. That means about 120 versions.
  - So the trigger needs briefs near the AC8 maximum on criteria and products: two worst-case briefs, or a few near-worst ones. That is a rare reachable input.
  - The hunter's claim that "many moderate brief versions" reach this state needs hundreds of versions.
  - The S10 overview size is also a documented limit that the contract leaves unchanged (S12-Q4; contract non-goal "S10 overview list sizes (unchanged)"). The new part is only that the client depends on it, when R9, R10 and R11 already give the heads.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 / claude-1

### C5 vote (voter claude-1)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence
- Cause: `src/smi_campaigns/comparison.py:39-40,62` adds one `marketer_known` candidate per known account (R1 admits 100, `decisions/commands.py:39`) and every dataset author on the frozen path; the 100 cap applies only `if current_knowledge`. `store.py:337` stores `enumerate(candidates)` positions, so positions pass 99. `reads.py:714` (`MAX_POSITION = 99`) and `governed.py:40` (`_POSITION = 0|[1-9][0-9]?`) refuse those positions as cursors, but `reads.py:1085` returns them as `next_after`.
- Requirement: contract AC6 "one candidate page of one comparison (100 candidates at most)", "`cursor` ... an integer from 0 to 99", "Each page, at each `limit` and `cursor`, is HTTP 200 ... the union of the pages holds each item exactly once"; `docs/local-review.md:134` and `docs/campaigns.md:365` "A comparison has at most 100 candidates."
- Own probe, fully through the real user path (R1 over HTTP with 100 known accounts, GET `/campaigns/{id}/dataset-comparison`, the kept frozen form POST `/campaigns/{id}/comparisons` with the in-tree `examples/curated/jp-kbeauty-tiktok-2026-10-05` dataset, then R13 over loopback HTTP):
  `OUT/probes/vote-C5-claude-1/test_vote_c5_frozen_http.py`, run review-20261208051921-31390. Literal output:
  ```
  known_accounts 100
  dataset-comparison GET 200
  frozen POST 303 /?campaign=f8b856bf-...&view=comparison&comparison=b961bfcc-...
  R13 limit=23 200 count 116 next 22
  limit=23: read=115 max_position=114 stop=('114', 400, 'invalid_request')
  limit=20: read=116 max_position=115 stop=end
  limit=10: read=110 max_position=109 stop=('109', 400, 'invalid_request')
  limit=1: read=101 max_position=100 stop=('100', 400, 'invalid_request')
  1 passed
  ```
- New detail: `limit=23` (the API maximum) also fails here, not only 10 and 1. The browser default 20 reads all 116 only by chance (the last cursor is 99). A dataset with more authors (SnapshotImporter has no member cap) breaks the default browser paging too.
- Real input: the documented R1 bound, the kept frozen route (S12-Q1) and an in-tree dataset. Not on S12-decided.md. The candidate list and paging contract are new in S12, so it is not pre-existing.
- Severity: MAJOR. It is a wrong result (400 on a returned `next_cursor`, candidates that cannot be read) on a reachable input that AC6 covers.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C5 / claude-2

### C5 — voter claude-2

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- `comparison.py:40-64`: the frozen path seeds one `marketer_known` candidate per known account (R1 allows 100, `commands.py:39`) and adds every in-window dataset author; the `len(candidates) == 100` cap applies only `if current_knowledge`. So a frozen comparison can store more than 100 positions (`store.py:337` enumerate).
- R13 bounds: `reads.py:714` `MAX_POSITION = 99` (owner refuses `after` > 99); `governed.py:40` `_POSITION = r'0|[1-9][0-9]?'`; but `reads.py:1085` returns `next_after = page[-1]['position']` without a bound.
- Requirement: contract AC6 "one candidate page of one comparison (100 candidates at most) ... the union of the pages holds each item exactly once"; cursor "an integer from 0 to 99"; S12-Q1 keeps the frozen form and opens its result in the new comparison screen; docs/local-review.md and docs/campaigns.md "A comparison has at most 100 candidates."
- Not decided: S12-R2-C2 keeps the 0-99 cursor domain but assumes the 100-candidate invariant; no decided item covers frozen comparisons above 100.
- Own probe (independent of the hunter's: R1 via public API, then the kept browser form GET /campaigns/{id}/dataset-comparison + POST /campaigns/{id}/comparisons over real HTTP, R13 over HTTP), example brief `hero-cushion-brief.json` plus N extra known accounts, in-tree curated dataset:
  probes/vote-C5-claude-2/test_vote_c5_frozen_over_100.py, run review-20261208051854-30512. Literal output:
  ```
  known=81 candidate_count=97 candidate_limit=None
  limit=20: read=97 stop=end
  limit=10: read=97 stop=end
  limit=1: read=97 stop=end
  known=100 candidate_count=116 candidate_limit=None
  limit=20: read=116 stop=end
  limit=10: read=110 stop=('109', 400, 'invalid_request')
  limit=1: read=101 stop=('100', 400, 'invalid_request')
  2 passed
  ```
- Reachable on real input (documented R1 bound, in-tree dataset, kept route); R13 emits a `next_cursor` it then refuses, so items 110-115 (limit 10) / 101-115 (limit 1) are unreadable, and `coverage.candidate_count` 116 contradicts the documented 100 bound. The browser default (20) survives this dataset only; a frozen dataset with 21+ more authors breaks it at cursor 119. Not an AC-wide failure on the default path, so MAJOR (wrong result on a reachable input the contract covers).

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

---

## C6 / claude-1

### C6 vote (claude-1)

Vote: REAL. Severity: MINOR (real but rare input: a JSON client of `/api/v1` that sends a lone surrogate escape; the S12 browser form does not normally produce one). own_repro: true.

Evidence:
- Own probe `OUT/probes/vote-C6-claude-1/test_vote_c6.py`, run through `dbtest_lock.sh --managed review` (run review-20261208052015-33201), literal output:
  ```
  R1 target_market  high      -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} rows_changed=[]
  R1 target_market  nul       -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} rows_changed=[]
  R1 target_market  ok_emoji  -> 200 ok rows_changed=['campaign_briefs', 'campaigns']
  R1 objective      high      -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} rows_changed=[]
     replay same request_id with valid objective -> 200 {'status': 'created', ...}
  R1 objective      low       -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect' ...} rows_changed=[]
  R1 objective      nul       -> 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read' ...} rows_changed=[]
  ```
- Cause: `check_brief` (`src/smi_review/decisions/commands.py:73-106`) checks only lengths; `parse_json` accepts `"\ud800"`; the owner `_digest` (`src/smi_campaigns/store.py:30-31`, `.encode()`) raises `UnicodeEncodeError`, which `owner_call` (`commands.py:54-61`) does not catch; the router (`src/smi_review/api/router.py:128-130`) maps it on a dispatched POST to 503 `unknown-external-response`/`inspect`.
- Differs from: AC3 "503 `unavailable`, `same-read`, reason null: a database error and any reason outside these lists" (the surrogate case gives `unknown-external-response`/`inspect`, although no row is written and the same request ID then succeeds with new content, so there is nothing to inspect); `src/smi_review/AGENTS.md:27` "Parsers validate every path ID, query key and body field before an owner call" (the bad text reaches the owner).
- Limits: AC8 itself only requires 400 for values above a bound, so a 400 for unstorable text is not literally required; the NUL case (psycopg DataError -> 503 `same-read`) matches the AC3 "database error" wording literally and is only a quality issue. The router mapping is pre-existing, but the JSON command routes that reach it are new in S12. No data is written or corrupted, so not MAJOR.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 / claude-2

### C6 vote (claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence (own probe OUT/probes/vote-C6-claude-2/test_vote_c6.py, real loopback HTTP via `served(app)`, run through dbtest_lock.sh --managed review, run review-20261208052023-33701, 1 passed):
```
R1 target_market hi_surr 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} []
R1 target_market nul 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} []
R1 target_market pair_ok 200 None ['campaign_briefs', 'campaigns']
R1 original_input lo_surr 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} []
R2 objective hi_surr 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
R2 objective nul 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R6 reason lo_surr 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
R6 reason nul 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
R6 reason pair_ok 200 confirmed
```
Mechanism confirmed in code: `check_brief` (src/smi_review/decisions/commands.py:73-106) checks only lengths; `owner_call` (:54-61) catches only EvidenceError, psycopg.Error, OSError; `_digest` (src/smi_campaigns/store.py:30-31) `.encode()` raises UnicodeEncodeError (a ValueError), which the router (src/smi_review/api/router.py `except (ValueError, UnicodeError)`, dispatched=True, POST) maps to 503 unknown-external-response/inspect. No row is written (count delta []).
Divergence: contract AC3 gives 503 `unavailable` only as `same-read` reason null; the surrogate case returns `unknown-external-response`/`inspect`, telling the client the command outcome is unknown when nothing was stored. src/smi_review/AGENTS.md: "Parsers validate every path ID, query key and body field before an owner call" — the text is not validated before the owner call. NUL matches AC3's "database error" row literally but is a permanent input fault reported as retryable.
Reachability: real but rare. Any JSON client of /api/v1 (JSON.stringify emits `\ud800` for a lone surrogate); the S12 static client has no isWellFormed/toWellFormed or NUL filtering (git grep empty), so a pasted lone surrogate also reaches it. No data loss, no wrong stored state -> MINOR (REVIEW.md: wrong result on a rare reachable input). Not on S12-decided.md. Not pre-existing: R1/R2/R6 JSON routes are new in S12.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C7 / claude-1

### C7 vote (claude-1)

Vote: NOT REAL. Severity if it were real: MINOR (synthetic input: SQL tamper only).

Evidence:
- Own probe without a database: OUT/probes/vote-C7-claude-1/probe_fitted.py (calls `_fitted` from governed.py and then `json_response`, using a 40,000-string list):
  ```
  item oversized     held=1 data_bytes=1308956 -> 500 response_too_large
  header oversized   held=1 data_bytes=1308961 -> 500 response_too_large
  ```
  The mechanism is as stated: `_fitted` (governed.py:117-136) keeps one item and does not check the header, and the response guard (api/contracts.py:254-258) returns 500 `response_too_large`.
- The cited requirements do not say that this case is wrong:
  - Contract stored-values rule (S12-contract.md:114) lists every case where a value is unreadable: the loader cannot decode it, it nests deeper than 32, or a key has the wrong type. Size is not on the list. A well-shaped long list is readable under this rule.
  - E23/E24 (contract:229-230) and catalog C3.7 give a closed set of tamper values (5,000-digit integers, 1e400, depth 33/10,000, wrong types). None of them is an oversized list. Their "no 500" applies to those values only.
  - Page rule (AC5/AC6, contract:116, 121): "Each page ... is HTTP 200 and at most 1,048,576 bytes" is followed by its scope: "The largest valid input is ... With that input, one item and the page header fit". The guarantee covers valid input. A single tampered item over 1 MiB cannot meet both "at least one item" and "at most 1 MiB", and the contract does not ask for a size-based unreadable state.
  - `response_too_large` is a documented public error code (docs/local-review.md:732; client registry.mjs:3), and the docs already call "still over 1 MiB after the cut fails with response_too_large" a known limit (docs/local-review.md:632). The server fails closed with that documented code. There is no crash and no oversized body.
- The input is synthetic. Through real routes the three named lists are bounded (100 candidates, bounded observations and acknowledgements). The candidate says this itself.
- Making a size-only overflow an unreadable state would add a new requirement. Raise it as a product request, not as a defect against S12.

{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C7 / claude-2

### C7 vote (claude-2)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper only; R1/R2/R3 bound every list that real routes write).

Evidence (own probe `probes/vote-C7-claude-2/test_vote_c7.py`, run through dbtest_lock.sh, review run review-20261208052140-35976; each tampered value is a jsonb list of 35,000 strings of 35 characters, well-shaped):
```
control                 GET /comparisons/<id>                 -> 200   7957B governed
control                 GET /shortlists/<id>?limit=1          -> 200  10177B governed
(1) last cand unknowns  GET /comparisons/<id>                 -> 500    374B source_free response_too_large
(1) last cand unknowns  GET /comparisons/<id>?limit=1         -> 500    374B source_free response_too_large
(1) other page cursor=0 GET /comparisons/<id>?cursor=0&limit=1-> 500    374B source_free response_too_large
(2) sel[0] acknowledged GET /shortlists/<id>?limit=1          -> 500    374B source_free response_too_large
(2) next page cursor=0  GET /shortlists/<id>?cursor=0&limit=1 -> 200  10104B governed
```
- Different fields from the hunter (candidate `unknowns`, not `observations`). This instance is wider than the hunter's (a): one candidate's `unknowns` goes into the page header `data.uncertainty` (`governed.py:107`), so every R13 page fails, not only the page that holds that candidate.
- Cause: `_fitted` (`governed.py:117-136`) keeps one item even when that item alone is over the budget, and it does not check the header size. Then `json_response` (`api/contracts.py:258`) gives the 500 `response_too_large` fault.
- Requirement: AC5/AC6 page rule (contract line 116): "Each page, at each limit and cursor, is HTTP 200 and at most 1,048,576 bytes". Contract line 114: a broken stored value gives 200 with an unreadable marker. Catalog C3.7: "nothing raises".
- Mitigation: the 500 is a controlled envelope, not an uncaught exception. The contract's list of unreadable causes names decode failure, depth, key type and count range. It does not name size, and its "fits" guarantee covers only the largest valid input. Under that reading this is a gap in hardening, so it is MINOR and not higher.
- Not a restatement of a decided item. R2-C4 is a 503 on an undecodable value. R2-C1 is a long date that real routes admit. Here the value is decodable and only its size is large. PRE-EXISTING: no (`governed.py` is new in this range).

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 / claude-1

### C8 vote (claude-1)
Vote: REAL. Severity: MINOR (rare external provider output; reproduced with simulated provider text, so MINOR at most).

Evidence (own probe OUT/probes/vote-C8-claude-1/test_vote_c8.py, owner call `CampaignStore.interpret_criteria`, the R3 owner;
the simulated transport returns raw provider output_text whose JSON label holds the escape below; run through dbtest_lock.sh):
```
\u0000 first: raised UntranslatableCharacter: unsupported Unicode escape sequence
\u0000 replay: returned status=in_progress reason=None
\u0000 rows=[('in_progress', None, True, True)] cost_entries=['usage'] model_calls=1
\ud83d first: raised InvalidTextRepresentation: invalid input syntax for type json
\ud83d replay: returned status=in_progress reason=None
\ud83d rows=[('in_progress', None, True, True)] cost_entries=['usage'] model_calls=1
\u0001 first: returned status=succeeded reason=None          (control)
```
(rows = status, reason, operation attached, finished_at null)
- Cause: `interpretation/__init__.py:45` checks only type and length <= 500, so `_interpret` returns `succeeded`;
  `store.py:231-235` final UPDATE (`Jsonb(executable_profile)`) is outside any try, PostgreSQL rejects NUL / lone surrogate,
  the transaction rolls back, and the committed claim row stays `in_progress` with a metered `usage` entry. Same-ID replay
  returns `in_progress` forever; there is no path that closes it.
- Requirement: spec §Failure and recovery "Model/configuration/usage failure is visible"; contract AC4 R3 lists `invalid`
  for model output the owner refuses. The docstring's "interrupted claims remain in progress" covers a crash, not a
  deterministic owner rejection of provider text; here the outcome is known (unstorable output) but is shown as unknown.
- PRE-EXISTING at 5460afe (same UPDATE and check); S12 exposes it through the new R3 route. Not in S12-decided.md.

{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C8 / claude-2

### C8 — voter claude-2

Vote: REAL. Severity: MINOR (rare external provider output; reproduced only with the simulated route, so MINOR at most). Pre-existing code path, now reachable through S12 R3.

Evidence (own probe `probes/vote-C8-claude-2/test_vote_c8.py`, run through dbtest_lock.sh --managed review; 3 passed):
- Input: the simulated Responses transport returns provider-shaped JSON text whose generated `label` holds the JSON escape `\u0000` or the lone surrogate `\ud83d` (control `\u0001`). `decode_json` (json.loads) accepts both; `_interpret` (`interpretation/__init__.py:45-47`, `text()` = isinstance + strip) accepts both, so the outcome is `succeeded` with the text in `executable_profile`.
- `store.py:231-235`: the final `UPDATE ... executable_profile=Jsonb(...)` is outside the `try`; PostgreSQL rejects `\u0000` in jsonb and the surrogate cannot be UTF-8 encoded, so the exception escapes and the row is never finished.
- Literal output:
  ```
  \u0000 R3 first: 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  \u0000 R3 replay: 200 {'status': 'duplicate', 'interpretation_id': '3b4af762-...', 'reason': None}
  \u0000 rows: [{'status': 'in_progress', 'reason': None, 'open': True, 'has_op': True, 'entries': 'usage'}]
  \u0000 model calls: 1
  \ud83d (same: 503, then duplicate; row in_progress, finished_at NULL, usage entry recorded; 1 model call)
  \u0001 R3 first: 200 {'status': 'succeeded', ...}; row succeeded, finished_at set (control)
  ```
- So a metered call (usage entry recorded) leaves the interpretation `in_progress` with no finish time, permanently: the same-ID replay returns `duplicate` of that row and never re-finishes it. The 503 tells the user to retry-read, which only ever shows `in_progress`.
- Requirement: S12 §Failure and recovery "Model/configuration/usage failure is visible"; AC4 R3 lists `invalid` (`model_output_invalid_or_unsupported`) for model output the owner cannot accept. Output that cannot be stored should end `invalid`, not an endless `in_progress` (which the docstring reserves for interrupted claims, not completed calls).
- Not in S12-decided.md or the accepted lists (no item on NUL/surrogate model text).

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 / claude-1

### C9 vote: claude-1

Vote: REAL. Severity: MINOR (real growth path; the 500 needs about 9,500 succeeded interpretations of one brief version, which only a synthetic SQL copy reaches).

Evidence (own probe `OUT/probes/vote-C9-claude-1/test_vote_c9_r15_growth.py`, run through dbtest_lock.sh --managed review, run review-20261208052548-42554, at 22a2a4b):
- `src/smi_campaigns/reads.py:677-679` `offer_context` selects every succeeded interpretation of the current brief with no LIMIT. `History.offer` (`src/smi_review/decisions/history.py:122-128`) serialises all of them and all actions.
- Literal output:
  - `PROBE base=690 after 20 R3=2889 per_interpretation=110.0` (real R3 calls through the simulated Responses route)
  - `PROBE synthetic 9,620 succeeded: status=500 bytes=374 error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`
- So R15 grows linearly at about 110 bytes for each succeeded R3. It passes the 1 MiB transport cap (`docs/local-review.md` D2 "Requests and responses have a limit of 1 MiB") at about 9,500. Then the offer screen, which is the only screen that accepts regeneration (A07), cannot open.
- Requirement: contract R15 row and AC8 list "the succeeded interpretations of the current brief" with no cap. The spec does not ask for a page here. But no rule lets an exact read fail with 500. Precedent: S12-Q3, S12-G2 and S12-R2-C2 bound the other reads so that they stay at or below 1 MiB.
- Reachability: each succeeded R3 is one metered model call on the same brief version. A revised brief starts a new list. About 9,500 calls is possible but very rare, and no fixture or file reaches it. So MINOR at most (REVIEW.md: synthetic trigger).
- Actions half of the claim: 100 R8 calls with stale heads gave `codes={(409, 'shortlist_version_conflict')}` and `actions=0`, so a conflict records no action. I did not probe blocked accepts that record an outcome. The "about 3,000 blocked R8 accepts" path is not confirmed.
- Not on S12-decided.md. R2-C4 (503 on undecodable JSON) is a different defect. Not pre-existing: `offer_context` and R15 are new in this range.

{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C9 / claude-2

### C9 vote (claude-2)

Vote: PRODUCT DECISION
Severity: MINOR (the 500 needs about 9,500 succeeded interpretations of one brief, each a metered model call; reproduced only with SQL copies)

Evidence (own probe: OUT/probes/vote-C9-claude-2/test_vote_c9.py, run through dbtest_lock.sh, run review-20261208052531-42055):
- Real path, 20 R3 calls (simulated route): `VOTE real R3 x20: status=200 bytes0=690 bytes20=2889 per_item=110.0 held=20`.
  So R15 crosses 1,048,576 bytes at about 9,520 succeeded interpretations of the current brief.
- SYNTHETIC, plus 10,000 SQL copies of the last succeeded row: `VOTE synthetic 10,020 succeeded: status=500 bytes=374
  error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`.
  On the same brief R9 stays `status=200 bytes=4559` (S12-G3 cap of 20).
- The `data.actions` part did not grow on my try: 40 R8 accepts with a stale head gave `results={(409, '"conflict"'): 40}` and
  `actions=0`; after a successor, a new accept returns `duplicate` with no new row (`regenerate`, src/smi_tasks/campaigns/__init__.py:213-219).
  So I do not confirm the "about 3,000 R8 accepts" instance.
- Code matches the claim: `offer_context` (src/smi_campaigns/reads.py:678-680) selects all succeeded rows with no LIMIT;
  `History.offer` (src/smi_review/decisions/history.py:112-123) returns them all.

Why PRODUCT DECISION, not REAL: the contract R15 row (S12-contract.md:45) says `interpretations` is "the succeeded interpretations
of the current brief", with no cap or page, and the implementation does exactly that. The constraints bound only R9 (S12-Q3, S12-G3),
R13/R14 (S12-G2, S12-R1-C8, S12-R2-C2) and R17; none names R15. docs/local-review.md:709 states the 1 MiB limit, and the server
applies it (500 `response_too_large`). Two readings:
  (a) R15 lists all succeeded interpretations as written; past 1 MiB the documented transport limit applies (current behaviour).
  (b) The owner's intent in S12-Q3/G3 (every read of a growing interpretation list stays within 1 MiB) also covers R15,
      so R15 needs a cap or a page, like R9 and R17.
The spec and constraints do not settle which one applies.

{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C10 / claude-1

### C10, voter claude-1

Vote: PRODUCT DECISION. Severity: MINOR (if the owner reads it as a defect).

Evidence:
- Own probe (real CLI subprocess through `_cli`, F12-tiktok journey, dbtest_lock wrapper):
  probes/vote-C10-claude-1/test_vote_c10_cli_href.py ->
  `VOTE-C10 list-inbox href='/inbox/ca4dda41-bf6b-42d0-9648-80536296c8c1/regenerate' inspect-completion href='/inbox/ca4dda41-bf6b-42d0-9648-80536296c8c1/regenerate' GET href=404 GET R15=200`
  So the behaviour is reproduced: the CLI prints a path that S12 retired (404). The offer screen API (R15) works for the same event.
- Why this is not a plain REAL: the value is pinned by a decided item. At base 5460afe, tests/test_campaign_regeneration.py:52-54
  asserts `'regeneration_href': '/inbox/' + event['event_id'] + '/regenerate'` exactly. S12-Q11 (S12-decided.md:5): "the owner
  assertions stay". src/smi_review/AGENTS.md:31 documents the chosen design: "`regeneration_href` stays an owner value; views
  build the offer screen URL from the event ID". AC15 "Kept" (contract l.188) requires new links only on the planning, inbox and task
  pages. It names no CLI. docs/tasks.md:450-456 says the operator commands "reopen the same public operations", so the CLI prints
  the owner record as it is.
- Two readings that the spec, the contract and the constraints do not settle:
  (a) `regeneration_href` is an owner gate value (non-null means offered). Its string is historical. The CLI JSON is the raw owner
      record, so the output is correct as decided (Q11 + AGENTS.md:31).
  (b) A field named `*_href` in the documented operator output is a link that an operator follows (docs/tasks.md:450 "returns
      source-free links ... and an offer"). After AC15 it must open a live route. To fix it, either change the owner value, which
      breaks a Q11-protected assertion, or let the CLI and AssistantEnrichment.read rewrite it, which no requirement asks for.
- Input is real (documented CLI path, docs/user-guide.md:307-308). If the owner picks reading (b), MINOR: it is doc and output drift
  with no wrong decision and no data effect.

{"candidate":"C10","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C10 / claude-2

### Vote C10 (voter claude-2)

Vote: PRODUCT DECISION
Severity: MINOR (if the owner reads it as a defect)

Evidence:
- Own probe `OUT/probes/vote-C10-claude-2/test_vote_c10_href.py` (via dbtest_lock.sh, review lease), literal output:
  `VOTE-C10 list-inbox regeneration_href='/inbox/da9a0b5e-5663-4c25-8b2e-170bcba86a56/regenerate' GET=404 detail_links_offer_screen=True`
  -> the claim reproduces: `app.inbox.list` (the call of `smi-ingest list-inbox`) returns a path that now answers 404; the HTML inbox detail links the offer screen.
- Contract AC15 "Kept" limits the link change to pages: "The planning routes, `GET /inbox`, `GET /inbox/{id}` and the task routes are unchanged except that their links to removed routes point to the new screen URLs". It names no CLI output and no owner value; inbox surfaces are S29 scope (decided known limit line 16).
- S12-Q11 (decided): "only the calls of retired routes; the owner assertions stay". At the base, `tests/test_campaign_regeneration.py:54` asserts the exact owner value `'regeneration_href': '/inbox/' + event['event_id'] + '/regenerate'` (still line 56 at head). Changing the owner value breaks a Q11-protected owner assertion.
- `src/smi_review/AGENTS.md:31` (protected path, changed in S12) states the chosen design: "`regeneration_href` stays an owner value; views build the offer screen URL from the event ID." `tests/test_decisions_retirement.py:117` pins it.
- Against: `docs/tasks.md:449` says "The inbox also returns source-free links ... and an offer for explicit regeneration", and `docs/tasks.md:456-457` / `docs/user-guide.md:307-308` document the CLI that prints this value, so an operator sees a dead path.

Two readings:
1. `regeneration_href` is an owner gate value (non-null = offer permitted); Q11 keeps its owner assertions and AGENTS.md says views build the URL. The raw CLI JSON is not a link surface under AC15. -> not a defect.
2. After AC15 every operator-visible link must resolve, so the owner value (or the CLI) must name `/?view=offer&offer=<id>` and docs/tasks.md must stop calling it a link. -> needs an owner approval to change the Q11-protected assertion at test_campaign_regeneration.py:56, or a CLI-side rewrite the contract does not ask for.
The spec/contract/constraints do not settle which reading holds; the fix path needs an owner decision.

{"candidate":"C10","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C11 / claude-1

### C11 vote (claude-1)

Vote: REAL
Severity: MINOR (reproduces only on a synthetic SQL tamper of `comparison_candidates.account_key`)

Evidence (own reproduction, probe OUT/probes/vote-C11-claude-1/test_vote_c11.py, through dbtest_lock.sh):
- F12, R1, R5 deterministic; SQL `account_key = jsonb_build_object('x', id::text)` on every candidate (wrong shape, not 4 strings).
  Output: `R13 200 {"state": "unreadable", "code": "candidate_identity_unreadable"}`
          `R14 200 {"state": "unreadable", "code": "candidate_identity_unreadable"} selected_count 4`
- Emitter is new in S12: `src/smi_campaigns/reads.py:899` (`decode_stored(..., CANDIDATE_IDENTITY_UNREADABLE)`), copied to R14 at `:1161`. At 5460afe only the S10 inspector path (`:334`) used this code.
- Client: `decision-text.mjs:64` `UNREADABLE_TEXT` has six codes, not this one; `grep -c decisions.unreadable.candidate_identity_unreadable catalogs.mjs` = 0
  (only `inspector.code.*` keys exist for the S10 inspector).
- `decision-results.mjs:195` and `:355` do not test `isUnreadable(key)`; they render the template literal on the unreadable object.
  `node -e` on `{state:"unreadable",code:"candidate_identity_unreadable"}` with that literal prints: `undefined · undefined · undefined`.
- Requirement: S12-r1-accepted (binding Answerer S12-R1-C67): "Any new unreadable code beyond E24 is non-binding and needs AC14 catalog keys in EN and KO";
  AC14: one `decisions.*` key per unreadable code, one finite client map; AC13: screens render the unreadable state. The server
  behaviour (200 + unreadable object per AC5) is correct; the client/catalog side is not.
- Not in S12-decided.md. Impact: display text only, on tampered/corrupted storage; no 500, no data loss.

{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C11 / claude-2

### C11 — voter claude-2

Vote: REAL
Severity: MINOR (input is SYNTHETIC: only an SQL tamper of `comparison_candidates.account_key` reaches it; REVIEW.md caps synthetic at MINOR)

Evidence (own probe `probes/vote-C11-claude-2/test_vote_c11_account_key.py`, run through dbtest_lock.sh --managed review at 22a2a4b):
- F12, R1, R5 deterministic; SQL `account_key = jsonb_set(account_key,'{native_id}', <5,000-digit integer>)` on the first selected candidate; R13 and R14 read; the item `account_key` fed to the same template literal as `decision-results.mjs:195`/`:355`.
  ```
  R13 200 {"state": "unreadable", "code": "candidate_identity_unreadable"}
  R14 200 {"state": "unreadable", "code": "candidate_identity_unreadable"}
  client undefined · undefined · undefined
  ```
- Server side follows the AC5 stored-value rule (200, `{state, code}` in place of the value). The defect is the S12 client: `decision-results.mjs:194-195` and `:354-355` test only `if (key)`, not `isUnreadable(key)`, so the unreadable object renders as "undefined · undefined · undefined" instead of an unreadable text.
- `decision-text.mjs` `UNREADABLE_TEXT` has six codes; `catalogs.mjs` has no `decisions.unreadable.candidate_identity_unreadable` (only the S10 `inspector.code.*` key, which the S12 screens do not use).
- Requirement: contract AC5 (all S12 reads put `{state:"unreadable", code}`), AC13 (screens render values), docs/local-review.md:84; S12-r1-accepted (C67 Answerer rule): "Any new unreadable code beyond E24 ... needs AC14 catalog keys in EN and KO". E24's list omits `account_key`, so AC14's literal per-E24-code clause is not itself violated; the reachable wrong rendering of a code an S12 read emits is the finding.
- Not in S12-decided.md. PRE-EXISTING: no (the R13/R14 owner decode at reads.py:899 and the S12 client are new in the range).

{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
