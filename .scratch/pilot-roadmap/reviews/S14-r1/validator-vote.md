# S14 r1 — Validator vote (blind third voter)

Head `e4df64e208c4157cf53d07d525dbba5fc588088b` (pwd `/Users/makinarocks/smi-h2/sources/validator/5a14c66fcd0145e298178e6dfb177f3c/tree`, detached HEAD, branch empty). Scope: `git diff 7cc96c9..e4df64e -- src tests tools docs pyproject.toml implementation-roadmap`.

## How I reproduced

Database probes: `probe/test_validator_probes.py` (in this OUT directory), run once through the managed wrapper:

```sh
PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed validator -- uv run --locked python -B -m pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -o addopts='' -p no:cacheprovider -p conftest -s -q --basetemp="$OUT/probe/tmp" "$OUT/probe/test_validator_probes.py"
```

Managed run `validator-20261214131530-52247` (source_sha e4df64e): 8 passed (observation probes; the printed lines are the evidence). Every journey, proposal, approval and task came from AC1/AC2/AC3 or `save_proposal`; SQL was used only for the tamper rows of C7–C10.
Client probe: `node probe/client_probe.mjs`. It reuses the `setup` harness of `tests/client/research.test.mjs` (lines 1–129, imports made absolute) with the production `mountResearch`, catalogs and freshness controller.
I did not rerun the full suite. The check record and the run log are staged.

## Root-cause classes

- **Class P (C9 + C11): the AR2 validity predicate does not equal the owner's admission validation.** `proposals._scope`/`_limit`/`SCOPE_FIELDS` and `_intact` are both too strict (C11: route version) and too lax (C9: discovery, limit range). One instruction is given below.
- **Class D (C7 + C8 + C10): S14 read paths that decode stored values without the S14 tolerant rule.** There are three layers: `AssistantEnrichment.context` (default loader), `proposals.page` cursor (raw timestamptz) and `AssistantEnrichment._row` + `research_reads._pending` (digit-string marker read as text). One instruction is given below.
- C1, C2, C3, C4, C5 and C6 each have their own root cause.

---

## C1 — Concurrent tool requests bind one identity to two campaigns

**Vote: REAL, MINOR.** own_repro true.
Evidence: `tools/__init__.py:256-259`. The adapter does the target check as a read (`campaign_reads.request_records`) outside any owner lock. Then `recommend_with_disposition` deduplicates only per campaign (`campaign_reads.recorded_requests(campaign_id, …)`). My probe holds both preflight reads at a barrier, then lets both continue:
```
C1 A isError False receipt generated error None
C1 B isError False receipt generated error None
C1 shortlist revisions with one tool identity: 2 distinct campaigns: 2
```
Severity: S14-G5 says "the same request ID with a changed target is a conflict and creates nothing", and AC11/E69 say the same. This sentence fails only when two tool calls with one `request_id` and two different campaigns run at the same time. The input is real, because the public producers make it and only the scheduling is forced. But it is a rare, reachable input (an agent that reuses a request ID concurrently), so MINOR. Sequential reuse (E69) is correct.

**CORRECTION INSTRUCTION (C1).**
- Behaviour (binding: S14-G5, AC11 `tool_request_conflict`, "no shortlist and no admission"): when two concurrent `campaign.recommend` calls use one `tool:campaign.recommend:<request_id>` for different campaigns, at most one shortlist revision and at most one admission are made for that identity. The other call returns `conflict`/`tool_request_conflict`. Sequential behaviour (E68, E69) stays unchanged.
- Mechanism (non-binding): the target check must run under the same lock as the owner write. The adapter holds no SQL (AC10), so the lock belongs in the owner. One option: `CampaignStore.recommend` (`src/smi_campaigns/store.py:420`) takes a workspace-scoped advisory lock on the request ID, as `campaign-start:` does at `store.py:83`, and refuses a request ID that a shortlist revision of another campaign holds. The adapter then maps that refusal to `tool_request_conflict`. A process-local lock in the adapter alone is not sufficient.
- Failing test first: `tests/test_research_r1.py::test_e69_concurrent_recommend_same_request_two_campaigns_creates_one_revision`. Input: `build_f12` with two started campaigns. Monkeypatch `smi_campaigns.reads.request_records` with a 2-party `threading.Barrier` after the real read. Run two threads that call `campaign.recommend` with the same `request_id` for campaign A and campaign B. Expected: exactly 1 `shortlist_revisions` row with `request_id = 'tool:campaign.recommend:'+R`, one result `generated` and the other `('conflict', 'tool_request_conflict')`, and 0 admissions for the refused campaign.
- Scope limits: do not change the S12 R5 receipts or `REASONS`, and do not touch `CampaignRecommendations.regenerate`. The S12 `_own_request` preflight has the same race, but it is outside S14. Record it, do not fix it here.

---

## C2 — The display schema rejects valid owner values

**Vote: REAL, MAJOR.** own_repro true (instance 1 reproduced; instance 2 confirmed by reading the code, and for the AR5 object value I rely on the hunter's run).
Evidence: `catalogs.mjs:3101` has `scope_version: COUNT`, but the owner always stores the string `'assistant-offline-v1'` (`store.py:316,326`). The client probe mounts AR2 with that real value:
```
C2 en scope_version text: Scope version: This value cannot be read.
C2 ko scope_version text: 범위 버전: 이 값을 읽을 수 없습니다.
```
Instance 2: the `VALUE` kind (`catalogs.mjs:3086`, `display` at 2746–2748) accepts only a string, a finite number or a boolean, so an observed `author_account` finding (an account-key object, `smi_knowledge/queries/store.py:261`) shows the unreadable text.
Severity: every saved proposal is affected (real input). AC2 requires the saved `scope_version` in the review, and the spec §UI requires the exact "version … before approval". AC4 requires the governed values that `KnowledgeAssistant.read` returns. A correct value shown as "cannot be read" is a wrong result on a reachable input the contract covers.

**CORRECTION INSTRUCTION (C2).**
- Behaviour (binding: AC2, AC4, AC14): AR2 `scope_version` shows its stored string. A governed finding value that is an object (account key) shows as labelled text values, not as the unreadable text and not as raw JSON (AC14 "No element text holds a raw code or JSON"). Wrong types still read as unreadable (E46).
- Change: `RESEARCH_DISPLAY.proposal.scope_version` becomes `DATA`. The finding `value` kind accepts a plain object whose leaves are strings or numbers, shown as `key: value` parts through the existing `composite`/`record` machinery (the exact form is non-binding). Field labels for the account-key keys (`kind`, `platform`, `namespace`, `native_id`) are new `research.field.*` EN/KO keys. The S04 catalog checker must pass.
- Failing tests first, in `tests/client/research.test.mjs` as new tests (no change to existing assertions):
  - `scope version from the owner shows as text`: AR2 `review({scope_version: 'assistant-offline-v1'})`. Expected: the root text holds `assistant-offline-v1` and not `research.value.unreadable` text, in EN and KO.
  - `an account-key finding value shows its fields`: AR5 `evidence({findings: [{…, value: {kind: 'account', platform: 'tiktok', namespace: 'public', native_id: 'a1-creator'}}]})`. Expected: the inspector shows `a1-creator`, no unreadable text and no `{`.
- Change the fixture `review()` `scope_version: 1` to the real string only with owner approval (existing-test edit). Otherwise add the new test beside it.
- Scope limits: client schema/catalog only. No server change.

---

## C3 — The proposal list never revalidates

**Vote: REAL, MAJOR.** own_repro true.
Evidence: `research.mjs:225-260` `openList` calls `api.read` on entry and on a next-page click only. It never calls `freshness.open`. The other A1 views use `openRead` (`research.mjs:201-203`). Client probe: the server state changes to approved, then focus, 60 s, focus again:
```
C3 initial GETs 1 row: …Approval state: No approval yet
C3 after server approval + focus + 60s GETs 1 row: …Approval state: No approval yet
```
Severity: AC14 says "The open A1 views revalidate through the shared S04 freshness utility", and the AR1 list is an A1 view. The input is real (open `/proposals` and approve in another tab). The list shows a stale approval and task state until a reload. I grade it MAJOR, not BLOCKER, because the source-dependent part of S14-A06 (the inspector) passes. The view that fails is source-free.

**CORRECTION INSTRUCTION (C3).**
- Behaviour (binding: AC14; `docs/local-review.md` "A1 screen"): the open list page re-reads its current page (the same cursor) on each shared freshness event, through `freshness.open`. Old responses are fenced (the existing `token` rule). A next-page click changes the registered key/path, and closing the view disposes the registration.
- Failing test first: `tests/client/research.test.mjs` new test `the proposal list revalidates through shared freshness`. Input: `setup({view: 'proposals'})` with a route function that returns `approved: false`, then `true`. Then `s.focus()` and `s.time.tick(60_000)`. Expected: a second `GET /proposals`, and the row text shows the approved state. Also expected: after `research.close()`/navigation, `s.time.timers` drops back (no leaked lease).
- Scope limits: `research.mjs` only. Reuse `openRead`/`freshness.open` and add no screen-specific timer (S14 spec §UI "rather than a screen-specific revalidation scheme").

---

## C4 — Changed bodies lose the saved-request conflict

**Vote: REAL, MINOR.** own_repro true.
Evidence: `store.py:433-436`. `approve_proposal` checks the proposal digest before it compares the saved `prior` request. In `submit_approved` (`store.py:483-489`), `approval is None` and the approval digest come before the `by_request` comparison. Probe (a journey through AC1–AC3):
```
C4 AC2 same request changed digest 409 ('conflict', 'proposal_scope_conflict')
C4 AC3 same request changed digest 409 ('conflict', 'proposal_scope_conflict')
C4 AC3 same request changed approval_id 409 ('conflict', 'proposal_approval_required')
C4 tasks 1 approvals 1
```
Severity: AC5 says "A changed body or target with the same request ID is 409 with the owner conflict reason (… `approval_request_conflict`, `task_request_conflict`)". The status, retry kind and "no row" are correct, and only the reason code is wrong. The input is real but rare (a client or agent that reuses a request ID with another digest or approval), so MINOR. The same owner docstrings (`store.py:410-414`, `:461-466`) and `src/smi_tasks/AGENTS.md` state the order the code does not follow. The ordering is pre-existing, but S14 adds the AC5 promise.

**CORRECTION INSTRUCTION (C4).**
- Behaviour (binding: AC5, AC11 "a changed argument … gives `conflict`", AC13 mapping): when the saved row of the same request ID exists, compare it first. `approve_proposal`: a `prior` with another `proposal_id`, `scope_digest` or approver gives `approval_request_conflict`, before the proposal digest check. `submit_approved`: a `by_request` whose `request_digest` differs gives `task_request_conflict`, before `proposal_approval_required` and `proposal_scope_conflict`. These stay unchanged: the not-found check first (S14-Q7), exact retry `duplicate`, the `existing`/`by_approval` branches of *another* request, AC7 (successor + old digest is `proposal_scope_conflict`) and E63/E69.
- Failing test first: `tests/test_research_r1.py::test_ac5_changed_body_under_a_saved_request_id_returns_the_request_conflict`. Input: `saved_journey`; AC1; AC2 with request X; AC2 with X and `scope_digest` `'f'*64`; AC3 with Y; AC3 with Y and `'f'*64`; AC3 with Y and a fresh UUID `approval_id`; plus tool `enrichment.submit` with the same request ID and a changed `approval_id`. Expected: `approval_request_conflict`, `task_request_conflict`, `task_request_conflict`, tool `('conflict','task_request_conflict')`, and a byte-identical `snapshot` before and after.
- Scope limits: `src/smi_tasks/store.py` (the two methods) and their docstrings only. No new code. Keep the docs/tasks.md order text, which already states the intended order.

---

## C5 — Owner-generated purpose bypasses gap-code localization

**Vote: PRODUCT DECISION** (if accepted as REAL: MAJOR, real input on every journey). own_repro true.
Evidence: the owner writes `purpose = 'Investigate assistant knowledge gap: <gap>'` (`assistant/__init__.py:134`). AR1, AR2 and AR4 show `purpose` as `DATA`. Client probe with that exact template:
```
C5 en AR2 root text holds raw gap code: true   C5 en AR1 root text holds raw gap code: true
C5 ko AR2 root text holds raw gap code: true   C5 ko AR1 root text holds raw gap code: true
```
Reading 1 (a defect): AC14 says "No element text holds a raw code or JSON". The purpose shows `missing_published_information` and English in KO.
Reading 2 (by design): `purpose` is part of the exact immutable saved scope and of the scope digest. AC2 lists it as text "cut at 1,000 code points", and the `data` kind is an open value set (AC14, E45 covers coded leaves only). The assistant owner instructions require that "the generated purpose contains only a fixed gap code". Showing anything other than the stored text changes the "exact scope" display.
The contract and constraints do not settle which reading wins.

**CORRECTION INSTRUCTION (C5), if the owner chooses reading 1.**
- Behaviour: for a journey proposal whose stored purpose equals the owner template for one known gap code, the A1 views show the catalog text of that gap (`RESEARCH_GAP_TEXT`) with a localized "assistant gap follow-up" label instead of the raw string. Any other purpose shows verbatim. The stored purpose, the digest and the owner template stay unchanged (non-binding: the recognition can be client-side or an AR2/AR1/AR4 `purpose_gap` field).
- Failing test first: client test `owner gap purpose is localized in EN and KO`, with AR1/AR2/AR4 purpose `Investigate assistant knowledge gap: <each of the 4 gaps>`. Expected: no gap code token in the root text, and the gap catalog text is present.
- Scope limits: display only. No owner template change (that would change digests of new revisions) and no migration.

---

## C6 — Active user guide still describes the retired combined journey

**Vote: REAL, MINOR.** own_repro true (by reading the docs and the code).
Evidence: `docs/user-guide.md:681` says "Approve … Record `approval_id` and the `task_id` that the system queues immediately". `:686` says "`approve(…)` uses the stored approval and submission owners". `:679` says "`/assistant-enrichments/JOURNEY_ID` shows the exact immutable scope and the actual automation proposer". The code now has `approve` calling only `approve_proposal` (`assistant/__init__.py:214-224`) and a separate `submit`. AR4 returns no proposer and no scope once the proposal is saved (`research_reads.py:298-306`). `git diff 7cc96c9..e4df64e -- docs/user-guide.md` is empty.
Severity: "Docs … that state behaviour the code no longer has" is MINOR doc drift (REVIEW.md). The workflow is real: an operator who follows step 5 never gets a task ID.

**CORRECTION INSTRUCTION (C6).**
- Behaviour (binding: AC15, E35, E37 "each hit gets the new text"): in the user guide §13 gap sequence, step 3 points to `/proposals/PROPOSAL_ID` for the exact scope and proposer. Step 5 is approval only (approval ID, no task). A new step submits the saved approval (AC3 / `AssistantEnrichment.submit`) and records `task_id`. The API paragraph lists `context`, `propose`, `read`, `approve` (approval only), `submit` and `find_journey`. Use ASD-STE100 style.
- Failing test first: extend coverage with a new test in `tests/test_research_docs.py` (a new function, no existing assertion changed): `test_user_guide_describes_separate_approval_and_submission`. Expected: `docs/user-guide.md` does not contain "queues immediately" or "approval and submission owners", and it contains `submit(`.
- Scope limits: `docs/user-guide.md` only. ADR 0018 is unchanged.

---

## C7 — AR3 bypasses tolerant journey JSON decoding

**Vote: REAL, MINOR** (synthetic-only; PRE-EXISTING mechanism). own_repro true.
Evidence: `assistant/__init__.py:85` `context` selects `*` with the default JSON loader. Probe: `proposal_body.purpose` set to a 5,000-digit integer on a linked journey:
```
C7 AR3 linked journey with 5000-digit purpose in proposal_body 503 {'code': 'unavailable', …, 'reason': None}
C7 AR4 same row 200 None
```
Severity: the A1 unreadable-value rule (contract Definitions; `docs/tasks.md:67`) and C3.7 apply. The input comes only from an SQL tamper (synthetic), so MINOR at most. AR3 does not even display `proposal_body`. Covered by class D.

## C8 — AR1 cursor lookup decodes a damaged timestamp

**Vote: REAL, MINOR** (synthetic-only). own_repro true.
Evidence: `proposals.py:254` selects the raw `created_at` for the cursor. The module docstring (`proposals.py:1-8`) says "the read never raises for a stored value". Probe (`created_at` = `10000-01-01`):
```
C8 AR1 no cursor 200 None
C8 AR1 cursor 503 {'code': 'unavailable', …}
C8 AR2 200 None
```
Severity: only an SQL tamper produces this value, so it is synthetic and MINOR. Covered by class D.

## C10 — AR4 pending scope treats oversized numbers as text

**Vote: REAL, MINOR** (synthetic-only). own_repro true.
Evidence: `AssistantEnrichment._row` uses `smi_ingestion.stored_json.tolerant_loads`, whose `_int_or_digits` returns the digit string. `research_reads._pending` (`:182-196`) then accepts that string as `purpose`. Probe (5,000-digit `purpose`, `proposal_id` NULL):
```
C10 AR4 pending purpose 200 str unreadable False len 2000
```
Severity: the contract says "a number out of range … reads as the A1 unreadable value". This number is shown as human text. The input is an SQL tamper only, so MINOR. Covered by class D.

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

---

## C9 — The intact gate accepts damaged discovery and invalid route limits

**Vote: REAL, MINOR** (synthetic-only; the gate is new, the behaviour is the same as at base). own_repro true.
Evidence: `SCOPE_FIELDS` (`proposals.py:205`) omits `discovery`, and `_limit` (`:140`) accepts 0 up to `MAX_COUNT`. Probe (tamper after AC1):
```
C9 discovery [] AR2 actions ['approve'] AC2 200 approved AC3 200 accepted
C9 max_requests 0 AR2 actions ['approve'] AC2 200 approved AC3 400 ('invalid_request', None)
C9 max_bytes 10485761 AR2 actions ['approve'] AC2 200 approved AC3 400 ('invalid_request', None)
```
Severity: AC5 says "A proposal with an unreadable or missing stored scope or limits value gives 409 `proposal_input_changed` and no row". Here a wrong-type executable scope value is approved, and even admitted. Only an SQL tamper produces it (synthetic), so MINOR.

## C11 — Valid configured route versions become unapprovable

**Vote: REAL, MAJOR.** own_repro true.
Evidence: `proposals.py:172` applies the S13 `status._identifier` grammar (`[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}`) to `route_version`. `OfflineRoute.validate` (`contracts.py:69-71`) accepts any nonblank string of at most 100 characters. The route comes from public `save_proposal` with `dataclasses.replace(route, version=…)`, and `validate()` passes:
```
C11 'offline-fixture-v1' save saved AR2 200 route_version offline-fixture-v1 actions ['approve']   AC2 200 approved
C11 'offline fixture v1' save saved AR2 200 route_version {'state': 'unreadable', …} actions []    AC2 409 proposal_input_changed
C11 '오프라인-v1'        save saved AR2 200 route_version {'state': 'unreadable', …} actions []    AC2 409 proposal_input_changed
```
Severity: S14-Q8 says "Keep every saved revision approvable". AC1 keeps the `approve_proposal`/`submit_approved` results, and AC2 requires the exact `route_version`. The version is operator-supplied through the documented `--offline-route-version`/`offline.version` configuration, so the input is real and reachable. It is a regression: base approves and submits these rows.

**CORRECTION INSTRUCTION (class P: C9 + C11).**
- Behaviour (binding: AC5, S14-Q8, AC2, contract "A1 unreadable value", `docs/tasks.md:67`): a stored executable value is readable exactly when the owner's admission validation would accept it. It is unreadable (so `intact` false and `proposal_input_changed`, no row) exactly when that validation would refuse it:
  - `route_version`: readable when it is a `str` with `strip()` non-empty and at most 100 characters (the `OfflineRoute.validate` predicate). Do not use `status._identifier`.
  - `limits`: each of `max_requests`, `max_pages`, `max_records` is an `int` in 1–100, and `max_bytes` is an `int` in 1–10,485,760 (the `OfflineRoute.validate` bounds). E15 (missing key → null, not intact) and E28 stay as they are.
  - `discovery`: for a keyword route (`smi_ingestion.adapters.keyword_fixture.ROUTE` or the live route), `scope.discovery` must be an object that passes `smi_ingestion.adapters.keyword_fixture.validate_keyword_scope` without an exception. It is added to the `intact` predicate. It is not a new AR2 display field (non-binding: it can be added later).
- Failing tests first (new file `tests/test_research_r1.py`):
  - `test_q8_operator_route_version_with_space_or_hangul_stays_approvable`: `save_proposal` with route versions `'offline fixture v1'` and `'오프라인-v1'`. Expected: AR2 `route_version` equals the string, `allowed_actions == ['approve']`, AC2 `approved`, AC3 `accepted`, 1 task.
  - `test_ac5_damaged_discovery_or_out_of_bound_limits_refuse_before_approval`: tamper `scope.discovery` to `[]`, `null` and a 5,001-digit integer, and limits `max_requests` 0 and 101, `max_bytes` 0 and 10485761. Expected: AR2 `allowed_actions == []`, AC2 and AC3 409 `proposal_input_changed`, a byte-identical snapshot, 0 tasks.
- Scope limits: `src/smi_tasks/proposals.py` only (`_scope`, `_limit`, `_intact`/`SCOPE_FIELDS`). Do not change `status._identifier` (S13 TR2 keeps its rule). Keep the E28/E72 rows passing. Update the `src/smi_tasks/AGENTS.md` sentence if the predicate is described there.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"PRODUCT DECISION","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
```
