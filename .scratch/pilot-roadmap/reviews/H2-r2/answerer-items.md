# H2 round 2 — items for the Answerer

Tally (tools/tally.py, reviews/H2-r2/tally.txt): C1 ACCEPT; C2 ACCEPT; C3 ACCEPT; C4 ANSWERER; C5 ACCEPT; C6 ANSWERER; C7 ANSWERER; C8 ACCEPT.

## Item C4 — PRODUCT DECISION vote

Votes: {'NOT REAL': 1, 'PRODUCT DECISION': 2} claude-1=NOT REAL/MINOR/repro claude-2=PRODUCT DECISION/MINOR/repro validator=PRODUCT DECISION/MINOR/repro

Candidate text (from reviews/H2-r2/candidates.md):

## C4 — `refresh` of an absent role initialises and chmods the layout before refusing
- Lens: L3-2. Tag: composition-order / behaviour-change (same class as decided H2-R1-C8, instance not covered by R128). Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/layout.py:89-92` (`admission` calls `initialize()` when `leases/` is missing) via `refresh` at `layout.py:169-173`; the `absent` refusal comes afterwards.
- Expected: decided C8/R128/constraint 28 class (no initialisation, permission change or artifact creation before an absent-role refusal); R128 names run and remove only. If R128 is read strictly as limited to run/remove this is a note.
- Actual: `refresh` on an absent role in an uninitialised layout creates `state/ leases/ sources/ outputs/ environments/`, per-role directories and `leases/review.lock`, chmods root and `sources/` to 0o555, then exits 1 `absent`.
- Reproduction (hunter L3, mode snapshot before/after, uninitialised layout):
  ```
  status -> {'schema_version': 1, 'role': 'review', 'present': False}   status changed: {}
  remove -> {'schema_version': 1, 'role': 'review', 'present': False}   remove changed: {}
  refresh -> Refused 1 absent
  refresh changed: {'state': (None, 493), 'leases': (None, 493), 'leases/review.lock': (None, 420), 'sources': (None, 365), 'outputs': (None, 493), 'environments': (None, 493), '.': (493, 365), ...}
  ```
- Instances: `refresh` only.

## Item C6 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 1, 'NOT REAL': 2} claude-1=PRODUCT DECISION/MINOR/repro claude-2=NOT REAL/MINOR validator=NOT REAL/N/A/repro

Candidate text (from reviews/H2-r2/candidates.md):

## C6 — Over-long path gives `invalid_input` with exit 1
- Lens: L2-3. Tag: hostile-input. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/model.py:108-110` (`absolute`: `Refused(1 if error.errno==errno.ENAMETOOLONG else 2, 'invalid_input')`).
- Expected: R24/AC15 — invalid input exits 2, operational refusal exits 1. No contract row, test or doc states a long-path exit (hunter searched).
- Actual: status `invalid_input` with code 1.
- Reproduction:
  ```
  holdout = <base>/<300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
  external input = <300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
  accept_role_worktrees.py --layout /d/d/... (3000)  -> {"code": 1, "status": "acceptance_incomplete", "reason": "invalid_input"}  exit 1
  (compare: holdout under a regular file             -> 2  invalid_input)
  ```
- Instances: every `absolute()` caller (`--layout`, holdout, roles_file, external entries, `state['paths']`).

## Item C7 — PRODUCT DECISION vote

Votes: {'NOT REAL': 1, 'PRODUCT DECISION': 2} claude-1=NOT REAL/MINOR/repro claude-2=PRODUCT DECISION/MINOR/repro validator=PRODUCT DECISION/MINOR/repro

Candidate text (from reviews/H2-r2/candidates.md):

## C7 — Vote-file exclusion still a finite basename list (decided H2-R1-C20, widened fix)
- Lens: L2-4. Tag: hostile-input / text-unicode. Proposed severity: MINOR. PRE-EXISTING: no.
- File:line: `tools/role_worktrees/projection.py:20,39` (`VOTE_FILES`, `reviews/` rule).
- Expected: "earlier votes" excluded from every reader; R83 forbidden selection exits 2; decided C20.
- Actual: four basenames plus a `votes/` directory component are excluded; other vote-artifact shapes are selectable and published.
- Reproduction (selecting the path as a required input):
  ```
  reviews/H2/vote-hunter.md        OK  (selected, visible)
  reviews/H2/voter-1.md            OK
  reviews/H2/votes-L1.md           OK
  reviews/H2/validator-votes.md    OK
  reviews/H2/claude-vote.md        OK
  reviews/H2/votes.json            OK
  reviews/H2/Votes/a.md            REFUSED (2, 'excluded_selection')
  reviews/H2/Claude-Votes.md       REFUSED (2, 'excluded_selection')
  ```
- New evidence vs decided: the fix still leaves five shapes open; real tracked names today (`claude-votes.md`, `validator-vote.md`, `votes/<id>-claude-<n>.md`) are all covered, and `reviews/` is default-deny (explicit selection only), so exposure depends on future naming. Possible PRODUCT DECISION whether the decided fix intended a pattern or the named list.
- Instances: `vote-*`, `voter-*`, `votes-*`, `*-votes`, `claude-vote*`, `votes.<ext>`.
