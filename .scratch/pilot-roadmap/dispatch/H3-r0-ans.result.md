DONE
Head SHA: df53ee86b87ec2046a7dcf1214b6304a037e3649 (control checkout, `coord/pilot-roadmap`; the two files below are written and not committed)
Outcome: succeeded
Report path: .scratch/pilot-roadmap/answers/H3-r0-decisions.md
Files modified:
- .scratch/pilot-roadmap/answers/H3-r0-decisions.md (new)
- .scratch/pilot-roadmap/dispatch/H3-r0-ans.result.md (new)

Counts by decision:
- Questions of intent: 22 decided, 0 open.
- Not-testable ACs: 9 resolved. The merged contract already settles T2 (consumer table) and parts of T1 and T4. The others get new wording or a stated verification.
- Gaps: 45 decided. 38 in scope with a rule and rows. 2 in scope in part (G25, G37). 1 in scope by the existing rules, row only (G16). 1 already true at the baseline, pin row only (G42). 3 out of scope (G15 option placement, G26 AGENTS.md prose, G43 stored `waiting` shapes).
- Contract conflicts named, with the governing statement: 9 (C1–C9).
- Rows: 47 added (R101–R147), 2 changed (R90, R98), 0 removed.
- Contract text: AC2, AC3 and AC4 replaced; appends to AC1, AC5, AC6, AC8, AC9, AC10, AC12, AC13 and AC16; 5 definitions changed or added; 1 consumer-table cell.
- Constraints: 20 new (23–42). 1 revised explicitly: constraint 7, the allowlist number is 100 and not 80 (constraint 32).
- Escalations: 0. Spec requirement changes: 0.

Summary:
- The merge must apply three corrections that the real tree needs (lesson ANSWER-003; found with a read-only probe of the baseline, no tests run):
  1. AC4 Name becomes a whole-token match in the corpus text. The definition-based rule fails real existing values (SQL literals inside Python strings, keyword names, attribute uses, JSON values) that AC6 forbids to allowlist and that have no correction.
  2. AC13 clause (a) becomes a per-registry slot table. As written it fails on the real tree: `src/smi_ingestion` raises an excluded vocabulary at the same call forms, and the owner modules iterate tuples of field names.
  3. The resolution corpus gains the test support files (`tests/` Python files whose name does not start with `test_`), for the documented fixture, variable and markers.
- Parsers are read statically; the check imports and runs no repository module. Shell fences use a closed subset. Markdown spans and fences use a closed subset.
- The generator path is fixed: `tools/generate_client_registry.py` (prints to stdout, writes no file). The marker names are a closed list in AC13.
- G42 is not a conflict: the baseline client already returns the `error.unavailable` text for the code `constructor` (read in the code, not run).
- For the product owner at the H3 sign-off (section 9 of the report): the token rule counts comments; the allowlist stop is 100; G43 stays a follow-up; positional helper arguments are outside the unregistered-code detection.
- No test, database operation, product-file change, commit or credential-file read was done.
