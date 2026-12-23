# Speed-up flow (owner approved 2026-12-23; WAIT for the owner's explicit "go" before any step)

Owner order: for a 24-hour window, work faster and care less about token use, without harming the workflow. The owner approves the flow below and will say "go" when ready. Until then: change nothing, start nothing new for S20.

## What changes (only for the 24 hours after "go"; end the window and say so)
1. Pipeline: plan, plan gate, gap exam, gapmerge and holdout authoring of the next ticket run while the previous ticket is in review or sign-off. Next ticket order: S20 (no dependency on S18: it needs S10 and S19), then S21 (needs S20), S22, S23, S24, S26-S30; skip U1, W01, W02 and live/human tickets. W02 acceptance is decided at the S20 plan (D8).
   - Start the next plan only when the Implementor is idle and no correction ticket of the previous ticket is due within about 1 hour; a correction ticket always goes first.
   - The plan base is the integration head at that time. Before the implement phase, re-check the contract against the new head: a fresh subagent lists drift (files and symbols the contract names); the Implementor fixes the contract in a gapmerge; regenerate the holdout MANIFEST (`gen_manifest.py`, first line `Hash base:` = the ticket base).
   - No two tickets are ever implemented at once. One writer branch, one Implementor.
2. Correction rounds: no full serial pytest in the correction tickets (rounds 1 to 3). Each correction runs the new and related focused tests, the Node stage, the checker, ruff, mypy, the import contracts, check_docs and the recorder. The sign-off prep keeps ONE full serial run and the green record keeps its full run. If a focused run shows a failure outside the changed area, the Implementor reports QUESTION.
3. Review lead: use the Claude fallback lead from the start of each round (no Codex wait); hunts and votes with fresh subagents, three at a time (the environment limit).
4. Tokens: no cap on subagent use inside the rules above.

## What does not change
Preflight before every dispatch (no bypass); one Implementor; holdout gates; 3 review rounds, blind votes, tally script; Answerer for product decisions; one sign-off question per ticket; trust entry after approval with a backup; green record after approval; nothing is pushed; secrets rule; the owner checkpoint at 20 completed tickets (counter is 16 until S18 closes).

## Owner side (in parallel, optional)
Answer sign-off questions fast; approve the fix of the `tests/test_h1_round6.py` ready-file race; rotate the H2 database role password; do the human and live checklists for U1, W01, W02 and the parked tickets. Do not touch /Users/makinarocks/smi-h2 while a run is going.

## Prepared and not started
- S20 plan ticket: use `tools/tickets/S18-plan2.txt` as the model; spec implementation-roadmap/specs/20-monitoring-workspace.md.
- Correction ticket variant: take `tools/tickets/S18-r3fix.txt`, delete the sentence that asks for ONE full serial managed pytest run, and add "no full pytest run: focused tests, Node stage, checker and static checks only".
