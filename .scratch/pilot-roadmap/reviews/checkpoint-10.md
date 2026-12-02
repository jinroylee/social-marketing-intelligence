# Owner checkpoint at 10 completed spec tickets (2026-12-01)

Completed spec tickets: S01-S04, S06, S07, S19, S09, S10, S11 (S11 closed 2026-12-01). Harness tickets H1-H5 are closed and do not count. H6 is not started. Next spec ticket: roadmap row 11, S17 graph-reads. The coordinator does not dispatch it until you finish this checkpoint.

Each decision has a recommendation (R). Reply "approve all recommendations", or give a decision per number.

## D1. Coordinator tool fixes (backlog lines marked PREFLIGHT-ELIGIBLE, and the H4 preflight proposal)
Sources: harness/backlog.md lines 66-68, 97, 108-112.
1. Waiter: report a role turn that ended with no result file (herdr state idle or error for 10 minutes), the OpenAI content notice and Claude limit text. Cost in S11: about 6 h idle; S10: 40 min.
2. Preflight `codex_status`: read `Permissions:` and the limit lines without the "OpenAI Codex" header (a short pane hides it). Found today; workaround `--no-status` used once.
3. Respawn step: commit roles.json and render the routes again (S10, S11 holds).
4. Holdout self-check before the gate: stop when setup or fixture errors are above 0 (5 tickets cite it).
5. Post-reboot check: Docker, PostgreSQL, worktrees, roles.json terminals, reader generations (4 tickets).
6. H4 proposal: refuse a correction dispatch unless accepted.md quotes each Answerer RULE word for word and marks each Validator instruction for it "superseded" or "consistent" (2 instances).
R: approve 1-6 as one coordinator-tools change in .scratch/pilot-roadmap/tools (no product code; not a spec ticket; written by the Implementor; tested on recorded screens), done before S17. Items 1 and 2 remove the largest idle-time causes of S10 and S11.

## D2. Protected-change requests (34 open, 8 tickets; harness/retro/protected-change-requests.md)
The rule for a change to a lens or REVIEW.md: the hunters run on harness/replay/ three times first, and a changed lens must not find fewer replay defects.
Themes that more than one ticket requests:
- A. Severity rule: show the Validator severity beside the tally severity; a PARTIAL of an accepted MAJOR keeps MAJOR when the rest fails the same binding sentence on real input (H3-1, S09-4, H5-3, S11-4). S11-R2-C1 would have stayed MAJOR under this rule.
- B. Validator template: for a failure-path or sibling class, the correction names the one-boundary method (total boundary over every exception kind) as binding (H2-6, S19-3, H3-3, S09-5, S11-3).
- C. Lens L2: probe stored database values through the real read path with SQL tamper, and a real filesystem OSError at the first save (S19-2, S11-1).
- D. Section 4.4: a step-back note when one class is accepted in two consecutive rounds (S19-1, H2-4).
R: approve A, B and C (with the replay check for C); keep D and the other single-ticket requests pending for checkpoint 20.

## D3. H6 (mutation testing on changed modules)
Ledger data (269 findings, 216 accepted): 14 accepted findings are tagged test-gap (6.5%), and none of them is MAJOR or BLOCKER. In the last 6 tickets, the MAJOR and BLOCKER findings were behaviour, hostile-input and spec-intent defects that the lenses and the holdout gate found. A mutation run would add time to a 55-minute serial check.
R: do not start H6. Look at it again at checkpoint 20. (Keep the H4 near-miss mutant input in backlog line 94.)

## D4. Implementor playbook at its cap (20 active lessons)
3 S10 lessons were rejected: one rule owner for a domain fact; expected test values from literals and non-empty every-item sets; one shared predicate for two reads of one state.
R: retire 3 lessons that only H1/H2 tool work cited and that no ticket updated after 2026-11-20: IMPLEM-005 (one row per forbidden mechanism), IMPLEM-006 (every API overload), IMPLEM-012 (shared server state in tests). Then add the 3 S10 lessons.

## D5. H7 (automatic fallback review lead; harness/tickets/H7-fallback-reviewer.md)
The review lead is on Codex Sol high. The coordinator switches to the Opus fallback (launcher rf) by hand when the Codex quota is low; that took no owner action in S10, H4 and S11.
R: do not schedule H7 now. Schedule it if a manual switch costs more than 1 h in a ticket.

## D6. S11 known issue R2-C1 (frontier lost on an OSError at the first save)
R: no separate ticket now. Add R2-C1 and R2-C3 to the next spec ticket that changes src/smi_ingestion/runner.py, or to a known-issue cleanup ticket after checkpoint 20. Answer "fix R2-C1 now" if you want a correction ticket before S17.

## D7. U1: live authorization and credentials (open since 2026-11-07)
Decision C4 keeps U1 not granted (parked). S05, S08 and S31 to S34 stay queued. The installed live keyword route returns at most one post for each task (docs/source-integrations.md:100). A corpus of a few hundred posts and N = 50 posts for each day (FR.md:45) are not reachable on it. The specs now state this bound.
R: keep U1 parked. Answer "grant U1" or "narrow U1" when you want live probes. Until then, no live source or X work can start.

## D8. W02: live X alerts (acceptance of the draft in implementation-roadmap/decisions/002-x-metric-measurement-time.md)
Decision C3 gives S20 the product change that selects the live-page method versions. The default stays version 1. Until you accept W02, no live X anomaly alert can fire.
R: accept W02 when S20 is planned, not now. The draft also names the live-page versions that S23 and S24 define.

## D9. Compliance cleanup (done 2026-12-02; information, no decision)
The work order applied C1 to C14: 13 decisions in the generated plan, C12 in four product docs. Six new acceptance items (S12-A07, S14-A05, S16-A05, S20-A04, S27-A05, S35-A05) and five new direct dependencies. The verifier passes and the check record is valid (exit 0, 5502 Python and 68 Node tests). Open for you: UD-03 (Japanese UI), the S07 100-account limit as coverage (FR.md:13), and the stale text in POPOSAL.md:22 and :172.
