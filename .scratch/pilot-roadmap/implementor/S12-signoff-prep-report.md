# S12 sign-off preparation report (second time)

## Context

- Ticket: `S12-signoff-prep2`. The S12 review loop ended with only MINOR known issues (`reviews/S12-known-issues.md`). This task fixes none of them. Product code did not change.
- This report replaces the first S12 sign-off report. The first approval request is stale, because product code changed after it. This report does not use it.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved `c31674f` to `1008fe1`.
- Comparison: base `5460afeec3b5c26901d48767cdc8d208e706d04f`, head `1008fe188f1460f5c3e4c3d2451689aca3356c1d` (`integration/pilot-roadmap`).
  - The code head is `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`.
  - `git diff --quiet 4499aa6 1008fe1 -- . ':!.scratch'` exits 0, and `git diff --name-only 4499aa6 1008fe1` lists only paths under `.scratch/pilot-roadmap/`. The product files are identical.
  - The manifest built against `4499aa6` is byte-identical to the manifest built against `1008fe1`.
- Procedure: docs/development.md, "Human approval channel". The model is `approval/S17-signoff-2026-12-07` and `S17-signoff-prep-report.md`.
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
  - IMPLEM-010: the worktree, its branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
  - IMPLEM-022: the manifest paths and rules come from the guard output, not from a hand-written list. I checked the hashes and modes a second time with an independent command (`git show <rev>:<path> | shasum -a 256` and `git ls-tree`). All 19 entries agree.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base 5460afeec3b5c26901d48767cdc8d208e706d04f --head 1008fe188f1460f5c3e4c3d2451689aca3356c1d` gave exit 1 with 253 diagnostics and no other line. The full output is `S12-signoff-prep2-evidence/guard-head.log`.

- 5 PROTECTED_CHANGE, 49 TEST_CHANGE and 199 ASSERTION_CHANGE. These are the same counts as the S12-parity2 record at `4499aa6f0cb1`.
- There is no diagnostic of another rule. All paths are the 5 AGENTS.md files and the 14 approved test files.

## Approval commit

- Branch: `approval/S12-signoff-2026-12-09` (local only, not pushed). The branch did not exist before.
- Commit: `b0b71d248534defe910af49b02da147cd6fafbb0`, `approval(S12): request exact protected-path and approved test-change sign-off`.
- Parent: `1008fe188f1460f5c3e4c3d2451689aca3356c1d`.
  - The commit adds one file only: `tools/check_approvals.json` (mode `100644`). The file is absent at the parent and at the base (`git diff --name-status` gives `A tools/check_approvals.json` only).
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree 1008fe1` into a temporary index file (`GIT_INDEX_FILE` in the scratchpad).
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p 1008fe1`.
  6. `git update-ref refs/heads/approval/S12-signoff-2026-12-09 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `b0b71d248534defe910af49b02da147cd6fafbb0`. A copy is `S12-signoff-prep2-evidence/check_approvals.json`.
- SHA-256 of the blob bytes (lowercase): `060329fccd4f29e4f8419f075e36876b2946e887005f2ab8d96b022102fb10ec`. I checked it again with `git cat-file blob b0b71d2:tools/check_approvals.json | shasum -a 256`, and `cmp` shows that the blob is byte-identical to the built file.
- Schema: `schema_version: 1`, with one approval: `ticket: "S12"`, `base_sha: "5460afeec3b5c26901d48767cdc8d208e706d04f"` and 19 path entries, with no wildcards.
- Source of paths and rules: the guard log. Source of hashes and modes: the Git objects of the base and of `1008fe1` (`git ls-tree`, `git cat-file blob`). The script is `S12-signoff-prep2-evidence/build_manifest.py`: `python3 build_manifest.py . <base> <head> guard-head.log <out>`. The script stops if a log line has another rule or if the totals are not 5, 49 and 199.
- All 19 paths exist on both sides as regular files (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

The counts are the guard diagnostics for each path. The manifest lists the rules of each path; it has no counts.

| Path | Rules (count) | Mode before / after | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|
| `src/smi_campaigns/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `2e78e8ebad3473c0d396446db807fb03119991f0da10e55b13d8fc1486633e93` | `e1f09c5a48badee5c8fa8b15da9b5dbf6e566f7f9e2a06720a6c6a387e666f97` |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `962279c7b767967ad4b6d412448b6e2587295c6726dc7b6ffcd2d910103b6ee9` | `66ada680f404f858fc726b088304e297e20d6af813fa68c93cb84478c63d578a` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `20f87f1fc9ceee58b70db5de5bca95d34d5ba44f386b82a19d505a6b7abfa6c9` | `38b75009acdedb7e5a45a484c710c7340f83e22fef0718529673af578eca1ae2` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `9fa6a087b335a543851e4921f90dc89b40d54487f992039bcd97d76dbda3a38c` | `1ce7640a5a5d54fa70950317e72e3288b1b4d44fe8d754190e7b5bda721fa2f3` |
| `src/smi_tasks/campaigns/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 / 100644 | `f80143db02376895da6f36194982fc2c90747b1bfc17300078eeebc16089b2aa` | `93414c54323d52ad123bd9b0fdbf23e649f3dfcd49f359f4983d15b3834a0822` |
| `tests/client/http-integration.mjs` | TEST_CHANGE (1) | 100644 / 100644 | `ed7458f835481306e65165068118bb8885c0ced29a47c3ddda7aab4b387eb666` | `33e49dd901d51151eaf598c7c2147bf25b7845e8dfb55864afd5209f625ca503` |
| `tests/client/workspace.test.mjs` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 / 100644 | `4dd8f54264080b001c0105f191de560628aadf960f8ae38e9be248bf7b877ee8` | `a34455da35c82d2762c050ead9e1ced16623e1cc3fe8630fa75f6de5ffbeac7d` |
| `tests/test_campaign_coverage.py` | ASSERTION_CHANGE (16), TEST_CHANGE (3) | 100644 / 100644 | `42bfba8f87a8ae12112ff88f5c94304ff826114eaa975ae186ad3fed37d896e3` | `bbb5da769e49df87f49c5078ab767983edef48901b8728716020115867809760` |
| `tests/test_campaign_regeneration.py` | ASSERTION_CHANGE (32), TEST_CHANGE (5) | 100644 / 100644 | `27867b0af945f2de981eeec93325ca900bc1f9af0e44943f7cfa408642aef1f6` | `0235946c8bf0fc1af61533df2a9a2fe6502fab10e0ab738813fe0db9c4e32ed8` |
| `tests/test_criteria_interpretation.py` | ASSERTION_CHANGE (18), TEST_CHANGE (2) | 100644 / 100644 | `21a6ca2bf534e3d8942e722655abefea8a9c13e5d775aab4dfe3c611d0085166` | `f046b0bc222716ad41e30f6c0366a2860f1a0c4e183f7488a72234b0b186f48c` |
| `tests/test_current_comparisons.py` | ASSERTION_CHANGE (17), TEST_CHANGE (3) | 100644 / 100644 | `ab57fb56db355aa37042cd5a5850ab6bd7658405e17ed506e43a231951758531` | `9cd2af0a0a8baf267c2be742a102eeabbba52cd36179976b2347f5d5bf56c174` |
| `tests/test_monitoring_planning.py` | ASSERTION_CHANGE (2), TEST_CHANGE (3) | 100644 / 100644 | `01cc7360cb5f16287cb597e8245d22db51d8f95efe1010c38ee0672c7afe0cbd` | `b27430d9dbdea4a4de18c4737b3c895ba05333610588c5296a3a84d5f5fa7ff9` |
| `tests/test_operator_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 / 100644 | `b6846f634a21101e56ffd0e4d5e52f610aed839496d6f12152f314e20e2c3fe5` | `32291fc49564e88ccad36d5105eda24e7bf2f16f93d835fa2090d5416ecf6539` |
| `tests/test_pilot_configuration.py` | ASSERTION_CHANGE (4), TEST_CHANGE (2) | 100644 / 100644 | `33b2f5e5bcbf154efe3dbc8cf5f3e052a7013a2fddf123eca245abebe46b61a2` | `f29fe39938c11ac1fe332b8db98a379bfd802ebb52001ca9bb319746e48a52ba` |
| `tests/test_ranked_recommendations.py` | ASSERTION_CHANGE (15), TEST_CHANGE (2) | 100644 / 100644 | `493b99c19a31d01df4354e39e2d6118fb503b40482676a1d3e630b7ec386bb40` | `fe2cfdde0a75c456a7137923a427f1e878c62ecae65a5e263f99fb18d0faf5c3` |
| `tests/test_recommendations.py` | ASSERTION_CHANGE (13), TEST_CHANGE (2) | 100644 / 100644 | `b57732ab06f6afe9992e0461ec679f14605ce412abd82781648fe13f9f13179e` | `085a4853b18db4bf9f01bcf1954d5d1e2d699621aad82ad9d5848936b31ae9bc` |
| `tests/test_review.py` | ASSERTION_CHANGE (53), TEST_CHANGE (17) | 100644 / 100644 | `5a0df09cc4e6a5b93d310826b996b813200ee991ced450a0a19ef35d42c63359` | `37db39def923c5e24cce71e6191d436d1654dbffb1c12ecffbd90719d2f6fdc3` |
| `tests/test_shortlist_curation.py` | ASSERTION_CHANGE (23), TEST_CHANGE (4) | 100644 / 100644 | `6eeadfb133dff8fabdfb666b2cab04df267e232fd7e434683cc93300c54b4993` | `38fa9cc7c9f5b2d84849881641f6a8e13f60580fea8a6e7400b04bf7dcce6c16` |
| `tests/test_workspace_http.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 / 100644 | `938a4de43134e5d7724fe1aad2997a92bea954916c6bf1c1720920e72e5de505` | `d4cf5b5d9fdcbdc9c7015efb17d1055f28fe0957cb8acb774779361e1ec9c1d8` |
| **Total** | 5 PROTECTED_CHANGE, 49 TEST_CHANGE, 199 ASSERTION_CHANGE | | | |

## What each file change does

The 5 AGENTS.md files (21 lines added, 13 removed in total), one line each:

- `src/smi_campaigns/AGENTS.md`: adds the S12 source-free history reads of `reads.py` (`read_brief`, `brief_page`, `shortlist_page` and others) that the decision routes use.
- `src/smi_review/AGENTS.md`: describes the S12 decision routes, R1 to R8 commands and R9 to R19 reads, with the R18 catalog choices, and the retired HTML forms.
- `src/smi_review/api/AGENTS.md`: the production command routes are now the locale command and the S12 decision commands R1 to R8; `ApiFault` has an optional `detail` (`reason`, `expected_head`, `current_head`).
- `src/smi_review/static/client/AGENTS.md`: adds the S12 decision screen modules (`decisions.mjs`, `decision-ui.mjs`, `decision-text.mjs`, `decision-briefs.mjs` and others), and names S12 as a consumer.
- `src/smi_tasks/campaigns/AGENTS.md`: adds the S12 public route ports (`recommend_with_disposition` saves first, then admits, and gives the disposition).

Each test file change, in one line:

- `tests/client/http-integration.mjs`: the loopback HTTP proof opens `/knowledge/questions` and its `question` and `text` fields, not the retired `/campaigns/new` form.
- `tests/client/workspace.test.mjs`: the detail links go to `/?view=edit-brief` and the decision screen of the current brief, not to `/campaigns/<id>` or `/campaigns/<id>/edit`. A new test checks the translation-pending note beside the original source link in the inspector.
- `tests/test_campaign_coverage.py`: the empty, cost-refused and unconfigured recommendation journeys use the JSON command and read routes, not the HTML form and page. Forged keys are refused in the payload and at the envelope top level.
- `tests/test_campaign_regeneration.py`: the regeneration journeys use `/regeneration-offers/<id>` and `/accept` with the four envelope keys, not `/inbox/<id>/regenerate`. The interrupted action is read through `/regenerations/<request_id>`.
- `tests/test_criteria_interpretation.py`: interpretation is requested and read through the JSON routes. The explicit comparison still uses the HTML form, now on `/campaigns/<id>/dataset-comparison`.
- `tests/test_current_comparisons.py`: the current comparison is prepared through `/campaigns/<id>/comparisons` and read as JSON. The provenance check reads the inspector route.
- `tests/test_monitoring_planning.py`: the confirmed shortlist that planning needs is saved through the owner as a draft and confirmed through HTTP R6, not through the retired shortlist form.
- `tests/test_operator_commands.py`: the shipped-server journey requests interpretation and ranked recommendation through the JSON routes with a CSRF header.
- `tests/test_pilot_configuration.py`: the same change as `test_operator_commands.py`. The new-default-catalog check reads `/investigations/new` and R18 `/api/v1/brief-options`, not `/campaigns/new`.
- `tests/test_ranked_recommendations.py`: ranked recommendation goes through `/campaigns/<id>/recommendations` with `method: ranked`. The campaign screen check reads R19.
- `tests/test_recommendations.py`: deterministic recommendation goes through the JSON command. The saved shortlist is read as JSON.
- `tests/test_review.py`: the shared helpers create briefs through R1 and confirm shortlists through R6 with JSON. The browser-form journeys, rejection, stale-save, withdrawal, escaping, setup guidance and structured-profile tests use the JSON routes and the client screen.
- `tests/test_shortlist_curation.py`: curation uses R6 `/shortlists/<id>/curations` with loopback HTTP. Forged keys are refused in the payload and at the envelope top level.
- `tests/test_workspace_http.py`: the retired legacy pages `/campaigns/<id>`, `/comparisons/<id>` and `/campaigns/new` now return 404, and `/campaigns/<id>/dataset-comparison` stays 200.

## Differences from the base assertions

The Validator checked at `4499aa6` that no base assertion was removed or made weaker. I read the 14 test diffs again at `1008fe1`; they are identical to `4499aa6`. I found no assertion that was removed without a replacement. These assertions now check a different thing. I list them so that the human can decide:

1. Retry context in an error page. The base read the re-rendered HTML form after a 409 or 422 and checked that it kept the request ID, the expected versions and the typed values. The JSON routes return no form. The tests now check the error reason and `expected_head` / `current_head` (and, in `test_review.py`, the echoed `request_id`). Places: the stale-form tests in `test_recommendations.py`, `test_current_comparisons.py`, `test_ranked_recommendations.py`, `test_criteria_interpretation.py` and `test_campaign_regeneration.py` (also the unavailable-offer test); `test_shortlist_curation.py` (withdrawn support, invalid order, stale save, display denial); `test_review.py` (invalid brief `KEEP_THIS_EDIT`, stale save `PRESERVE_CONFLICT_EDIT`, structured-profile stale revision). The client keeps these values now. Client tests check this, for example `e60 … a stale-head 409 with request ID and selection kept`, `ac13 curation: … a 409 keeps the selection and shows the heads` and `s12-parity offer view: a 409 keeps the request ID` in `tests/client/decisions.test.mjs`. These are element-stub tests, not server tests.
2. HTML escaping. The base checked that the server page held `&lt;script&gt;` and not `<script>`. The JSON reads now return the raw text, and the tests check the exact raw value. `test_review.py` also checks `Content-Type: application/json` and `X-Content-Type-Options: nosniff`. The client renders this text. Places: `test_recommendations.py`, `test_current_comparisons.py`, `test_ranked_recommendations.py`, `test_criteria_interpretation.py`, `test_campaign_regeneration.py` (offer), `test_shortlist_curation.py` (successor), `test_review.py` (escaped data).
3. Draft saves through the owner. No route saves a draft (AC15). So the draft save and its idempotent retry are owner calls (`curate` or `save_shortlist`), not HTTP. Places: `test_shortlist_curation.py` (successor form, membership-only retry after withdrawal), `test_review.py` (browser journey, retry and stale save, confirmation, withdrawal) and the helper in `test_monitoring_planning.py`.
4. Changed status codes and reasons. Invalid input is 400 `invalid_request`, not 422 `invalid_form`. A bad CSRF token is 403, not 422. The unavailable regeneration accept is 409, not 422. The accepted set of the forged-write test is `{400, 403, 415}`, not `{403, 415, 422}`. The invalid-order case in `test_shortlist_curation.py` now names one account two times and expects `duplicate_selected_account`, not `invalid_selection_order`, because R6 orders by list position.
5. Retired pages. `test_workspace_http.py` expects 404, not 200, for `/campaigns/<id>`, `/comparisons/<id>` and `/campaigns/new`.

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch and the base were fetched into it, and `1008fe1` was checked out detached.
  - Its own git-common-dir is `<scratchpad>/s12sp2/synth/.git`, not the real one. The script refuses to continue unless the clone's git-common-dir is different from the real one and is inside the scratch directory. The `h1-trust/` directory existed in that clone only, and the script deleted the clone afterwards.
- Script: `S12-signoff-prep2-evidence/synthetic_verify.sh <worktree> <scratch-dir>`. It runs, from the worktree root, three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 5460afeec3b5c26901d48767cdc8d208e706d04f --head 1008fe188f1460f5c3e4c3d2451689aca3356c1d`.
- Results (full output: `S12-signoff-prep2-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | 253: 5 PROTECTED_CHANGE, 49 TEST_CHANGE, 199 ASSERTION_CHANGE |
| 2 | the S12 entry, `revoked: []` | 0 | none |
| 3 | the S12 entry, `revoked: ["S12-signoff-2026-12-09"]` | 1 | the same 253 |

Output:

```text
synthetic git-common-dir: <scratchpad>/s12sp2/synth/.git
== case 1: synthetic context absent (no S12 approval)
ls: <scratchpad>/s12sp2/synth/.git/h1-trust: No such file or directory
comparison base=5460afeec3b5c26901d48767cdc8d208e706d04f head=1008fe188f1460f5c3e4c3d2451689aca3356c1d
diagnostics: 253
 199 ASSERTION_CHANGE
   5 PROTECTED_CHANGE
  49 TEST_CHANGE
exit=1
== case 2: synthetic context with the S12 approval
{"schema_version": 1, "approvals": [{"approval_commit": "b0b71d248534defe910af49b02da147cd6fafbb0", "manifest_sha256": "060329fccd4f29e4f8419f075e36876b2946e887005f2ab8d96b022102fb10ec", "decision_id": "S12-signoff-2026-12-09"}], "revoked": []}
comparison base=5460afeec3b5c26901d48767cdc8d208e706d04f head=1008fe188f1460f5c3e4c3d2451689aca3356c1d
diagnostics: 0
exit=0
== case 3: synthetic context with the S12 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "b0b71d248534defe910af49b02da147cd6fafbb0", "manifest_sha256": "060329fccd4f29e4f8419f075e36876b2946e887005f2ab8d96b022102fb10ec", "decision_id": "S12-signoff-2026-12-09"}], "revoked": ["S12-signoff-2026-12-09"]}
comparison base=5460afeec3b5c26901d48767cdc8d208e706d04f head=1008fe188f1460f5c3e4c3d2451689aca3356c1d
diagnostics: 253
 199 ASSERTION_CHANGE
   5 PROTECTED_CHANGE
  49 TEST_CHANGE
exit=1
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit must be in that repository's object store. The managed worktree shares this git-common-dir, so the local branch `approval/S12-signoff-2026-12-09` is already there.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "b0b71d248534defe910af49b02da147cd6fafbb0", "manifest_sha256": "060329fccd4f29e4f8419f075e36876b2946e887005f2ab8d96b022102fb10ec", "decision_id": "S12-signoff-2026-12-09"}
```

- To revoke: add `"S12-signoff-2026-12-09"` to `revoked`.
- Before granting, review the manifest and the patch it binds:
  - Manifest: `git show b0b71d248534defe910af49b02da147cd6fafbb0:tools/check_approvals.json`.
  - Patch: `git diff 5460afeec3b5c26901d48767cdc8d208e706d04f 1008fe188f1460f5c3e4c3d2451689aca3356c1d -- <the 19 paths above>`.

## Next head

This report and its evidence folder `S12-signoff-prep2-evidence/` are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `1008fe1`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`. So the 19 covered files stay identical at the new head, and the approval still applies there. `check_record.py` runs after the human installs the approval.
