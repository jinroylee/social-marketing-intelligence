DONE

Task: H2-accept-r1-ans — product intent decisions for C1–C3 (H2 focused acceptance review).
Head SHA (control checkout, unchanged by me): 2456667c8d6ca6663a3508f8292cf8e6685d1fdc. Review subject head per candidates.md: 415e1c03ab4869731c4c2bfcf98908ca1f8b4efb.
Report: .scratch/pilot-roadmap/answers/H2-accept-decisions.md, section "C1-C3 (H2-accept-r1)" (appended; nothing committed).

## Counts by decision

- In scope (correct now): 1 — C2.
- Out of scope, documented limit + known-issue entry: 2 — C1, C3.
- Escalations: 0. Earlier decisions revised: 0.
- Contract rows added: 2 — R140 (C2 behaviour), R141 (docs row for the C1 and C3 limits).
- Neutral constraints added: 3 — 40 (C2), 41 (C1), 42 (C3).

## Decisions in one line each

- C2 — IN SCOPE. PATH is part of the caller's virtual-environment selection. In every managed run child (all three roles) the role's environment `bin` is first on PATH and the inherited VIRTUAL_ENV's `bin` is absent, so a bare `python` / `pytest` runs from the role's environment and imports the role's source. A6 behaviour and H1 validation stay unchanged. Applies AC18 and R67 as written.
- C1 — OUT OF SCOPE beyond the six names. The removed caller-selection set is closed (the six plus the C2 PATH entry). Other inherited uv or tooling variables are an operator prerequisite (clean shell), stated in `docs/development.md` and recorded as a known issue. Failure stays closed (RECORD_INVALID / child failure / `dependency_setup`).
- C3 — OUT OF SCOPE. Provisioned acceptance supports an ASCII layout path; a non-ASCII path leaves acceptance incomplete and nonzero, never complete. Documented limit + known issue. The witness is not changed. R14 lifecycle support for non-ASCII paths is unchanged.

## Cost note for the coordinator

- C2 alone justifies the new correction, full check record and paired acceptance run. The change alters the environment of every managed child, including both acceptance children.
- C1 and C3 do not justify a run. Their only product-tree change is two sentences in `docs/development.md` (row R141), to go in the C2 correction. If the product owner overrules C2, C1 and C3 need no product-tree change before closure; the known-issue entries are sufficient.
- No protected-path or existing-test edit is required by these decisions. `tools/role_worktrees/AGENTS.md` does not name the environment variables today; AC20 applies only if the Implementor finds it must change.
- Coordinator actions that follow: add C1 and C3 to `reviews/H2-known-issues.md`; paste R140, R141 and constraints 40–42; repeat the R140 end-to-end check through `dbtest_lock.sh --managed` for each role after the correction (the wrapper itself needs no change).

## Files modified

- .scratch/pilot-roadmap/answers/H2-accept-decisions.md (appended section)
- .scratch/pilot-roadmap/dispatch/H2-accept-r1-ans.result.md (this file)

## Not done / boundaries kept

No tests run. No application, test, tool or docs file edited. No lifecycle or database operation. No `.env` or credential file opened. hunt-*.md, claude-votes.md and validator-vote.md in reviews/H2-accept-r1/ were not opened. No `orca` command run. Nothing committed.
