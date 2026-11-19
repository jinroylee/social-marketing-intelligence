DONE

Task: H2-accept-r2-ans — product intent decisions for C1 and C3 (H2 A8 review round).
Head SHA (control checkout, unchanged by me): 9660ff0bcb5e97cd68ad442ae1fbea023ad2d0a1. Review head per candidates.md: 503f88b1d81e34e18cfbbb3ee637b07825fd5519.
Report: .scratch/pilot-roadmap/answers/H2-accept-decisions.md, section "C1,C3 (H2-accept-r2)" (appended; nothing committed).

## Counts by decision

- Intended behaviour is the current behaviour (no code or test change; documented limit + known-issue entry): 2 — C1, C3.
- In scope for correction: 0.
- Escalations: 0. Earlier decisions revised in intent: 0.
- Contract rows added: 1 — R142 (documentation row for both limits).
- Neutral constraints added: 2 — 43 (C1), 44 (C3).
- Constraint 40: two exact wording replacements, meaning as decided unchanged.
- Not decided (as instructed): C2, C4.

## Decisions in one line each

- C1 — The lexical comparison after path normalization is the intended rule. The entry is removed when its text equals `<inherited VIRTUAL_ENV>/bin` after normpath-class normalization. No symlink resolution, case folding, Unicode normalization or relative-path resolution. Another spelling of the same directory stays after the role's `bin`.
- C3 — The sentence "no entry for the inherited VIRTUAL_ENV's `bin`" governs: the entry is removed whatever directory it names, and no other entry is removed. No environment check, no refusal. A VIRTUAL_ENV that names a system prefix is an operator prerequisite violation; the result is a visible start failure, never a wrong-source run or complete evidence.

## Constraint 40 — exact wording changes

- C1: replace "no entry for the `bin` directory of the inherited VIRTUAL_ENV" with "no entry whose text, after lexical path normalization, equals `<inherited VIRTUAL_ENV>/bin`".
- C3: replace "no removal of CONDA_PREFIX or system directories" with "no removal of any other entry, including a CONDA_PREFIX `bin` entry and system directories".
- No other word of constraint 40 changes. R140 needs no change.

## Cost note for the coordinator

- Neither item needs a correction, a new full check record or a new paired acceptance run.
- Both decisions state the intended rule, not a deferral. If another correction is made before closure (for example for C2), do not add a comparison change or an environment check to it.
- Coordinator actions that follow: add two entries to `reviews/H2-known-issues.md`; paste R142 and constraints 43–44; apply the two wording replacements to constraint 40.
- R142 asks for two sentences in `docs/development.md`. If your process requires a new check record for that edit and you do not want one now, the known-issue entries are sufficient for closure and the sentences go in with the next change to that docs section.

## Files modified

- .scratch/pilot-roadmap/answers/H2-accept-decisions.md (appended section)
- .scratch/pilot-roadmap/dispatch/H2-accept-r2-ans.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool or docs file edited. No lifecycle or database operation. No `.env` or credential file opened. hunt-*.md, claude-votes.md and validator-vote.md in reviews/H2-accept-r2/ were not opened. No `orca` command run. Nothing committed. The code was read at review head 503f88b only to confirm that the decided rules match the current behaviour.
