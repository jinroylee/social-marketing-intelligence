# S14 sign-off preparation report

## Context

- Ticket: `S14-signoff-prep`. The S14 review loop ended with only MINOR known issues (`reviews/S14-known-issues.md` in the control checkout). This task fixes none of them, except the test lines of step 0 (finding F5 of `reviews/S14-parity-check-vote.md`).
- Product code did not change in this task.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `8937621` to `daf344e`.
- Comparison: base `7cc96c9efbeb1ce9b158e8fead289be231c24490`, head `65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44` (`integration/pilot-roadmap` after step 0).
- Procedure: `docs/development.md`, "Human approval channel". The model is `approval/S13-signoff-2026-12-10` and `S13-signoff-prep-report.md`. The S13 scripts are reused with only the base, branch, decision ID, ticket and allowed rules changed (`S14-signoff-prep-evidence/build_manifest.py`, `synthetic_verify.sh`).
- Lessons applied (control checkout `harness/playbook/implementor.jsonl`):
  - IMPLEM-007: the real guard command ran with no stubs, three times against a synthetic clone. Case 1 also gives the list of diagnostics.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
  - IMPLEM-022: the step 0 assertions take their expected values from the server reply, the stored state and the product's own selection, never from the test's own data. Each one fails under a temporary mutation of its server fact. The manifest paths and rules come from the guard output, not a hand-written list. I checked every hash a second time with an independent read (`git show <rev>:<path>` and SHA-256): 0 mismatches.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`. The guard list comes from a synthetic clone with its own git-common-dir, so no guard run read the real trust store.
  - I ran no `check_record.py`.
  - I approved nothing.

## Step 0: approved test lines assert server facts again (F5)

Commit `65b6e5f` `test(s14): approved test lines assert server facts again`. Only the lines that F5 names changed, all inside the approved ranges (Q5 and Q5b).

| File and lines | Before (test's own data) | After (server fact) |
|---|---|---|
| `tests/test_tasks.py` 655 | `retry['request_id'] == approval['request_id']` (two test dicts) and the error reason | The 400 reply of AC2 names the submitted `request_id`, the reason `approval_confirmation_required`, and has no `receipt`. Line 656 (no stored approval) stays. Base fact kept: the refusal keeps the request identity and records no confirmation. |
| `tests/test_tasks.py` 662–664 | `trusted['payload']['scope_digest'] == proposal['scope_digest']`, `trusted['request_id'] == retry['request_id']`, `confirmed is True` (all test data) | The forged body (`scope_digest '<forged>'`, extra `actor_id`) is refused in the request phase: `invalid_request`, phase `request`, no `request_id`, no `receipt`. AR2 then still shows the trusted `scope_digest`, `approval` null and `allowed_actions ['approve']`. Base fact kept: the forged digest and actor change nothing on the server, and the trusted digest stays. |
| `tests/test_task_retirement.py` 85 | `re.fullmatch(r'/tasks/…', '/tasks/' + fields['task_id'])` (a string the test builds) | AR2 of the proposal links the task that AC3 returned: `data.task == {task_id, status: 'queued'}`. The 404 of the retired route and "no form" stay. Lines 86–90 (TR2 shows the queued task) stay. |
| `tests/test_source_capability_docs.py` 183–186 | The test picked `keywordUnranked` or `keywordRanked` with its own conditional | The product selection `routeDescriptionKey` (client `catalogs.mjs`, through `node_json`) picks the key for a proposal without and with a selection policy. |

The coordinator's example "the stored approval keeps the trusted scope digest and the server actor" cannot apply at lines 662–664: no approval exists yet at that point, and the later lines that read the stored approval (676–680) are outside the F5 list. The server actor of the approval is asserted in `tests/test_tasks.py` 552 (`approval.approver.actor_id == 'configured-approver'`, another test of the same file).

Mutation proof (each mutation applied for one run, then `git checkout` of the product file; runs under the database lock):

| Mutation (temporary) | Test result |
|---|---|
| M1: the AC2 confirmation refusal loses its reason (`research_reads.approval_command` raises `invalid()`) | fails at `tests/test_tasks.py:655` |
| M2: every error envelope says phase `command` (`contracts.error_envelope`) | fails at `tests/test_tasks.py:662` |
| M3: AR2 shows another `scope_digest` | fails at `tests/test_tasks.py:664` |
| M4: AR2 links no task (`task = None`) | fails at `tests/test_task_retirement.py:85` |
| M5: `routeDescriptionKey` ignores the selection policy | fails at `tests/test_source_capability_docs.py:188` (the line that reads the selected text) |

After the revert: the three files under the database lock, run `implementor-20261214180005-80705`: 67 passed, 0 failed. `git status` showed only the three test files before the commit.

## Guard at the head

`uv run --locked python tools/check_test_integrity.py --repo <synthetic clone> --base 7cc96c9efbeb1ce9b158e8fead289be231c24490 --head 65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44`, with no trust context, gave exit 1 with 106 diagnostics and no other line. The full output is `S14-signoff-prep-evidence/guard-head.log`.

- 7 PROTECTED_CHANGE, 26 TEST_CHANGE, 70 ASSERTION_CHANGE, 1 PARAMETER_CHANGE and 2 EXCEPTION_GUARD_CHANGE.
- There is no diagnostic of another rule. The paths are the 6 AGENTS.md files and the `CLAUDE.md` symlink of the new tools module, and 12 existing test files. These 12 files are exactly the test files that existed at the base and changed (`git diff --name-status <base> HEAD -- tests`, status `M`).
- Compared with the last record (label `S14-r1fix` at `cf7247f`, 105 lines): the (path, rule) sets are equal. There is one more line, `tests/test_tasks.py:659 ASSERTION_CHANGE`. Line 659 is the forged AC2 POST that Q5b already changed. The guard aligns the changed assertion lines in order, and the new assertions at 662–664 moved where it reports. No other path or rule is new.

## Approval commit

- Branch: `approval/S14-signoff-2026-12-14` (local only, not pushed). The branch did not exist before.
- Commit: `89d1e1521262dc5d970092440d85aa3ea0568833`, `approval(S14): request exact protected-path and approved test-change sign-off`.
- Parent: `65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44`.
  - The commit adds one file only: `tools/check_approvals.json` (mode `100644`). The file is absent at the parent and at the base (`git diff --name-status` gives `A tools/check_approvals.json` only).
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 65b6e5f` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 65b6e5f`.
  6. `git update-ref refs/heads/approval/S14-signoff-2026-12-14 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `89d1e1521262dc5d970092440d85aa3ea0568833`. A copy is `S14-signoff-prep-evidence/check_approvals.json`.
- SHA-256 of the blob bytes (lowercase): `8dfec3dfa1dd59d248b5b4bf6dedaba2f0b66a5cb698aaf222d6ed83dd7aeddc`. I checked it again with `git cat-file blob 89d1e15:tools/check_approvals.json | shasum -a 256`, and `cmp` shows that the blob is byte-identical to the built file.
- Schema: `schema_version: 1`, with one approval: `ticket: "S14"`, `base_sha: "7cc96c9efbeb1ce9b158e8fead289be231c24490"` and 19 path entries, with no wildcards.
- Source of paths and rules: the guard log. Source of hashes and modes: the Git objects of the base and of `65b6e5f` (`git ls-tree`, `git cat-file blob`). Command: `python3 build_manifest.py . <base> <head> guard-head.log <out>`. The script stops on a diagnostic of a rule outside the five allowed rules.
- Two paths are new files, so their before side is null (hash and mode): `src/smi_review/tools/AGENTS.md` (`100644`) and its relative symlink `src/smi_review/tools/CLAUDE.md` (mode `120000`; the hash covers the link target bytes `AGENTS.md`). All other paths are regular files (`100644`) on both sides. There are no renames or deletions.

## Covered paths

The counts are the guard diagnostics for each path. The manifest lists the rules of each path, without counts.

| Path | Rules (count) | Mode before / after | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `2c50654934bb7e28464019be787500fc7126de7ac6408ed18d75b5bf49585ba3` | `11e27d6c5f3c38f5d71e08e085b4fbfeb7f09a399b5269046909c98566add909` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `ded989b5752c07aff451a4b628e7ceef9b40ba1b5c1ecb22e727cbc1d1054efb` | `aa02117a1f8df6b9fdccdb8ef8f6b58f863f0c6f04b747d43b3db3f62e74a57c` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `579e36bc4c025b807b8e5c6427721e18e786408a064ebd5e335a02bd1a965907` | `2f38dc0962101346ddf04726e7010130ba6397cb41e15b68bbcd955dec2ccf4e` |
| `src/smi_review/tools/AGENTS.md` | PROTECTED_CHANGE (1) | null / 100644 | null | `bf24d3e5d3aee5245fa357b743e0c2246aef72e00d5a1a4ac85f17011993f9d7` |
| `src/smi_review/tools/CLAUDE.md` | PROTECTED_CHANGE (1) | null / 120000 | null | `a54ff182c7e8acf56acfd6e4b9c3ff41e2c41a31c9b211b2deb9df75d9a478f9` |
| `src/smi_tasks/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `903c9644575d4768f220b46d5711e7ff377dd5907a0a67f96f3edfd61c07af9d` | `ff7b8d03e37664c07d8cc9ec0cfab1a2afcb6c32724dfad9b8a7e17d089d83ac` |
| `src/smi_tasks/assistant/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `9ca316cd70184d573946c2d8fc6834939b7f2c2bc7453d6ba42362bdf627b153` | `73e4851403a526cf5fe34d7ec9602cd8e402d3f7b958104ff5ae32d0f84b6a14` |
| `tests/test_assistant_enrichment.py` | ASSERTION_CHANGE (24), TEST_CHANGE (9) | 100644 / 100644 | `e9e1b8cc147d4630eae4753bd04f80fcbbd8376222f3616ce147c44266446a10` | `8a100e7774611bb1509269ea94b9719a2d701251041a752028b69dc165cab779` |
| `tests/test_campaign_coverage.py` | EXCEPTION_GUARD_CHANGE (1), TEST_CHANGE (1) | 100644 / 100644 | `5f507786c8f653b2904eec2c124dac05b3f9adc96bb1ad897dee39e728b26d78` | `37933997d30efd9398c410bbdbf89ebbff953fb6dd237f9248caf4d27c95daa5` |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `9a13201fcb1277633755649818559e4a804d2b3b6e9f18adc65d83cde7c5f062` | `a09f8ca4e29f6b5be1970c3a7dfcea922f2175e271b481e4f1c49888bdb77169` |
| `tests/test_keyword_discovery.py` | ASSERTION_CHANGE (5), TEST_CHANGE (2) | 100644 / 100644 | `7b9ccbd289117a20fd4569b193d58e4794deacb2021ba2d191e261dc9f2a6269` | `ab288a8548e30d6721b68199d22321107c936cec44447a62cd833948c6d34355` |
| `tests/test_live_discovery.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `036cde3a486357a79f63d1b55e068c31fc0170b0ae1b10af22c90c9c180e2420` | `b7503e4f84ad57a6662964f4032f48184f947747597c4fcdb4c28da52f1b9d5d` |
| `tests/test_source_capabilities.py` | PARAMETER_CHANGE (1), TEST_CHANGE (1) | 100644 / 100644 | `6aa1335642fc33faef4ceeb0e339a2923549f4952ed5ffaccbf6cf335ad9e50f` | `0e7cfdacc80b91935050bb0c9875b88b805540d35fd7b1d5a1fe0edba2da6c4b` |
| `tests/test_source_capability_docs.py` | TEST_CHANGE (1) | 100644 / 100644 | `a58cc737001fedcb87ec1e2cc858bccddf93ff153c82a0768d5c89eb57ba88a9` | `9734fc071f884c6601012772b13f1647a74c4b38a2bd963032c3a2a26a71b341` |
| `tests/test_supplementation.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 / 100644 | `3484b34622013b72a3686ea9e2619d53b3c91b649a4ad61b6b6285119bd0e550` | `5d89682b3092caa8fb9af3c034c2d8768488028271f17fed99ad5ad1ceb36fee` |
| `tests/test_task_callers.py` | TEST_CHANGE (1) | 100644 / 100644 | `507e47c879ad233a006a18a8a77e12fb5e68aa337bd627f941f330fb241ce199` | `2c196ca5a8670c6bf220916182eeb5d0bef654e9bbdb20b5fe6cb52dd3948e16` |
| `tests/test_task_reads_http.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `d5dbd378761808bdbd44eec0bce0cbfe0653afb0ac29ee6f0c8b8f1651b65d19` | `ef2db685af133058fe6cb5a21880060fd00ea3558d67b345b957b96bab916d0f` |
| `tests/test_task_retirement.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) | 100644 / 100644 | `ebf6cfb53fe6c543e9e31c8256ebff7378fefd899086097c0f3b54bb5301527a` | `2eca42b171d664a8a357f89d98494f002b45fca30b8bdaea10d331f5504a3a72` |
| `tests/test_tasks.py` | ASSERTION_CHANGE (32), EXCEPTION_GUARD_CHANGE (1), TEST_CHANGE (5) | 100644 / 100644 | `4dab8347135525bf66f1b68ed6c12c364409e7f76c7b6ba59c7602e7d0b2263a` | `1a30c2744b926779be92b3310449523d98102e35c10391fe8339179cc7063136` |

## Test changes by decision (step 3)

Source: `git diff 7cc96c9efbeb1ce9b158e8fead289be231c24490 65b6e5f -- tests`, the 12 existing files with status `M` (185 lines added, 157 removed). New S14 test files are not listed. Line numbers are those at the head. Kinds: **route call** (a retired HTML route or form call changes to an A1 JSON route or AC1/AC2/AC3), **text source** (a visible-text check of a retired page changes to a JSON field or catalog text), **expected status or code**, **count or set**, **other** (imports, signature, identity).

### Q5 (owner, 2026-12-12) and Q5b (owner, 2026-12-13)

- `tests/test_decisions_commands.py` 397–400, 410–411: **count or set**. New `S14_ROUTES` (the 8 A1 routes) joins the route count and the union. The `'tool' in pattern` assertion stays.
- `tests/test_source_capabilities.py` 211: **count or set**. The copied module list adds `src/smi_review/research_reads.py` and `src/smi_review/tools/__init__.py`.
- `tests/test_source_capability_docs.py` 176 (import), 183–186 (step 0 changed them again; see above): **text source**. The base rendered `proposal_views.detail` for a proposal without and with a selection policy. Now the client product selection picks the catalog route description.
- `tests/test_keyword_discovery.py` 6–11 (imports), 105–116: **route call** and **text source** and **expected status**.
  - The review page HTML changes to AR2 JSON: `route`, `selection_policy` null and `published_before` come from the server.
  - The text checks (`literal-caption-subject-time-v1` present, `does not perform query discovery` absent) now read the catalog text `keywordUnranked`, which the test names itself.
  - The approval without review: 422 → 400. Approval: 303 → AC2 200, then AC3, and the task path comes from the AC3 receipt.
- `tests/test_live_discovery.py` 7 (import), 241–243: **route call** and **text source**.
  - The detail page HTML changes to AR2 `route == 'brightdata-tiktok-keyword'`.
  - `brightdata-keyword-caption-time-v1` present and `pinned synthetic response` absent are now checked in the catalog text `live`, which the test names itself.
- `tests/test_supplementation.py` 10–12 (imports), 131–137: **route call** and **text source**.
  - Text `nickname`, the profile URL and `9876` in the page change to AR2 `supplementation_policy.field` and `profile_supplement`.
  - Approval 303 changes to AC2, then AC3 200. The task path comes from the AC3 receipt.
- `tests/test_task_retirement.py` 15 (import), 83–85 (85 changed again in step 0): **route call** and **expected status**.
  - The form approval with 303 to `/tasks/<id>` changes to `approve_and_submit` (AC2, AC3).
  - The retired POST `/proposals/{id}/approve` now gives 404, and the page has no approval form.
- `tests/test_tasks.py`:
  - 4–9: **other** (imports).
  - 530–549 (`test_local_supplied_proposal_requires_exact_review_and_reopens_approval_after_restart`): **route call**, **text source** and **expected status**.
    - Review text changes to AR2 fields: `workspace_id`, `intent`, `subject_ids`, `search_queries` and the raw `purpose`.
    - Escaped markup changes: the raw `<script>` must not be in the HTML shell.
    - Missing review: 422 → 400. Forged fields: 422 → 400. Changed digest: 409 stays (the digest is now `'f'*64`). Forged CSRF: 422 → error code `csrf_required`. Foreign Origin: 403 stays.
    - Approval: 303 → 200 `approved`, then AC3. A second AC3 gives the same `task_id` (the base checked the same `Location`).
  - 550–553: **text source**. `configured-approver` and the task path in the page change to AR2 `approval.approver.actor_id` and `task.task_id`.
  - 649–690 (`test_approval_errors_reopen_exact_scope_and_original_action_after_submission_failure`): **route call** and **expected status**.
    - Missing confirmation: 422 → 400 with reason. Forged digest and actor: 422 → 400 (request phase).
    - Wrong digest: 409 stays, and the base check that the re-rendered form keeps the trusted digest changes to reason `proposal_scope_conflict`. AR2 still shows the trusted digest (line 664).
    - The route-file change: base AC2 422 with the approval kept → now AC2 200, then AC3 refused with `proposal_input_changed`.
    - The durable approval `request_id`: the base request ID → `'a1:approval:' + <request_id>`.
    - Retry: the base re-rendered form with the same request ID → AC2 `duplicate` with the same `approval_id` and digest.
    - Another request ID: 409 stays, and the base form check of the original ID changes to reason `approval_request_conflict`.
    - Forged CSRF: 422 → 403 (AC3 without the CSRF header). Final: 303 and the same `Location` → AC3 200 `accepted`, and a retry gives the same `task_id`.
  - 770–777 (`test_approval_only_restart_reuses_original_human_action_to_finish_submission`): **route call** and **other**.
    - The base reopened the form with `request_id == 'original-human-action'` and posted it (303 twice, same `Location`).
    - Now AR2 shows the stored `approval_id` and `allowed_actions ['submit']`, and no approval form. There is no task before AC3. AC3 with a new request ID gives 200, and a retry gives the same `task_id`.
- `tests/test_assistant_enrichment.py`:
  - 3–7, 17–18: **other** (imports, and the fixed UUID `R` for Q5c).
  - 48–49, 53, 128–129, 142–143, 176–177, 205–206 (Q5b): **other**. `journey.approve(..., include_synthetic=True)`, which returned a task, changes to `journey.submit(approval_id=journey.approve(...)['approval_id'], ...)`. The `task_id` checks stay.
  - 55, 138, 140, 162, 188, 208, 214 (S14-G4 in Q5 and Q5b): **other**. `include_synthetic` is removed from `read` and `approve`, and the expected errors stay.
  - 72, 77–109 (`test_http_gap_review_approval_status_completion_and_later_ask_survive_restart`): **route call**, **text source** and **expected status**.
    - `/knowledge/answers/{id}/enrichments` changes to `/answers/{id}/enrichments`. The gap text in the page changes to AR3 `gap`. Forged `approved`/`origin`: 422 → 400. Save: 303 → 200.
    - Review text changes to AR2 `search_query`, `published_before` and `intent`. `Original answer` in the page changes to AR4 `answer_href == /knowledge/answers/<id>`.
    - Missing review: 422 → 400. Approval: 303 → AC2 200 plus AC3 200. Repeat: 303 → `duplicate`.
    - `Task acknowledged` and `queued` change to AR4 `task.status == 'queued'`.
    - `Usable update completed.`, `/inbox/` and `Ask again` change to `completion.outcome == 'usable_update'`, a non-empty `completion.event_id` and `later_question_href == '/knowledge/questions'`.
  - 163–167: **expected status**. GET of the journey by another human: 422 → 200 (the shell page) plus AR4 reason `answer_requester_required`. The other workspace: 404 stays (now on AR4).
  - 192–194: **text source**. `Task failed.`, `No new publication.` and `publication_support_unavailable` change to `completion.outcome == 'failure'`, `published_count == 0` and `failure_code`.
  - 223–224: **text source**. `Partial update completed.` and `Support unavailable` change to `completion.outcome == 'partial_update'` and `available_count == 0`.
  - 253–259: **route call** and **other** (Q5 and Q5c).
    - The base read the pending form with `request_id == 'lost-link'` and the saved query. Now AR4 `pending_scope` gives the query, and the page has no form.
    - The AC1 retry with R and a changed query gives 409 (stays). The exact retry: 303 → 200.

### Q5c (owner, 2026-12-13)

- `tests/test_assistant_enrichment.py` 241 and 261: **other**. The owner request identity `'lost-link'` changes to `'a1:enrichment:' + R`, so the AC1 retry with R meets the saved journey.
- `tests/test_assistant_enrichment.py` 311–318: **route call** and **other**.
  - The base reopened the approval form with `request_id == 'original-human-approval'` and expected `task.request_id == 'original-human-approval'`.
  - Now AR2 shows the stored `approval_id` and `allowed_actions ['submit']`, with no form. AC3 gives `accepted`, then `duplicate`.
  - The task has `proposal_approval.request_id == 'original-human-approval'`, the same `approval_id` and `request_id == 'a1:submission:' + <AC3 request_id>`.

### Q6 (coordinator under the owner's delegation, 2026-12-13)

- `tests/test_task_callers.py` 569: **count or set**. The `git grep` pathspec excludes only `src/smi_review/tools/__init__.py`. Lines 570–571 stay.
- `tests/test_task_reads_http.py` 485, 487: **count or set**. Governed read calls: 4 → 5. The path set adds `smi_review/research_reads.py`.

### Q7 (coordinator under the owner's delegation, 2026-12-14)

- `tests/test_tasks.py` 476: **expected code**. `proposal_approval_required` → `enrichment_proposal_not_found` for AC3 from another workspace. Line 477 stays.

### Q8b (coordinator under the owner's delegation, 2026-12-14)

- `tests/test_campaign_coverage.py` 285: **expected code**. `proposal_approval_required` → `enrichment_proposal_not_found` (a campaign ID is not a proposal). Line 286 stays. The coverage of a real saved proposal without an approval is in the new test `tests/test_research_r1.py::test_q8b_assistant_submit_of_a_saved_proposal_without_approval_is_refused`.

### Step 0 (this task)

- `tests/test_tasks.py` 655, 662–664; `tests/test_task_retirement.py` 85; `tests/test_source_capability_docs.py` 183–186. See the step 0 section.

### Base assertions removed, weakened or made empty (flags)

1. **`tests/test_tasks.py` 665: empty.** `assert 'actor_id' not in trusted['payload']` checks only the test's own dict, because `trusted = retry` was built by the test. This is in the Q5b range, and F5 did not name it, so step 0 did not change it. The server fact (the forged actor changes nothing) is now at 662–664.
2. **`tests/test_tasks.py` 534: weakened.** The base checked that the review page escapes the purpose markup. Now the raw `<script>` is checked in the HTML shell, which holds no proposal data, so the check is true without escaping. The purpose value itself is checked in AR2 JSON (533); the client display escaping is covered by the client tests.
3. **`tests/test_keyword_discovery.py` 106 and 108, and `tests/test_live_discovery.py` 242–243: weakened.** These are the same pattern as F5. The route description text is read from the catalog key that the test names (`keywordUnranked`, `live`), not from the product selection for the proposal. The server facts `route` and `selection_policy` are asserted. The selection itself is covered by `tests/test_source_capability_docs.py` 183–188 (step 0) and `tests/client/research.test.mjs`.
4. **`tests/test_assistant_enrichment.py` 104: weakened.** The base checked an `/inbox/` link in the page. Now it checks only that `completion.event_id` is not empty, not the link address.
5. **Changed on purpose (A1 design: a new request ID for each click):** `tests/test_tasks.py` 772–777 and `tests/test_assistant_enrichment.py` 311–318 no longer reuse the original human request ID for the submission. The stored approval keeps it, and the task names it in `proposal_approval.request_id`.
6. **Removed: none.** Every other base fact has a server-side equivalent above.

## Expected results that changed (old → new)

| Where | Old | New |
|---|---|---|
| Approval without confirmation (test_tasks 538, 652–655; keyword 111; assistant_enrichment 91) | 422, form again | 400 (`approval_confirmation_required` where checked) |
| Forged extra fields (test_tasks 540–541, 659–662; assistant_enrichment 81) | 422 | 400 (`invalid_request`, request phase, at test_tasks 662) |
| Changed scope digest (test_tasks 542, 667–669) | 409, form keeps the trusted digest | 409 `proposal_scope_conflict` (AR2 keeps the trusted digest) |
| Forged CSRF (test_tasks 543, 687) | 422 | error code `csrf_required` (543), 403 for AC3 (687) |
| Approval success | 303 to `/tasks/<id>` | AC2 200 `approved`, AC3 200 `accepted` with `task_id` |
| Repeated approval | 303, same `Location` | AC2 `duplicate`, same `approval_id`; AC3 retry gives the same `task_id` |
| Route file changed after approval (test_tasks 673–674) | AC2 422, approval kept | AC2 200, AC3 `proposal_input_changed` |
| Durable approval request ID (test_tasks 676) | the submitted request ID | `'a1:approval:' + <request_id>` |
| Another request ID (test_tasks 684–685) | 409, form with the original ID | 409 `approval_request_conflict` |
| Journey read by another human (assistant_enrichment 165) | 422 | 200 shell, AR4 reason `answer_requester_required` |
| Restart task request ID (assistant_enrichment 318) | `task.request_id == 'original-human-approval'` | `task.proposal_approval.request_id == 'original-human-approval'`, `task.request_id == 'a1:submission:' + <AC3 request_id>` |
| Owner request identity of AC1 (assistant_enrichment 241, 261) | `'lost-link'` | `'a1:enrichment:' + R` |
| AC3 from another workspace (test_tasks 476, Q7) | `proposal_approval_required` | `enrichment_proposal_not_found` |
| AC3 with a campaign ID (test_campaign_coverage 285, Q8b) | `proposal_approval_required` | `enrichment_proposal_not_found` |
| Route count (test_decisions_commands 410) | S10 + 19 + S13 | S10 + 19 + S13 + 8 |
| Governed read calls (test_task_reads_http 485) | 4 | 5 |
| Retired POST `/proposals/{id}/approve` (test_task_retirement 84–85) | 303 | 404 |

## Synthetic verification (step 2)

`S14-signoff-prep-evidence/synthetic_verify.sh <worktree> <scratchpad>/s14sp 65b6e5f… 89d1e15… 8dfec3df…`.

- It clones the worktree repository into the scratchpad.
- It refuses to run when the git-common-dir of the clone is the real one or lies outside the scratchpad.
- It writes `h1-trust/context.json` only inside the clone.

The full log is `S14-signoff-prep-evidence/synthetic-verification.log`:

```
synthetic git-common-dir: <scratchpad>/s14sp/synth/.git
== case 1: synthetic context absent (no S14 approval)
ls: <scratchpad>/s14sp/synth/.git/h1-trust: No such file or directory
comparison base=7cc96c9efbeb1ce9b158e8fead289be231c24490 head=65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44
diagnostics: 106
  70 ASSERTION_CHANGE
   2 EXCEPTION_GUARD_CHANGE
   1 PARAMETER_CHANGE
   7 PROTECTED_CHANGE
  26 TEST_CHANGE
exit=1
== case 2: synthetic context with the S14 approval
{"schema_version": 1, "approvals": [{"approval_commit": "89d1e1521262dc5d970092440d85aa3ea0568833", "manifest_sha256": "8dfec3dfa1dd59d248b5b4bf6dedaba2f0b66a5cb698aaf222d6ed83dd7aeddc", "decision_id": "S14-signoff-2026-12-14"}], "revoked": []}
comparison base=7cc96c9efbeb1ce9b158e8fead289be231c24490 head=65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44
diagnostics: 0
exit=0
== case 3: synthetic context with the S14 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "89d1e1521262dc5d970092440d85aa3ea0568833", "manifest_sha256": "8dfec3dfa1dd59d248b5b4bf6dedaba2f0b66a5cb698aaf222d6ed83dd7aeddc", "decision_id": "S14-signoff-2026-12-14"}], "revoked": ["S14-signoff-2026-12-14"]}
comparison base=7cc96c9efbeb1ce9b158e8fead289be231c24490 head=65b6e5fd57af22ee1f5f9d04ec52fbfec1193c44
diagnostics: 106
  70 ASSERTION_CHANGE
   2 EXCEPTION_GUARD_CHANGE
   1 PARAMETER_CHANGE
   7 PROTECTED_CHANGE
  26 TEST_CHANGE
exit=1
```

- Case 1 (no context): exit 1, 106 diagnostics.
- Case 2 (with the S14 approval): exit 0, 0 diagnostics.
- Case 3 (decision ID revoked): exit 1, 106 diagnostics.

## Entry for the real trust store (the human installs it; I did not)

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The file is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay. The human adds this object to `approvals`:

```json
{"approval_commit": "89d1e1521262dc5d970092440d85aa3ea0568833", "manifest_sha256": "8dfec3dfa1dd59d248b5b4bf6dedaba2f0b66a5cb698aaf222d6ed83dd7aeddc", "decision_id": "S14-signoff-2026-12-14"}
```

To revoke it, the human adds `"S14-signoff-2026-12-14"` to `revoked`.
