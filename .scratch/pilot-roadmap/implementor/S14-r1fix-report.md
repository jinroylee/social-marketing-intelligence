# S14 correction round 1 (S14-r1fix): implementor report

Goal: fix the accepted findings C1 to C11 of `reviews/S14-r1/accepted.md`. Each root cause has a failing test commit first, then the fix commit. The fixes are narrow, and nothing else changes behaviour.

Start: the tree was clean, and `git merge --ff-only coord/pilot-roadmap` fast-forwarded `ee0286a..a2b8997`. Final code head: `cf7247f`.

Lessons applied (control checkout `harness/playbook/implementor.jsonl`):
- **IMPLEM-001.** I reran each review reproduction: the L1, L2 and L3 probes and the four Node probes. They run against this tree, from copies in the scratchpad. The rerun found a defect in my first C1 fix, and commit `9572607` corrects it.
- **IMPLEM-002.** The old and new route-version and limit predicates have rows below.
- **IMPLEM-011.** I wrote a step-back note for the display class, then fixed it in the one display function.
- **IMPLEM-014.** I updated each docs and AGENTS.md sentence about the changed behaviour.
- **IMPLEM-015.** Each bound has a test at one above the bound: 101, 10,485,761, 101 characters and 5,001 digits.
- **IMPLEM-017 and IMPLEM-019.** The sibling call kinds of each class are listed below.
- **IMPLEM-022.** The expected values come from literals and from an `ast` read of the writer. A mutation run proves that the structural test catches a change.
- **IMPLEM-023.** One predicate decides both the AR2 view and the owner gate.

## Per finding

| Finding | Test commit | Fix commit | Before the fix (failing) | After the fix (passing) |
|---|---|---|---|---|
| C1 | `b0acd7b` | `7dc4b93`, `9572607`, `6f7cfac` | run `implementor-20261214133046-85157`: `test_research_r1.py:55 assert 2 == 1` (two revisions with one tool identity) | runs `…133233-85987` (27 passed with `test_agent_tools.py`), `…134601-91405` (99 passed), `…153909-14844` (with `test_campaign_coverage.py`) |
| C4 | `8c0c314` | `2b51cb6` | same run: `:89 (409, 'proposal_scope_conflict') != (409, 'approval_request_conflict')` | run `…133341-86547`: 96 passed (r1, gatefix, gatefix2, commands, test_tasks, agent tools, assistant enrichment) |
| C7, C8, C10 (class D) | `f3baed6` | `072626a` | same run: AR3 `:117 503 == 200` (both signs); AR1 cursor `:130 (503, …)` (three times); AR4 `:151 ('purpose', '')` | run `…133557-87657`: 45 passed (r1, reads, assistant enrichment, commands) |
| C9, C11 (class P) | `679f87c` | `ec4b317` | same run: `:170` route version reads unreadable (three versions); `:205 ['approve'] == []` (14 damage rows) | run `…133807-88406`: 95 passed (r1, reads, gatefix, gatefix2, commands, agent tools) |
| C2 | `82622b8` | `91076ea` | Node: `scope version from the owner shows as text` (assert at `:709` en), `an account-key finding value shows its fields` (`en a1-creator`), `every finding value shape…` (`Value: This value cannot be read.`) | Node `research.test.mjs` 20 passed; all client tests 158 passed |
| C3 | `438f0e7` | `3d5a1af` | Node: `the proposal list revalidates through shared freshness` (`AssertionError: /proposals`, no second read) | Node 21 passed; all client tests 159 passed |
| C5 | `2f540fc` | `ac4186a` | Node: `owner gap purpose is localized…` (`Purpose: Investigate assistant knowledge gap: missing_published_information`); real-owner test run `…134158-89484` (`GAP_PURPOSE` text in the AR1 text) | Node 160 passed; real-owner run `…134247-90011`: 2 passed |
| C6 | `eaaf5fb` | `00057b4` | `tests/test_research_docs.py::test_user_guide_describes_separate_approval_and_submission` failed at line 45 (`queues immediately` in the guide) | `test_research_docs.py` 8 passed; `check_docs.py` passed |

Commit `e6ec91a` changes only my two new S14 test files: it composes the tamper SQL with `psycopg.sql` and adds `zip(strict=True)`, so that ruff passes.

Commit `cf7247f` is the approved existing-test edit S14-Q8b (question S14-r1fix-Q1; see Checks). It also adds the coverage test `test_q8b_assistant_submit_of_a_saved_proposal_without_approval_is_refused` and the contract Risk flags line.

## Instances found by the class checks

**C1, the request identity of a tool command:**
- **Fixed instance.** `campaign.recommend` with one tool identity for two campaigns, sequential and concurrent.
- **Owner change.** `CampaignStore.recommend` has the keyword `unique_in_workspace` (default `False`). With `True`, it takes the advisory lock `shortlist-request:<workspace>:<request_id>`, and under it a revision of another campaign that holds the identity gives `shortlist_request_conflict`. Only the tool adapter passes `True`.
- **Narrowing (`6f7cfac`).** My first owner rule (`7dc4b93`) applied to every caller. The first full run showed that it broke `test_campaign_coverage.py::test_unavailable_campaign_platform_and_empty_human_window_refuse_without_losing_results` (line 478), which reuses `request_id='recommend'` for two campaigns through the S12 path. The binding text says sequential behaviour stays unchanged, so other callers now keep request IDs scoped to the campaign, as at the base.
- **Adapter.** The adapter maps that refusal to `tool_request_conflict` when its own campaign holds no revision of the identity (`recorded_requests`). It reads `request_records` one time per call. The first fix read it a second time, so the review probe, which uses a two-party barrier on every read, got `unavailable`. Commit `9572607` corrects this, and the probe now gives `generated`, `tool_request_conflict` and one revision (also at `6f7cfac`, run `…154208-16011`).
- **Other tool commands.** `enrichment.propose` and `enrichment.submit` already take owner locks on the workspace and the request (`assistant-enrichment:` and `task:`).
- **Recorded, not fixed.** S12 R5 `_own_request` keeps its preflight race (accepted.md keeps it outside S14). The flag is off for it, so its receipts, `REASONS` and behaviour do not change.

**C4, the saved request row first:**
- `approve_proposal` checks the saved row of the request ID first: another proposal, digest or approver gives `approval_request_conflict`, and an exact retry gives `duplicate`.
- `submit_approved` checks `by_request` first: a changed digest gives `task_request_conflict`, and an exact retry gives `duplicate`.
- **Unchanged.** The not-found check stays first (S14-Q7). The `existing` and `by_approval` branches of another request stay. AC7 (a successor with the old digest gives `proposal_scope_conflict`) stays.
- **Callers with the new order.** A1 AC2 and AC3, `AssistantEnrichment.approve` and `submit`, the tool `enrichment.submit` and the CLI `approve-proposal` and `submit-approved-task`. All call these two methods.

**Class D (C7, C8, C10): no S14 read raises, and no read shows digits for a stored number:**
- **AR3.** `AssistantEnrichment.context` decodes its rows with `smi_tasks.proposals.loads`.
- **AR4 and the other journey operations.** `_row` decodes with the same loader. It serves `read`, `propose`, `approve` and `submit`. An oversized or non-finite number, or a refused nesting, is now the `DAMAGED` marker. `_pending` then gives the unreadable value for each of the six fields, in lists too. A resume of a damaged body gives `assistant_proposal_not_saved`, because `from_document` refuses `DAMAGED`.
- **AR1 cursor.** `proposals.page` compares the cursor time in SQL with a subquery. A cursor whose time is year 10000, `infinity` or `-infinity` pages by the same order and gives 200.
- **Rerun of the L2 probe.** AR3 and AR4 give 200 for every `proposal_body` control: 5,000 and 4,300 digits with both signs, 10**400, non-finite values, nesting 5,000 and 10,000, a boolean and a wrong-type string. The AR1 cursor gives 200 for 10000-01-01 and `infinity`.
- **Siblings not fixed (outside the scope that accepted.md sets).** The same rerun shows AR3 and AR4 still return 503 when the stored `created_at` of the proposal (`AcquisitionTasks.read_proposal`) or of the journey (`_journey` `created_at.isoformat()`) is year 10000 or `infinity`. These are the raw-time siblings that the hunter recorded as pre-existing, and no test of this ticket reaches them.

**Class P (C9, C11): readable exactly when admission accepts:**
- **`route_version`.** The old predicate was `status._identifier`: the first character a letter or digit, then `[A-Za-z0-9._:@+-]`. It refused a space, Hangul and a leading symbol. The new predicate is `OfflineRoute.validate`: text with a non-blank `strip()` and at most 100 characters.
  - Rows that now read: `'offline fixture v1'`, `'오프라인-v1'`, `' v'` and `'v' * 100`. Each one approves (AC2) and submits (AC3, one task).
  - Rows that stay unreadable: `'  '` and `'v' * 101`. Both are `proposal_input_changed`.
- **Limits.**
  - Old predicate: an `int` from 0 to `MAX_COUNT`.
  - New predicate: `max_requests`, `max_pages` and `max_records` from 1 to 100, and `max_bytes` from 1 to 10,485,760.
  - Rows that are now unreadable: `max_requests` 0 and 101, `max_pages` 0, `max_records` 101, `max_bytes` 0 and 10,485,761.
  - E15 (a missing key reads null) and E28 (`1e400`, `-10**400`, 5,000 digits) still pass.
- **Discovery.** For `offline-keyword-json` and `brightdata-tiktok-keyword`, `intact` also needs `scope.discovery` to pass `validate_keyword_scope`. The rows are `[]`, `null`, 5,001 digits, nesting 10,000, a missing `query`, empty `subject_ids` and a missing `discovery`. Each gives AR2 `allowed_actions` `[]`, AC2 and AC3 409 `proposal_input_changed`, a byte-identical snapshot and 0 tasks. `discovery` is not an AR2 field.
- **Unchanged.** `status._identifier` keeps the S13 TR2 rule. The stored `route` keeps its read (`_route`), because accepted.md names only `route_version`, `limits` and `discovery`.
- **Rerun of the L3 probe.** The two versions with a space and with Hangul now approve and submit. The L2 discovery and limit rows now refuse before approval with `tasks_created 0`.

**C2, step-back of the display class (IMPLEM-011):**
- **Method.** There is one schema (`RESEARCH_DISPLAY`) and one total function (`researchDisplay`). I changed the schema kinds, not the render sites.
- **Producer types per value leaf, checked against real owner output.** The new test `tests/test_research_r1_display.py` builds F12-tiktok and a real assistant answer that selects every published fact. A real journey supplies the pending scope and the linked proposal. The test then renders the real AR1, AR2, AR4 (pending and linked) and AR5 data in EN and KO through `researchDisplay` (`tests/client/research-values.mjs`). No text holds the unreadable or the unknown text, `{` or the raw template.
  - AR2 `scope_version` is the string `assistant-offline-v1`. It is now `DATA`.
  - AR5 `findings[].value` comes from `smi_assistant.answers.support_facts`. Its shapes are a string (caption, handle, URLs, times), a number (metrics), the object `ExternalKey` (`author_account`) and the object values of a caption interpretation (`smi_knowledge.extraction`: brand, product with `specificity` and `ambiguity`, topic, `script_evidence`, `literal_marker`).
  - The `value` kind now shows an object as the labelled parts of one `object` record. It has 12 new `research.field.*` labels and 7 code maps (`interpretationMethod`, `stance`, `specificity`, `ambiguity`, `script`, `language`, `marker`) in EN and KO. An object of another shape (an unknown key, a nested object) stays unreadable (E46).
- **Structural test.** `test_c2_finding_value_schema_equals_the_owner_value_shapes` compares the client object fields with the `ExternalKey` fields plus an `ast` read of the `validate_support` keys. It also compares each client code map with the string constants that the writer puts or compares at that key.
  - Mutation run: when I remove `variant` from `RESEARCH_SPECIFICITY_TEXT`, the test fails.
- **Not in the real-owner test.** AR3 values are IDs, booleans, counts and the gap code, and the existing E45 and E46 walks render them. The receipt and the error reason are covered by those walks too.

**C3, revalidation of each open view:**
- `openList` was the only A1 view outside freshness. Each AR1 page now reads through `openRead`, with the key `proposals:<cursor | first>`. A next-page click closes the old view and opens the new key.
- After `research.close()` and `workspace.close()`, `time.timers` is 0 and focus plus 60 s sends no read.
- The proposal, enrichment-new and journey views already used `openRead`.

**C5, the owner gap purpose (Answerer rule S14-R1-C5):**
- **All purpose leaves.** `list.purpose`, `proposal.purpose` and `journey.pending_scope.purpose`. AR3 and AR5 have no purpose.
- **New kind.** The new `template` kind (`PURPOSE`) shows `research.purpose.gap` ("Assistant knowledge gap follow-up: {gap}") with the gap text in EN and KO. It does this only for the exact owner template with one of the four gap codes.
- **Rows that show as stored.** An unknown code, the empty code, another letter case, a leading space, a trailing space, a trailing period and human text.
- **No owner change.** The stored purpose, the digest and the owner template do not change.
- **Prefix check.** The real-owner test reads the prefix from real owner output (`proposal['purpose'] == GAP_PURPOSE + gap`) and checks the localized label.
- **Rerun of the L4 probe.** All 24 lines (4 gaps × 3 views × 2 locales) show the label and the gap text.

**C6, the user guide:**
- Step 3 links `/proposals/PROPOSAL_ID`.
- Step 5 records only the approval.
- The new step 6 submits the saved approval and records `task_id`.
- The API paragraph lists `context`, `propose`, `read`, `approve` (approval only), `submit` and `find_journey`.
- `git grep` of `docs/` and `README.md` for the old combined text found nothing more to change. `docs/tasks.md:685` and `docs/local-review.md:599` already describe two steps. The capability row in `docs/implementation-spec.md:15` names both operations.

## Docs and AGENTS.md changed

- `docs/campaigns.md`: the C1 identity sentence.
- `docs/local-review.md`:
  - the AR1 to AR4 oversized-number sentence and the cursor time sentence;
  - the scope version and object finding value sentence;
  - the list freshness sentence;
  - the gap purpose sentence.
- `docs/tasks.md:67`: the readable rule of the route version, the limits and the discovery scope. The AC5 order text at `:689` stays, as accepted.md says.
- `docs/user-guide.md`: C6.
- `src/smi_tasks/AGENTS.md`: the C4 order and the class P predicate.
- `src/smi_review/tools/AGENTS.md`: C1.
- `src/smi_review/static/client/AGENTS.md`: the C2 value kind and the C5 `template` kind.

## Checks

- **Static checks.**
  - ruff: all files of the round pass.
  - mypy: the 6 changed source modules pass.
  - lint-imports: 11 kept, 0 broken.
  - `tools/check_docs.py`: passed, and the docs freshness check passed.
  - `node tools/check_client.mjs`: 1,087 keys in EN/KO and 501 references.
- **Recorder.** `tools/check_record.py --base 7cc96c9efbeb1ce9b158e8fead289be231c24490 --label S14-r1fix` ran at the final code head `cf7247f`.
  - Result: exit 1 at the guard, `valid` true, the test stages `not_run`.
  - Record: `.scratch/pilot-roadmap/harness/check-records/cf7247f547cd-1797233320728532000-2d9b524bf5ee45e08af0e608769fcb4a.json`.
  - Diagnostics: 105 lines. The kinds are PROTECTED_CHANGE (the AGENTS.md paths and the tools CLAUDE.md symlink), TEST_CHANGE, ASSERTION_CHANGE, PARAMETER_CHANGE and EXCEPTION_GUARD_CHANGE.
  - The 105 lines equal the record at `ac3be4b` plus 4 lines, all from approved edits: `tests/test_tasks.py:438 TEST_CHANGE` and `:472 EXCEPTION_GUARD_CHANGE` (S14-Q7, `ee0286a`), and `tests/test_campaign_coverage.py:273 TEST_CHANGE` and `:285 EXCEPTION_GUARD_CHANGE` (S14-Q8b, `cf7247f`). EXCEPTION_GUARD_CHANGE is the kind that the guard gives to a changed `pytest.raises` match.
  - An earlier recorder run at `e6ec91a` (record `e6ec91a0ac16-1797223667041722000-d5715d7d1836435d864b44102349240d.json`) had the same lines without the two S14-Q8b lines.
- **Full suite (one serial managed run) at `e6ec91a`:** run `implementor-20261214134834-92586`, 3 failed and 6,435 passed in 1 h 49 min.
  - `test_campaign_coverage.py::test_unavailable_campaign_platform_and_empty_human_window_refuse_without_losing_results`: caused by my first C1 owner rule. Fixed in `6f7cfac` with no test edit.
  - `test_edge_cases_library.py::test_e31_import_creates_no_repository_directory` (listed twice): an untracked `.hypothesis` cache in my worktree, made at 09:21 by runs of an earlier ticket. Not product code. I deleted the cache.
  - `test_campaign_coverage.py::test_assistant_cannot_select_campaign_authority_or_skip_exact_human_approval` line 285: older than this round. The S14-Q7 order (gatefix2, `ee0286a`) checks first that the proposal belongs to the workspace, and the call passes a campaign ID. QUESTION S14-r1fix-Q1 was answered as S14-Q8b, option A: only the match changes to `enrichment_proposal_not_found`, and the new test `test_q8b_…` keeps the coverage (`cf7247f`).
- **Targeted run at `cf7247f` (the coordinator's change of step 4, no second full suite):** run `implementor-20261214154435-16941`, 957 passed and 0 failed in 44 min. It covers every test file that imports or calls the campaign recommend owner or `submit_approved`, directly or through `a1_support.py` and `decisions_support.py`, plus every S14 test file and `test_edge_cases_library.py`, 47 files in all. The file list is the union of `git grep -l -E "submit_approved|\.recommend\(|recommend_with_disposition|recommend_ranked|campaign\.recommend|CampaignRecommendations|submit-approved-task|campaigns\.recommend"` and `git grep -l -E "recommend|submit_approved|AssistantEnrichment|/approved-tasks|approve_and_submit"` over `tests/*.py`.
- **Node stage:** `node --test tests/client/*.test.mjs` gives 160 tests, 160 passed and 0 failed. No client file changed after that run.

## Open points

- The AR3 and AR4 raw-time siblings that class D recorded (503 for a proposal or journey `created_at` of year 10000 or `infinity`) are not fixed. accepted.md keeps them out of scope.
- The S12 R5 `_own_request` preflight race stays open, as accepted.md says (record, do not fix). The new owner flag is off for that caller.
