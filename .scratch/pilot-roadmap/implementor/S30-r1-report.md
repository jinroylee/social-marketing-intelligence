# S30-r1 implementation report (implementor2)

Base `e55f11b819a1cb3c94ef3bdf931d0ca009f772c8`. Branch `integration/pilot-roadmap-b` in `/Users/makinarocks/smi-b`. Code head (the record head) `4c9b1c83788e8d638e71cb27145159ee7596e8b8`. The commit of this report and of the summary comes after it and changes `.scratch` only.

## Commits (base..code head, oldest first, S30 only)

| Commit | Subject |
|---|---|
| 598e4cf1 | test(s30): owner regression tests for PO1, PO2, the guard and QO1-QO4 |
| 41e752be | feat(s30): planning and quality owner changes for the P1 reads and commands |
| 116f2b69 | test(s30): LR1, LR2, LR4 and LC1-LC3 API tests |
| 28e0d0bb | feat(s30): P1 adapter LR1-LR5 and LC1-LC3, learning shell and navigation |
| a0b85d74 | test(s30): LR3 and LR5 governed reads, reason map, shell and retirement tests |
| 9e9e6f56 | test(s30): add the P1 routes to the S12 route union (S30-Q6) |
| d223f35c | test(s30): record real P1 bodies for the client tests (AC22) |
| 275c304d | test(s30): P1 screen, display, form reducer and model checker tests |
| 3961d382 | feat(s30): P1 screen, form reducer, display schema and catalogs |
| 083525db | test(s30): LC2 reads the shortlist in the owner transaction |
| 62bfd17b | fix(s30): add_note reads the shortlist on the owner connection |
| 14b64bbd | test(s30): planning HTTP tests use LR1-LR3, LC1 and LC2 (S30-Q6) |
| 81835be8 | test(s30): base planning page record and the P01-P74 parity tests (AC20) |
| 3169f9e4 | feat(s30): the P1 status region speaks the last answered form (P05) |
| 75431052 | test(s30): LC2 and LR3 answer after a revoke on a frozen knowledge run |
| bcc428e8 | fix(s30): read the shortlist before the PO1 and PO2 transactions |
| b0971f82 | feat(s30): retire the planning page and its form POSTs (AC20) |
| 61400df7 | fix(s30): satisfy mypy in learning_brief and the packet review items |
| 5f260a7d | docs(s30): P1 screen, LR1-LR5, LC1-LC3, retired routes and ADR 0027 (AC23) |
| 10f37cb9 | docs(s30): remove the stale P1 freshness allowance |
| 4c9b1c83 | test(s30): no skip, type ignore or broad except in the S30 tests |

083525db and 62bfd17b are superseded by 75431052 and bcc428e8: the first test asked for the owner connection, and that premise was wrong (see Known limits, item 1).

## Files (base..code head, `.scratch` excluded)

- Added (35):
  - Product: `src/smi_review/learning_reads.py`, `src/smi_review/static/client/learning.mjs`, `learning-form.mjs`, `learning-display.mjs`.
  - Docs: `docs/adr/0027-p1-packet-preview-without-browser-review-records.md`.
  - Tests: `tests/s30_support.py`, `tests/test_s30_{client_display,client_values,commands,faults,governed,owners,parity,reads,shell}.py`, `tests/client/learning{,-display,-form,-parity}.test.mjs`, `tests/client/learning-form-check.mjs`, `learning-form-fixtures.mjs`, `learning-render.mjs`, `learning-values.mjs`, `tests/fixtures/s30/` (`make_legacy.py`, `MANIFEST.sha256`, 8 `legacy-*.html`, `legacy-statuses.json`, `legacy-errors.json`).
- Removed (1): `src/smi_review/planning_views.py`.
- Modified (29):
  - Product: `src/smi_campaigns/planning/store.py`, `src/smi_campaigns/reads.py`, `src/smi_review/app.py`, `http.py`, `views.py`, `quality/store.py`, `static/client/catalogs.mjs`, `entry.mjs`, `navigation.json`.
  - Docs: `docs/README.md`, `architecture.md`, `client-review-checklist.md`, `evaluation.md`, `local-review.md`, `planning.md`, `user-guide.md`, `implementation-roadmap/traceability.md`.
  - Instruction files (protected): `src/smi_campaigns/AGENTS.md`, `src/smi_campaigns/planning/AGENTS.md`, `src/smi_review/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/quality/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`. Each CLAUDE.md symlink is unchanged.
  - Tools (protected): `tools/registry_literal_exceptions.toml`, `tools/docs_freshness_allowlist.toml`.
  - Existing tests (S30-Q6): `tests/test_decisions_commands.py`, `tests/test_decisions_retirement.py`, `tests/test_graph_screen.py`, `tests/test_monitoring_planning.py`.

## Build order

Owner tests, then owner changes; API tests, then the adapter, shell and navigation; governed, reason-map and shell tests; S30-Q6 route union; the real recording (AC22); client tests, then the screen, reducer, display and catalogs; the remaining S30-Q6 edits; the base record and the parity tests (P73 failed until the retirement); the retirement; docs and ADR 0027 last.

## Per-AC evidence

| AC | Evidence (tests) |
|---|---|
| AC1 Shell addresses | `tests/test_s30_shell.py` (E01–E07, E190); `learning.test.mjs` "AC1, E03, E04" |
| AC2 Navigation | `tests/test_s30_shell.py::test_e09_e189_learning_destination`, `test_e10_e189_navigation_markup` |
| AC3 LR1 | `tests/test_s30_reads.py` E11–E15, E169–E172, E04 |
| AC4 LR2 | `tests/test_s30_reads.py` E16–E23 and the check order test |
| AC5 LR3 | `tests/test_s30_governed.py` E26–E33, E178; `test_s30_commands.py::test_lc2_and_lr3_on_a_frozen_knowledge_run_answer_after_a_revoke` |
| AC6 LC1 | `tests/test_s30_commands.py` E34–E56, E154–E158, E162–E164, E176 |
| AC7 LC2 | `tests/test_s30_commands.py` E57–E62, E163, E164, E166 |
| AC8 LC3 | `tests/test_s30_commands.py` LC3 tests; `tests/test_s30_owners.py` QO1 |
| AC9 LR5 | `tests/test_s30_governed.py` E66, E71–E74, E78–E81, E184, E185 |
| AC10 Withdrawal | `tests/test_s30_governed.py` E27, E28, E82, E83, E149; `learning.test.mjs` E120/E121, E123 |
| AC11 Damaged values | `tests/test_s30_reads.py` E19–E24, E167, E172, E173; `test_s30_governed.py` E33, E85, E86; `test_s30_owners.py` PO2, QO4 |
| AC12 Replay | `tests/test_s30_commands.py` E34–E39, E162–E164; `test_s30_owners.py` PO1, QO1 concurrency |
| AC13 Authority | `tests/test_s30_commands.py` E154, E155 and the human-actor tests; `test_s30_faults.py` reason table |
| AC14 P1 screen | `learning.test.mjs` (22 tests); `test_s30_reads.py`; `learning-parity.test.mjs` |
| AC15 Display and catalogs | `learning-display.test.mjs` E127–E129, P37; `tests/test_s30_client_display.py` E127, E130; `node tools/check_client.mjs` |
| AC16 Form model | `learning-form.test.mjs` (34 tests) |
| AC17 Model checker | `learning-form.test.mjs`: default profile (depth 8, ≤2,000,000 states, exhausted) and M01–M32; the deep profile is `node tests/client/learning-form-check.mjs --deep` (depth 12) and a test checks its budget |
| AC18 Offers and focus | `learning-form.test.mjs` offers and `focusTarget` rows; `learning.test.mjs` "E117, AC18" |
| AC19 Freshness | `learning.test.mjs` "AC14, AC19", E97/E124, E120/E121, E122, E195, AC19 key test |
| AC20 Retirement and parity | `tests/fixtures/s30/` record; `learning-parity.test.mjs` (P01–P74 except the server items) and `tests/test_s30_parity.py` (P47, P63, P71, P73); `test_s30_shell.py::test_e125_legacy_planning_posts_are_retired` |
| AC21 KR/JP cases | `tests/test_s30_governed.py` (AC21 block); `tests/test_s30_client_values.py` E135 |
| AC22 Fixtures | `tests/test_s30_client_values.py` E133, E135, E157 (`learning-values.mjs`) |
| AC23 Documents | the docs commit; `tools/check_docs.py` passes; `tests/test_decisions_docs.py` passes |

## Existing-test edits (S30-Q6), exact lines (`git diff -U0 e55f11b HEAD`)

- `tests/test_decisions_commands.py`: `@@ -416,0 +417,4 @@` (new `S30_ROUTES` after :416), `@@ -426,2 +430,2 @@` (`+ len(S30_ROUTES)` and `| S30_ROUTES`).
- `tests/test_decisions_retirement.py`: `@@ -107,0 +108,6 @@` (LR1–LR4 over HTTP with `client.get` and the client render; `app.reviews.migrate()`, because LR1 reads the packet counts of the quality owner and this fixture does not migrate it), `@@ -112 +118,3 @@` (the planning link assertions now check the P1 render links). The loop over `detail`, `planning`, `task_form` stays.
- `tests/test_graph_screen.py`: `@@ -476,0 +477 @@` (`STATIC_FILES` gets the three learning modules).
- `tests/test_monitoring_planning.py`: `@@ -320,11 +320,21 @@` (LC1 and LC2 over HTTP; LR2/LR3 facts; the render holds "Outcome access: not verified · No measured results"), `@@ -338,5 +348,8 @@` and `@@ -346,4 +359,11 @@` (LC2, revoke, LC2 with a new request ID: 409 `decision_note_support_unavailable`; no sentinel in the error body or in the shown screen; LR3 keeps `recorded_by` `marketer-reviewer`). Base lines 318–330 and 333–349.
- The guard lists 5 TEST_CHANGE and 10 ASSERTION_CHANGE lines, all inside these ranges. Every call stays HTTP.

## Protected paths changed

- Six AGENTS.md files (contract "Interfaces touched"): `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_review/api/`, `src/smi_review/quality/`, `src/smi_campaigns/`, `src/smi_campaigns/planning/`.
- `tools/registry_literal_exceptions.toml`: one entry for the literal `conflict` of `learning-form.mjs` (the AC16 form event).
- `tools/docs_freshness_allowlist.toml`: one entry removed (`docs/data-model.md`, name `P1`). The P1 code made `P1` a real token, so the entry was unused and `tools/check_docs.py` failed. This narrows the allowlist, as the S26 commit f2d24732 did for `MANIFEST`. It needs product-owner approval like the other protected changes.

## Static check

`SMI_CHECK_BASE=e55f11b… uv run --locked python tools/check.py --static`: exit 1 at the guard with only 8 PROTECTED_CHANGE, 5 TEST_CHANGE and 10 ASSERTION_CHANGE (the paths above). The first run also gave 1 BROAD_EXCEPT_ADDED and 2 SUPPRESSION_ADDED in new S30 tests; commit 4c9b1c83 removed them.
With the default base (`HEAD~1`, then 10f37cb9 with the tree equal to it): exit 0. The stages after the guard all pass: ruff ("All checks passed!"), mypy, import-linter (11 contracts kept, 0 broken), `check_docs.py` (links, ERD, symlinks, freshness), `check_client.mjs` (3995 keys in EN/KO, 1484 references) and the Node stage.

## Record

`dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked python tools/check_record.py --base e55f11b… --label S30-r1` at `4c9b1c83`: `check_record: CHECK_FAILED`, exit 1, at the guard with the same 23 expected diagnostics. Record: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/4c9b1c83788e-1798168637864766000-1f7c304c75d34fb782b4e11630f840f2.json`.

## Full suite

One full run at `4c9b1c83` (`dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- uv run --locked pytest -q --tb=short`, Python 3.13.9): **13 failed, 7876 passed, 282 errors in 6303.64 s**, exit 1.

- 2 failures come from S30 and are OPEN (see the QUESTION in `dispatch/S30-r1.result.md`):
  - `tests/test_h3_registries.py::test_no_client_literal_equals_an_api_code_outside_the_registry_module`: `src/smi_review/static/client/learning-display.mjs:71` holds the object key `unavailable` (the QO2/LR5 `denominators.unavailable` wire key). The scan counts it as the API code `unavailable`. The fix is a second entry in the protected `tools/registry_literal_exceptions.toml`. The contract allows one conditional entry only.
  - `tests/test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` (:485-488): the test pins 7 `compose_governed` sites and their path set. `learning_reads.py` adds the eighth (LR3/LR5, contract AC5/AC9), and it passes `request_time`. The test is not in the S30-Q6 set, and the contract says such an edit is a new owner question.
- The other 11 failures and all 282 errors have one cause: `psycopg.OperationalError: connection failed: connection to server at "127.0.0.1", port 6543 failed: server closed the connection unexpectedly` (288 tracebacks), or a 503 or timeout in the same windows. The database server dropped its connections. Evidence that they are not S30:
  - `pytest --lf` (the 295 failed or errored tests): 4 failed, 259 passed, 23 errors. The 23 errors were again the same connection error, after `test_b3_r15` answered 503.
  - Alone: `test_decisions_regeneration.py::test_b3_r15_…` 1 passed (304 s); `tests/test_operational_reviews.py` with `tests/test_operational_reviews_isolation.py` (A4, A7 and the 21 errored tests) 35 passed.
  - So only the 2 scan tests fail outside a connection drop.
- The seven tests that fail only under Python 3.14 do not fail here (Python 3.13.9).

## Node

`node --test` of every `tests/client/*.test.mjs`, as `check.py` runs it (Node v25.2.1):

- At 10f37cb9 (twice, standalone and inside the static check): 789 tests, 788 pass, 0 fail, 0 cancelled, 1 skipped. The skip was the old `--deep` test, which 4c9b1c83 replaced.
- At 4c9b1c83 the one changed file `tests/client/learning-form.test.mjs`: 36 pass, 0 fail, 0 skipped. No other Node file changed. So the stage at the code head is 789 tests, 789 pass, 0 skipped.

## mypy

`uv run --locked mypy` on the changed Python files under `src/` and `tools/` (`src/smi_campaigns/planning/store.py`, `src/smi_campaigns/reads.py`, `src/smi_review/app.py`, `http.py`, `learning_reads.py`, `quality/store.py`, `views.py`): "Success: no issues found in 7 source files". No file under `tools/` changed except the two TOML files.

## Contract names (gate lesson 1)

A script read the 856 backticked names of the contract and searched the tree. Every identifier, catalog key, reason code and file exists. The names that do not occur as text are `Class.method` spellings of existing methods, the commit ID `cb89eb7a`, the removed `planning_views`, `do_HEAD` (absent on purpose: HEAD gives 501, E06) and the refused example values `excellent`, `future_reason`, `outcome_value`.

## Known limits

1. **Owner fix outside the contract text.** Over HTTP on a frozen knowledge-run comparison, a revoke made LR3 (and LC2) wait forever: the support read of the note transaction runs the installed retention purge, and `read_shortlist` then reaches `KnowledgeStore.read` and `EvidenceSetReader.read`, which open their own connections (the second starts a READ ONLY REPEATABLE READ transaction, so it cannot join a writing caller). `note_page` and `add_note` now read each shortlist before the locking transaction (`_shortlist_read`), as the base page did; a refusal is raised at its old place, so the PO1 order stays. In `note_page`, a shortlist that a newer note adds between the two reads counts as one that requires review. The change is in `src/smi_campaigns/planning/store.py` only. `KnowledgeStore.read` and `CampaignStore.read_comparison` are unchanged.
2. **Parity record status.** The parity map calls the refused note form "(409)". The base gave 422, because the base error branch gives 409 only for a code that holds "conflict". `legacy-statuses.json` records 422. LC2 gives 409, as AC7 says.
3. **Base record cannot be made again.** `make_legacy.py` needs `planning_views.py`, which the retirement removed. The committed files and `MANIFEST.sha256` are the record.
4. **Status region.** `[data-learning-status]` speaks the status line of the form whose command answer came last (P05). It uses the same text as the form status line.
5. **Form model notes** (no SPEC CONFLICT): e20 cannot be reached, because e18 ends F8 at submit, so M32 breaks it another way; a tab with a draft and a stale head gets the version conflict until discard (R3, R10, E103); E158 holds for the trimmed value that is sent; e3 does not end F5; an untouched form is hidden when LR1 does not offer its action.
6. **Deep profile.** The depth 12 run is the checker command (`node tests/client/learning-form-check.mjs --deep`): 1.87 M states, exhausted, about 310 s on this machine (not asserted). The default profile in the Node stage: depth 8, 452,246 states, exhausted, about 85 s.
7. **Python 3.14.** Seven old tests fail only under Python 3.14 (`tests/test_graph_pages.py` x2, `tests/test_task_status.py` x4, `tests/test_role_worktrees_round3.py` x1). They are not S30. This run used Python 3.13.9, and they passed.
8. Element stubs prove state and DOM contracts only. The human browser check (EN/KO, focus, IME) stays in the "not run" checklist section for S25/S35.
