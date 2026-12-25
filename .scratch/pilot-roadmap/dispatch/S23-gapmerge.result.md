DONE

Ticket: S23-gapmerge (harness v2.1, step 4; full lane)
Worker: implementor2
Worktree: /Users/makinarocks/smi-b
Branch: integration/pilot-roadmap-b (not pushed, not merged; no merge, fast-forward or rebase onto coord, decision S22-D5)
Head SHA: 83ea2d2f (one chore(scratch) commit on 65f60f36)

Outcome:
- Copied from coord/pilot-roadmap with git checkout (scratch files only): reviews/S23-contract-gaps.md, reviews/S23-constraints.md, answers/S23-ans-gate-decisions.md, answers/S23-g1a-ans-decisions.md, answers/S23-g1b-ans-decisions.md.
- reviews/S23-constraints.md: 12 decision lines added (S23-G2, G11, G14, G15, G18, G19, G20, G21, G22, G24, G32, G34), in the form `S23-G<n> (Answerer, decision <x>): <RULE>`.
- contracts/S23-contract.md: changed to match each constraint and the expected output of each gap. Every gap G1 to G37 has a row that names it (checked with a script). The 12 items that could not be tested now have a canonical form (E48, E50, E92/AC15, the AC9 MR1 states, the AC12 sites, mutations, report bound, focus rows (0) and lease rows (6), AC14 table, AC16 outcomes, E58 503).
- The settlements the ticket named:
  - G1: support_ids are observation UUIDs.
  - G4 and G5: a damaged cadence, route or synthetic flag gives 409 monitoring_state_unreadable at assess, or a registered limitation. MR8 gives 200 with comparison null. Never 503.
  - G6: window_readable does not change. The engagement owner uses window_damaged (S22). Volume, MR8 and the MR10 posts series are unchanged (E122). recent/AGENTS.md is not touched.
  - G23: the constructor takes automations and clock.
  - G26: each read guards absent tables, gives empty results and runs no DDL.
- Re-check against the code at 65f60f36 found more existing tests that the change reaches: the runtime call-site class test, the S26 STORED_REASONS digest pin, the S20 COMMANDS and screen lists, and the recorded M1 stubs. E58 is now 503, as MC5 is. Plan §6 items 9 to 11 (the S21 recordings) stay unchanged because the S21 harness does not register the series.
- implementor/S23-plan-notes.md: new section 10 "Gap merge" (changes by gap, the 12 items, the code facts, the existing-test changes, the deviations G30 and E47, the counts).

Counts: 16 AC (AC1 to AC16) plus the sub-table AC9a; 158 edge-case rows (E1 to E158; 42 new); 14 existing-test entries (T1 to T14), plus a list of reached tests that stay unchanged.

Files modified (one commit): .scratch/pilot-roadmap/contracts/S23-contract.md, .scratch/pilot-roadmap/reviews/S23-constraints.md, .scratch/pilot-roadmap/implementor/S23-plan-notes.md, and the 4 other copied files (reviews/S23-contract-gaps.md, answers/S23-ans-gate-decisions.md, answers/S23-g1a-ans-decisions.md, answers/S23-g1b-ans-decisions.md). No product code, tests or tools/ changes. No files of S30.

Questions: none. A constraint, the gap table or the installed code settles each gap and each item.

Deviations to note for the reviewer:
- G30: the time authority is the recent owner clock (snapshot now), as in the installed owners. It is not the database clock.
- E47: the definition is checked before the saved request, in the same order as volume_threshold_unconfigured in QuantitativeAlerts.detect.
