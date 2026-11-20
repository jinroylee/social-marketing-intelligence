DONE

Task: S19-r1-ans — S19 review round 1, product decision for item C3.
Outcome: succeeded.
Head SHA (control checkout, unchanged by me): 3f7e35bebf0d66b04bc7df7fb8dcf02d5da1bdb6.
Report: .scratch/pilot-roadmap/answers/S19-r1-decisions.md, section "C3" (new file; nothing committed).

## Counts by decision

- Change the roadmap files: 1 (C3). Leave unchanged: 0.
- Instances with replacement wording: 3 (the same sentence in each).
- Contract rows added: 1 (R92). Neutral constraints added: 1 (32).
- Escalations: 0. Earlier decisions revised: 0.

## Decision

C3 — change. The sentence "The live-page versions are registered only when W02 is accepted; installed v1 behavior is unchanged." is replaced in all three instances by:

"The live-page versions exist in the owners and are selectable only by a trusted constructor argument; no product composition, configuration, CLI or HTTP path selects them, and product enablement waits for an accepted W02. Installed v1 behavior is unchanged."

Instances: `implementation-roadmap/source/plan_source.json` (S19 `interface`, line 1675), `implementation-roadmap/plan.json` (line 1057), `implementation-roadmap/specs/19-monitoring-depth-and-timing.md` (line 35).

## Notes for the coordinator

- The edit is made in `source/plan_source.json`; the roadmap README names it as the only file to edit, and regeneration overwrites the rendered files. The two rendered files carry the same sentence.
- Scope is one sentence. The Status line, other specs and the sentence "Live-page method versions are enabled only under an accepted W02" stay unchanged. If regeneration changes other rendered content, that content stays out of the correction and is reported to you.
- I did not run the generator, so I do not know whether the rendered files are currently in sync with the source.
- No spec requirement changes; W02 stays open.

## Files modified

- .scratch/pilot-roadmap/answers/S19-r1-decisions.md (new)
- .scratch/pilot-roadmap/dispatch/S19-r1-ans.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool, docs or roadmap file edited. No `.env` or credential file opened. hunt-*.md, claude-votes.md and validator-vote.md in reviews/S19-r1/ were not opened; only the C3 section of candidates.md was read. No `orca` command run. Nothing committed.
