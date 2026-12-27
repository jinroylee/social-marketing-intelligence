# S22 sign-off pack (2026-12-26)

1. Result: S22 is ready to close with known issues.
   - One review round and one correction round. No MAJOR or BLOCKER finding is open.
   - The holdout gate found one product defect (item 5). It is fixed.
   - The full pytest run at the sign-off head is not green: 34 lost-database-connection problems (item 8). No product defect is in them.
   - The trust entry is installed (item 16).
2. Owner decision of 2026-12-24: you said "I will always sign off anyway, so do not wait for me". The coordinator used this pre-approval. This pack tells you what was approved. You can still revoke the decision id (item 19).
3. What S22 delivers. S22 is "alert investigation and promotion". An "alert" is a notice that the topic of a campaign changed (more posts, or more controversy). "KB" is the knowledge base, the store of evidence the product already holds. A "capture" is one saved post sample. A "promotion" sends chosen captures into the KB through the normal intake.
   - Six new API routes, called M2. Reads: IR1 (an alert and its investigations), IR2 (one investigation), IR3 (the promotions of a window), IR4 (one promotion). Commands: IC1 (investigate an alert with existing KB knowledge only) and IC2 (promote chosen captures, 1 to 20). The `/monitoring` route count goes from 16 to 22.
   - Three new client modules show the four views: `investigation.mjs`, `investigation-form.mjs`, `investigation-display.mjs`. Texts are in English and Korean.
   - A commands makes no source, transport or model call. IC1 only reads what the KB already has. It never searches the outside world.
   - A lost permission is handled in a fixed way. If the support of an investigation is lost (for example a post is withdrawn), the explanation is "withheld" and the owner stores a flag. A damaged stored value is a different case: the field shows "unreadable" and the other fields stay.
   - S22 retires five old English pages (item 4 and the section on what you see).
   - No schema file changed in the range (no new table, no new column). The installed table count stays 98.
   - Four old modules are deleted: `context_views.py`, `recent_views.py`, `alert_views.py`, `semantic_views.py`. One new module is added: `investigation_reads.py`.
   - One new method `KnowledgeQueries.member_support` (gate fix, item 5).
4. The head and the range:
   - Guard base (the S22 ticket base): `1ca76ac785fa34728de4768471ac0b3a241f5586`. Sign-off head H: `4daf748fb05e375a93d1c20d00dddacedb2e85ce`, on the S22 branch `integration/pilot-roadmap-b` (not pushed).
   - Range: 51 commits. Without `.scratch`, 99 files change (15,645 lines added, 415 removed); 24 of them are under `src/`.
   - The product code of H equals the code head of the review, `65f60f369d5c0f57555bc8f68e8e3cf04aedcea4`. Only two test files are new after it (item 12).
   - Scope guard: the branch holds S22 only (decision S22-D5: no merge, fast-forward or rebase of the coordination branch). No path of the range has `learning` or `s30` in its name. The branch has no S30 or S23 product code.
5. Review and gate:
   - Before review, the plan gate and the holdout gate ran. The holdout gate found one product defect (AC4): lost support of one knowledge member beside damage in another member was read as "unreadable". The right result is "withheld" with the flag. Gate fix S22-gf1 (decisions S22-GF3 and S22-GF4) added `KnowledgeQueries.member_support` and fixed `context/store.py`. The gate also found two gaps in the contract (S22-GF1 on stale read answers, S22-GF2 on the size bound of IR2). After the fixes: Node 229 of 229 and Python 1,113 of 1,113.
   - Round 1 (review head `dfd355e4`, S22 branch `a5e01948`): 4 candidates (C1 to C4) and one question outside them (D2). All are MINOR and all were corrected (head `65f60f36`). The Codex Sol lead ran the plan gate, the hunts, the merge and the tally. 8 blind Claude voters (2 for each candidate) and 1 Validator vote for each candidate.
     - C1: a stored time that Python cannot hold (for example `infinity`) in a KB row gave 503. It now gives the "unreadable" marker (IR2) or 409 `monitoring_state_unreadable` (IC2).
     - C2: a stored policy reference that is not text crashed the damage check with 503. It now counts as damage.
     - C3 (decision S22-R1D1): lost support beside a damaged capture of the same alert gives "withheld", not "unreadable".
     - C4: two sentences in `docs/local-review.md` said the screen keeps IDs only. The screen also keeps the loaded answers in memory. Both sentences are corrected.
     - D2 (decision S22-R1D2): a new IC1 that meets a damaged KB row gives 409 `monitoring_state_unreadable` and writes no row, not 503.
   - Each correction has a failing test first. 47 new test cases failed before the fixes (C2 12, C1 27, D2 3, C3 4, C4 1). No existing test was edited in the correction round.
   - Focused Validator check of the correction (`reviews/S22-r1check/validator-vote.md`): 4 new MINOR findings (V1 to V4), no BLOCKER, no MAJOR. They are the known issues (item 17).
   - Rules say MINOR findings after round 1 become known issues. There is no round 2.
6. Closure note: `reviews/S22-closure-note.md` is written. It is dated before the sign-off preparation, so its line "full suite not run after gate fix 1 and the correction" is old (item 8 has the run at H).
7. Tests and checks. Results are for H, Python 3.13.9, unless said otherwise.
   - Node, all client test files: 973 tests, 973 pass, 0 fail, 0 skipped (2,505 s).
   - ruff passed. mypy passed on the 9 changed `src` and `tools` files. mypy on all changed Python files also shows 2 errors in `tests/fixtures/s22/make_legacy.py:86` (return type `str | None`). That file is outside the type stage (known issue 5).
   - Import contracts: 11 kept, 0 broken. `tools/check_docs.py` passed. Client catalog: passed (4,367 keys, 1,666 references).
   - Model checker (AC12): the known-issues file says it ran in the focused check of the correction. I found no separate record at H. Product code did not change after `65f60f36`.
   - New tests of the sign-off step: 3 tests (item 12). Parity tests (P rows) were in the history before the old modules were removed, as AC15 requires.
   - Check record at H (label `S22-signoff`): exit 1 at the guard, as expected without approval. 93 diagnostics: 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 5 PROTECTED_CHANGE, 1 EXCEPTION_GUARD_CHANGE. The Node and Python stages did not run (the guard stops first).
   - Green record: running now (label `S22-final`, at H). The coordinator reports the result in the status message: see the status message.
8. The full run and the known failures:
   - One full serial pytest run (07:54 to 09:57 KST, 7,398 s): 8,809 passed, 2 failed, 32 errors. All 34 problems are `psycopg.OperationalError` "server closed the connection unexpectedly" (port 6543). They are in 3 files that S22 does not change: `test_decisions_regeneration.py` (1 failed, 1 error at teardown), `test_discovery_rows.py` (1 failed, 6 errors), `test_workspace_inspector.py` (25 errors). The 503 of `test_b3_r15_…` has the same cause. S22 changes nothing under `src/smi_tasks`.
   - Reruns: each of the two remaining failing tests passed alone (3 s and 529 s). Every test of the 3 files passed in at least one run. When the files ran together or alone, they lost connections again at later tests. `test_e12_e19…` calls `configure` 198 times and opens many short connections. The S21-S26 record lost the connection at the same line. The cause is inferred (the Docker forwarder on port 6543 closes connections under this load), not proved.
   - The two known S12 failures at the base did not occur in this run.
   - Two sources differ on the full run. `reviews/S22-closure-note.md` and `reviews/S22-decided.md` report an earlier Implementor run at an earlier head (`4ddba2a6`): 8,723 passed, 6 failed, 51 errors, with two S12 tests that also fail at the base. The sign-off run above is the later run at H. Both runs show only lost connections and known base failures.
   - The Python 3.14 failures of S18 to S26 (7 old tests) did not run: the runs used Python 3.13.9.
9. Sign-off reasons: 5 protected `AGENTS.md` paths; edits of 22 entries of existing tests in 16 files (one is an exception-guard change); 5 retired pages and 4 deleted modules; 6 new API routes; 93 guard findings; more than 2,000 changed lines.
10. The 5 protected paths (all `AGENTS.md`):
    - `src/smi_knowledge/queries/AGENTS.md`: the new method `member_support` and its rule (gate fix, S22-GF4). One new sentence, apart from the lock-order sentences.
    - `src/smi_monitoring/context/AGENTS.md`: the investigation owner; the damage rules (round 1 C3 and D2).
    - `src/smi_monitoring/promotion/AGENTS.md`: the promotion owner; the damage rules.
    - `src/smi_review/AGENTS.md`: `investigation_reads` (IR1 to IR4, IC1, IC2); the removed page modules.
    - `src/smi_review/static/client/AGENTS.md`: the three M2 client modules.
    - The `CLAUDE.md` symlinks of `context` and `promotion` are not changed (same Git object at base and at H; mode 120000). The prep report calls them "new"; the Git objects show they exist at the base. The guard lists no `CLAUDE.md` and no tool file.
11. Existing-test edits. You approved none of them one by one. They fall under these plan decisions: S22-Q2 (entries 1 to 17; I infer this range from the "17 entries" in S22-Q2), S22-Q2b (entry 18), S22-Q2c and S22-D3 (entries 19 to 21; the contract table wins where the files differ) and S22-Q1 (entry 22). The coordinator accepted them under your delegation. Source: `git diff 1ca76ac7 4daf748f -- tests` and `implementor/S22-signoff-prep-report.md`. No test file is deleted. Classes: R route call, X text source, S expected status or code, C count or set, O other. All edits: APPROVE unless a row says "with note". I checked each changed line of the 22 entries: no assertion is made empty. Old page-text checks become checks of the exact read data (stronger), with the exceptions in items 12 and 13.
    - **Group A, S22-Q2, entries 1 to 17 (counts, forms, pages).**
      - 1 `test_decisions_commands.py` (416-419, 435-436; C): a new set `S22_ROUTES` (6 routes) joins the exact route union. 2 `test_graph_screen.py` (479; C): `STATIC_FILES` gets the 3 client modules. 3 `test_task_reads_http.py` (485, 489; C): governed callers 9 to 10; `investigation_reads.py` joins the exact set. APPROVE all.
      - 4 `test_alert_investigations.py` (94-136; R, X, S, O): the form POST becomes IC1 (JSON); the saved page becomes IR2. Forged keys give 400, not 422. The save gives 200 `recorded`, not 303; the resend gives `duplicate`. New checks: a refused request writes no row; the shell page holds no source value. APPROVE, with note: the old checks for "causation", the markup ID and the request-ID echo are replaced or dropped (items 12 and 13).
      - 5 `test_monitoring_promotion.py` (162-240; R, X, S, O): the form POST `/promote` becomes IC2; the result page becomes IR3 and IR4; the window page becomes MR5. Forged keys give 400, not 422. A bad CSRF token gives 403, not 422 (new: a missing token gives 403). The restarted server without the operator flag gives 503 `monitoring_operator_required`, not 422. New checks: no row on refusal; IR3 offers no promotion without the flag. 6 same file (333-356; R, S): IC2; 303 becomes 200 `recorded`; the zero-call assertion stays. APPROVE both.
      - 7 and 8 `test_quantitative_alerts.py` (104, 132-138, 145, 178-184; R, X): the alert page becomes IR1 (`current_support` `unavailable`, no source text); the window page becomes MR5 (text `A cushion <sample>`). 9 `test_semantic_alerts.py` (280, 330-340; R, X): the loop is split; `unavailable` comes from IR1. 10 `test_live_recent.py` (296-300) and 11 `test_recent_monitoring.py` (243-245, 263-266): the window page becomes the shell; the text comes from MR5; new check: no secret in MR5. 12 `test_s19_live_semantic.py` (366, 372-375; R): the old view call becomes the `limitations` of MR8. APPROVE all.
      - 13 `test_s20_retirement.py` (73-75; O): the test checked that five view functions exist. It now checks that the four view modules do not exist (AC15). Dropped fact D3. 14 (92-99; X): two page sentences become MR8 `comparison` objects (`count_bound` `exact` and `lower_bound`). 15 (105-111; R, X): "Capture detail" twice and the button text become two MR5 texts and the IR3 offer. APPROVE.
      - 16 `test_s20_docs.py` (75-76; C): English page routes 11 to 3. APPROVE.
      - 17 `tests/client/monitoring.test.mjs` (488-510; X, O): the link texts `/in English/` become the exact new texts. New checks: Ctrl-click keeps the browser default; a plain click adds one history entry, loads no page, and moves focus to the view heading. Dropped fact D5. APPROVE, with note.
    - **Group B, S22-Q2b, entry 18.** `test_s20_monitoring_limits.py` (203; C): 16 routes become 22. APPROVE.
    - **Group C, S22-Q2c and S22-D3, entries 19 to 21 (damaged-value tests of S20).**
      - 19 `test_s20_recent_owner.py` (9, 14, 16, 324-334, 351-354, 363-366; R, X, S): the import of `recent_views` goes. The 5,000-digit integer, the `infinity` times and the damaged capture documents are now checked in MR5: the unreadable marker, `requests` 1 and two members, no `DAMAGED` text. Dropped facts D1 and D2. APPROVE.
      - 20 `test_s20_retirement.py` (3-6, 14-16, 116-145, 150-161, 168-197; R, X, S): the fixture also returns receipts; a new helper reads MR5, MR8, IR1 and IR2. The count of "Assess volume" links becomes the topic key of each shown window (1, 2, 1) plus the investigation alert. The digits and `infinity` on pages become the unreadable marker in the reads. The inbox checks stay. Dropped facts D1 and D2. APPROVE.
      - 21 `test_s20_retirement.py` (206-214; S, O): the `infinity` write moves after the first promotion. The second promotion raises `StateUnreadable` (IC2: 409 `monitoring_state_unreadable`), not `EvidenceError('invalid_recent_x_time')`. The digest check stays. This is the one EXCEPTION_GUARD_CHANGE. Dropped fact D6. APPROVE, with note: the change of the error type is deliberate (S22-G6).
    - **Group D, S22-Q1, entry 22.** `test_s21_history_routes.py` (2, 19, 26-28; C, R, X): `import re` goes; 16 routes become 22; `'<form' in page` becomes `'<section data-monitoring ' in page` (the shell); the topic link becomes the MR5 `topic_key` `cushion`. APPROVE.
    - Docstring only: `test_s20_retirement.py:1-4` gets one sentence about S22 AC15. No assertion changes.
    - Expected results that changed (all on purpose): forged key 422 `invalid_form` becomes 400; save 303 becomes 200 `recorded`, resend `duplicate`; bad CSRF 422 becomes 403; restarted server without the operator flag 422 becomes 503 `monitoring_operator_required`; five kept view functions become four missing modules; the 5,000 digits and `infinity` on a page become the unreadable marker `{"state":"unreadable","code":"monitoring_value_unreadable"}`; "Assess volume" link becomes the topic key; `EvidenceError` `invalid_recent_x_time` becomes `StateUnreadable`; `'<form' in page` becomes the shell marker; 11 English page routes become 3; 16 routes become 22 (entries 18 and 22); 9 governed callers become 10; link texts `/in English/` become `Select captures for promotion` and `Investigate with existing knowledge`.
12. Lost checks, now carried by new tests. Three display facts of the old pages had no test in the new views. The Implementor wrote 3 tests in `tests/test_s22_lost_checks.py`; they run `tests/client/investigation-lost-checks.mjs` over the recorded M2 answers (`tests/fixtures/s22/m2.json`) with literal expected values. Both files are new.

    | Old assertion (entry) | New test | Mutation that made it fail |
    |---|---|---|
    | `'cushion-&lt;unsafe&gt;' in page and 'cushion-<unsafe>' not in page` (4): a native ID with markup shows as text | `test_the_investigation_view_shows_a_native_id_with_markup_as_text` | text sinks escape `<` and `>` a second time |
    | `'A cushion &lt;sample&gt;'` (7, 11): a capture text with markup shows as text | `test_the_window_view_shows_a_capture_text_with_markup_as_text` | same mutation |
    | `'causation' in page` (4): the uncertainty sentence denies a cause | `test_the_uncertainty_text_denies_a_cause_in_both_languages` | EN text says "a link to the alert" in place of "a cause of the alert" |

    - Mutation proof: mutation 1 makes the 2 markup tests fail (1 passed). Mutation 2 makes the uncertainty test fail (2 passed). After the revert: 3 passed. No new test found a product defect.
    - One more old fact is carried only by a parity row and by an edited test, not by a new test: the dates and the other page texts of entry 4 (IR2 data, P47, P49, P41).
13. Dropped facts (the new screen has no equal fact; you see them here). The contract or a decision gives the reason for each:
    - D1: `'9' * 5000 in page` (digits shown on pages; `test_s20_recent_owner.py`, `test_s20_retirement.py`). AC8: a damaged value shows the unreadable marker. The digits are not shown.
    - D2: `'infinity'` shown on pages (same files). AC8, as D1. The inbox part of the old check stays.
    - D3: the five kept view functions are callable (`test_s20_retirement.py`, entry 13). AC15 and S22-Q1: the pages are retired, so the functions are gone.
    - D4: the echo of the request ID `browser-context` and `invalid_form` in a refused page (`test_alert_investigations.py`, entry 4). Parity P37, P83 and P18: the request ID is now part of the command envelope. The reason and the selection stay (P37).
    - D5: the link texts match `/in English/` (`monitoring.test.mjs`, entry 17). Parity P82: M2 has English and Korean text, so the English notice is dropped.
    - D6: a promotion beside a damaged capture that was not selected gives `published` and `invalid_recent_x_time` (`test_s20_retirement.py`, entry 21). S22-G6 (AC6): IC2 refuses with 409 `monitoring_state_unreadable` when any capture of the window is damaged. The digest check stays.
    - Recommendation: accept all six. Each is a change of the form, or a deliberate new rule, and not a lost fact that the user sees.
    - Observation, not a decision: the new uncertainty text is narrower than the old sentence. Old: "Co-occurrence establishes neither causation nor entity equivalence. No complete market coverage, verified controversy, semantic relevance or change explanation …". New (`investigation.uncertainty.literal_context_only`): "It does not prove a cause of the alert, a sentiment or a change over time." The old test checked only the word "causation". The parity row P45 maps the old sentence to the new text. The new text keeps "no cause" and drops "entity equivalence" and "market coverage". Say if you want the longer text back.
14. Decisions of the coordinator and the Answerer under your delegation (you approved none one by one):
    - S22-Q1 (retire five pages; each old address opens the new view), S22-Q2, Q2b, Q2c, D1 to D3 and D5, S22-G3 (an IC2 where every item fails is saved as `unavailable` and counts toward the 5,000 limit), G4 (IC2 publishes when process and retain are allowed, also when display is denied; each reader checks display), G6 (damage anywhere in the window refuses IC1 and IC2), G8 (lost support wins over damage in another dependency), G13, G14, G15.
    - Gate: S22-GF1 to GF4. Round 1: S22-R1D1 and S22-R1D2.
    - Full list: `reviews/S22-constraints.md`, `reviews/S22-decided.md`. Two lines in the constraints file are old and differ from the final state: S22-Q2 says "17 existing test entries and four AGENTS.md files" (final: 22 and five), and S22-Q2b says routes "15 to 21" (final: 16 to 22; S22-D3 corrects it).
15. Approval request and ownership table:
    - Branch `approval/S22-signoff-2026-12-26` (local, not pushed). Approval commit `1c48f078c1267496a7c35547417f8aaa49bc3214`; its parent is H; it adds only `tools/check_approvals.json`.
    - Manifest SHA-256 `313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13`. Schema 1, one entry `S22`, base `1ca76ac7…`, 21 exact paths (5 `AGENTS.md`, 16 test files), no wildcard. Hashes and modes come from the Git objects.
    - Guard findings, 93 in all: 5 PROTECTED_CHANGE, 1 EXCEPTION_GUARD_CHANGE, 32 TEST_CHANGE, 55 ASSERTION_CHANGE. All belong to S22. There are no S20, S21 or S26 findings. The counts per path add up to these totals.
    - The per-path counts are in `implementor/S22-signoff-prep-report.md` (table "Approval request"). The biggest are `test_monitoring_promotion.py` (14 assertion, 2 test), `test_s20_retirement.py` (12 assertion, 9 test, 1 exception guard) and `test_alert_investigations.py` (7 assertion, 1 test).
    - Round 1 added one finding against 92: `src/smi_knowledge/queries/AGENTS.md` (gate fix S22-GF4). 92 at `6b8a7760` and 93 at `8d5308f2` and at H.
    - Synthetic guard check (temporary clone with its own Git directory; the real trust store was not used): no approval gives exit 1 (93); with the approval, exit 0 (0 findings); with the decision id revoked, exit 1 (93; the protected paths are exactly the 5 of the manifest). Log: `implementor/S22-signoff-prep-evidence/synthetic-verification.log`.
16. Installed: the coordinator added this entry to `approvals` in `.git/h1-trust/context.json` on 2026-12-26 at 10:22, after the sign-off pre-approval, under the decision id `S22-signoff-2026-12-26`. The backup `context.json.bak-20261226102234` is in the `h1-trust` folder of the git-common-dir (I saw its file name in the folder; I did not open it). The earlier entries stay.
    {"approval_commit": "1c48f078c1267496a7c35547417f8aaa49bc3214", "manifest_sha256": "313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13", "decision_id": "S22-signoff-2026-12-26"}
17. Known issues and limits (`reviews/S22-known-issues.md`). All four are MINOR. Each needs a damaged stored value that no product path writes (a manual SQL write). All are leftovers of classes fixed in round 1. The faulty code was there before the correction.
    - V1: a KB policy with a value of the wrong type (for example `can_display` `"yes"`) is not seen as damage. IC1 saves a row (200) and IR2 shows an empty "withheld" answer. The rule says 409 and "unreadable".
    - V2: a damaged policy of a promoted copy (for example `expires_at` `"garbage"`) gives 503 for the full recent workspace (IR1 to IR3, MR5, IC1, IC2). AC8 says never 503. The file belongs to ingestion (`src/smi_ingestion/dependencies.py:80`).
    - V3: a finite time near the limits, with a database session time zone that is not UTC, gives 400 or a wrong "recorded". In UTC every column is correct. This is the class of S30 known issue 1.
    - V4: two damaged forms count as loss and store the flag: a topic `query` that is not text, and a capture body with the JSON value `null` and no purge reason. The flag is permanent, so a repair does not bring the explanation back.
    - 5: `mypy` reports 2 errors in `tests/fixtures/s22/make_legacy.py:86`. The file is outside the type stage.
    - Environment: lost database connections under load (item 8). The load of `test_e12_e19…` needs its own backlog ticket (also in the S21-S26 pack).
    - Not done: no real browser was run (the screens are tested with a DOM shim and the real routes). The M2 checklist in `docs/client-review-checklist.md` stays "not run". No live provider request.
18. Open points for you. None blocks anything:
    - Backlog ticket for the connection load of `test_e12_e19…` (and the same weakness seen in `test_b3_r15`).
    - Fix V1 to V4 later in one ticket, or accept them as limits.
    - The narrower uncertainty text (item 13). Keep it, or ask for the longer old wording.
    - A round 2 review is not in the folder. If you want one, say so; the rules then correct only MAJOR and BLOCKER findings.
    - The green record may still end red in the Python stage because of the lost connections. The coordinator reports it plainly.
19. What you can do now: nothing is required. The entry is installed. A passing or known-issue green record closes S22 without a second question. To revoke, add the decision id `S22-signoff-2026-12-26` to `revoked` in `.git/h1-trust/context.json` (the guard then fails again with the 5 protected paths and 93 findings), or ask the coordinator to restore the backup `context.json.bak-20261226102234`. This pack was written without opening `.env`, any secret file, the trust store or the holdout folder.
20. Next tickets: the coordinator merges S30 into the coordination branch and resolves conflicts (S22-D5). Green record: see the status message.

## What the five old pages look like now (S22-Q1)

- The five old English pages are: the window page, the volume alert page, the controversy alert page, the saved investigation page and the promotion result page. Their addresses do not change (`/monitoring/windows/{id}`, `/monitoring/alerts/{id}`, `/monitoring/semantic-alerts/{id}`, `/monitoring/alert-investigations/{id}`, `/monitoring/promotions/{id}`).
- You open the same address. Before S22 you saw a page that the server wrote, in English only. Now you see the new screen inside the monitoring shell, in English or Korean. The server writes no source value into the page. The client loads the values from the new reads after the page opens.
- The three old form routes (`POST …/promote` and the two `POST …/investigations` on the old alert pages) are gone. They answer 404, after the shared checks. A `GET` on them gives 404. `HEAD`, `PUT` and `DELETE` on the five addresses give 501, as on every other address.
- The `/inbox` links to both alert pages stay and open the alert view. The pages `/investigations`, `/investigations/{id}`, `/insights/{id}`, `/knowledge/results/{id}` and `/knowledge/publications/{id}` stay as they were.
- A browser bookmark of an old page still works. A script that reads the old HTML for the page text no longer gets the text. It must call the new reads.

## What you may want to check by eye (not a gate)

- Open one alert address and one window address. You see the new screen, not the old page. Switch English and Korean.
- On an alert, press "Investigate with existing knowledge". Read the uncertainty sentence (item 13). Does it say enough for a marketer?
- On a window, select 1 to 3 captures and press "Select captures for promotion". Check that a second press of the same selection says "duplicate" and writes no second row.
- Look at a post text that holds `<` and `>`. It must show as plain text.
- Reload the investigation page. Check the focus and the keyboard order (Ctrl-click opens a new tab; a plain click stays in the page).
- These checks are the human checklist for M2 in `docs/client-review-checklist.md`. It stays "not run" until you do it.

## Summary for the status message (paste)

- S22 sign-off pack: `.scratch/pilot-roadmap/reviews/S22-signoff-pack.md`. Owner pre-approval of 2026-12-24 used. Trust entry `S22-signoff-2026-12-26` installed on 2026-12-26 10:22 (approval commit `1c48f078`, manifest `313f68cd…`, backup `context.json.bak-20261226102234`; earlier entries stay); revoke by adding the id to `revoked`.
- Head H `4daf748f`, base `1ca76ac7`; 21 paths (5 `AGENTS.md`, 16 test files), 93 guard findings (5 P, 1 exception guard, 32 T, 55 A); S22 only, no S30 or S23 code.
- One product defect found by the holdout gate (AC4, lost support of one knowledge member beside damage in another), fixed by gate fix S22-gf1; round 1: 4 MINOR plus D2, all corrected; 4 MINOR known issues V1 to V4. 22 test entries edited, 6 dropped facts, 3 lost checks carried by 3 new tests; one observation: the new uncertainty text is narrower.
- Tests at H: Node 973 of 973; holdout gate Node 229 of 229 and Python 1,113 of 1,113; pytest on Python 3.13.9: 8,809 passed, 2 failed, 32 errors, all lost database connections in 3 files S22 does not change.
- Green record: see the status message.
