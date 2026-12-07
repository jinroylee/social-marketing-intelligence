# S12 round 3: verification of the round 2 correction (S12-R2-C2 for C2 and C3)

Correction range: 6cc9225..42079b9 (src, tests, docs). Worktree HEAD 22a2a4b has the same code.
Binding rule: S12-R2-C2 (OUT/inputs/S12-constraints.md). A comparison or shortlist page holds at most `limit` items. It stops before the next item would take the response above 1 MiB, holds at least one item, and returns `next_cursor` so that the next page starts at the first item it did not hold. With the largest valid input, one item and the page header always fit within 1 MiB.
Items in S12-decided.md (R2-C1, C4, C5, C6, C7 and all earlier outcomes) are not reported again. Long publication dates (R2-C1) are left out of every check here.

## Verdicts

| Finding | Verdict | Summary |
|---|---|---|
| C2 (6-byte control-character criteria) | **PARTIAL** | The reproduced input and the worst admitted criteria profile are fixed: R13 and R14 pages fit, are complete, and keep the cursor rule. But R14 items still hold lists whose size depends on the request (R6 `support_ids`, `acknowledged_unknowns` and the `evidence` claims that follow `support_ids`). These lists have no bound. With a valid R6 request, one item plus the header is larger than 1 MiB, and R14 gives 500 `response_too_large` at every `limit` (REAL, probe below). |
| C3 (maximal selected interpretation) | **FIXED** | The page layer handles the 20-addition interpretation, alone and together with the 6-byte criteria (tests pass; the measured header plus one item is 618,729 / 628,915 bytes). The remaining gap is the R14 item-list gap reported under C2. It does not come from the interpretation input. |

## C2/C3: class instances

| # | Instance | Verdict | Evidence | Real / synthetic |
|---|---|---|---|---|
| 1 | R13 page fit (`Governed.comparison`) | FIXED | `src/smi_review/decisions/governed.py:117-136` `_fitted`: the header is measured with `key: []` and `next_cursor: '99'`. Each item adds `len(encoded(item))` plus a comma. The first item is always held. Applied at `:164-165` with `next_cursor = items[held-1]['position']`. Owner page `src/smi_campaigns/reads.py:1072` filters on `position > after`, so the next page starts after the last held position. | REAL (tests) |
| 2 | R14 page fit (`Governed.shortlist`) | FIXED | `governed.py:216-218`: `start = cursor+1` and `next_cursor = start+held-1`. Owner `reads.py:1214-1217` uses the same index slice `selected[start:start+limit]` over every selection row; withdrawn rows stay in the list (`reason_state: unavailable`). | REAL (tests) |
| 3 | Budget equals the real envelope bound | FIXED | `src/smi_review/api/contracts.py:243-251` `read_data_budget` uses the longest values: `kind: 'command'` (the GET envelope writes `'read'`, `:206`), `content_state: 'source_free'` (the envelope writes `governed`), a 32-character instant, the same `frontier` and `allowed_actions`. `correlation_id` is always a server `uuid4` (`contracts.py:61`; no request field sets it). The router serializes `envelope(...)` directly (`src/smi_review/api/router.py:138`) through `encoded` (`contracts.py:256`). The test assertion at `tests/test_decisions_governed_bounds.py:441` checks that the real frame is at most the budget frame. | REAL |
| 4 | Every `limit` 1–23 and every cursor 0–99, union and order, cursor of the last held item | FIXED | Pure probe `OUT/probes/verify/fit_probe.py` calls the real `_fitted`, `envelope` and `json_response` and replays the owner page rules (R13 position filter with gaps in positions; R14 index slice). It covers 40 random size mixes × n ∈ {1, 2, 23, 45, 100} × limit 1–23, every start cursor 0–99 at limit 23, and cursor 99 (empty page, `next_cursor` null). Literal output: `cases=2044 failures=0`. Each page is 200 and ≤ 1,048,576 bytes and holds 1..`limit` items. The union equals all items once, in order, and `next_cursor` equals the cursor of the last held item. | SYNTHETIC item sizes on the real code |
| 5 | Withdrawal or tamper between page reads (skip or repeat) | FIXED | R14 rank index = list index over all `shortlist_selections` rows. The read purge only sets values to null (`src/smi_campaigns/store.py:662-663`). No `DELETE FROM shortlist_selections/comparison_candidates` exists in `src` (`git grep` returns no result). R13 uses stored positions. Probe section "mutation": every item grows ×1.5 (tamper) or shrinks to 10 code points (withdrawal) after page 1, for R13 and R14. Union complete, no skip, no repeat (inside `cases=2044 failures=0`). A SQL tamper of `position` itself changes the order by definition and is not counted. | REAL path (withdrawal); tamper SYNTHETIC |
| 6 | Worst admitted criteria profile: header + 1 item ≤ 1 MiB | FIXED | `tests/test_decisions_governed_bounds.py::test_r13_r14_worst_admitted_profile_fits_one_item_and_the_header` uses 50 human \u0001 criteria and 20 generated ones (id `'NN'+498×\u0001`, namespaced `generated:<uuid>:`, the owner bound at `src/smi_campaigns/interpretation/__init__.py:41-56`). Each `limit=1` page is ≤ 700,000 bytes (E81: R13 618,729, R14 628,915). This leaves about 420,000 bytes for item content that the criteria do not set. | REAL |
| 7 | **Lists in R14 items that grow with requested data (R6 body)** | **NOT FIXED** | R6 accepts duplicate entries. `src/smi_campaigns/contracts.py:146-150` and `store.py:716-719` check only types. `store.py:759-760` and `:765` check only set inclusion (`set(selection.support_ids) <= allowed_ids`). `store.py:781-784` stores `list(selection.support_ids)` and `list(selection.acknowledged_unknowns)` as sent, without removing duplicates (the request digest at `:721-723` removes them, but the stored rows keep them). `src/smi_review/decisions/commands.py:298-306` adds no bound. R14 returns every entry, and one full claim per `support_ids` entry (`src/smi_campaigns/reads.py:1157-1170`: `'support_ids': support_ids`, `'evidence': [claims[i] for i in support_ids ...]`, `acknowledged_unknowns` filtered only for `criterion:` codes). One such item cannot be split, so `_fitted` holds it alone and `json_response` raises 500. See the probe output below. | **REAL** (documented R6 route, `docs/local-review.md:70`, `:240`; contract line 61; one human request below the 1 MiB request cap) |
| 8 | Other lists in the R13/R14 header that grow with stored data | No gap found (code reading) | `criteria` ≤ 70 (AC8 50 + owner 20). `successor_shortlist_ids` holds the curations of this revision plus the regeneration successors (`reads.py:1149-1150`, `governed.py:167-179`); only the current revision offers `curate`. `result_statement.evidence` (R14) is the set of observation, assertion and interpretation IDs of the cited rows of selected items. These are bounded by the 100-member query and the matched claims. `uncertainty` holds codes only. | — |
| 9 | Lists in R13/R14 items that grow with stored knowledge data (judgment `support_ids`, `observation_ids`, `source_dates`, `support_manifest`, R14 `evidence` from the generated selection) | Not established (no probe) | These are bounded by the S07 `member_limit` of 100 members and by the claims that match a criterion (`src/smi_campaigns/comparison.py:85-108`). No path in the tree or in the documented callers was shown to make one item larger than about 420,000 bytes. Not reported as a finding. | — |
| 10 | Client screens that follow `next_cursor` | FIXED | `src/smi_review/static/client/decision-results.mjs:41-51` `readAllSelected` follows `next_cursor` until it is not a string and does not count items against `limit`. Comparison pager `:234`, `:239` and shortlist pager `:380`, `:412` store the server cursor. The string `'0'` is truthy in JS, so a one-item first page still shows **Next**. New Node test `tests/client/decisions.test.mjs:621-631` (pages of 5, 5 and 3). Node: 100 passed (S12-decided.md). | REAL |
| 11 | Curation dialog | PARTIAL | The dialog seeds from `readAllSelected` (`decision-results.mjs:285-286`), which handles short pages (instance 10). With instance 7, every R14 page of that revision is 500. `readAllSelected` returns the error response, the dialog does not seed (`if (closed \|\| source.kind !== 'read') return;`), and the shortlist screen shows the error. So the confirmed revision can no longer be read or curated in the browser. | REAL (via instance 7) |
| 12 | Docs and contract | FIXED | AC5 (contract line 116) and AC6 (line 121) state the page rule and the worst admitted profile. E69/E78 restate the page counts, E81 is added, and E49 covers E01–E81. `docs/local-review.md:85` drops "A worst page of 23 items stays at or below 1 MiB" and states the rule. `:134`, `docs/campaigns.md:365` and `docs/user-guide.md:455` are updated, as are both AGENTS.md files. Minor note: `docs/campaigns.md` "Decision route limits" has an R13 line but no R14 line (this was already true before the correction). | — |
| 13 | Tests at the head | PASS | Staged full serial run at 42079b9: `5973 passed in 4233.29s` (OUT/inputs/S12-full-suite.log:84). Rerun of the governed bound tests through the DB wrapper: see "Test rerun" below. | — |

Observation (not a finding): the budget is conservative. A page can stop up to about 22 bytes before the exact 1 MiB point (`'command'` vs `'read'`, `'source_free'` vs `'governed'`, `'99'` vs a shorter cursor, an instant without microseconds). The method note in R2-accepted allows non-exact numbers.

### Probe: R14 lists that grow with requested data (instance 7)

Probe file: `OUT/probes/verify/test_probe_r14_requested_lists.py` (outside the tree; it imports the tree's `conftest` fixtures). Command (from the tree):

```
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider --rootdir . <OUT>/probes/verify/test_probe_r14_requested_lists.py
```

Input: F12 (`build_f12`), R1 default brief, R5 deterministic. Take one available selected item with support, `confirmable(item)`, then:
(a) `support_ids` = the item's one valid support ID repeated 18,000 times (R6 payload 720,317 bytes).
(b) `acknowledged_unknowns` = the full gap list plus the non-criterion gaps repeated (payload 900,261 bytes, and 1,030,293 bytes).
(c) The test-module input `_control_criteria()` (50 \u0001 criteria, `large=19`), then (b) at 899,887 bytes.

Literal output:
```
PROBE base support_ids 1 gaps 9
PROBE R6 support duplicates: request payload bytes 720317 receipt {'status': 'confirmed', 'shortlist_id': '658fd4cc-4f78-4d5c-bd6d-a5b8c3a6dc04', 'version': 2}
PROBE support-dup R14?limit=1: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
PROBE support-dup R14(default): status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
PROBE R6 acknowledged duplicates: request payload bytes 900261 receipt {'status': 'confirmed', 'shortlist_id': 'ea65e89e-fc57-4856-96e6-79cd3de5f9d4', 'version': 2}
PROBE ack-dup R14?limit=1: status=200 bytes=859552 detail={'held': 1, 'support_ids': 1, 'evidence': 1}
PROBE R6 acknowledged duplicates (near cap): request payload bytes 1030293 receipt {'status': 'confirmed', 'shortlist_id': '3046adc8-36a6-4d17-a1c8-01ea849b6725', 'version': 2}
PROBE ack-dup-cap R14?limit=1: status=200 bytes=982528 detail={'held': 1, 'support_ids': 1, 'evidence': 1}
PROBE six-byte header+1 item before curation: status 200 bytes 382347
PROBE R6 acknowledged duplicates (six-byte criteria): request payload bytes 899887 receipt {'status': 'confirmed', 'shortlist_id': '0e7e6571-9b5a-42e5-a7fe-70a00ce403e1', 'version': 2}
PROBE ack-dup-six-byte R14?limit=1: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
PROBE ack-dup-six-byte R14(default): status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
```
(2 passed + 1 passed + 1 passed; the probe tests assert only the R6 success and print the reads.)

### Test rerun

`dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider tests/test_decisions_governed_bounds.py -k "r13_r14 or e69 or e78 or e14 or e13"`, literal tail: `12 passed, 1 deselected, 1 warning in 249.55s (0:04:09)`. This run includes the three new tests (C2, C3, worst profile) and the E13, E14, E69 and E78 page tests.

## Candidate findings (NOT FIXED / PARTIAL)

### V-R3-1: R14 page for a curated revision with repeated `support_ids` or `acknowledged_unknowns` is 500 `response_too_large` at every `limit` (original severity MAJOR; PARTIAL of R2 C2)
- Instance: R14 `GET /api/v1/shortlists/{id}` (any `limit` 1–23, any `cursor` that reaches the item) after R6 `POST /api/v1/shortlists/{source}/curations`. Lists: selected item `support_ids`, `evidence` (one claim for each `support_ids` entry), and `acknowledged_unknowns`.
- Location: `src/smi_campaigns/store.py:759-760`, `:765` (set-inclusion checks only), `:781-784` (stores the lists as sent, duplicates kept); `src/smi_campaigns/reads.py:1157-1170` (returns each entry, and one claim for each `support_ids` entry); `src/smi_review/decisions/governed.py:129-133` (the first item is always held, whatever its size); `src/smi_review/api/contracts.py:257-258` (500).
- Expected: S12-R2-C2 (S12-constraints.md): "with the largest valid input, one item and the page header must always fit within 1 MiB". AC5 (contract line 116): "Each page, at each `limit` and `cursor`, is HTTP 200 and at most 1,048,576 bytes". R2-accepted C2 behaviour: "R9, R13 and R14 never return `response_too_large`". AC16 (reopen) applies to the saved shortlist.
- Actual: R6 accepts the request (200 `confirmed`, version 2). Every R14 read of the new revision is 500 `response_too_large` (374 bytes), at `limit=1` and at the default. The browser shortlist screen shows the error, and the curation dialog (`readAllSelected`) cannot seed from this revision.
- Reproduction (verbatim): F12; R1 default brief; R5 `deterministic`; take one available R14 selected item `item` with `support_ids` (1 ID); R6 with `selections: [{candidate_id, reason: 'Fits the brief', support_ids: item.support_ids * 18000, acknowledged_unknowns: full_gaps(item)}]`, `confirmed: true`, `expected_head` 1 (payload 720,317 bytes) → `confirmed`; `GET /api/v1/shortlists/{new}?limit=1` → `status=500 ... 'code': 'response_too_large'`. Second form: 50 \u0001 criteria (`_control_criteria()`, `large=19`), R5, R6 with `acknowledged_unknowns` = the gap list plus the non-criterion gaps repeated (payload 899,887 bytes) → R14 `limit=1` 500. Probe: `OUT/probes/verify/test_probe_r14_requested_lists.py`.
- Real/synthetic: REAL. A human sends one R6 request through the documented public route (docs/local-review.md:70, :240; contract line 61), below the 1 MiB request cap, with only valid support IDs and valid gap codes. No SQL tamper is used. The browser client removes duplicates (`supportChoices` uses a `Set`), so the path is the API, not the browser UI.
- Original severity: MAJOR (a PARTIAL of an accepted MAJOR, R2 C2).
