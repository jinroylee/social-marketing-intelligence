# S18 sign-off preparation report

Goal: prepare the human sign-off of the S18 protected-path changes and of the approved edits of existing tests. The product code does not change. I installed no approval. Only the human product owner writes the real trust store.

Ticket base: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`. Start: `git merge --ff-only coord/pilot-roadmap` to `fbfd67b6`.

## Commits of this ticket

| Commit | Kind | Change |
|---|---|---|
| `3b222c71` | step 0 | `test(S18): R3CHK-V1 the visible caption assertion can fail` (`tests/test_graph.py` only) |
| `96c512ee` | step 5 | `test(S18): sign-off lost checks carried on the new screen` (`tests/client/graph.test.mjs`, `tests/test_graph_screen.py`, both S18 files) |
| `6953148c` | step 1 | the approval commit on `approval/S18-signoff-2026-12-23` (parent `96c512ee`) |
| this report | step 4 | `chore(scratch)` on `integration/pilot-roadmap`, after the approval commit |

The approval commit has the final code and test head `96c512ee` as its parent. The report commit comes after it, because the report holds the SHA of the approval commit. The report commit changes only `.scratch/` files, and the guard reports none of them.

## Step 0: S18-R3CHK-V1

- Defect: P6 assigned `hidden` again to the labelled path. The base assertion `'visible caption' not in hidden` (base line 541) then read a page that never holds the caption, so it could not fail.
- Change (head lines 576 to 585):
  - New positive control before the revocation: `assert 'visible caption' in request(url, path=selected_path)[2]`.
  - `'visible caption' not in hidden` reads the selected path after the revocation again. Its text is the base text, so the guard does not report it.
  - The labelled path after the revocation goes into its own variable, `hidden_labelled`, for the two label checks.
- Proof (managed runs):
  - `implementor-20261223123928-22485`: the test passes (1 passed).
  - `implementor-20261223123941-22671`: temporary mutation, with the revocation and the `root_unavailable` line removed. The test fails at the caption line (`assert 'visible caption' not in '{"api_versi...'`). I restored the file from a copy, and `git diff` showed only the intended change.
- Guard effect: base lines 539 and 540 (`'FIRST-SOURCE-LABEL' not in hidden`, `'SECOND-SOURCE-LABEL' not in hidden`) now name `hidden_labelled`. Before this, they read the labelled path through the reused name and kept their text. The ASSERTION_CHANGE count goes from 46 to 48 for this reason.

## Approval request

- Approval commit: `6953148c16602daaeaf11c822e030e5e472d181b` on the local branch `approval/S18-signoff-2026-12-23`. It is not pushed.
  - Parent: `96c512ee269ca30e9c411966c32d8644d1369e70`. The commit adds only `tools/check_approvals.json`, so there is no self-hash cycle.
  - I made it with Git plumbing (a temporary index, `hash-object`, `update-index`, `write-tree`, `commit-tree`, `update-ref`; `make_approval.sh` in the evidence folder). The worktree branch, index and files did not change.
  - An earlier approval commit `94fd5345d1d60e23b56dd2dbc77ebd0b0d06eb64` (parent `3b222c71`, the head after step 0) held the same manifest bytes. The branch moved from it to `6953148c`. Do not use `94fd5345`.
- Manifest path: `tools/check_approvals.json` in the approval commit.
  - Evidence copy: `.scratch/pilot-roadmap/implementor/S18-signoff-prep-evidence/check_approvals.json`.
  - Lowercase SHA-256: `bcb89a4f7ec413fe59daeaba1a15a8121aeabb814d68579f546e5fcfe83e81ac`.
- Schema: `schema_version` 1, ticket `S18`, `base_sha` `6ae04fc7d86b72dc17950848e80fb9cbfa996219`, 7 exact paths, no wildcard.
  - The paths and rules come from the guard output at `96c512ee` against the base (`guard-head.log`).
  - The hashes and modes come from the Git objects of the base and of `96c512ee` (`build_manifest.py`).

| Path | Rules and guard counts | Before SHA-256 | After SHA-256 | Mode |
|---|---|---|---|---|
| `src/smi_knowledge/graph/AGENTS.md` | PROTECTED_CHANGE 1 | 768b20c50f5a… | 026f2a4fdd2a… | 100644 → 100644 |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE 1 | c157f097a8a4… | c6f07e0e87fd… | 100644 → 100644 |
| `src/smi_review/api/AGENTS.md` | PROTECTED_CHANGE 1 | 5793c8be44ef… | 1ecff1446b1a… | 100644 → 100644 |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE 1 | 32d1aae6ba47… | 626c71782939… | 100644 → 100644 |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE 2, TEST_CHANGE 1 | acfb73a4f7c1… | c9b746ffa905… | 100644 → 100644 |
| `tests/test_graph.py` | ASSERTION_CHANGE 45, TEST_CHANGE 3 | 9d069596024e… | 0ad6b19f939a… | 100644 → 100644 |
| `tests/test_graph_pages.py` | ASSERTION_CHANGE 1, TEST_CHANGE 1 | fcbd5914d578… | 9fa321a611ff… | 100644 → 100644 |

Totals: PROTECTED_CHANGE 4, TEST_CHANGE 5, ASSERTION_CHANGE 48 (57 diagnostics). The guard reports no diagnostic of another rule or path. No `CLAUDE.md` link changed since the base: `git diff --name-status` shows only the four AGENTS.md files, so the manifest covers no CLAUDE.md path. The manifest holds the full hashes.

## Trust entry for the human

`<git-common-dir>` is `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "6953148c16602daaeaf11c822e030e5e472d181b", "manifest_sha256": "bcb89a4f7ec413fe59daeaba1a15a8121aeabb814d68579f546e5fcfe83e81ac", "decision_id": "S18-signoff-2026-12-23"}
```

## Synthetic verification (no grant)

- `synthetic_verify.sh` (evidence folder) clones the worktree with `--no-checkout` into the scratchpad. The clone has its own git-common-dir. The script stops if that directory is the real one or is outside the scratchpad. It then runs `tools/check_test_integrity.py --repo <clone> --base 6ae04fc7… --head 96c512ee…` three times.
- Nothing opened, created or wrote the real `h1-trust/`. `check_record.py` did not run in this step.
- I ran it for the first approval (`synthetic-verification-first-approval.log`, head `3b222c71`: exit 1, 0, 1) and again for the final approval. Output for the final approval (`synthetic-verification.log`):

```text
synthetic git-common-dir: <scratchpad>/s18sp/synth/.git
== case 1: synthetic context absent (no S18 approval)
ls: <scratchpad>/s18sp/synth/.git/h1-trust: No such file or directory
comparison base=6ae04fc7d86b72dc17950848e80fb9cbfa996219 head=96c512ee269ca30e9c411966c32d8644d1369e70
diagnostics: 57
  48 ASSERTION_CHANGE
   4 PROTECTED_CHANGE
   5 TEST_CHANGE
exit=1
== case 2: synthetic context with the S18 approval
{"schema_version": 1, "approvals": [{"approval_commit": "6953148c16602daaeaf11c822e030e5e472d181b", "manifest_sha256": "bcb89a4f7ec413fe59daeaba1a15a8121aeabb814d68579f546e5fcfe83e81ac", "decision_id": "S18-signoff-2026-12-23"}], "revoked": []}
comparison base=6ae04fc7d86b72dc17950848e80fb9cbfa996219 head=96c512ee269ca30e9c411966c32d8644d1369e70
diagnostics: 0
exit=0
== case 3: synthetic context with the S18 decision_id revoked
{"schema_version": 1, "approvals": [{"approval_commit": "6953148c16602daaeaf11c822e030e5e472d181b", "manifest_sha256": "bcb89a4f7ec413fe59daeaba1a15a8121aeabb814d68579f546e5fcfe83e81ac", "decision_id": "S18-signoff-2026-12-23"}], "revoked": ["S18-signoff-2026-12-23"]}
comparison base=6ae04fc7d86b72dc17950848e80fb9cbfa996219 head=96c512ee269ca30e9c411966c32d8644d1369e70
diagnostics: 57
  48 ASSERTION_CHANGE
   4 PROTECTED_CHANGE
   5 TEST_CHANGE
exit=1
case 3 PROTECTED_CHANGE paths:
src/smi_knowledge/graph/AGENTS.md
src/smi_review/AGENTS.md
src/smi_review/api/AGENTS.md
src/smi_review/static/client/AGENTS.md
```

- The 4 PROTECTED_CHANGE paths of case 3 are exactly the 4 manifest paths with that rule. The case 3 diagnostics (`guard-revoked.log`) are equal line for line to case 1 (`guard-head.log`).

## Test file changes by decision

`git diff 6ae04fc7 HEAD -- tests` changes four files that exist at the base:

- `tests/client/freshness.test.mjs`: 64 lines added at the end (the S18-R2-C1 `shorten` tests), 0 lines removed. No base line changed. The guard does not report it.
- `tests/test_decisions_commands.py`, `tests/test_graph_pages.py` and `tests/test_graph.py`: the S18-Q9 lines, S18-Q10 (line 289) and the R3CHK-V1 lines of step 0. The manifest covers all three files.

### S18-Q9: `tests/test_decisions_commands.py` (e64 route list)

- Head 407 (added): `S18_ROUTES = {('POST', '/graph/searches'), ('GET', '/graph/searches/(?P<search_id>[^/]+)')}`. Count or set edit.
- Base 416 → head 417: the route count adds `+ len(S18_ROUTES)`. Count or set edit.
- Base 417 → head 418: the route set adds `| S18_ROUTES`. Count or set edit.
- No assertion is removed or weakened. The exact set equality stays.

### S18-Q9: `tests/test_graph_pages.py` (e39)

- Base 1211 `for path in ('/api/v1/graph/searches', pages_path(f1)):` (each POST is 404 `not_found`) → head 1211 to 1213: a POST to `/api/v1/graph/searches` with an empty payload is 400 `invalid_request`; the loop keeps only `pages_path(f1)` with 404 `not_found`. Route-call change and expected status and code change.
- Base 1216 `csrf = re.search(...)` (the form token of the HTML page) → head 1218 `assert status == 200 and re.search(r'<section data-graph-screen[ >]', page)`. Something else: the page is now the screen shell. The token comes from `app.csrf`.
- Base 1217 to 1218 the form POST `/knowledge/graph` is 303 with `Location: /knowledge/graph/<uuid>` → head 1219 to 1220: the same POST is 404 with no `Location`. Expected status change.
- Head 1221 (added): the search row count is unchanged after that POST.
- Removed fact: "the form POST saves a search and redirects to it". See "Lost checks" (L1).
- Inverted fact: "no API command route" (base) becomes "the API command route exists and refuses an empty payload" (head). S18 adds GC1 (AC3) by design.

### S18-Q9: `tests/test_graph.py`, journey test (base 230 to 288)

| Base | Head | Kind | Note |
|---|---|---|---|
| 231 `import re` | 231 to 232, 236 to 237, 243 | something else | imports and `texts = catalog_texts()['en']` |
| 243 '5,000 combined …' in page | 247 | text source | catalog `graph.search.budgetNote` (P14) |
| 244 'inspected window', 'continuation coverage' | 248 | text source | catalog `graph.search.rankingNote`, `graph.search.workNote` |
| 245 '100 recent publications' not in page | 249 | text source | now no EN catalog text holds it |
| 246 form csrf | 250 | route call | `/api/v1/bootstrap` token |
| 247 to 252 form POST, 303, `Location`, GET | 251 to 257 | route call, status 303 → 200 | GC1 then the PR seed page |
| — | 259 | added | JSON content type and `nosniff` |
| 254 '&lt;script&gt;graph-handle&lt;/script&gt;' in page | 260 | something else | the HTML escape becomes the JSON string; see L2 |
| 255 '<script>graph-handle</script>' not in page | 261 | something else | the raw label is now the exact node label; see L2 |
| 256 'named-graph-marketer' in page | 262 | route call | GR1 `producer.actor_id` (exact) |
| 257 selection link from the HTML | 263 | route call | `?root=<entity_id>` |
| 260 'Immediate relationships' in detail | 266 to 267 | text source | `max_hops == 1` and the `{hops}` template (P36); exact relationship list added |
| 264 escaped caption in detail | 271 | something else | the HTML escape becomes the JSON string |
| 267 to 270 forged POST, 422 | 274 to 277 | route call, status 422 → 400 `invalid_request` | |
| 271 'forged-actor' not in forged | 278 | unchanged fact | bytes check |
| 272 '&lt;img src=x&gt;' in forged | 279 `b'<img' not in forged` | expected value inverted | the base page echoed the text, the API does not; see L3 |
| 273 to 274 wrong csrf, 422 | 280 to 282 | route call, status 422 → 403 `csrf_required` | |
| 275 foreign Origin, 403 | 283 to 284 | route call | status 403 unchanged |
| 277 to 279 empty search, 303, empty text | 286 to 290 | route call, status 303 → 200, text source | catalog `graph.seed.empty` (P32) and PR `status == 'empty'` |
| 284 'Selected entity unavailable' in detail | 295 to 296 | text source | catalog `graph.inspector.unavailable` (P33) and `status == 'root_unavailable'` |
| 287 'graph-handle' not in detail | 299 to 300 | something else (P6) | reads the seed page after the revocation; the control is head 260 on the same path |

### S18-Q10: `tests/test_graph.py` line 289

| Base | Head | Kind | Note |
|---|---|---|---|
| 289 `request(url, path=selection)[0] == 404` (foreign workspace) | 302 | route call | GR1 read of the search in the foreign workspace; 404 kept; see L4 |

### S18-Q9: `tests/test_graph.py`, multi-hop test (base 483 to 545), with step 0

| Base | Head | Kind | Note |
|---|---|---|---|
| 484 `import re` | 497 to 499, 504 to 505, 508 to 517, 522 | something else | imports, `supports()` (P6), `texts` |
| 496 to 499 form POST, 303 | 524 to 528 | route call, status 303 → 200 | |
| 501 root from the HTML | 530 | route call | |
| 502 to 503 query keys `entity`, `observation_ids`, `predicates`, `bases` | 531 to 532 | route call | PR keys `root`, `observation`, `predicate`, `basis` |
| 507 'FIRST-SOURCE-LABEL' in page | 536 to 540 | something else | the label is on the labelled path (a PR membership never holds its root) |
| 508 'SECOND-SOURCE-LABEL' not in page | 541 to 543 | something else (P6) | on the labelled path, with a positive control on the unfiltered path |
| 510, 511 'Bounded traversal', 'current exploration' | 545 to 546 | text source | catalog `graph.filters.title`, `graph.filters.intro` (P18) |
| 512 `name="max_hops" value="2"` | 547 | something else | PR `traversal.max_hops == 2` |
| 513 to 514 neighbor link from the HTML | 548 | route call | |
| 517 'Back to previous selection' in neighbor | 551 to 553 | something else | asserts that the client test E119 exists (P22, browser Back) |
| 518 to 519 back link | 554 | route call | reads the selected path again |
| 520 'FIRST-SOURCE-LABEL' in back | 555 | something else | `first.id in supports(back)` |
| 521, 522 form values of max_hops and direction | 556 to 557 | something else | PR `traversal` echo |
| 523 first.id in neighbor | 558 to 560 | something else (P6) | `first.id in supports(both)` |
| 524 'SECOND-SOURCE-LABEL' not in neighbor | 561 to 562 | something else (P6) | on the `both` page, with a positive control |
| 527 status 422 | 565 | status 422 → 400 | |
| 528 'invalid_graph_traversal' in error | 566 | code change | `invalid_request` |
| 529 `name="max_hops" value="99"` in error | 567 | expected value inverted | the 400 body echoes no value; see L5 |
| 530 'FIRST-SOURCE-LABEL' in error | 568 to 569 | something else (P6) | `first.id in bad_path and first.id not in error`; see L5 |
| 532 forged `actor_id`, 422 | 571 | status 422 → 400 | |
| 534 'FIRST-SOURCE-LABEL' in selected path | 573 to 575 | something else (P6) | `supports()` on the selected path; the label on the labelled path |
| — | 576 to 577 | added (step 0) | caption positive control on the selected path |
| 538 'Selected entity unavailable' in hidden | 581 | something else | PR `status == 'root_unavailable'` |
| 539, 540 FIRST/SECOND not in hidden | 583 to 585 | something else (P6, step 0) | read the labelled path after the revocation (`hidden_labelled`), with the control at 575 |
| 545 'Selected entity unavailable' in error | 589 | code change | `invalid_request`; see L6 |

### S18-Q9: `tests/test_graph.py`, explicit multi-hop test (base 599 to 630)

| Base | Head | Kind | Note |
|---|---|---|---|
| 600 `import re` | 644 to 645, 649 to 650, 656 | something else | imports, `texts` |
| 610 to 614 form POST, root, path keys | 658 to 663 | route call | `root` key |
| 617 'Traversed relationships' in page | 666 | text source | `depth_reached == 2` and the `{hops}` template (P36) |
| 619 'basis derived', 'basis human' in page | 668 | something else | the exact basis set of the relationships |
| 623 'Traversal truncated' in truncated | 672 | text source | `traversal_coverage.truncated is True` and the catalog key `graph.branch.more` (P30) |
| 624 `&bases=observed` | 673 | route call | `&basis=observed` |
| 625 'No permitted relationships …' in empty | 674 to 675 | text source | PR `status == 'empty'`, no relationships, catalog `graph.branch.empty` (P37) |
| 628 'Selected entity unavailable' in denied | 678 | text source | PR `status == 'root_unavailable'` and catalog (P33) |

## Expected results that changed (old → new)

- POST `/knowledge/graph` (the form save): 303 with `Location` → 404 with no `Location` and no row (e39, journey, multi-hop and explicit tests).
- POST `/api/v1/graph/searches`: 404 `not_found` → 400 `invalid_request` for an empty payload (e39); 200 with `search_id` for a valid payload (journey, multi-hop, explicit).
- Forged `actor_id` in the search command: 422 → 400 `invalid_request`.
- Wrong CSRF token: 422 → 403 `csrf_required`.
- Foreign Origin: 403 → 403 (unchanged).
- Invalid traversal (`max_hops=99`): 422 `invalid_graph_traversal` → 400 `invalid_request`.
- Forged `actor_id` in the traversal query: 422 → 400.
- Invalid traversal after the revocation: 'Selected entity unavailable' on the 422 page → 400 `invalid_request`.
- The invalid-traversal response echo: the form held `max_hops` 99 and the selection label → the body holds no submitted value and no label.
- The forged search echo: the page held '&lt;img src=x&gt;' → the body holds no `<img`.
- Label and caption escaping: HTML entities → JSON strings of the raw text.
- Foreign workspace: the selection page 404 → the GR1 read 404 (S18-Q10).
- `test_e64` route count and set: + 2 S18 routes.

## Assertions that the change removed, weakened or made empty

I checked every changed line of the three files above. These base assertions no longer hold their base fact, or can no longer fail:

1. Base 254 to 255 (escape and no raw markup in the HTML page). Removed: the JSON page holds the raw label by design. Carried by L2.
2. Base 272 '&lt;img src=x&gt;' in forged. Inverted. See L3.
3. Base 289 selection 404 in a foreign workspace. Its route call now reads GR1 (S18-Q10). The PR branch read in the foreign workspace had no test. Carried by L4.
4. Base 529 `name="max_hops" value="99"` in error, and base 530 'FIRST-SOURCE-LABEL' in error. The 400 body holds neither. Carried on the screen by L5.
5. Base 531 'SECOND-SOURCE-LABEL' not in error (head 570), base 543 'FIRST-SOURCE-LABEL' not in error and base 544 'SECOND-SOURCE-LABEL' not in error (head 587 to 588). Their text is unchanged, so the guard does not report them. They are made empty: the 400 body never holds data, also if the product were wrong. Head 569 (`first.id not in error`) keeps the "no data in the 400 body" fact. The screen-side fact is L5. The "re-rendered page with no revoked label" fact is dropped (D2).
6. Base 545 'Selected entity unavailable' in error. Dropped (D3).
7. Base 1211 and 1217 to 1218 of `tests/test_graph_pages.py`. Carried by L1 and dropped in part (D1).
8. The Validator parity lines 508, 523, 524, 539, 540, 530 and 287 of `tests/test_graph.py`, and R3CHK-V1 (base 541). P6 and step 0 put each one on a page that holds the value if the product is wrong, with a positive control on the same path. The manifest covers these lines. Line 530 is item 4.

I also checked the unchanged negative lines that read a changed page. A probe (managed run, temporary file, deleted after the run) showed that each one reads a page that holds the value before the revocation:

- Head 297 to 298 `'visible caption'` and `'example.test'` not in detail: the same path holds both before the revocation (head 271; probe: `example.test` True).
- Head 679 to 680 `claim['span']['text']` and `claim['source_reference']` not in denied: the same path holds both before the revocation (probe: both True).
- Head 544 `first.id in page`: the page holds `first.id` outside the `traversal` echo (probe: True).

These lines can fail, so they are not lost.

## Lost checks (step 5)

I did not edit any existing test file except the step 0 lines. Each new test is in a file that does not exist at the base, and each has a failing-then-passing proof by a temporary mutation that I then reverted.

### Carried by new tests

- **L2** (base 254 to 255, P35). `tests/client/graph.test.mjs` `S18-SO1 P35 a label with markup is its exact text in the row and the inspector, and makes no element`. The seed label of A is `<script>graph-handle</script>`. The row name starts with that exact text. The inspector name shows it after a select. No SCRIPT element exists. Control: row B does not hold it.
  - Mutation: `entityTitle` escapes `<` as `&lt;` (graph.mjs). Result: S18-SO1 fails (`&lt;script>graph-handle&lt;/script>, Platform: test; …`), S18-SO2 passes. Reverted (`git checkout`).
- **L5** (base 529, 530 and the made-empty lines 531, 543, 544, P17). `tests/client/graph.test.mjs` `S18-SO2 P17 a refused filter keeps the typed values and the shown rows; a refused branch read names the bounds and filters`.
  - `max_hops` 99: the filter status is `graph.filters.range`, the field still holds `99`, the rows are unchanged, and no read is sent.
  - A server 400 for the branch read with an observation filter: one failed notice that ends with `graph.filters.retry`, the observation field still holds the value, and row A keeps its label.
  - Mutation 1: the filter submit clears every filter input after a range error. Result: S18-SO2 fails (`actual: ''`, `expected: '99'`).
  - Mutation 2: the P17 recovery text is always empty. Result: S18-SO2 fails at the failed notice.
  - Both reverted.
- **L4** (base 289, S18-Q10). `tests/test_graph_screen.py` `test_s18_signoff_pr_branch_read_of_a_foreign_workspace_is_404`. The own workspace serves the seed page and the branch page of the root (a positive control). In the foreign workspace, the branch read is 404 `not_found` with `data == {}` and no echo of the root.
  - Pass: managed run `implementor-20261223124857-29436` (1 passed).
  - Mutation: the PR route maps `graph_search_not_found` to 503 `unavailable` (graph_routes.py). Result: run `implementor-20261223124903-29527` fails at the status line. Reverted.
  - My first version used the `refused()` helper, which needs `error.reason`. The PR 404 of S17 has no `reason` key (the GR1 404 has `reason: null`). No contract line asks for it, and `tests/test_graph_pages.py:1151` checks only the status and the code. So I check the status and the code directly. This is not a product defect.

### Carried by existing S18 tests (no new test needed)

- **L1** (e39 base 1217 to 1218: the form POST saves a search). `tests/test_graph_screen.py` `test_e01_e04_e07_e08_gc1_saves_the_text_and_gr1_echoes_it_byte_identical` (GC1 200 `saved` with `search_id`; GR1 reads it). The 404 of the old POST: `test_gf10_post_knowledge_graph_is_404_with_a_valid_token_and_a_body_after_the_shared_checks` and `test_e120_other_paths_and_both_posts_are_404_with_no_row`.
- **L3** (base 272: the form echoed the submitted text). The screen keeps the typed input after a GC1 400: `tests/client/graph.test.mjs` `P03 AC3 a 400 with a GC1 reason keeps the inputs and shows the reason text with graph.search.retry`.
- Text-source lines (P14, P18, P30, P32, P33, P36, P37): `tests/test_graph_parity.py` `test_e85_each_kept_key_has_en_and_ko_text_and_shows_in_its_state` renders each kept key in its screen state, in EN and KO.
- P22 (base 517, Back): `tests/client/graph.test.mjs` `E119 Back and Forward apply the select value with no push`.
- P23 (base 256, the saved-by actor): GR1 `producer` (head 262) and `test_e85` (`graph.header.saved`).

### Dropped (no equal fact on the new screen)

- **D1**: `tests/test_graph_pages.py` base 1211, POST `/api/v1/graph/searches` → `assert status == 404 and json.loads(raw)['error']['code'] == 'not_found'`. S18 adds GC1 (AC3), so this route exists by design. No equal fact.
- **D2**: `tests/test_graph.py` base 543 to 544, `assert 'FIRST-SOURCE-LABEL' not in error` and `assert 'SECOND-SOURCE-LABEL' not in error` after the revocation. Base 530 also asserted `'FIRST-SOURCE-LABEL' in error`. The base 422 page showed the graph again, and these lines proved that it held no revoked label. A PR 400 holds no data (P17: "catalog text of the code plus `graph.filters.retry`; filter inputs kept"), so no re-rendered error page exists. L5 carries the screen side (rows and inputs kept). R9 (contract) and its withhold tests carry the screen side of the revocation.
- **D3**: `tests/test_graph.py` base 545, `assert 'Selected entity unavailable' in error` (an invalid traversal of a revoked root). The PR route checks the request first and gives 400 `invalid_request` (head 589). The screen shows `graph.inspector.unavailable` (P33) only for a page with the status `root_unavailable`. No equal fact.

### Known issues, not lost checks

- P3 (P30, no "partial view" note for a hop bound), P4 (P36, the inspector relationship heading names more hops than the list holds) and P5 (P50, P51, the predicate filter codes): `reviews/S18-known-issues.md`. Base 617 ('Traversed relationships') and base 623 ('Traversal truncated') touch P36 and P30. Their text-source lines are carried by `test_e85`, and the gaps stay as P3 and P4.
- The ticket names an "enforcement-guard line" (DR1 `enforcement`). No changed line of the S18 test diff names `enforcement` or DR1, so this note does not apply to S18.

## Checks

- ruff (`src tests tools`): pass. mypy `tests/test_graph.py tests/test_graph_screen.py`: no issues. Import contracts: 11 kept, 0 broken. `tools/check_docs.py`: pass. `node tools/check_client.mjs`: pass (2,387 keys, 1,089 references). Every AGENTS.md has its CLAUDE.md symlink.
- Full suite: one serial managed pytest run at `96c512ee`: 7,027 passed, 0 failed, exit 0 (8,221 s).
- Node stage at `96c512ee`: 589 tests, 589 pass, 0 fail, 0 skipped, exit 0.
- Recorder: run at the report commit (the final head). The result file gives the record path, the status and the exit code.

## Lessons applied

- IMPLEM-022: a rewritten negative line keeps a positive control on the same path (step 0, L4, L5); expected values come from literals.
- IMPLEM-014: every existing-test hit goes through the owner channel (the manifest); no further existing-test edit.
- IMPLEM-001: I ran the earlier V1 reproduction with its control again (the mutation of step 0).
- IMPLEM-007: each documented step ran for real (plumbing commit, synthetic guard runs, managed probes).
