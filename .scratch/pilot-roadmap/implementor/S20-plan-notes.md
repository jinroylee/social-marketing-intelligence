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
