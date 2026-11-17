# H2 round 3 — items for the Answerer

Tally (tools/tally.py, reviews/H2-r3/tally.txt): C1 ACCEPT; C2 ACCEPT; C3 ACCEPT; C4 ACCEPT; C5 ACCEPT; C6 ANSWERER.

## Item C6 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 2, 'NOT REAL': 1} claude-1=PRODUCT DECISION/MINOR/repro claude-2=PRODUCT DECISION/MINOR/repro validator=NOT REAL/NONE/repro

Candidate text (from reviews/H2-r3/candidates.md):

## C6 — Non-UTF-8 Git names under hidden or excluded paths now refuse every reader create/refresh
- Lens(es): L3 (H2-R3-L3-3). Tags: behaviour-change. Proposed severity: MINOR. (L1 recorded the non-UTF-8 refusals as conforming; L3 raises the hidden/excluded case.)
- Location: `tools/role_worktrees/projection.py:53-54` (`snapshot`, strict UTF-8 decode of every tree entry before exclusion).
- Expected: constraint 16 / docs: excluded content is not read and exclusions are metadata-only; decided H2-R2-C5 (accepted MINOR) concerns names reaching the visible/included set. `docs/development.md` says "Unsupported UTF-8 Git names refuse before checkout" without saying hidden names count.
- Actual: any tracked non-UTF-8 name, including under `.scratch/pilot-roadmap/answers/` or `.../implementor/`, makes reader create/refresh refuse `unsupported_git_path`. Versus 688fe75 (same fixture):
  ```
  == HEAD (d5db56d)
  RESULT review hidden refused 1 unsupported_git_path                (.scratch/pilot-roadmap/answers/caf\xe9.md)
  RESULT review excluded-name-only refused 1 unsupported_git_path    (.scratch/pilot-roadmap/implementor/caf\xe9.md)
  RESULT review visible refused 1 unsupported_git_path               (src/caf\xe9.txt)
  == 688fe75
  RESULT review hidden created
  RESULT review excluded-name-only created
  RESULT review visible refused 1 unavailable
  ```
  Probe: `<scratchpad>/probe/test_utf.py`. The writer was already refused at 688fe75 (`unavailable`).
- Instances: `snapshot` is the only decoder; it feeds `project` (all roles), `validate` (status/run/remove) and `refresh`. The real repository tracks zero non-UTF-8 names (`git ls-tree -r -z HEAD`), so there is no present impact.
- Product-intent note: if "refuse every unsupported name, hidden or not" is intended, only a doc line and a hidden-case test are missing; otherwise decode only names that survive exclusion.
- PRE-EXISTING: no (the module is absent at b662c7a).
