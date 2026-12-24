DONE
role: implementor2
dispatch_id: S26-gf1fix
head: 3e06d306 (integration/pilot-roadmap-b, worktree /Users/makinarocks/smi-b; fast-forwarded to coord/pilot-roadmap 6d6b0cb7 at the start; not pushed)

Outcome: the S26-GF1 rule is in place. An applied read that changes the stored digest of the selected definition now replaces an F5 of reason `cost_scope_conflict` or `cost_scope_request_conflict` (row C6) with the changed-read F5. The form moves to row C5 and offers `acceptCurrent`; the draft F2 stays. An F5 of `cost_definition_changed` or of a changed read stays as it was. No other behavior change.

Report: .scratch/pilot-roadmap/implementor/S26-gf1-report.md

Commits (in order):
- b1701f82 test(s26): failing tests first (checker extension + new test file; 4 of 7 new tests failed before the fix, 3 controls passed; the extended checker found the gap at depth 8)
- 68546549 chore(scratch): contract AC16 (F5 end event e16, rows C5 and C6), AC17 (three file versions, S26-GF1 oracle, M26, `rules`), new edge row E162; plan notes "Gate fix 1" section
- ad4a3889 fix(s26): the reducer guard in `loaded`
- 3e06d306 docs(scratch): report

Files modified:
- src/smi_review/static/client/spending-form.mjs
- tests/client/spending-form-check.mjs (the committed model checker: world with two file changes, positive oracle `S26-GF1` from the rule text, `rules` in the result)
- tests/client/spending-form-gf1.test.mjs (new: E162 for both C6 reasons, 3 controls, oracle reached in the default profile, mutation M26 fails the checker)
- .scratch/pilot-roadmap/contracts/S26-contract.md, .scratch/pilot-roadmap/implementor/S26-plan-notes.md, .scratch/pilot-roadmap/implementor/S26-gf1-report.md
- No existing test file edited.

Counts:
- spending-form tests: 22/22 pass (7 new, 15 existing incl. M01–M25); M26 fails the checker with exactly the S26-GF1 violation.
- Checker default: depth 8, 7,072 states, exhausted, 0 violations. Deep: depth 12, 1,397,823 states, exhausted, 0 violations (62.1 s).
- All client tests: 714/714 pass. check_client: 3,710 keys, 1,397 references, pass.
- ruff src tests tools: pass. mypy: no Python file changed. check_docs: pass.
- Contract: 22 ACs, 162 edge rows (E01–E162), 60 parity rows, 26 mutations.
- No database command, no full pytest, no recorder run.
