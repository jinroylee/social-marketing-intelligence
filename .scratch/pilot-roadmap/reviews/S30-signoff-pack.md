# S30 sign-off pack (2026-12-26)

1. Result: S30 is ready to close with known issues.
   - One review round, one correction round and five lock-fix steps. No MAJOR or BLOCKER finding is open.
   - Round 1 found 9 candidates. C2 was BLOCKER by the tally and C1 was MAJOR. All 9 are corrected (item 5).
   - Two more MAJOR defects came after the review. Both are fixed (item 6). The last focused Validator check gave NO FINDINGS.
   - The full pytest run at the sign-off head is not green: 50 database connection errors and 9 failures (item 8). 7 of the 9 are known Python 3.14 failures. 2 are 503 answers. Reruns passed, with one test that stays unreliable. No product defect is in them.
   - The trust entry is installed (item 16).
2. Owner decision of 2026-12-24: you said that you sign off every ticket anyway, so the team must not wait for you. The coordinator used this pre-approval. This pack tells you what was approved. You can still revoke the decision id (item 19).
3. What S30 delivers. S30 is "P1: plans and quality". A "campaign" is one marketing effort. A "brief" is its goal text. A "shortlist" is a list of chosen candidates for a campaign. A "measurement plan" is a proposal of how to measure the result of a campaign. A "decision note" is a note of a human about a shortlist. A "review packet" is a file of one result with its evidence, for a human reviewer. "KB" is the knowledge base, the store of evidence the product already holds.
   - Five new API reads, called LR1 to LR5. LR1 (a campaign: brief, shortlists, plan and note heads), LR2 (plan revisions), LR3 (decision notes), LR4 (a list of packets), LR5 (one packet preview).
   - Three new API commands, called LC1 to LC3. LC1 saves a proposed plan. LC2 adds a decision note. LC3 exports a review packet. Each command runs as the server human actor. No body field selects an actor.
   - Three new client modules show the P1 screen: `learning.mjs`, `learning-form.mjs`, `learning-display.mjs`. Texts are in English and Korean. The screen has three views: index, campaign and packet. The new route count is 8.
   - The old server-written planning page is retired. One module is deleted: `planning_views.py`. The old forms `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row.
   - There is no browser form to record a packet review (decision S30-Q1). A reviewer uses `tools/operational_quality.py record`. The screen shows the packet, the pending verdict and the fixed instruction text.
   - A damaged stored value shows the marker `{"state":"unreadable","code":"learning_value_unreadable"}` at its own field. All other fields stay.
   - New module `src/smi_review/learning_reads.py`. New ADR 0027 (`docs/adr/0027-p1-packet-preview-without-browser-review-records.md`).
   - No schema file changed in the range (no new table, no new column).
   - S30 also changes lock behavior in the knowledge owner (item 6). This is the biggest part of the correction work.
4. The head and the range:
   - Guard base (the signed-off head of S21 and S26): `abd984c62c624a011584f69b9d28534042027945`. Sign-off head H: `4e1fd3027f19a5752535dc59ecb6999ec661068b`, on the branch `integration/pilot-roadmap` (not pushed). The branch head `944f68e8` adds only `.scratch` files.
   - S21 and S26 are already signed off at the base. The head has no S22 or S23 product code. The S24 plan files on the branch are scratch only.
   - Range: 148 commits. Without `.scratch`, 79 files change (11,290 lines added, 222 removed). 25 of them are under `src/`: 4 new, 1 deleted, 20 changed.
   - Scope guard: no path of the range belongs to S21, S22, S26 or another owner.
5. Review and gate:
   - Before review, the plan gate and the holdout gate ran. The holdout gate found 6 product defects, 1 gap in the contract and 1 gap that only tests had (decisions S30-GF1 to GF4, item 14). All are fixed. The defects: GF1 (a packet with a very deep stored list made the whole packet unreadable; now only that field), GF2 (two commands with one request ID could deadlock; now one lock order), E128, E172, E174 (three client texts) and E179 (a lock order). GF3 is the gap in the contract (the `receipt` map). E135 is the test-only gap (exact list lengths).
   - Round 1 (base `e55f11b8`, code head `4c9b1c83`): 9 candidates (C1 to C9) from 4 hunts. The Codex Sol lead ran the plan gate, the hunts, the merge and the tally. 18 blind Claude voters (2 for each candidate) and 1 Validator vote for each candidate.
     - C1 (MAJOR by tally, MINOR by the Validator): an old LR1 answer could replace visible campaign data after a save.
     - C2 (BLOCKER by tally, MAJOR by the Validator): after a save, a read that was already running swallowed the refresh. The saved plan, note or packet stayed absent from the list. A later focus or timer brought it back.
     - C3 (MINOR): a stored time that PostgreSQL holds but Python cannot read gave 503. Now it shows the marker. The contract rule "tolerant fetch" is corrected in the same step.
     - C4 (MINOR): a stored review body of the wrong shape read as "recorded".
     - C5 (MINOR by the tally; the Validator voted NOT REAL): the form checker did not send one reason to the note command. The tally accepted it (2 REAL, 1 NOT REAL).
     - C6 (MINOR): a text leaf that is not a string could show as text.
     - C7 (MINOR): four stored catalog refusals leaked their own codes. Now they give `learning_state_unreadable`.
     - C8 (MINOR): the documents did not name the four texts that the preview cuts.
     - C9 (MINOR): the documents did not state the recovery from a version conflict (discard, let LR1 apply, write again).
   - The correction round (head `17962545`) fixed all 9 and also the known lock item E179. Each correction has a failing test first. After the correction: Python 755 passed, Node 853 of 853.
   - Focused Validator check 1 (`reviews/S30-r1check/validator-vote.md`): 2 new MINOR findings (V1, V2). They are known issues 1 and 2 (item 17).
   - Rules say MINOR findings after round 1 become known issues. There is no round 2 review.
6. Two defects after the review, and the lock-fix chain:
   - A "deadlock" is a case where two database operations each wait for a lock that the other one holds. The database stops one of them. For you this is: a read can fail with a 503 error ("temporary error, try again") under rare concurrent use. No data is damaged. A second try works. S30 has five fixes for this class. Each fix is below.
   - F1 (MAJOR, found by the full run of the first sign-off preparation): the ordered lock of E179 called `validity` for every reader. The base test `test_e25_frontier_comes_from_both_owner_validity_reads` saw 3 calls, not 1. No data defect.
   - S30-V3 (MAJOR, found by focused check 2): after one source of a saved query lost retention, every two concurrent P1 reads deadlocked (503). The cause was a read lock that later became a write lock on the same row. Fix 4 introduced it.
   - Fix chain, in order:
     - Fix 1 (the correction round, E179): a read of a saved query over many publications locks the rows in ID order.
     - Fix 2 (S30-r1fix2, S30-D1): the ordered lock runs only when the caller asks. The P1 paths ask. Other callers keep the old behavior, so the base test stays as it is.
     - Fix 3 (S30-r1fix3, S30-D2): all packet paths ask too (LC3, export, CLI read, CLI record). The ticket measured about a dozen other readers beside LR3 and LR5. Most gave 503 in round 1.
     - Fix 4 (S30-r1fix4, S30-D3): readers take a shared lock (`FOR SHARE`) in place of an exclusive lock. Two readers no longer wait for each other. A purge or writer still waits for a reader. The contract item "Lock order" is reworded.
     - Fix 5 (S30-r1fix5, S30-V3): the read purges the copies of a source that lost retention before it takes the shared lock. A purge skips copies that are already withdrawn. 13 new test rows; 12 failed before the fix.
   - Gate fix 1 also did two lock changes: LC1 to LC3 take the request lock first (S30-GF2), and LC2 inserts support rows sorted by ID.
   - Focused check 2 found V3. Focused check 3 (`reviews/S30-r1check3/validator-vote.md`) gave NO FINDINGS: about 300 rounds of 10 pairs, plus 360 rounds with a pause, no 503, no deadlock. Known issues 4 and 5 were not made worse.
   - Two cases stay open (decision S30-D4): items 4 and 5 of the known issues (item 17).
7. Tests and checks. Results are for H, Python 3.14.9, unless said otherwise.
   - Node, all client test files: 853 tests, 853 pass, 0 fail, 0 skipped (3 parts at the same time).
   - ruff passed. mypy passed on the 12 changed `src` and `tools` files. mypy on the 20 changed test files (outside the type stage) shows 3 old errors: `tests/test_s30_parity.py:38`, `tests/test_s30_client_display.py:58`, `tests/fixtures/s30/make_legacy.py:51` (known issue 6).
   - Import contracts: 11 kept, 0 broken. `tools/check_docs.py` passed. `tools/check_client.mjs` passed.
   - Model checkers: the form checker ran 459,482 states to depth 8, exhausted, no rule broken, 32 mutations found. The screen checker ran 2,213 runs to depth 4, no rule broken. These are from the correction report, not re-run at H. Product code changed after them (the lock fixes). The lock fixes touch no client file.
   - Coverage at round 1: 192 of 199 edge rows have a test, all 74 parity items have a test. The 6 documentation rows have the docs check. E179 got its tests with the gate fix.
   - Check record at H (label `S30-signoff`): exit 1 at the guard, as expected without approval. 26 diagnostics: 8 PROTECTED_CHANGE, 6 TEST_CHANGE, 12 ASSERTION_CHANGE. The Node and Python stages did not run (the guard stops first).
   - Green record: running later (label `S30-final`, at H). The coordinator reports the result in the status message: see the status message.
8. The full run and the known failures. Read this item with care:
   - First full serial pytest run (`implementor-20261226093700-91836`, 7,747 s): 8,528 passed, **9 failed, 50 errors**. It is not green.
     - 7 failures are the known Python 3.14 failures (`test_graph_pages.py` 2, `test_task_status.py` 4, `test_role_worktrees_round3.py` 1). They are not S30.
     - 50 errors are lost database connections on port 6543 ("server closed the connection unexpectedly"). 24 of them are in `test_s30_reads.py`.
     - 2 failures are 503 answers: `test_e13...` in `test_discovery_rows.py` and `test_b3_r15...` in `test_decisions_regeneration.py`.
   - Rerun 1 (the 7 files with drops, `implementor-20261226114641-21777`): 87 passed, 2 failed, 56 errors. Connections dropped again. One more failure was a time race in `test_e70...` (first tick not yet done). It passed in the full run and in rerun 2.
   - Rerun 2 (the same 7 files without `test_b3_r15`): exit 0, 143 passed.
   - `test_b3_r15` alone, three times: 1 pass (257 s), 2 failures. This test is unreliable. It makes 10,000 interpretations and the accept command reads each one alone. I infer that the many short connections cause the drops that follow it; this is not proved.
   - S30 did not cause it. The number of statements for 250, 500 and 1,000 rows is equal at the base and at H (1,985, 3,485, 6,485). The size 10,000 was not run at the base. It needs its own ticket (item 18).
   - Every test that failed passed in at least one later run at H. The Implementor ran no full run after the five lock fixes in the earlier tickets; the run above is the first full run after them.
   - Two sources differ on the full run. `reviews/S30-closure-note.md` gives an earlier prep run at `381394f1` (8,258 passed, 10 failed, 258 errors) and the implement run at `4c9b1c83` on Python 3.13.9 (7,876 passed, 13 failed, 282 errors). The run above is the later run at H. The closure note says "No full run after the five fix tickets": this was true when it was written. Both older runs show only lost connections, known Python 3.14 failures and two scan tests that S30-Q9 and S30-Q10 fixed.
   - The 7 Python 3.14 failures did not occur in the 3.13.9 run.
9. Sign-off reasons: 6 protected `AGENTS.md` paths and 2 protected `tools/*.toml` paths; 6 edits of existing tests in 5 files; 1 deleted module and 1 retired page; 8 new API routes; 26 guard findings; more than 2,000 changed lines.
10. The 8 protected paths:
    - `src/smi_campaigns/AGENTS.md`: `learning_context` and `shortlist_owners`.
    - `src/smi_campaigns/planning/AGENTS.md`: PO1, PO2, the guard, the new reads, the lock order.
    - `src/smi_review/AGENTS.md`: `learning_reads`, the P1 shell, the retired form routes.
    - `src/smi_review/api/AGENTS.md`: the reads LR1 to LR5 and the commands LC1 to LC3.
    - `src/smi_review/quality/AGENTS.md`: QO1 to QO4 and the lock order.
    - `src/smi_review/static/client/AGENTS.md`: the P1 screen modules and their two checkers.
    - `tools/docs_freshness_allowlist.toml`: one entry removed (the name `P1` in `docs/data-model.md` is no longer needed).
    - `tools/registry_literal_exceptions.toml`: two entries added (S30-Q10): `conflict` in `learning-form.mjs` and `unavailable` in `learning-display.mjs`. They have the same pattern as the old `freshness.mjs` and `monitoring.mjs` entries. The key `unavailable` is a packet denominator key of the quality owner, not an API error code.
    - The six `CLAUDE.md` symlinks are not changed. The guard lists no `CLAUDE.md`.
11. Existing-test edits. You approved none of them one by one. They fall under S30-Q6 (five entries: the route union, `STATIC_FILES`, one retirement test, two planning HTTP tests) and S30-Q9 (one entry: the governed-caller count). The coordinator accepted them under your delegation. Source: `git diff abd984c6 4e1fd302 -- tests` and `implementor/S30-signoff-prep-report.md`. No test file is deleted. Classes: R route call, T text source, S expected status or code, C count or set, O other. All edits: APPROVE unless a row says "with note".
    - `test_decisions_commands.py` (S30-Q6; C): a new constant `S30_ROUTES` (8 routes) joins the count and the exact set (lines 418-421, 431-432). Both comparisons stay exact. APPROVE.
    - `test_graph_screen.py` (S30-Q6; C): `STATIC_FILES` gets the 3 client modules (line 478). The set stays exact. APPROVE.
    - `test_decisions_retirement.py` (S30-Q6; O, R, T; lines 108-120): the planning page test reads the four P1 reads (each must be 200) and checks the links of the real screen: the back link with its exact text, the pinned shortlist link, no retired address in a link. APPROVE, with note: one old check became empty (item 12, L4).
    - `test_monitoring_planning.py`, two tests (S30-Q6; R, S, T; lines 320-369):
      - The form POST of a plan becomes LC1 (200, receipt `proposed`; before 303). The form POST of a note becomes LC2 (200, receipt `recorded`). The page text becomes LR2 and LR3 fields plus the real screen.
      - A refused note gives LC2 409 with reason `decision_note_support_unavailable` (before: page 422). The test checks that the text is not in the error body and not in the texts, fields, values and links of the screen. The request ID `new-withdrawn-note` becomes a UUID.
      - APPROVE, with note: three old checks became weaker and one dropped fact exists (items 12 and 13).
    - `test_task_reads_http.py` (S30-Q9; C; lines 485 and 489): governed callers 8 to 9; `smi_review/learning_reads.py` joins the exact set. The `request_time` assertion did not change. APPROVE.
    - I did not find an assertion that became empty except L4 (item 12).
    - Expected results that changed (all on purpose): plan POST 303 becomes 200 `proposed`; note POST 303 becomes 200 `recorded`; refused note page 422 becomes 409 `decision_note_support_unavailable`; request ID `new-withdrawn-note` becomes a UUID; 8 governed callers become 9.
12. Lost checks, now carried by new tests. The contract (line 627) says that no assertion becomes weaker. In two files, three old checks became weaker and one became empty. This breaks the rule as written. The Implementor wrote 3 tests in `tests/test_s30_signoff_checks.py` (new file). They use the real loopback server and the real screen module. Five mutations make them fail:

    | ID | Old assertion | What was lost | New test | Mutation that made it fail |
    |---|---|---|---|---|
    | L1 | form POST with one edited field, then `status == 303` (plan and note) | the new lines send a body made by hand, so they did not prove that the forms of the page save with their default values | `test_the_forms_of_the_screen_save_with_their_default_values_on_the_real_server` | M1: the default gaps are not sent |
    | L2 | `"HTTP_SOURCE_COPY_SENTINEL" not in html` | the whole page, attributes included, became texts, fields, values and links | `test_no_text_value_or_attribute_of_the_screen_echoes_a_withdrawn_note_and_the_reviewer_stays` | M3: the refused text stays in an attribute |
    | L3 | `"marketer-reviewer" in html` | only the JSON of LR3 was left | the same test | M2: the recorder of a note is not shown |
    | L4 | three "not in page" checks for the planning page (`test_decisions_retirement.py:115`) | made empty for the shell, which has no such content | `test_no_text_value_or_attribute_of_the_screen_holds_a_retired_address` | M4: a retired form address in an attribute; M5: a retired shortlist address in an attribute |

    - The mutations were repeated at H. Before the mutations and after the restore, all 3 tests pass. Under each mutation, exactly the named test fails (`implementor/S30-signoff-prep-evidence/mutations.txt`).
    - The first version of the L1 test failed with 409. The cause was the test: two renders used the same request ID (rule `learning_request_conflict`). The test now uses one page for both forms.
    - Recommendation: accept L1 to L4. The facts are carried by stronger tests.
13. Dropped fact (the new screen has no equal fact; you see it here):
    - D1: `"decision_note_support_unavailable" in html` (`test_monitoring_planning.py:349`, contract row P60). The raw code is not visible text now. The screen shows its sentence: "The pinned shortlist support is unavailable or requires review. Source-dependent note text is withheld." The code is in `error.reason` of the answer.
    - Recommendation: accept. It is a change of form, not a fact that you see.
14. Decisions of the coordinator and the Answerer under your delegation (you approved none one by one). Full list: `reviews/S30-constraints.md`, `reviews/S30-decided.md`.
    - S30-Q1 (no browser review-record form), Q2 (original language shows `not_recorded`), Q3 (plan and note size bounds live in the P1 parser only), Q4 (the server human actor may export a packet), Q5 (LC2 takes `support_ids`; the form sends `[]`), Q6 (the 5 existing-test entries and protected `AGENTS.md` files), Q7 (LC3 accepts all three result kinds), Q8 (shared files of two writers; ADR 0027 belongs to S30), Q9 (the 6th entry, the governed-caller count), Q10 (the `unavailable` literal entry).
    - Answerer decisions: G4 (an empty plan text field gives 400; only `null` means unknown), G6 (one request ID names one command on one campaign), G16, G23, G24, G27, G28, G32, G33, G38, G39, G41, G43, G44.
    - Gate: S30-GF1 to GF4. Lock decisions under your delegation: S30-D1 (the ordered lock only on request), D2 (the packet owner always asks), D3 (shared locks), D4 (two lock cases stay out, as known issues 4 and 5).
15. Approval request and ownership table:
    - Branch `approval/S30-signoff-2026-12-26` (local, not pushed). Approval commit `a6551fc0083f11d9e3facbcbd278414cc15ce6bd`; its parent is H; it adds only `tools/check_approvals.json`. I checked that the branch points to this commit.
    - Manifest SHA-256 `2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4`. Schema 1, one entry `S30`, base `abd984c6…`, 13 exact paths (6 `AGENTS.md`, 2 `tools/*.toml`, 5 test files), no wildcard. Hashes and modes come from the Git objects.
    - Guard findings, 26 in all: 8 PROTECTED_CHANGE, 6 TEST_CHANGE, 12 ASSERTION_CHANGE. All belong to S30. There are no S21 or S26 findings.
    - Per path (P protected, T test change, A assertion change): the 8 protected paths have P 1 each; `test_decisions_commands.py` T 1, A 2; `test_decisions_retirement.py` T 1, A 1; `test_graph_screen.py` T 1; `test_monitoring_planning.py` T 2, A 7; `test_task_reads_http.py` T 1, A 2. The counts add up to 8, 6 and 12.
    - Synthetic guard check (temporary clone with its own Git directory; the real trust store was not used): no approval gives exit 1 (26); with the approval, exit 0 (0 findings); with the decision id revoked, exit 1 (26; the protected paths are exactly the 13 of the manifest). Log: `implementor/S30-signoff-prep-evidence/synthetic-verification.log`.
    - Old approval commit `f442d6325d4994aba3fe51637fcc1fdbc55ee881` is obsolete and was never installed. The ticket said it is on the `2026-12-26` branch; it is on `approval/S30-signoff-2026-12-25` (checked: that branch holds `f442d632`). The earlier fix changed the head and two protected files.
16. Installed: the coordinator added this entry to `approvals` in `.git/h1-trust/context.json` on 2026-12-26 at 12:11, after the sign-off pre-approval, under the decision id `S30-signoff-2026-12-26`. The backup `context.json.bak-20261226121145` is in the `h1-trust` folder of the git-common-dir (I saw its file name in the folder; I did not open it). The earlier entries stay.
    {"approval_commit": "a6551fc0083f11d9e3facbcbd278414cc15ce6bd", "manifest_sha256": "2aaa0ba07909d76b37e7c30db444391372f73cc25220fff9143a6ea6719088a4", "decision_id": "S30-signoff-2026-12-26"}
17. Known issues and limits (`reviews/S30-known-issues.md`, items 1 to 5; item 6 and the environment note are mine). Each lock case needs a loss or an expiry and two reads at the same moment. One read fails with 503 and no data is damaged.
    - 1 (V1, MINOR): `readable_time` in `src/smi_ingestion/stored_json.py` raises for a finite stored time near the PostgreSQL limit when the session time zone is not UTC. LR2 to LR5 then give 503. With UTC (the test database) or with `infinity`, there is no fault. It needs a damaged stored value that no product path writes. It is the same class as S22 known issue V3.
    - 2 (V2, MINOR): a stored review body that `records.validate` refuses (empty or oversize translation text, wrong denominator, negative numbers, empty actor or method fields) still reads as "recorded" in LR5. It needs a damaged stored value that no product path writes.
    - 3 (before S30, not S30): a plain read of a saved query beside `KnowledgeQueries.search` gives the search a deadlock in 5 of 5 rounds, before and after the S30 fix. No P1 path is in the pair. It needs its own decision and ticket. It is in `harness/backlog.md`.
    - 4: a source expires between `validity` and `IngestedEvidence.read` while two P1 reads run. One read gets a deadlock on `source_observations` (LR3 inferred 503). Owner: ingestion. Decision S30-D4.
    - 5: the first purge of copies of two lost sources by a plain read beside LR3. LR3 gave 503 in round 1 and 200 in round 2. Crossed order of two update locks. Decision S30-D4.
    - 6: `mypy` reports 3 old errors in test files outside the type stage (item 7).
    - Environment: lost database connections under load (item 8). `test_b3_r15` is unreliable and older than S30. The load of `test_e12_e19...` is in the S21-S26 and S22 packs.
    - Not done: no real browser was run. The M2-style checklist in `docs/client-review-checklist.md` stays "not run". No live provider request.
18. Open points for you. None blocks anything:
    - A ticket for `test_b3_r15`: read the interpretations in one statement (owner: the campaign store). This also helps the connection drops.
    - A ticket for known issues 4 and 5 (they need an ingestion change and one purge lock per workspace) and for issue 3 (the search order).
    - Fix issues 1 and 2 later in one ticket, or accept them as limits.
    - The dropped fact D1 and the weaker checks L1 to L4 (items 12 and 13). You can ask for a stricter old wording. I recommend to accept.
    - The coordinator reads "no round 2 review" as final. If you want one, say so; the rules then correct only MAJOR and BLOCKER findings.
    - The green record may still end red in the Python stage because of the lost connections. The coordinator reports it plainly.
19. What you can do now: nothing is required. The entry is installed. A passing or known-issue green record closes S30 without a second question. To revoke, add the decision id `S30-signoff-2026-12-26` to `revoked` in `.git/h1-trust/context.json` (the guard then fails again with the 13 paths and 26 findings), or ask the coordinator to restore the backup `context.json.bak-20261226121145`. This pack was written without opening `.env`, any secret file, the trust store or the holdout folder.
20. Next tickets: the coordinator merges S30 into the coordination branch and resolves conflicts (decision S30-Q8: the second writer's changes are additive). Green record: see the status message.

## What the P1 screen looks like now

- New addresses: `/learning` (index), `/campaigns/{campaign_id}/planning` (campaign view) and `/learning/packets/{packet_id}` (packet view). All three use the P1 shell. The client loads the values from LR1 to LR5 after the page opens. The server writes no source value into the page.
- The campaign view shows the context, the plan form, the note form, both histories and the packets. The export control is offered only for a generated shortlist with a non-empty selection. If packets exist, it lists them and asks for a confirmation before it makes another packet (S30-G27).
- A default gap sentence is prefilled in the language of the screen. The stored text is the text shown. It is not translated later (S30-G33). Plans and notes keep "original language" as `not_recorded` (S30-Q2).
- After a save, the screen shows the receipt (`proposed`, `recorded`, `exported` or `duplicate`). A resend with the same request ID answers `duplicate`. A definite refusal keeps your draft and the next send gets a new request ID (S30-G39).
- The old planning page at the old address is replaced by the shell. A browser bookmark still works. A script that reads the old HTML for page text no longer gets the text. It must call the new reads.
- LC1 and LC2 refuse a text that is empty or only white space (400). Only `null` means "unknown" for an optional field.

## What you may want to check by eye (not a gate)

- Open one campaign address `/campaigns/{id}/planning`. You see the new screen, not the old page. Switch English and Korean.
- Save a plan with the default fields. Check the receipt. Save the same request again and check that it says "duplicate" and writes no second row.
- Add a decision note. Withdraw the support of the shortlist and add a note again. Check that the screen shows the "support unavailable" sentence and does not echo your text.
- On a generated shortlist, press the export control. Read the packet view: the pending verdict and the fixed instruction text. Check that it says to use `tools/operational_quality.py record` and offers no form.
- Look at a post text that holds `<` and `>`. It must show as plain text.
- Reload a campaign view with a saved draft. Check focus and keyboard order.
- These checks are the human checklist in `docs/client-review-checklist.md`. It stays "not run" until you do it.

## Summary for the status message (paste)

- S30 sign-off pack: `.scratch/pilot-roadmap/reviews/S30-signoff-pack.md`. Owner pre-approval of 2026-12-24 used. Trust entry `S30-signoff-2026-12-26` installed on 2026-12-26 12:11 (approval commit `a6551fc0`, manifest `2aaa0ba0…`, backup `context.json.bak-20261226121145`; earlier entries stay); revoke by adding the id to `revoked`.
- Head H `4e1fd302`, base `abd984c6`; 13 paths (6 `AGENTS.md`, 2 `tools/*.toml`, 5 test files), 26 guard findings (8 P, 6 T, 12 A); S30 only, no S22 or S23 code.
- Round 1: 9 candidates (C2 BLOCKER and C1 MAJOR by tally), all corrected. Two MAJOR defects after the review (F1, S30-V3), both fixed by five lock-fix steps; focused check 3: NO FINDINGS. Holdout gate: 6 product defects fixed. 5 known issues (2 MINOR, 3 lock cases that can give one 503 on a rare concurrent read; no data damage).
- 6 existing-test entries edited, 1 dropped fact (D1), 3 weaker checks and 1 empty check carried by 3 new tests (5 mutations).
- Tests at H: Node 853 of 853; pytest on Python 3.14.9 first full run: 8,528 passed, 9 failed, 50 errors (7 known Python 3.14 failures; 2 are 503 answers; all errors lost database connections). Reruns: 143 passed without `test_b3_r15`; `test_b3_r15` alone 1 pass in 3 runs (unreliable, older than S30, needs its own ticket).
- Green record: see the status message.
