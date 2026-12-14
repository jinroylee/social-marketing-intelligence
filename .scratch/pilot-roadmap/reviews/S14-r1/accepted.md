# S14 round 1 accepted findings (reviews/S14-r1/)

Tally: `python3 tools/tally.py reviews/S14-r1` (2 Claude votes and 1 Validator vote for each candidate). Answerer decision: answers/S14-r1-answer-decisions.md (card in reviews/S14-r1-cards.md). Round 1 sends every accepted finding to the Implementor. Binding lines: reviews/S14-constraints.md.

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| C1 | MAJOR | MINOR | fix |
| C2 | MAJOR | MAJOR | fix |
| C3 | MAJOR | MAJOR | fix |
| C4 | MINOR | MINOR | fix |
| C5 | BLOCKER | MAJOR | fix; decided (a) |
| C6 | MINOR | MINOR | fix |
| C7 | MINOR | MINOR | fix |
| C8 | MINOR | MINOR | fix |
| C9 | MINOR | MINOR | fix |
| C10 | MINOR | MINOR | fix |
| C11 | MAJOR | MAJOR | fix |

Answerer RULE lines (binding):
- S14-R1-C5: When the saved purpose is exactly the system gap template with a known gap code, all screen views show a localized label with the gap text of the screen language; every other purpose shows unchanged, and the stored purpose does not change.

## Validator correction instructions

Every instruction below is `consistent` with the Answerer rule and the constraints (none is `superseded`).

**CORRECTION INSTRUCTION (C1).**
- Behaviour (binding: S14-G5, AC11 `tool_request_conflict`, "no shortlist and no admission"): when two concurrent `campaign.recommend` calls use one `tool:campaign.recommend:<request_id>` for different campaigns, at most one shortlist revision and at most one admission are made for that identity. The other call returns `conflict`/`tool_request_conflict`. Sequential behaviour (E68, E69) stays unchanged.
- Mechanism (non-binding): the target check must run under the same lock as the owner write. The adapter holds no SQL (AC10), so the lock belongs in the owner. One option: `CampaignStore.recommend` (`src/smi_campaigns/store.py:420`) takes a workspace-scoped advisory lock on the request ID, as `campaign-start:` does at `store.py:83`, and refuses a request ID that a shortlist revision of another campaign holds. The adapter then maps that refusal to `tool_request_conflict`. A process-local lock in the adapter alone is not sufficient.
- Failing test first: `tests/test_research_r1.py::test_e69_concurrent_recommend_same_request_two_campaigns_creates_one_revision`. Input: `build_f12` with two started campaigns. Monkeypatch `smi_campaigns.reads.request_records` with a 2-party `threading.Barrier` after the real read. Run two threads that call `campaign.recommend` with the same `request_id` for campaign A and campaign B. Expected: exactly 1 `shortlist_revisions` row with `request_id = 'tool:campaign.recommend:'+R`, one result `generated` and the other `('conflict', 'tool_request_conflict')`, and 0 admissions for the refused campaign.
- Scope limits: do not change the S12 R5 receipts or `REASONS`, and do not touch `CampaignRecommendations.regenerate`. The S12 `_own_request` preflight has the same race, but it is outside S14. Record it, do not fix it here.

Status: `consistent`.

**CORRECTION INSTRUCTION (C2).**
- Behaviour (binding: AC2, AC4, AC14): AR2 `scope_version` shows its stored string. A governed finding value that is an object (account key) shows as labelled text values, not as the unreadable text and not as raw JSON (AC14 "No element text holds a raw code or JSON"). Wrong types still read as unreadable (E46).
- Change: `RESEARCH_DISPLAY.proposal.scope_version` becomes `DATA`. The finding `value` kind accepts a plain object whose leaves are strings or numbers, shown as `key: value` parts through the existing `composite`/`record` machinery (the exact form is non-binding). Field labels for the account-key keys (`kind`, `platform`, `namespace`, `native_id`) are new `research.field.*` EN/KO keys. The S04 catalog checker must pass.
- Failing tests first, in `tests/client/research.test.mjs` as new tests (no change to existing assertions):
  - `scope version from the owner shows as text`: AR2 `review({scope_version: 'assistant-offline-v1'})`. Expected: the root text holds `assistant-offline-v1` and not `research.value.unreadable` text, in EN and KO.
  - `an account-key finding value shows its fields`: AR5 `evidence({findings: [{…, value: {kind: 'account', platform: 'tiktok', namespace: 'public', native_id: 'a1-creator'}}]})`. Expected: the inspector shows `a1-creator`, no unreadable text and no `{`.
- Change the fixture `review()` `scope_version: 1` to the real string only with owner approval (existing-test edit). Otherwise add the new test beside it.
- Scope limits: client schema/catalog only. No server change.

Status: `consistent`.

**CORRECTION INSTRUCTION (C3).**
- Behaviour (binding: AC14; `docs/local-review.md` "A1 screen"): the open list page re-reads its current page (the same cursor) on each shared freshness event, through `freshness.open`. Old responses are fenced (the existing `token` rule). A next-page click changes the registered key/path, and closing the view disposes the registration.
- Failing test first: `tests/client/research.test.mjs` new test `the proposal list revalidates through shared freshness`. Input: `setup({view: 'proposals'})` with a route function that returns `approved: false`, then `true`. Then `s.focus()` and `s.time.tick(60_000)`. Expected: a second `GET /proposals`, and the row text shows the approved state. Also expected: after `research.close()`/navigation, `s.time.timers` drops back (no leaked lease).
- Scope limits: `research.mjs` only. Reuse `openRead`/`freshness.open` and add no screen-specific timer (S14 spec §UI "rather than a screen-specific revalidation scheme").

Status: `consistent`.

**CORRECTION INSTRUCTION (C4).**
- Behaviour (binding: AC5, AC11 "a changed argument … gives `conflict`", AC13 mapping): when the saved row of the same request ID exists, compare it first. `approve_proposal`: a `prior` with another `proposal_id`, `scope_digest` or approver gives `approval_request_conflict`, before the proposal digest check. `submit_approved`: a `by_request` whose `request_digest` differs gives `task_request_conflict`, before `proposal_approval_required` and `proposal_scope_conflict`. These stay unchanged: the not-found check first (S14-Q7), exact retry `duplicate`, the `existing`/`by_approval` branches of *another* request, AC7 (successor + old digest is `proposal_scope_conflict`) and E63/E69.
- Failing test first: `tests/test_research_r1.py::test_ac5_changed_body_under_a_saved_request_id_returns_the_request_conflict`. Input: `saved_journey`; AC1; AC2 with request X; AC2 with X and `scope_digest` `'f'*64`; AC3 with Y; AC3 with Y and `'f'*64`; AC3 with Y and a fresh UUID `approval_id`; plus tool `enrichment.submit` with the same request ID and a changed `approval_id`. Expected: `approval_request_conflict`, `task_request_conflict`, `task_request_conflict`, tool `('conflict','task_request_conflict')`, and a byte-identical `snapshot` before and after.
- Scope limits: `src/smi_tasks/store.py` (the two methods) and their docstrings only. No new code. Keep the docs/tasks.md order text, which already states the intended order.

Status: `consistent`.

**CORRECTION INSTRUCTION (C5), if the owner chooses reading 1.**
- Behaviour: for a journey proposal whose stored purpose equals the owner template for one known gap code, the A1 views show the catalog text of that gap (`RESEARCH_GAP_TEXT`) with a localized "assistant gap follow-up" label instead of the raw string. Any other purpose shows verbatim. The stored purpose, the digest and the owner template stay unchanged (non-binding: the recognition can be client-side or an AR2/AR1/AR4 `purpose_gap` field). [consistent]
- Failing test first: client test `owner gap purpose is localized in EN and KO`, with AR1/AR2/AR4 purpose `Investigate assistant knowledge gap: <each of the 4 gaps>`. Expected: no gap code token in the root text, and the gap catalog text is present. [consistent]
- Scope limits: display only. No owner template change (that would change digests of new revisions) and no migration. [consistent]

Status: `consistent`.

**CORRECTION INSTRUCTION (C6).**
- Behaviour (binding: AC15, E35, E37 "each hit gets the new text"): in the user guide §13 gap sequence, step 3 points to `/proposals/PROPOSAL_ID` for the exact scope and proposer. Step 5 is approval only (approval ID, no task). A new step submits the saved approval (AC3 / `AssistantEnrichment.submit`) and records `task_id`. The API paragraph lists `context`, `propose`, `read`, `approve` (approval only), `submit` and `find_journey`. Use ASD-STE100 style.
- Failing test first: extend coverage with a new test in `tests/test_research_docs.py` (a new function, no existing assertion changed): `test_user_guide_describes_separate_approval_and_submission`. Expected: `docs/user-guide.md` does not contain "queues immediately" or "approval and submission owners", and it contains `submit(`.
- Scope limits: `docs/user-guide.md` only. ADR 0018 is unchanged.

Status: `consistent`.

**CORRECTION INSTRUCTION (class D: C7, C8, C10).**
- Behaviour (binding: contract "A1 unreadable value"; AC3 "AR3 and AR4 … write no row"; `docs/tasks.md:67`; `proposals.py` docstring): no S14 read (AR1 with a cursor, AR3, AR4) raises for a stored value. An oversized or non-finite number, or a refused nesting, reads as `{state:"unreadable", code:"a1_value_unreadable"}`, never as a digit string.
- Layers:
  1. `AssistantEnrichment.context` reads its rows with the same tolerant cursor as `_row` (`set_json_loads(...)` on its cursor), or through `_row`-style decoding.
  2. `proposals.page` reads the cursor row's `created_at` with `readable_time` (or compares in SQL with a subquery). A cursor whose time is unreadable either pages by a defined rule or raises `invalid_proposal_cursor`; it never gives 503. Which of the two is non-binding.
  3. The journey `proposal_body` is decoded with `smi_tasks.proposals.loads` (marker `DAMAGED`) instead of `tolerant_loads`, and `research_reads._pending` treats `DAMAGED` (also inside lists) as unreadable. Keep `tolerant_loads` for the other `_row` columns if they need it.
- Failing tests first (new file `tests/test_research_r1.py`, SQL only in tamper rows):
  - `test_e29_ar3_reads_a_journey_with_an_oversized_body_number`: tamper `proposal_body.purpose` with a 5,000-digit integer (positive and negative). Expected: AR3 200, and the journey listed.
  - `test_e33_ar1_cursor_over_an_unreadable_time`: tamper `enrichment_proposals.created_at` to `10000-01-01` and to `infinity`. Expected: AR1 with that cursor is 200 or 400 `invalid_proposal_cursor`, never 503.
  - `test_e29_ar4_pending_oversized_number_is_unreadable`: `proposal_id` NULL, then each of `purpose`, `intent`, `published_from`, `published_before` set to a 5,000-digit integer, and `subject_ids`, `search_queries` set to `[<5,000-digit integer>]`. Expected: AR4 200 with `pending_scope` the unreadable value (or that field unreadable), and no digit string.
- Scope limits: read paths only. No schema change. Keep the S13 task-row decoding and the `read_proposal`/`_row` raw-time siblings out of scope unless the same tests reach them (the hunter recorded them as pre-existing siblings).

Status: `consistent`.

**CORRECTION INSTRUCTION (class P: C9 + C11).**
- Behaviour (binding: AC5, S14-Q8, AC2, contract "A1 unreadable value", `docs/tasks.md:67`): a stored executable value is readable exactly when the owner's admission validation would accept it. It is unreadable (so `intact` false and `proposal_input_changed`, no row) exactly when that validation would refuse it:
  - `route_version`: readable when it is a `str` with `strip()` non-empty and at most 100 characters (the `OfflineRoute.validate` predicate). Do not use `status._identifier`.
  - `limits`: each of `max_requests`, `max_pages`, `max_records` is an `int` in 1–100, and `max_bytes` is an `int` in 1–10,485,760 (the `OfflineRoute.validate` bounds). E15 (missing key → null, not intact) and E28 stay as they are.
  - `discovery`: for a keyword route (`smi_ingestion.adapters.keyword_fixture.ROUTE` or the live route), `scope.discovery` must be an object that passes `smi_ingestion.adapters.keyword_fixture.validate_keyword_scope` without an exception. It is added to the `intact` predicate. It is not a new AR2 display field (non-binding: it can be added later).
- Failing tests first (new file `tests/test_research_r1.py`):
  - `test_q8_operator_route_version_with_space_or_hangul_stays_approvable`: `save_proposal` with route versions `'offline fixture v1'` and `'오프라인-v1'`. Expected: AR2 `route_version` equals the string, `allowed_actions == ['approve']`, AC2 `approved`, AC3 `accepted`, 1 task.
  - `test_ac5_damaged_discovery_or_out_of_bound_limits_refuse_before_approval`: tamper `scope.discovery` to `[]`, `null` and a 5,001-digit integer, and limits `max_requests` 0 and 101, `max_bytes` 0 and 10485761. Expected: AR2 `allowed_actions == []`, AC2 and AC3 409 `proposal_input_changed`, a byte-identical snapshot, 0 tasks.
- Scope limits: `src/smi_tasks/proposals.py` only (`_scope`, `_limit`, `_intact`/`SCOPE_FIELDS`). Do not change `status._identifier` (S13 TR2 keeps its rule). Keep the E28/E72 rows passing. Update the `src/smi_tasks/AGENTS.md` sentence if the predicate is described there.

Status: `consistent`.

