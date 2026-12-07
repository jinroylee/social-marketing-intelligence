# S12 round 3 — hunt L3 (composition and regression)

Status: DONE. Correction range 6cc9225..42079b9 read first (all of `governed.py`, `contracts.py`, the docs and the client test), then the full range 5460afe..42079b9 (callers of every changed owner function, retired routes, router, history reads, task-owner ports).

Probe command form (all DB probes ran through the wrapper, one at a time):
`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests pytest -q -p no:cacheprovider -p conftest -s <probe>`
(`PYTHONPATH=tests` and `-p conftest` load the repository fixtures for a probe file outside `tests/`.)

## S12-R3-L3-1 — R10 at a valid `limit` returns 500 `response_too_large`; the history page cap does not compose with the 1 MiB response bound

- Class tag: composition-order (a page `limit` applied with no byte bound; the same class as round-2 S12-R2-C2 for R13/R14, here on a route that the round-2 rule did not cover).
- Severity: MAJOR. A documented valid request (contract row E04 "R10 `limit=50` → 200") gives HTTP 500, with the same admitted 6-byte input class (U+0001) that round 2 accepted as MAJOR for R13/R14. Only the API is affected: the browser history pane (`decision-briefs.mjs:283`) uses the default `limit` 20, which fits (484,705 bytes). Leads may grade it MINOR on that ground; I report the precedent.
- Input: REAL. Public R1, then 49 public R2 calls, each brief with `objective` and `target_market` of 2,000 × U+0001 (at the AC8 bounds; `check_brief` admits them). Nothing is tampered.
- PRE-EXISTING: no. R10 is new in S12 (`git show 5460afe:src/smi_review/decisions/history.py` fails: the file does not exist at the base).
- Location: `src/smi_review/decisions/history.py:81-85` (`History.briefs`) over `src/smi_campaigns/reads.py:538-563` (`brief_page`, `LIMIT limit+1` rows); the bound is checked only by `src/smi_review/api/contracts.py:254-259` (`json_response` raises `response_too_large`).
- Expected: contract AC8 (line 140) "R10 and R11 page by version, newest first. `limit` is 1–50, default 20"; contract E04 "R10 `limit=50` → 200"; `docs/local-review.md:133` "History pages (R10, R11 and R17): `limit` is from 1 to 50, default 20". The S12-Q9 source-free cut is 2,000 code points, so one full-bound item is about 24 KB of JSON and 44 of them pass 1,048,576 bytes; R13/R14 got the S12-R2-C2 early-stop rule for this, R10 did not.
- Actual: `limit` 44 to 50 give HTTP 500 `response_too_large` with `retry_kind` `configuration-required`. No page stops early, there is no `next_cursor`, and the same request never succeeds.
- Reproduction: `OUT/probes/L3/test_l3_r10_page_size.py`. Literal output (full log `/Users/makinarocks/smi-h2/outputs/review/b72f237c75b0465695e11a58a42a6ca3/runs/review-20261208050708-13918/stdout.log`):
  ```
  PROBE R10 (default): status=200 bytes=484705 detail=(20, '31')
  PROBE R10?limit=40: status=200 bytes=969145 detail=(40, '11')
  PROBE R10?limit=43: status=200 bytes=1041808 detail=(43, '8')
  PROBE R10?limit=44: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  PROBE R10?limit=50: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  PROBE R10?limit=50&cursor=50: status=500 bytes=374 detail={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}
  E       AssertionError: (500, 374)
  1 failed, 1 warning in 3.33s
  ```
- Every instance of the class that I checked: R10 (this finding). R11 items (IDs, codes, `selection_summary`, times) and R17 items (IDs, codes, times) are small at `limit` 50: no instance. R13/R14: fixed by S12-R2-C2. R15: see S12-R3-L3-2.

## S12-R3-L3-2 — R15 lists every succeeded interpretation and every regeneration action with no cap; past about 9,900 succeeded interpretations the offer read is 500

- Class tag: composition-order (an uncapped owner list inside a read with a 1 MiB bound).
- Severity: MINOR (the real path needs about 9,900 successful R3 calls on one brief; the literal 500 uses a synthetic bulk copy).
- Input: REAL path, measured linear growth; the 500 itself is SYNTHETIC. R3 on the current brief with the simulated Responses route (documented caller path) adds one item of about 105 bytes to `data.campaign.interpretations` each time, with no page or cap (`src/smi_campaigns/reads.py:678-683`, `offer_context`, no `LIMIT`). PRE-EXISTING: no (`offer_context` and R15 are new in S12).
- Location: `src/smi_campaigns/reads.py:661-683`; `src/smi_review/decisions/history.py:112-123` (`History.offer` serializes all `interpretations` and all `actions`).
- Expected: the contract R15 row (line 45) lists the keys only; every read must stay within the 1 MiB transport bound (`docs/local-review.md:709`, "Requests and responses have a limit of 1 MiB"), and the offer screen is the only way to accept regeneration (A07).
- Actual: R15 grows without bound; at 10,001 succeeded interpretations it is HTTP 500 `response_too_large`, so the offer screen cannot open and the offer cannot be accepted in the browser.
- Reproduction: `OUT/probes/L3/test_l3_r15_interpretations.py`.
  - Real path, 300 R3 calls (`L3_R15_COUNT=300`, log `.../runs/review-20261208050842-15200/stdout.log`): `PROBE R15 after 300 R3 calls (49.7s): status=200 bytes=33689 interpretations=300` (passes; about 105 bytes per item, so about 9,900 items pass 1 MiB).
  - SYNTHETIC, `-k synthetic`: one real R3, then 10,000 SQL copies of that succeeded row (log `.../runs/review-20261208051000-15792/stdout.log`): `PROBE R15 synthetic 10,001 succeeded: status=500 bytes=374 error={'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure', 'reason': None}`.
- Other instance (read, not probed): R15 `data.actions` holds every regeneration request of the event (`src/smi_tasks/campaigns/__init__.py:140-148`, no `LIMIT`); each `blocked` R8 (contract E10, ranked original without a model) records a new request and leaves the offer open, so about 3,000 blocked accepts give the same 500.

## S12-R3-L3-3 — the inbox owner value that `smi-ingest list-inbox` and `inspect-completion` print still names the retired route

- Class tag: behaviour-change (an unrequested side effect of the AC15 route retirement on another caller).
- Severity: MINOR. It may be the intended effect of S12-Q11 ("the owner assertions stay"; `tests/test_decisions_retirement.py:117` asserts it with the message "the owner value stays unchanged"); the leads should decide. New evidence against the decided list: none of R2-C1..C7 covers it.
- Input: REAL (documented CLI path: `docs/user-guide.md:307-308`, `docs/tasks.md:456-457`; `src/smi_ingestion/cli.py:252-258` prints `app.inbox.list`/`read` as JSON).
- PRE-EXISTING: the value is unchanged since the base (`src/smi_tasks/notifications/store.py:90`), but at the base `GET /inbox/{id}/regenerate` served the offer; S12 made it 404, so the printed link is now dead.
- Expected: AC15 retires the legacy routes and keeps working links (`src/smi_review/AGENTS.md:31`: "views build the offer screen URL from the event ID"); the CLI output is a consumer of the same owner value and was not updated.
- Actual: `campaign_discovery.regeneration_href` is `/inbox/<event_id>/regenerate`, which returns 404.
- Reproduction: `OUT/probes/L3/test_l3_inbox_href.py` (passes; literal output):
  `PROBE regeneration_href='/inbox/0c986289-1ac9-42ba-84fb-122ed11891f4/regenerate' GET status=404`
- Other instances: the same `completion` object is returned by `AssistantEnrichment.read` (`src/smi_tasks/assistant/__init__.py:130`). The HTML inbox detail (`src/smi_review/inbox_views.py:41-42`) and R15 (`history.py:122`) use the value only as a gate: no instance there.

## Checked with no finding (correction range composition)

- `_fitted` (`governed.py:117-136`) runs after `compose_governed` and `cut`, on the same `data`, `frontier` and `allowed_actions` that `envelope` writes (`contracts.py:192-215`); the frame in `read_data_budget` uses the longest values of every other envelope key (`kind` "command", `content_state` "source_free", 32-character times, a 36-character UUID), and the header uses `"99"` for `next_cursor`. A withheld or a fitting page returns unchanged, so all pages that fit keep their round-2 bytes.
- R14 cursor: `start + held - 1` equals the owner's rank-index slice (`reads.py:1214-1217`, `selected[start:start+limit]`); R13 cursor is the last held `position`, which matches the owner filter `position > after` (`reads.py:1073`). `held >= 1`, so `next_cursor` always advances and `readAllSelected` (`decision-results.mjs:40-50`) cannot loop.
- `json_response` now calls `encoded` with the same `json.dumps` arguments as before: no behaviour change.
- Client: the comparison and shortlist pagers take `next_cursor` from the latest render, and `readAllSelected` follows it; no consumer assumes `limit` items per page (`git grep` of `limit=` and `next_cursor` in `static/client`).
- Doc drift: `git grep` of "23 items", "page of 23", "pages of 20", "worst page", "largest valid input", "at most 23" in docs, AGENTS.md and the client: every hit states the S12-R2-C2 rule ("at most" / "fewer when"). `docs/user-guide.md:455` and `src/smi_review/static/client/decision-results.mjs:39` are correct.
- Full range: `store.py` now delegates to `reads.support_state`, `reads.gated_coverage` and `reads.shortlist_execution_profile`; each is equal to the removed inline code (compared with `git show 5460afe:src/smi_campaigns/store.py`). `Route.reasons`: no S12 pattern fully matches an S10/S17 path with the same method, so S10/S17 error objects keep their keys. No HTML view, client module or doc links to a retired route (`git grep` of the 14 retired paths); `planning_views.py`, `task_views.py`, `inbox_views.py` link to the new screens.
- `regenerate` returns the earlier successor as `duplicate` for a new request with current heads even when `interpretation_id` differs: this is contract line 163 (S12-A07, E72), not reported.
