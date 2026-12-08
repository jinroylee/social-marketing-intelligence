# S12 sign-off preparation report

## Context

- Ticket: `S12-signoff-prep`. The S12 review loop ended with only MINOR known issues (`reviews/S12-known-issues.md` in the control checkout). This task fixes none of them, and product code is unchanged.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved the branch to `c641938bff68678c1d384c9eded85165e25b55da`.
- Comparison:
  - Base: `5460afeec3b5c26901d48767cdc8d208e706d04f`.
  - Head: `c641938bff68678c1d384c9eded85165e25b55da` (`integration/pilot-roadmap`).
  - Code head: `47ed05442ffe` (S12-r3fix). `git diff --quiet 47ed054 c641938 -- src tests tools docs` exits 0, so the product files are identical.
  - The manifest built against `47ed054` is byte-identical to the one built against `c641938`.
- Procedure: `docs/development.md`, "Human approval channel". The precedent is `approval/S17-signoff-2026-12-07` (`e08b840`) and `S17-signoff-prep-report.md`. The scripts are copies of the S17 scripts with the S12 values.
- Lessons applied:
  - IMPLEM-007: the real guard command ran with no stubs, once at the head and three times against a synthetic clone.
  - IMPLEM-010: the worktree branch and the real trust store did not change. I made the approval commit with plumbing and a temporary index file in the session scratchpad.
  - IMPLEM-022: the manifest hashes were checked a second time with `git show <rev>:<path> | shasum -a 256`, and all 38 values agree.
  - IMPLEM-017: two independent read-only reviews audited each changed test file. They are summarized below.
- What I did not do:
  - I did not open, create or write the real `<git-common-dir>/h1-trust/`.
  - I ran no `check_record.py` and no database test.
  - I approved nothing.
  - I fixed no finding.

## Guard at the current head

`uv run --locked python tools/check_test_integrity.py --base 5460afeec3b5c26901d48767cdc8d208e706d04f --head c641938bff68678c1d384c9eded85165e25b55da` gave exit 1 with 252 diagnostics:

- 5 PROTECTED_CHANGE;
- 48 TEST_CHANGE;
- 199 ASSERTION_CHANGE.

Each diagnostic is in a path listed below. No diagnostic has another rule or path. The full output is `S12-signoff-prep-evidence/guard-at-head.log`. The counts are the same as in the S12-r3fix record of `47ed05442ffe`.

## Approval commit

- Branch: `approval/S12-signoff-2026-12-08` (local only, not pushed).
- Commit: `1f5889f287b9903ea826d3d82b73d2ca54461c8d`, `approval(S12): request exact protected-path and test-change sign-off`.
- Parent: `c641938bff68678c1d384c9eded85165e25b55da`.
  - The commit adds one file only: `tools/check_approvals.json`. `git diff --name-status` gives `A tools/check_approvals.json` only.
  - There is no self-hash cycle, because the integration branch does not contain this commit.
- How it was made:
  1. `git read-tree c641938` into a temporary `GIT_INDEX_FILE` in the scratchpad.
  2. `git hash-object -w` for the manifest.
  3. `git update-index --add --cacheinfo 100644,<oid>,tools/check_approvals.json`.
  4. `git write-tree`.
  5. `git commit-tree -p c641938`.
  6. `git update-ref refs/heads/approval/S12-signoff-2026-12-08 <commit> ""` (create only).

  The worktree branch stayed `integration/pilot-roadmap`. I used no `git worktree add`.

## Manifest

- Path: `tools/check_approvals.json` in commit `1f5889f287b9903ea826d3d82b73d2ca54461c8d`.
- SHA-256 of the blob bytes (lowercase): `ad0321fa5d5b60751018dbbfe19803be50e3d053fdb7c665e0edd50f8b13ce3b`. `git cat-file blob 1f5889f:tools/check_approvals.json | shasum -a 256` gives the same value.
- Content: `schema_version: 1`, with one approval: `ticket: "S12"`, `base_sha: "5460afeec3b5c26901d48767cdc8d208e706d04f"` and 19 path entries, with no wildcards.
  - 32 (path, rule) pairs in total: 5 PROTECTED_CHANGE, 14 TEST_CHANGE and 13 ASSERTION_CHANGE.
  - The rule lists are the set of rules that the guard reports for each path.
- Hashes and modes come from the Git objects of the base and of `c641938` (`git ls-tree`, `git cat-file blob`).
  - The script is `S12-signoff-prep-evidence/build_manifest.py <repo> <base> <head> <guard-log> <out>`. It takes the (path, rule) pairs from the guard log, and it refuses any rule other than the three.
  - Every path exists on both sides as a regular file (`100644`), so no side is null. There are no symlinks, renames or deletions.

## Covered paths

The count after each rule is the number of guard diagnostics. The manifest lists rules, not counts.

| Path | Rules (diagnostic count) | Mode | Before SHA-256 | After SHA-256 |
|---|---|---|---|---|
| `src/smi_campaigns/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 → 100644 | `2e78e8ebad3473c0d396446db807fb03119991f0da10e55b13d8fc1486633e93` | `2160321b772207fa660ef7f1b1d40f989420e9d2058b4f3cbd38973d2e5f55a7` |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 → 100644 | `962279c7b767967ad4b6d412448b6e2587295c6726dc7b6ffcd2d910103b6ee9` | `a81afe66e3641eb98f9ea5f7b21bab24d6c3e95be1932fe984425cd53cb29033` |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 → 100644 | `20f87f1fc9ceee58b70db5de5bca95d34d5ba44f386b82a19d505a6b7abfa6c9` | `dad209808967671b796f0780fa0307db258724c7f54ffc5f8ed740e378c5473d` |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 → 100644 | `9fa6a087b335a543851e4921f90dc89b40d54487f992039bcd97d76dbda3a38c` | `dea7ae4f4f12f1f8465e27c5073183cbdcf39fc01e53171b5576eaeab23c3078` |
| `src/smi_tasks/campaigns/AGENTS.md` | PROTECTED_CHANGE (1) | 100644 → 100644 | `f80143db02376895da6f36194982fc2c90747b1bfc17300078eeebc16089b2aa` | `93414c54323d52ad123bd9b0fdbf23e649f3dfcd49f359f4983d15b3834a0822` |
| `tests/client/http-integration.mjs` | TEST_CHANGE (1) | 100644 → 100644 | `ed7458f835481306e65165068118bb8885c0ced29a47c3ddda7aab4b387eb666` | `33e49dd901d51151eaf598c7c2147bf25b7845e8dfb55864afd5209f625ca503` |
| `tests/client/workspace.test.mjs` | ASSERTION_CHANGE (3), TEST_CHANGE (2) | 100644 → 100644 | `4dd8f54264080b001c0105f191de560628aadf960f8ae38e9be248bf7b877ee8` | `3ee991a5da7ad9e59db04ba929f54aee038a247570fcc8cdebc64dc414545093` |
| `tests/test_campaign_coverage.py` | ASSERTION_CHANGE (16), TEST_CHANGE (3) | 100644 → 100644 | `42bfba8f87a8ae12112ff88f5c94304ff826114eaa975ae186ad3fed37d896e3` | `afd6c0b6d99903f38842fe7d1ef0f1c9ed00b93782930a01ef3d728c4bc8d6aa` |
| `tests/test_campaign_regeneration.py` | ASSERTION_CHANGE (32), TEST_CHANGE (5) | 100644 → 100644 | `27867b0af945f2de981eeec93325ca900bc1f9af0e44943f7cfa408642aef1f6` | `eb9b02b256bede1593c6a4d84587685b4f1e5f76d8b5ed9c6d0d6c6d14c9f319` |
| `tests/test_criteria_interpretation.py` | ASSERTION_CHANGE (18), TEST_CHANGE (2) | 100644 → 100644 | `21a6ca2bf534e3d8942e722655abefea8a9c13e5d775aab4dfe3c611d0085166` | `153341ff488f0c8514f3dcd5980444e8d38937d46b6f2ea624f892dc87632eb6` |
| `tests/test_current_comparisons.py` | ASSERTION_CHANGE (17), TEST_CHANGE (3) | 100644 → 100644 | `ab57fb56db355aa37042cd5a5850ab6bd7658405e17ed506e43a231951758531` | `c4a2309b9544acfbe4d854c88789d9086f07029562cce6dd268de65de9886f1a` |
| `tests/test_monitoring_planning.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 → 100644 | `01cc7360cb5f16287cb597e8245d22db51d8f95efe1010c38ee0672c7afe0cbd` | `9baa03e1d9a7a86d7ab9d4df3cdd69935d5ff03213aed620c8517f5278569134` |
| `tests/test_operator_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) | 100644 → 100644 | `b6846f634a21101e56ffd0e4d5e52f610aed839496d6f12152f314e20e2c3fe5` | `71b1c6ccbe77884f8922c76d19e13964efe3d9345533ecd173c4e99545c51301` |
| `tests/test_pilot_configuration.py` | ASSERTION_CHANGE (4), TEST_CHANGE (2) | 100644 → 100644 | `33b2f5e5bcbf154efe3dbc8cf5f3e052a7013a2fddf123eca245abebe46b61a2` | `bf34c6f8ea2a44db59fbc8673bacacaeda912e0b2028c35cf032d5a1e2ae8692` |
| `tests/test_ranked_recommendations.py` | ASSERTION_CHANGE (15), TEST_CHANGE (2) | 100644 → 100644 | `493b99c19a31d01df4354e39e2d6118fb503b40482676a1d3e630b7ec386bb40` | `73a9846d309c2bf509f52d6dc0f332530afc2abc82f9c64d76bc0c4e6c05821f` |
| `tests/test_recommendations.py` | ASSERTION_CHANGE (13), TEST_CHANGE (2) | 100644 → 100644 | `b57732ab06f6afe9992e0461ec679f14605ce412abd82781648fe13f9f13179e` | `d2ca86714522e9c8a5ff247ecd1fba913cefe1924d223dadae024e93099d59d4` |
| `tests/test_review.py` | ASSERTION_CHANGE (52), TEST_CHANGE (17) | 100644 → 100644 | `5a0df09cc4e6a5b93d310826b996b813200ee991ced450a0a19ef35d42c63359` | `a661e18be7f0433373c88893f7f868ee26239838599d6e9c216d0c9e7ee1f175` |
| `tests/test_shortlist_curation.py` | ASSERTION_CHANGE (23), TEST_CHANGE (4) | 100644 → 100644 | `6eeadfb133dff8fabdfb666b2cab04df267e232fd7e434683cc93300c54b4993` | `db7a8b9099caa9e1a4ba5f7811a3203dc4ad73616a0468f6fcc6fd5e3701fa0a` |
| `tests/test_workspace_http.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) | 100644 → 100644 | `938a4de43134e5d7724fe1aad2997a92bea954916c6bf1c1720920e72e5de505` | `d4cf5b5d9fdcbdc9c7015efb17d1055f28fe0957cb8acb774779361e1ec9c1d8` |

The 5 AGENTS.md files are documentation edits of S12 (reply budget, routes, client screens, campaign reads, campaign tasks). The 14 test files are inside the owner approval S12-Q11 (`answers/OWNER-2026-12-07-s12-q11.md`, "the 15 existing test files that call the routes S12 retires"). `tests/test_decisions_governed.py` and `tests/test_decisions_governed_bounds.py` are new in S12, so the guard does not report them.

## Test file changes

Two independent read-only reviews read the full diff of each file (`git diff 5460afe c641938 -- <file>`). I checked two of their claims myself (the `test_review.py` items marked "checked"). Each line says what changed. Then it names each assertion that was removed with no equivalent, or that is weaker at the head. "Not applicable to JSON" means a check that applied only to the HTML form page (HTML escaping, a redirect `Location`, a re-rendered form that kept the user input). The head replaces these with a raw-value equality or an `error.expected_head`/`current_head` check.

1. `tests/test_review.py` (+49/−52 assert lines). The campaign form, brief, comparison and shortlist HTML calls became R1/R2, R9/R10, R13/R14 and R6. A human draft or first save became a direct `app.campaigns.save_shortlist` call, because no JSON route saves a draft.
   - Removed:
     - `start`: the `GET /campaigns/new` 200 (the page is retired).
     - `test_browser_forms_…`: "Translation pending" and "Open original source" (R13 has no such field).
     - The same test: the draft-save 303.
     - `test_structured_profile…`: the `original_input` form-field check.
     - `test_missing_setup…`: the "Offline sample setup" guidance text (now `catalog_count == 0`).
   - Weaker:
     - `test_http_retry_and_stale_save…`: the concurrent idempotent retry is checked on store calls, not over HTTP.
     - `test_confirmation_requires…`: the brief conflict is checked as a store exception, not as an HTTP 409.
     - `test_confirmation_requires…` (checked): the acknowledgement check sends to `/shortlists/{uuid4()}/curations`, a shortlist that does not exist. It tests only the parser.
     - `test_http_rejections_offer_trusted_recovery_navigation` (checked): the rejection matrix now posts to `/knowledge/questions`, but the "nothing saved" check still reads `list_campaigns`, which that route never writes. The check is now empty.
   - Outside a retired-route call: the same test now asserts on the non-retired `/knowledge/questions` page and on the `href="/?view=new-brief"` link.
   - Not applicable to JSON: 3 escaping checks and 4 re-rendered-form checks.
2. `tests/test_shortlist_curation.py` (+19/−25). The `GET /comparisons/{id}?shortlist_id=` and `POST /comparisons/{id}/shortlists` calls became R14 and R6. Draft saves became the store helper `curate()`.
   - Removed:
     - `test_curation_form_rejects…`: `invalid_selection_order` (R6 has no position field, and no other order check was added).
     - `test_http_successor_form…`: the draft 303.
     - `test_withdrawn_support…`: the retry 303. The "retry never rebuilds reasons" behaviour is no longer tested through a route.
   - Weaker:
     - The idempotent successor retry is checked on the store, not over HTTP.
     - The forged keys are put only in `payload`, not in the top-level envelope.
   - Not applicable to JSON: 1 escaping check and 5 re-rendered-form checks.
3. `tests/test_campaign_regeneration.py` (+33/−35). `/inbox/{id}/regenerate`, `GET /campaigns/{id}` and the recommendation form became R15, R8 accept, R16, R14, R9/R12 and one store read.
   - Removed:
     - `test_http_restart_journey…`: the `saved_path.startswith('/shortlists/')` check.
     - `test_http_recovers_exact_interrupted…`: `expected_shortlist_version == 1`. R16 returns `body`, but no assertion reads it.
     - `test_unavailable_publication…`: the check that the publication reference is not shown is not kept on the offer JSON. The secret, `creator-1` and `synthetic://` checks stay.
     - UI text: "Reload current context for a new request".
   - Weaker:
     - `test_stale_http_action…`: `fresh['request_id'] != fields['request_id']` is always true now, because the client makes a new UUID.
     - `test_offer_shows_current_human_needs…`: the model provenance is checked on a store read, not on the offer route.
   - Outside a retired-route call: on the non-retired `/inbox` page, `action in page` became the `/?view=offer&amp;offer=<id>` link check.
   - Not applicable to JSON: 1 escaping check and 2 re-rendered-form checks.
4. `tests/test_current_comparisons.py` (+12/−17). `GET /campaigns/{id}`, `POST /campaigns/{id}/current-comparisons` and `GET /comparisons/{id}` became R4, R13 and the S10 inspector read.
   - Removed:
     - `test_http_prepares_current_support…`: "Compare current knowledge".
     - The same test: "Actual retrieved support manifest" (now `candidate_inspections == 1`, a different fact).
   - Weaker:
     - "seed-only" became `discovery_seed_count == 1`.
     - "not_assessed" became the input `time_window.max_age_seconds is None`.
   - Not applicable to JSON: 1 escaping check, and 3 retry-form checks that became one error-head check.
5. `tests/test_criteria_interpretation.py` (+23/−21). The interpretation form and post became R3 and the R9, R17, R12 and R13 reads. The comparison form is read from `/dataset-comparison`.
   - Weaker:
     - The model name and the "route unavailable" state are checked through owner calls, not over HTTP.
     - `test_browser_unavailable_route…` now uses the in-process `Api`, not loopback HTTP.
     - The forged-approval status changed from 422 to 400 (the API convention). It is still exact.
   - Not applicable to JSON: 1 escaping check, the redirect `Location`, and the retry-form `request_id`/`brief_id` echo.
6. `tests/test_ranked_recommendations.py` (+16/−16). The ranked form and the HTML shortlist became R5 (`method: ranked`), R14 and R9.
   - None removed or weaker. The ranking assessment is now an exact equality.
   - Not applicable to JSON: 1 escaping check and the retry-form echo of 5 keys.
7. `tests/test_recommendations.py` (+12/−13). The campaign-page form and the HTML shortlist became R5 (`method: deterministic`) and R14.
   - Removed: "Recommend and save automatically". Nothing checks that the action is offered.
   - Not applicable to JSON: 1 escaping check and the retry-form echo of 5 keys.
8. `tests/test_campaign_coverage.py` (+16/−16). The recommendation form and the HTML shortlist became R5 and R14 (`coverage_assessment`, `disposition`).
   - Weaker: `test_worker_cost_refusal…` no longer checks `cost_allowance_exhausted` on the shortlist read. The task page and the owner read still check it.
   - Other label checks became exact numeric equalities.
9. `tests/test_pilot_configuration.py` (+4/−5). `GET /campaigns/{id}` and the interpretation and ranked form posts became R3 and R5, with the CSRF token from bootstrap.
   - Removed:
     - `test_catalog_default_change…`: `'new-default-catalog' in GET /campaigns/new`. It is replaced by a check on `/investigations/new`, a page that is not retired. See "Behaviour finding" below.
     - `test_shipped_file_server…`: the retired page GET 200.
   - Weaker: one interpretation post moved from loopback HTTP to the in-process `Api`.
10. `tests/test_operator_commands.py` (+2/−3). The same migration as item 9.
    - Removed: the retired page GET 200.
    - The 303 checks became exact 200 checks.
11. `tests/test_monitoring_planning.py` (+2/−2). A setup step (the HTML shortlist save) became the owner call `save_shortlist(..., confirmed=True)`.
    - Weaker: setup only. Every planning and note assertion is unchanged.
12. `tests/test_workspace_http.py` (+3/−2).
    - The home link is now `/?view=new-brief`.
    - The three retired pages are asserted to give 404, not 200.
    - A new check asserts that `/campaigns/{id}/dataset-comparison` gives 200.
    - None weaker. The test name `…legacy_routes_stay` is now inaccurate.
13. `tests/client/workspace.test.mjs` (+3/−3). The edit link is now `/?view=edit-brief&campaign=<id>`.
    - Removed: the campaign detail link to `/campaigns/<id>` and its `campaigns.openPage` label. They became a negative check ("no retired link") and `links.length > 0`. The detail has no entry link to the comparison or recommendation screens at the head.
14. `tests/client/http-integration.mjs` (+2/−2). The host page moved from `/campaigns/new` to `/knowledge/questions`, and the probe controls changed with it.
    - None removed or weaker.

**Summary for the decision:**

- Empty checks (2): the "nothing saved" check in `test_http_rejections_offer_trusted_recovery_navigation`, and the acknowledgement check that targets a shortlist that does not exist.
- Removed with no equivalent (14 facts):
  - `invalid_selection_order`;
  - translation-pending and source-link display;
  - "Recommend and save automatically";
  - "Compare current knowledge";
  - the support-manifest text;
  - the recovered `expected_shortlist_version`;
  - the publication reference not shown on the offer;
  - the `startswith('/shortlists/')` path check;
  - the "Reload current context" text;
  - the campaign detail entry link and its label;
  - the new-campaign default catalog;
  - three draft or retry 303 statuses.
- Checks moved from HTTP to a store or in-process call (6):
  - concurrent retry and save;
  - the brief conflict 409;
  - the successor retry;
  - the model provenance on the offer;
  - the model name and route-unavailable state;
  - the monitoring setup save.
- Assertions on non-retired pages (3 files): `test_review.py` (`/knowledge/questions`), `test_campaign_regeneration.py` (`/inbox` link), `test_pilot_configuration.py` (`/investigations/new`).
- Not applicable to JSON: the HTML escaping checks and the re-rendered retry-form checks in 9 files.

## Behaviour finding (not fixed; product code unchanged)

At the base, `ReviewApp._brief_page` (`git show 5460afe:src/smi_review/app.py`, lines 167-170) filled the new-campaign form with the configured `default_catalog_id`. At the head, `default_catalog_id` is used only by `_scope_page` (`src/smi_review/app.py:115`). The client brief form starts with `catalog_id: ''` (`src/smi_review/static/client/decision-briefs.mjs:37`), and no API read exposes the default.

So a configured default catalog no longer fills the new-campaign brief. `tests/test_pilot_configuration.py::test_catalog_default_change_preserves_older_brief_and_new_form_defaults` now checks the investigation form in its place. `reviews/S12-known-issues.md` does not list this. I did not fix it, because this task changes no product code.

## Synthetic verification

- Repository:
  - A fresh `git clone --no-checkout` of the worktree into the session scratchpad.
  - The approval branch and the base were fetched into it, and `c641938` was checked out detached.
  - Its git-common-dir is `<scratchpad>/s12/synth/.git`. The script refuses to continue unless that directory is different from the real one and is inside the scratch directory.
  - `h1-trust/` existed only in that clone, and the script deleted the clone afterwards.
- Script: `S12-signoff-prep-evidence/synthetic_verify.sh <worktree> <scratch-dir>`. It runs, from the worktree root, three times: `uv run --locked python tools/check_test_integrity.py --repo <synth> --base 5460afeec3b5c26901d48767cdc8d208e706d04f --head c641938bff68678c1d384c9eded85165e25b55da`.
- Results (full output: `S12-signoff-prep-evidence/synthetic-verification.log`):

| Case | Synthetic context | Exit | Diagnostics |
|---|---|---|---|
| 1 | absent | 1 | the 252 above |
| 2 | the S12 entry, `revoked: []` | 0 | none |
| 3 | the S12 entry, `revoked: ["S12-signoff-2026-12-08"]` | 1 | the same 252 |

Case 2 output:

```text
{"schema_version": 1, "approvals": [{"approval_commit": "1f5889f287b9903ea826d3d82b73d2ca54461c8d", "manifest_sha256": "ad0321fa5d5b60751018dbbfe19803be50e3d053fdb7c665e0edd50f8b13ce3b", "decision_id": "S12-signoff-2026-12-08"}], "revoked": []}
comparison base=5460afeec3b5c26901d48767cdc8d208e706d04f head=c641938bff68678c1d384c9eded85165e25b55da
exit=0
```

## What the human installs

- Real trust store: `<git-common-dir>/h1-trust/context.json`.
  - `<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`.
  - The full path is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`.
  - I did not open it.
- The approval commit is already in that object store, because the managed worktree shares this git-common-dir.
- Add this object to `approvals`. Keep the existing entries and the `revoked` list as they are:

```json
{"approval_commit": "1f5889f287b9903ea826d3d82b73d2ca54461c8d", "manifest_sha256": "ad0321fa5d5b60751018dbbfe19803be50e3d053fdb7c665e0edd50f8b13ce3b", "decision_id": "S12-signoff-2026-12-08"}
```

- To revoke: add `"S12-signoff-2026-12-08"` to `revoked`.
- Before granting, review the manifest, the patch it binds and the test-change list above:
  - Manifest: `git show 1f5889f287b9903ea826d3d82b73d2ca54461c8d:tools/check_approvals.json`.
  - Patch: `git diff 5460afeec3b5c26901d48767cdc8d208e706d04f c641938bff68678c1d384c9eded85165e25b55da -- <the 19 paths>`.

## Next head

This report and its evidence directory are committed on `integration/pilot-roadmap` as a `chore(scratch)` commit after `c641938`. That commit changes only paths under `.scratch/pilot-roadmap/implementor/`. So the 19 covered files stay identical at the new head, and the approval still applies there. `check_record.py` runs after the human installs the approval.
