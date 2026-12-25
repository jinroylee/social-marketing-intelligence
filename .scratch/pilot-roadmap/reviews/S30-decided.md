# S30 decided points, known limits and the expected guard result (do not report these again without new evidence)

## Decided
- S30-Q1 to Q10, the S30-G lines and S30-GF1 to GF4: reviews/S30-constraints.md (binding). The contract gaps and the items that could not be tested as written: reviews/S30-contract-gaps.md, merged into the contract.
- S30-Q1: no browser review-record form; a reviewer submits through `tools/operational_quality.py record`; P1 shows the packet, the pending verdict and the fixed instruction text.
- S30-Q2: "original language" shows `not_recorded` for each text; the text stays unchanged; no guess of a language.
- S30-Q3: the bounds of plans and notes (plan text 2,000, gaps 20 x 500, products 50 x 200, note 4,000, support IDs 100) live in the P1 parser only; the owner keeps its rules for Python callers; old long rows show through the reply rule.
- S30-Q4: the server human actor may export a packet (LC3), as for LC1 and LC2; no new setting.
- S30-Q5: LC2 accepts `support_ids`; the P1 form sends `[]` and has no picker.
- S30-Q6: five existing-test entries and the six protected AGENTS.md files, exactly as the contract lists them; Q9 adds the sixth entry.
- S30-Q7: LC3 accepts all three result kinds that the owner supports; the P1 screen offers the export only for a generated shortlist of the campaign.
- S30-Q8: the two writers share files (app.py, views.py, http.py, entry.mjs, catalogs.mjs, navigation.json, AGENTS.md files, docs, four existing tests); each edit is additive; ADR 0027 belongs to S30 (0026 to S26).
- S30-Q9: `tests/test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time`: the call count becomes 9 (S21 made it 8) and `smi_review/learning_reads.py` joins the path set; the `request_time` assertion stays.
- S30-Q10: a second entry in `tools/registry_literal_exceptions.toml`: `src/smi_review/static/client/learning-display.mjs`, literal `unavailable` (the LR5 packet denominator key of the quality owner, not an API error code).
- S30-G4: an optional plan text field that is empty or only white space gives 400 `invalid_learning_payload`; only `null` means unknown; the form sends `null` for a blank area.
- S30-G6: the owner read `request_holder(request_id)` runs inside the campaign lock (LC1, LC2) or the workspace advisory lock (LC3); the same request ID on another command or campaign gives 409 `learning_request_conflict`.
- S30-G16: `export_packet` is offered only for a generated shortlist with a non-empty selection and a current-KB method; `add_note` stays coarse; a support withdrawal stays a visible 409.
- S30-G23: lost permission gives governed data with null leaves; a withheld read is only for broken metadata or an expired lease; the client shows a withheld notice and no attribution.
- S30-G24: a shortlist with zero support rows counts as available, with a synthetic LR3 owner entry.
- S30-G27: for a shortlist that has a packet, the export control lists its existing packets and asks for a confirmation before it makes another.
- S30-G28: LR4 does not list a packet exported with `--include-synthetic`; `packet_count` and the cursor ignore it.
- S30-G32: an incomplete review with an uncorrected material error gives `failed` as the owner does; an incomplete review with no such error stays `pending`.
- S30-G33: a default gap sentence is prefilled in the UI locale; an untouched default follows a locale switch until the user edits it; the stored text is the text shown and is not translated later.
- S30-G38: no `checkSaved`; a `resend` with the same request ID returns `duplicate` and is the check.
- S30-G39: a definite refusal that is not 400 or 409 (403 CSRF, 413, 415, 404, 503 `human_action_required`) gives `refused`, keeps the draft and gives the next `submit` a new request ID; only a lost response, a network error or 503 `unavailable` gives `uncertain`.
- S30-G41: after a receipt the client drops the list pages behind the first page; "more" loads them again in order.
- S30-G43: drafts and an uncertain send stay in the mounted screen state per campaign across the plan, note and packet views and Back until a page load.
- S30-G44: the parity map records three drops as decision rows: the 200 shell for an unknown campaign, a "more shortlists" statement with `shortlist_count` for the 51st and older, and typed text kept in the draft after a refusal.

## Pre-review gate fixes (S30-GF1 to GF4)
Independent acceptance tests ran at the product head. The differences that they found were decided or fixed before this review:
- GF1 (E85, AC11): a packet manifest is read per key; `bounded` applies per key. A deep container (10,000 levels) in `input_support_ids` or `versions` gives the unreadable marker at that leaf only; `membership`, `membership_count`, `campaign_id` and the other leaves stay readable; HTTP 200.
- GF2 (E159, E160, G25): LC1, LC2 and LC3 take the request lock first (one lock order). LC3 takes the request lock (lock only) before `_view` and keeps its conflict decision at its place, so the check order of E160 does not change. Two concurrent calls with one request ID write one row; the other gets 409 `learning_request_conflict`; no deadlock, no 503.
- GF3: the `receipt` map (proposed, recorded, exported, duplicate) is accepted. AC15 lists 18 maps.
- GF4: rows E128, E172, E174, E179 and E135 bind as written. Fixes: E128 (`error.reason` leaf shows `learning.reason.unknown` for an unknown reason), E172 (`learning.plan.briefUnreadable` for an unreadable brief), E174 (a prefilled stored plan that is too long shows `learning.form.tooLong` or `tooMany` and offers no submit), E179 (`knowledge_assertions` locks in one fixed order, rows sorted by ID), E135 (the learning client tests that walk plans, notes, packets or sources assert exact lengths).

## Evidence at the review head
- Ticket base: `e55f11b819a1cb3c94ef3bdf931d0ca009f772c8`. Reviewed head: the coord head after the merge of the S30 gate fix. Writer 2 head is `871a9ea4`; the S30 product code is identical to it. The scope is `git diff e55f11b819a1cb3c94ef3bdf931d0ca009f772c8 871a9ea4 -- src tests tools docs pyproject.toml implementation-roadmap`.
- That range also holds S21 and S26 work (merged from coord, with their corrections). That work is reviewed and closed: do not report it. Hunt only the S30 files: `src/smi_review/learning_reads.py`, `src/smi_review/static/client/learning.mjs`, `learning-form.mjs`, `learning-display.mjs`, the S30 changes of `catalogs.mjs`, `entry.mjs`, `navigation.json`, `app.py`, `views.py`, `http.py`, `src/smi_review/planning_views.py` (removed), `src/smi_campaigns/planning/store.py`, `src/smi_campaigns/reads.py`, `src/smi_review/quality/`, `docs/evaluation.md`, `docs/planning.md`, the S30 lines of the other docs and ADR 0027, `tests/test_s30_*.py`, `tests/s30_support.py`, `tests/client/learning*`, `tests/fixtures/s30/`, and the five edited existing tests.
- Implementor full pytest (Python 3.13.9, writer 2, one run at code head `4c9b1c83`): 13 failed, 7,876 passed, 282 errors. 11 failures and all 282 errors are database connection drops (port 6543); they passed in a `--lf` rerun or alone. The 2 real failures (the scan tests) were decided (S30-Q9, S30-Q10) and fixed. The seven tests that fail only under Python 3.14 pass here. The gate fix came after: no full rerun; focused tests, the Node stage and the checker ran.
- Node: 789 of 789 at the round 1 code head; 843 of 843 after the gate fix. Model checker of the form reducer: default profile (depth 8) 452,246 states, exhausted, no rule broken; `--deep` (depth 12) is a separate command.
- Check record S30-r1 (inputs/S30-r1-check-record.json): recorder `S30-r1b`: guard stop only.
- Expected guard diagnostics (do not report them). Against the S30-only base `67d1388e`: 8 PROTECTED_CHANGE (the six AGENTS.md files, `tools/registry_literal_exceptions.toml` with its 2 entries, `tools/docs_freshness_allowlist.toml` with one removed entry), 6 TEST_CHANGE and 12 ASSERTION_CHANGE for the 6 approved existing-test entries (no assertion becomes weaker):
  1. `tests/test_monitoring_planning.py::test_independent_investigation_and_campaign_planning_http_paths` (LC1, LC2, LR2, LR3 in place of the form POSTs)
  2. same file, `test_note_error_page_does_not_echo_withdrawn_source_text`
  3. `tests/test_decisions_retirement.py` (the planning page lines)
  4. `tests/test_decisions_commands.py` (`S30_ROUTES` in the count and the union)
  5. `tests/test_graph_screen.py` (`STATIC_FILES`, three new client modules)
  6. `tests/test_task_reads_http.py` (S30-Q9)
  Against the ticket base `e55f11b` the recorder lists 15, 16 and 19; the difference holds S21 and S26 lines. Gate fix 1 changed three of the six AGENTS.md files again (planning, review, quality; the new lock order and the manifest rule) and added E135 length asserts in two S30 client tests (`learning-display.test.mjs`, `learning-parity.test.mjs`): not findings. After the guard, the static stages pass (ruff, mypy, import contracts 11 kept, `tools/check_docs.py`, `tools/check_client.mjs` with 4,126 catalog keys).
- Holdout tests (written by separate authors, not shown to the Implementor): not described here.

## Known limits
- No real browser was run; the screen is tested with a DOM shim and the real routes. The checklist in `docs/client-review-checklist.md` has the state "not run" (S25 and S35).
- No live provider request.
- Owner change outside the contract text: `note_page` and `add_note` read each shortlist before the locking transaction (`_shortlist_read`), as the old page did, because the knowledge readers open their own connections. A refusal is raised at its old place, so the PO1 order stays.
- The parity map calls the refused note form "(409)"; the old page gave 422 and `tests/fixtures/s30/legacy-statuses.json` records 422. LC2 gives 409 (AC7).
- The base page record cannot be made again: `make_legacy.py` needs the removed `planning_views.py`. The committed files and `MANIFEST.sha256` are the record.
- The status region `[data-learning-status]` speaks the status line of the form whose command answer came last (P05).
- Form model notes: e20 cannot be reached because e18 ends F8 at `submit` (a mutation breaks it another way); a tab with a draft and a stale head gets the version conflict until discard (R3, R10, E103); E158 holds for the trimmed value that is sent.
- Element stubs prove state and DOM contracts only.
- Coverage at round 1: 192 of 199 edge rows have a test; the six documentation rows have the docs check; E179 got its test with the gate fix.
- Intermittent database tests can fail at random in full runs and pass alone. They are not S30.
- The protected files and the 6 test entries wait for owner approval at sign-off (S30-Q6; pre-approved).
- Round 2 and 3 correct only MAJOR and BLOCKER findings; MINOR findings become known issues.
- Known open defect (E179, G25): with four concurrent calls (two LR3 reads, one LC2 command, one LR5 read) a lock conflict can still give 503 to the LR3 reads. The Implementor fixed the LR3/LC2 order at gate fix 1, and a rare case remains. The correction round fixes it. Report it only with new evidence (a different pair of calls or a different lock).
