# S20 plan notes (Implementor)

Goal: write the S20 contract for the M1 monitoring workspace. The contract is `contracts/S20-contract.md`. These notes hold the reasoning, the options and the questions for the product owner. Checked by reading at `f42c03f8`. I ran no test for this plan.

## Inputs read

- Spec 20 and its neighbours 21–24; `decisions/002` (W02) and `decisions/003`; the owner answers D8 and C3; the shared contract; the M1 design; `analysis/fr-proposal-compliance/g5-monitoring.md`.
- S16 and S18 contracts, S18 known issues and retro notes, the edge-case catalog, the active Implementor lessons.
- The recent, polling, alert, semantic and snapshot owners; the runtime volume component; the legacy pages; the S16 adapter; the client registration; each test that names a monitoring page or a method version.

## Lessons applied

- IMPLEM-011, 017: AC14 names each fact with its start and every end event, has R1–R12, and one control table. AC15 has a positive oracle and a mutation for each rule, and a cost limit of 5 minutes.
- IMPLEM-004: the depth check runs before the decode, so Python 3.12 and 3.14 agree (AC7).
- IMPLEM-010: the MC4 version check and the MC2 interval check hold the owner lock with the write.
- IMPLEM-014: all existing-test edits are in one table and one question (S20-Q8).
- IMPLEM-015, 020: each client value has an upper bound; each capped list has a count; the worst page uses U+0001.
- IMPLEM-016: the docs name the exact versions.
- IMPLEM-019, 021: the saved request comes before current-state checks; `compose_governed` gets `request_time`.
- IMPLEM-022: one recorded real response for each stub. IMPLEM-023: `activation_blockers` comes from the same validators as MC2.

## Facts that shaped the contract

1. The spec needs W02 for more than a labelled gap. S20-A04 has two halves: without a recorded acceptance each composition builds version 1; with it, the change selects the live-page versions. I found no dated acceptance record. `decisions/002` still says "Status: open", and D8 says "Accept W02 when S20 is planned, not now". The ticket sentence says that W02 is accepted at this plan, but `decisions/002` asks for a recorded human acceptance. See S20-Q1.
2. The recent owner has no validity port, so a governed M1 read is not possible today. AC6 adds it.
3. A resumed activation can name an interval that already has an uncertain, discarded or collected attempt. `run_due` then returns that attempt each time and never moves on. The topic looks active and collects nothing. `tests/test_live_recent.py:312-334` pins this owner behavior, so the contract adds an optional owner argument and does not change the default. See S20-Q10.
4. `run_due` moves past an offline window with `duplicate`, so that case needs no refusal.
5. The runtime uses only a baseline of the same activation. The first window after a pause and resume has no baseline. M1 shows this (compliance finding 4).
6. The runtime request ID holds the method version. After enablement, each old collected pair with only a version 1 result gets one new assessment. See S20-Q3.
7. The history lists stop at 100 rows and each row is a full read. AC2 and AC3 use pages, so older rows are reachable.
8. A semantic read removes judgments permanently when support is lost. This is installed behavior and stays.
9. `RecentPolling` in the review application has no live configuration. M1 therefore shows the live gates only through the capability read and the attempt reasons. It cannot state that the worker is ready.
10. The kept alert page shows a saturated count as an exact count. S19 ruling G19 gives the truthful label to S20.

## Risks

- The spec says size M. The estimate in Risk flags is nearer to L: 15 routes, a validity port and a reducer with a checker. The work can be divided into three commits: owner reads and routes; screen and parity; enablement and W02 documents.
- The checker cost is not measured. Two topics and a second writer can make the state space large. If the default profile exceeds 5 minutes, I reduce the per-event counts and report the coverage that is lost.
- The diff size is an estimate from S16 and S18, not a measurement.

## Questions for the product owner

**S20-Q1 — W02 acceptance.** Do you accept W02 now, and may S20 enable the live-page versions? The three rules are: (1) the receipt time is only an upper bound on capture and measurement time; (2) a page with no next token is a complete sample of the provider's results for the literal query, with market coverage unknown; (3) a saturated window supports only a lower-bound crossing claim.
- (a) Accept all three rules for the two installed live-page versions and for the versions that S23 and S24 will define, as the draft says. S20 changes both compositions, ADR 0019, ADR 0023, `docs/monitoring.md` and the decision status in one separate commit. An owner record file holds the name, the date and the scope.
- (b) Accept only for the two installed versions. S23 and S24 ask again.
- (c) Do not accept now. S20 ships with version 1, and live pairs stay `not_assessable`.
- Recommendation: (a).

**S20-Q2 — Which old pages does S20 retire?**
- (a) All monitoring pages. The promotion and investigation forms then have no place until S22.
- (b) Topic, capture and assessment pages and their five form routes. The window page (promotion form) and the two alert pages (investigation form) stay until S22, and M1 links to them.
- (c) None. This does not agree with S20-A05.
- Recommendation: (b).

**S20-Q3 — Old version 1 pairs after enablement.** Each old same-activation pair gets one new assessment, so an alert can appear for an old window.
- (a) Accept. The alert shows the original window times.
- (b) Limit the runtime to windows collected after the enablement. This needs a stored start time.
- Recommendation: (a).

**S20-Q4 — Request identity of pause and offline collection.** The owners store no request ID for these two commands.
- (a) Keep them idempotent by activation ID and by topic and window end. No table change. The person who paused is not recorded.
- (b) Add columns for the request, the person and the time of a pause. This needs a migration.
- Recommendation: (a) for S20.

**S20-Q5 — Source policy and thresholds.** Do they stay trusted operator work, shown read-only in M1?
- (a) Yes. (b) Add browser commands, with a new authority design.
- Recommendation: (a).

**S20-Q6 — Snapshot investigations in M1.**
- (a) A read-only list of the newest 50 with links to the existing pages. (b) Replace the snapshot pages now.
- Recommendation: (a).

**S20-Q7 — Activation from the browser.** Today only trusted Python and the CLI activate recurring collection.
- (a) The configured monitoring operator can activate and pause in M1, with an explicit confirmation of the version and the first interval. The worker gates, the credentials and the cost limits stay separate.
- (b) Keep activation in the CLI and show only its state. This does not agree with the spec's user outcome.
- Recommendation: (a).

**S20-Q8 — Protected files and existing tests.** May S20 edit the six `AGENTS.md` files under Interfaces touched and the 21 existing test entries in the Risk flags table, exactly as listed there?
- (a) Yes, as listed. (b) Yes, without the entries that depend on S20-Q1. (c) No.
- Recommendation: (a) with an accepted S20-Q1, else (b).

**S20-Q9 — Labels on the kept English alert pages.** May S20 add "at least" before a lower-bound count on these pages?
- (a) Yes. (b) Leave the pages until S22; they then show a lower bound as an exact count after enablement.
- Recommendation: (a).

**S20-Q10 — Resume on an interval that was already attempted.**
- (a) M1 refuses it with `monitoring_poll_interval_attempted` and suggests the next free boundary. The CLI and Python calls do not change.
- (b) Refuse it for all callers. This changes a pinned test.
- (c) Allow it. The topic can stay blocked with no collection.
- Recommendation: (a).

## Gap merge

Inputs: `reviews/S20-constraints.md`, `reviews/S20-contract-gaps.md`, the DECISION and RULE lines of `answers/S20-ans-gate-decisions.md` and `answers/S20-g1-ans-decisions.md`. Checked by reading at `494c827e`; the product code is equal to `f42c03f8`. I ran no test. A script checked the row numbers, the column counts, the AC coverage, the gap coverage and the reason count.

The questions S20-Q1 to S20-Q10 above are answered. The constraints file has the answers.

### Changes in the contract

1. Header: the marks name binding decisions. W02 is accepted.
2. Definitions: GET parser rules (G17); head rule (G4); request digest (G7); receipt table (G8); `stalled` and the run-time checks (G3); blocker order and codes (G1, G2); action predicates (G11 to G14); 54 reasons in place of 49; text codes and result statement (G24); owner exceptions.
3. AC1 to AC3: `request_id` on revisions (G18), order ties, MR7 topic rule (G16), MR8 `windows`, the comparison keys, the MR9 keys.
4. AC4 and AC5: owner orders of MC2, MC4 and MC6 (G3, G5, G6, G14); replay with unchanged configuration (G15); pause with no document read (G10).
5. AC7: `instant()` (G25). AC9 and AC17: the accepted W02, the enablement commit and the owner record file (Q1, Q8).
6. AC11, AC13, AC14, AC16: shell paths (G29), forms (G23), read after a receipt (G19), `openExisting` (G20), read-only confirmation (G21), already paused (G9), focus (G28). New rules R13 and R14.
7. AC15: depth and state bounds in place of a time.
8. Rows: E12 to E115 keep their numbers. Changed: E15, E22, E33, E34, E50, E52, E59, E75, E76, E78, E96, E105, E109, E110, E115. New: E116 to E159. Each of G1 to G29 has a row.
9. Parity: P01 to P81 keep their numbers. Changed: P01, P05, P25, P44 to P48, P58, P65 to P67. New: P82 to P114 (browser titles, hidden fields, required marks, empty states, the embedded window, the five form routes with their success and recovery steps).
10. Interfaces and Risk flags: each owner change with its AC and its rows; the complete list of tests that S20 reaches and does not change.

### Items that could not be tested

| Item | Now |
|---|---|
| Order ties | AC1 to AC3 state each direction; E156 |
| MR9 keys | AC3; E157 |
| MR8 `windows` | `{baseline, detection}` and `{window}`; AC3 |
| `result_statement` | ten keys with closed codes and data keys; E150 |
| AC15 cost | depth 8, 2,000,000 states |
| AC9 bullet 2 and E115 | a check of the enablement commit and its parent |
| Blocker order | the MC2 order; E59, E117 |
| E34 | API in E34, shell in E155 |
| E22 | the five M1 keys and the owner keys of each version; AC3 |

### Statements that did not match the code

- The contract added two codes to the polling registry. `tests/test_h3_registry_golden.py` pins the exact sets, and it is not in the 21 entries of S20-Q8. The owners now raise exceptions with no code, and the M1 adapter gives the reasons. The registries do not change (E158).
- The contract said that `tools/` does not change. The client scan refuses the literals `conflict` and `unavailable` in a new client module without an exception entry, as in S16. The contract now names the entries.
- E50 rewrote sentences that `test_r92` pins. E50 now lists the files that change and the sentences that stay. The rows OFR-C01 and R2-STREAM do not state that the versions are disabled, so they stay. The plan generator sets each decision to `open` in code, so its generated decision entries stay a planning snapshot.
- `docs/monitoring.md` has a pinned heading list (`test_r26`). S20 adds no heading there.
- The MC4 order was not the owner order (observation limit before the route, end rules before the existing window).

### Interpretations to confirm at the gate

- **G4 and topic creation.** The rule makes 0 invalid on each command that carries `expected_head`. MC1 used 0 to create a topic. MC1 now uses `null` for "no topic", as the locale preference command does. A conflict body then reports `expected_head` 0, because the client accepts only integers there.
- **G3 evaluation instant.** At the present clock the run-time validator refuses each future end (`invalid_recent_x_window`, `live_x_indexing_delay`). The contract evaluates at the later of the read clock and the end plus 30 seconds. As a result, `window_minutes` 10,080 cannot be activated in M1, and 10,079 can.
- **G3 validator order.** MC2 runs only the validator with `activation=False`. The CLI and Python calls do not change, so they can still activate a topic that is then `stalled`.
- **G12.** `collect_offline` hides at 20,000 observations. MC4 can still succeed there for a file with only known captures (E126).
- **G11 to G13.** The constraints file has no line for these three gaps. The contract follows the RULE line of the decisions file.

### Lessons applied

- IMPLEM-011, 017: each new fact has its start and end events; R13 and R14 have a mutation each.
- IMPLEM-014: no test entry is added to the 21. The registry conflict is solved in the design.
- IMPLEM-010: each count check and its insert hold one lock. IMPLEM-023: the actions and blockers use the validators of the commands.
- IMPLEM-019: the saved request comes before the current-state checks. IMPLEM-021: one owner clock value for each read.
- IMPLEM-004: the time range error has one result for each caller. IMPLEM-015, 020: MR9 has a cut, a count and a flag.
- IMPLEM-016: each document change names its file. IMPLEM-022: the receipts and reads come from real rows.
