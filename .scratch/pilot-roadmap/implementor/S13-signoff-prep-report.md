# S13 sign-off preparation report

## Context

- Ticket: `S13-signoff-prep`. The S13 review loop ended with only MINOR known issues (`reviews/S13-known-issues.md`). This task fixes none of them. Product code did not change.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `4be5a78` to `2acf039`. (`git fetch coord` failed with an access error. The local ref `coord/pilot-roadmap` already held `2acf039`, which contains the `S13-signoff-prep` ticket.)
- Comparison: base `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`, head `2acf03954ad1231f28419411e9360ef2da2b81c3` (`integration/pilot-roadmap`).
  - The code head is `7cc96c9efbeb`. `git diff --name-only 7cc96c9 2acf039` lists only paths under `.scratch/`. The product files are identical.
  - The manifest built against `7cc96c9` is byte-identical to the manifest built against `2acf039` (`cmp`).
- Procedure: `docs/development.md`, "Human approval channel". The model is `approval/S12-signoff-2026-12-09` and `S12-signoff-prep-report.md`.
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, four times against a synthetic clone (case 1 also gives the coverage list).
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
  - IMPLEM-022: the manifest paths and rules come from the guard output, not from a hand-written list. I checked the hashes a second time with an independent command (`git show <rev>:<path> | shasum -a 256`). All 21 entries agree (0 mismatches).
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`. The guard list comes from a synthetic clone with no context, so no guard run read the real trust store.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --repo <synthetic clone> --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --head 2acf03954ad1231f28419411e9360ef2da2b81c3`, with no trust context, gave exit 1 with 56 diagnostics and no other line. The full output is `S13-signoff-prep-evidence/guard-head.log`.

- 5 PROTECTED_CHANGE, 29 TEST_CHANGE and 22 ASSERTION_CHANGE. These are the same counts as the S13-r4fix record at `7cc96c9efbeb`.
- There is no diagnostic of another rule. The paths are the 5 AGENTS.md files and 16 existing test files. These 16 files are exactly the test files that existed at the base and changed (`git diff --name-status <base> HEAD -- tests`, status `M`).

## Approval commit

- Branch: `approval/S13-signoff-2026-12-10` (local only, not pushed). The branch did not exist before.
- Commit: `b0667cd50ed748f49e064df3f4e658f2db5e6a19`, `approval(S13): request exact protected-path and approved test-change sign-off`.
- Parent: `2acf03954ad1231f28419411e9360ef2da2b81c3`.
  - The commit adds one file only: `tools/check_approvals.json` (mode `100644`). The file is absent at the parent and at the base (`git diff --name-status` gives `A tools/check_approvals.json` only).
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 2acf039` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 2acf039`.
  6. `git update-ref refs/heads/approval/S13-signoff-2026-12-10 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `b0667cd50ed748f49e064df3f4e658f2db5e6a19`. A copy is `S13-signoff-prep-evidence/check_approvals.json`.
- SHA-256 of the blob bytes (lowercase): `48a9359b92fd95afa2f3908e19a930051e6d55df8d4948a5f66855c63d8cf0f2`. I checked it again with `git cat-file blob b0667cd:tools/check_approvals.json | shasum -a 256`, and `cmp` shows that the blob is byte-identical to the built file.
- Schema: `schema_version: 1`, with one approval: `ticket: "S13"`, `base_sha: "4499aa6f0cb1b8f15847295e998d1f7ce03073a2"` and 21 path entries, with no wildcards.
- Source of paths and rules: the guard log. Source of hashes and modes: the Git objects of the base and of `2acf039` (`git ls-tree`, `git cat-file blob`). The script is `S13-signoff-prep-evidence/build_manifest.py`: `python3 build_manifest.py . <base> <head> guard-head.log <out>`. The script stops if a log line has another rule or if the totals are not 5, 29 and 22.
- All 21 paths exist on both sides as regular files (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

The counts are the guard diagnostics for each path. The manifest lists the rules of each path. It has no counts.

| Path | Rules (count) | Mode before / after | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `66ada680f404f858fc726b088304e297e20d6af813fa68c93cb84478c63d578a` | `2c50654934bb7e28464019be787500fc7126de7ac6408ed18d75b5bf49585ba3` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `38b75009acdedb7e5a45a484c710c7340f83e22fef0718529673af578eca1ae2` | `ded989b5752c07aff451a4b628e7ceef9b40ba1b5c1ecb22e727cbc1d1054efb` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `1ce7640a5a5d54fa70950317e72e3288b1b4d44fe8d754190e7b5bda721fa2f3` | `579e36bc4c025b807b8e5c6427721e18e786408a064ebd5e335a02bd1a965907` |
| `src/smi_tasks/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `f5973f05636fdeb0c27a50e50ab9dc252bc8dc0c87814094ad7eaf9a36e0c17f` | `903c9644575d4768f220b46d5711e7ff377dd5907a0a67f96f3edfd61c07af9d` |
| `src/smi_tasks/lineage/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `b35385e1bc82ee7750c76d85778b157414cc9474eaee7dedcac1e2c824df9fa4` | `bdc7682a1f234aaea50e95dd08b59afc1e4af387696aed4e5a74e230f7f5f912` |
| `tests/client/task-coverage.mjs` | TEST_CHANGE (2) | 100644 / 100644 | `c6b3f3f08c63d26a572090c406a28ffb2f34602661d93fcf865b51ed29e5506d` | `bcbee6322ef70d3c94e2433838b09558f612bc50e45e680e1b92490de1979901` |
| `tests/test_automated_interpretation.py` | TEST_CHANGE (2) | 100644 / 100644 | `61156b615b2bccebb3924a85d7fa7b5288ad6991eea72b3ae2474f315c8e5fd7` | `dd0eb9db5d8cf8df672738f05831a0fa52195a8954a2ff2476608b664084e909` |
| `tests/test_campaign_coverage.py` | ASSERTION_CHANGE (1), TEST_CHANGE (2) | 100644 / 100644 | `bbb5da769e49df87f49c5078ab767983edef48901b8728716020115867809760` | `5f507786c8f653b2904eec2c124dac05b3f9adc96bb1ad897dee39e728b26d78` |
| `tests/test_cost_admission.py` | TEST_CHANGE (1) | 100644 / 100644 | `799a3ac5d12a6be45448919953c765aba4bfbe56d32b08a6773f455cf0c6cfee` | `7027ab7e59c2e9f279ed08eb5e14248d49542b7c20b4bd1dd5adf6db13ec3d26` |
| `tests/test_cost_reconciliation.py` | TEST_CHANGE (1) | 100644 / 100644 | `aaea0480222226d66aabfa3247b6d70a95cd0737df529acd91dec11f1d095dfc` | `3d2300a4f0211821e77f3a2559e30e23bb5bb52e465603850a76442de8017711` |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `993cdfb3d5630962b8d979b66bb2ca39279594462e38ca58458eee70b1bb4654` | `9a13201fcb1277633755649818559e4a804d2b3b6e9f18adc65d83cde7c5f062` |
| `tests/test_discovery_history.py` | TEST_CHANGE (1) | 100644 / 100644 | `256a4783fdaec4534d8369f19e33af7182dfd02b9584d95530fd05389edd6174` | `a4946039755241a59d0cd4309a2875d903f6bf91cd2be47bd69dd3db1b63537a` |
| `tests/test_graph_pages.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 / 100644 | `605cf9b43eb5b56b4c8c4f1233c050f8e8b1ce1070a671492868c4bc1da1f04c` | `7bd710386788a00946c9d2e605896cf642b033f4113b0284235ab81578cd5d43` |
| `tests/test_keyword_discovery.py` | TEST_CHANGE (1) | 100644 / 100644 | `2b44f46a65bdbead461061a225e9480e74d0cefe05c4f2e885bebff052f03aa4` | `7b9ccbd289117a20fd4569b193d58e4794deacb2021ba2d191e261dc9f2a6269` |
| `tests/test_live_discovery.py` | TEST_CHANGE (2) | 100644 / 100644 | `fc8f8fcf4a3bd91c18e8aae81b7317b877a2d885616db155318200424b6d65ae` | `036cde3a486357a79f63d1b55e068c31fc0170b0ae1b10af22c90c9c180e2420` |
| `tests/test_schedule_allowance.py` | TEST_CHANGE (1) | 100644 / 100644 | `0d099d7b9337c77f156f1eb84b64f026a5f39d509ab85edd8fb5dd53a0831cf4` | `b9a1a125b2395344ab11fe8b91b164aed5d5649b7cc0fd508ee604654259d927` |
| `tests/test_schedules.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) | 100644 / 100644 | `f6148f35edde9cf231666b5b462e434223ddb3c5f00cfc4b8e783ce4c427cd6e` | `d0b59a7ed7f583ed8504ad2901038ed5a09065cc5ffc040bfc5e289788774bc3` |
| `tests/test_supplementation.py` | TEST_CHANGE (1) | 100644 / 100644 | `2f379b87f16586e73180d2feab2b99fc1acd12d02458c74bd1379e91ea5f8f47` | `3484b34622013b72a3686ea9e2619d53b3c91b649a4ad61b6b6285119bd0e550` |
| `tests/test_task_concurrency.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `9aca6d9155d6856a236e7b5e50cc91b0c6c595dafdb44e55c359760451f32226` | `c3baca81af81c6e6321fef5e928c1b0ee2e70fca35f60dd84d9c3e375f35dcb3` |
| `tests/test_task_lineage.py` | ASSERTION_CHANGE (12), TEST_CHANGE (7) | 100644 / 100644 | `94d5176401fe9fc608d8b927cd0d05b10e9caec48d64381367c27dc9641b9b69` | `a5d33e98c4b8f765a5de5bf7d7431b12c78fbce0eb6aff0ebe303f5321ddada4` |
| `tests/test_tasks.py` | ASSERTION_CHANGE (2), TEST_CHANGE (3) | 100644 / 100644 | `a24892a527f43018a8c4dacd651c34ef41685c893e6a30043eae3d640565586f` | `4dab8347135525bf66f1b68ed6c12c364409e7f76c7b6ba59c7602e7d0b2263a` |

## Test file changes by owner decision

Source of the decisions: `answers/OWNER-2026-12-09-s12-signoff.md` in the control checkout. Line numbers in this section are head lines. The guard log gives base lines.

### S13-Q3: route calls of the retired task pages

The retired pages `GET /tasks/{id}` and `GET /tasks/{id}/lineage` are replaced by calls of the same kind. `task_page(url, '/tasks/{id}')` (S13-new `tests/task_page_support.py`) reads TR2 or TR4 over HTTP and renders T1 and the inspector with the real bundled client. `request(url, path='/tasks/{id}/costs')` reads the task cost page. `ReviewApp(...).handle('GET', '/api/v1/tasks/{id}')` replaces an in-process `handle` call.

- `tests/client/task-coverage.mjs`: two new imports (5-6); the TR2 read replaces the page fetch (19); the T1 markup now comes from `tasks-http.mjs` over the same server (21-24), not from the raw page HTML. The assertions after it do not change.
- `tests/test_automated_interpretation.py`: the unused `exchange` import goes (20); a `task_page` import (519); `task_page` replaces `exchange` (523); `text = body` replaces `body.decode()`, because `task_page` returns text (529).
- `tests/test_campaign_coverage.py`: `task_page` replaces `request` for the task page (51, 75, 265, 270).
- `tests/test_cost_admission.py`: a `task_page` import (138); `task_page` replaces `request` for the task page (172).
- `tests/test_cost_reconciliation.py`: the cost loop reads `/tasks/{id}/costs` in place of `/tasks/{id}` (226). The four cost assertions in the loop do not change.
- `tests/test_discovery_history.py`: import change (87-88); `task_page` replaces `request` (94).
- `tests/test_live_discovery.py`: import changes (223, 423-424); `task_page` replaces `request` (246, 431).
- `tests/test_schedule_allowance.py`: a `task_page` import (39); the task path of the loop uses `task_page`, and `/schedules` keeps `request` (47).
- `tests/test_schedules.py`: a `task_page` import (107); `task_page` replaces `request` inside the assertion (135).
- `tests/test_task_lineage.py`: `task_page` imports (128, 209-210, 264-265, 305-306, 367-368, 394-395, 424-425); the lineage page call becomes `task_page(url, '/tasks/{id}?lineage={id}&synthetic=true')` (167, 173, 175, 197, 230, 253, 293, 335, 382, 417, 441).
- `tests/test_tasks.py`: `task_page` imports (187, 512, 911-912); `task_page` replaces `request` (203, 213, 914).

### S13-Q3b: further route calls, counts, route sets and the 12 listed assertion lines

- `tests/test_keyword_discovery.py`: a `task_page` import (10); `task_page` replaces `request` (115).
- `tests/test_supplementation.py`: a `task_page` import (12); `task_page` replaces `request` (138).
- `tests/test_tasks.py`: `open_task` (the `task_page` helper) replaces `request` (550).
- `tests/test_graph_pages.py`: installed-table count 92 -> 93 (1833), for the new table `task_progress_events`.
- `tests/test_decisions_commands.py`: a new `S13_ROUTES` set with the 4 task routes (395-396); the route count adds `len(S13_ROUTES)` and the route set adds `S13_ROUTES` (406-407). The S10 and S12 parts stay.
- `tests/test_task_concurrency.py`: the in-process call reads `/api/v1/tasks/{id}` (244); `'Execution'` -> `'"execution"'` (247); `'offline-task-worker'` moves to a second in-process call of TR4, with `status == 200` (249-252, S13-G11).
- `tests/test_task_lineage.py`:
  - 169: `assert path in request(...)` -> `assert 'data-open-lineage' in task_page(...)`.
  - 181-188: the loop is split. The lineage texts stay on the lineage screen. The cost texts (`oid`, `0.125`, `2.5`, `1000`, the two method versions, the three control texts) move to the task cost page `/tasks/{id}/costs` (new read, with `status == 200`). The three "not in" checks run on both pages.
  - 189: forged `actor_id`: `== 422` -> TR4 `== 400`.
  - 201-202: the "no link to the withdrawn publication" check reads the inspector region.
- `tests/test_tasks.py`: `'Origin: &quot;campaign&quot;'` -> `'Origin: campaign'` (S13-Q3b). S13-Q3c later sets the final text (below).

### S13-Q3c: catalog-text literals

- `tests/test_task_lineage.py`: `'Queue acceptance: Accepted'`, `'Source collection: Completed'`, `'Ingestion: Completed'`, `'Publication: Published'`, `'Historical completion: Usable update'` (177-178); `'Ingestion: Partial'` (232); `'Publication: Failed'` (255); `'Historical completion: Failure'` (256); `'Historical completion: Usable update'` (297); `'Source collection: Partial'` (384). Each was the raw code before.
- `tests/test_tasks.py`: `'Origin: Campaign'` (207).

### S13-Q3d

- `tests/test_tasks.py`: `assert 'resumable' in detail` -> `assert 'Resumable: Yes' in detail` (917).

### S13-Q3e

- `tests/client/task-coverage.mjs`: the module list `['catalogs', 'i18n', 'registry']` -> `['api', 'catalogs', 'i18n', 'freshness', 'registry']` (12). There are no assertion changes.

### Coordinator-allowed line (owner approves or rejects at sign-off)

- `tests/test_graph_pages.py:1265`: `'all 92 installed tables' in model` -> `'all 93 installed tables' in model`. This is the same table-count fact as the S13-Q3b line 1833. The `all 86` absence check on the same line stays. If the owner rejects it, the line is reverted.

## Test diff check

I read every changed line of the 16 existing test files (`git diff 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 HEAD -- tests`, status `M`: 102 lines added, 69 removed). Each line is in one of these classes:

| Class | Lines |
|---|---|
| Route-call change (with its import) | all S13-Q3 lines; S13-Q3b `test_keyword_discovery.py`, `test_supplementation.py`, `test_tasks.py:550`, `test_task_concurrency.py:244`; the `text = body` line of `test_automated_interpretation.py:529` follows the return type of `task_page` |
| Catalog-text literal change | S13-Q3c (8 lines); S13-Q3d `test_tasks.py:917`; S13-Q3b `test_tasks.py:207` (superseded by S13-Q3c) |
| Count or route-set edit | `test_graph_pages.py:1833` and `:1265`; `test_decisions_commands.py:395-396, 406-407`; `task-coverage.mjs:12` (module list) |
| Something else | `test_task_concurrency.py:247` (label -> JSON key), `:249-252` (fact moved to TR4); `test_task_lineage.py:169` (link -> control), `:181-188` (cost facts moved to the cost page), `:189` (422 -> 400), `:201-202` (region) |

No base assertion is removed without a replacement, and no assertion is made empty. Every fact of the base `test_task_lineage.py` loop is still checked, on the lineage screen or on the cost page. The three "not in" checks now run on two pages, not one.

The Validator found no weakened assertion at `7cc96c9`. I list two lines where my reading differs, so that the owner can decide:

1. `tests/test_task_lineage.py:169`. The base checked that the task page contains the exact link `/tasks/{task_id}/lineage`, which names this task. The new line checks only that T1 has the `data-open-lineage` control. The control has an empty attribute value (`tasks.mjs:352`), so this existing line no longer binds the control to the task ID. The binding is checked in S13-new tests: `tests/client/tasks.test.mjs:369-371` (E47: a click sets `lineage=<task id>` and reads `/tasks/<task id>/lineage`, with stub routes) and `tests/test_task_parity.py:229` (a click over real HTTP, then a parity check against the owner read). The existing line is narrower than its base. The fact is still tested, but in other tests.
2. `tests/test_task_lineage.py:201-202`. The base checked that the whole denied lineage page has no link to the withdrawn publication. The new line checks only the inspector region (`region='data-evidence-inspector'`). The inspector region is what replaces the retired lineage page. The T1 region replaces the retired task page, which had publication links. So the check keeps the rule of the retired lineage page, but its scope is the inspector region, not the whole rendered screen. The guard reports it at base line 195. The S13-r1 report lists this change among the 12 S13-Q3b lines (its row "the 'no link to the withdrawn publication' check reads the inspector region").

I found nothing else that is different from the Validator result.

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The base, the head and the approval branch were fetched into it, and `2acf039` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s13sp/synth/.git`, not the real one. The script refuses to continue unless the clone's git-common-dir is different from the real one and is inside the scratch directory. The `h1-trust/` directory existed in that clone only, and the script deleted the clone afterwards.
- Script: `S13-signoff-prep-evidence/synthetic_verify.sh <worktree> <scratch-dir> <head> <approval> <manifest-sha256>`. From the worktree root it runs this command three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 --head 2acf03954ad1231f28419411e9360ef2da2b81c3`.
- Results (full output: `S13-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | 56: 5 PROTECTED_CHANGE, 29 TEST_CHANGE, 22 ASSERTION_CHANGE |
| 2 | the S13 entry, `revoked: []` | 0 | none |
| 3 | the S13 entry, `revoked: ["S13-signoff-2026-12-10"]` | 1 | the same 56 |

Output:

```text
synthetic git-common-dir: <scratchpad>/s13sp/synth/.git
== case 1: synthetic context absent (no S13 approval)
ls: <scratchpad>/s13sp/synth/.git/h1-trust: No such file or directory
comparison base=4499aa6f0cb1b8f15847295e998d1f7ce03073a2 head=2acf03954ad1231f28419411e9360ef2da2b81c3
diagnostics: 56
  22 ASSERTION_CHANGE
   5 PROTECTED_CHANGE
  29 TEST_CHANGE
exit=1
== case 2: synthetic context with the S13 approval
{"schema_version": 1, "approvals": [{"approval_commit": "b0667cd50ed748f49e064df3f4e658f2db5e6a19", "manifest_sha256": "48a9359b92fd95afa2f3908e19a930051e6d55df8d4948a5f66855c63d8cf0f2", "decision_id": "S13-signoff-2026-12-10"}], "revoked": []}
comparison base=4499aa6f0cb1b8f15847295e998d1f7ce03073a2 head=2acf03954ad1231f28419411e9360ef2da2b81c3
diagnostics: 0
exit=0
== case 3: synthetic context with the S13 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "b0667cd50ed748f49e064df3f4e658f2db5e6a19", "manifest_sha256": "48a9359b92fd95afa2f3908e19a930051e6d55df8d4948a5f66855c63d8cf0f2", "decision_id": "S13-signoff-2026-12-10"}], "revoked": ["S13-signoff-2026-12-10"]}
comparison base=4499aa6f0cb1b8f15847295e998d1f7ce03073a2 head=2acf03954ad1231f28419411e9360ef2da2b81c3
diagnostics: 56
  22 ASSERTION_CHANGE
   5 PROTECTED_CHANGE
  29 TEST_CHANGE
exit=1
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S13-signoff-2026-12-10` is already there.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "b0667cd50ed748f49e064df3f4e658f2db5e6a19", "manifest_sha256": "48a9359b92fd95afa2f3908e19a930051e6d55df8d4948a5f66855c63d8cf0f2", "decision_id": "S13-signoff-2026-12-10"}
```

- To revoke: add `"S13-signoff-2026-12-10"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show b0667cd50ed748f49e064df3f4e658f2db5e6a19:tools/check_approvals.json`.
  - Patch: `git diff 4499aa6f0cb1b8f15847295e998d1f7ce03073a2 2acf03954ad1231f28419411e9360ef2da2b81c3 -- <the 21 paths above>`.
- If the owner rejects `tests/test_graph_pages.py:1265`, this manifest does not apply. The line is reverted, and a new manifest is built.

## Next head

This report and its evidence folder `S13-signoff-prep-evidence/` are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `2acf039`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`. So the 21 covered files stay identical at the new head, and the approval still applies there. `check_record.py` runs after the human installs the approval.
