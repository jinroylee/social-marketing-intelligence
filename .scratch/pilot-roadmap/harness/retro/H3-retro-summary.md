# H3 retrospective summary

Deltas: `harness/retro/H3-deltas.jsonl` (9 lines). Counts before merge: implementor 17, gate-examiner 8, answerer 5, holdout-author 5, hunter-L1 4, hunter-L2 4, hunter-L3 3, hunter-L4 3, review_lead 3, validator 3. After merge no role is above 18.

## First step that had to find each class (28 accepted findings, 8 classes)

1. Hand-written JavaScript lexer edge cases (R2-C3, R3-C1, R3-C3, R3-C4, R4-C2, R4-C4, R5-C1, R5-C2): contract, with a gate backstop. `answers/H3-r0-decisions.md` G41 and rows R141/R142 list a few spellings and never decide how client JavaScript is read; T9 ("no JavaScript parser is needed") was read as covering the test helper. Constraint 48 (Acorn) came only after round 5.
2. Correction-created siblings and "boundary persists" (R2-C1, R3-C2, R4-C1, R4-C2, R4-C3, R5-C1): contract, then implementor. Constraint 35 stated the closed slot grammar only after round 2, and the fixes patched one operator family per round (`implementor/H3-fix2..5-report.md`); no step-back note changed the method until the owner did.
3. Static argparse reading, scope and composition (R1-C1, R1-C6, R1-C7, R1-C8): gate. Rows R113-R115 and decision C9 ("union over any parser of the program") had no row with two same-named parsers in different functions or an imported subprogram, and the gate list had no sibling-scope check.
4. Predicate too loose (R1-C3 any binding counts as defined, R1-C4 `*schema.sql` suffix): holdout test. Rows named the accepted case but had no near-miss control (constant, import, `other_schema.sql`); IMPLEM-002 and HOLDOU-001 cover accepted spellings, not rejected neighbours.
5. Hostile input in tool reads (R1-C2 padded here-document delimiter, R1-C5 1,100-class inheritance chain, R2-C2 wrong-type project table): gate. `implementor/H3-plan-notes.md` IMPLEM-004 line names the TOML parser as the only recursive input; R32 bounded only that, and GATEEX-007 checks stored fields, not walked structures or wrong-type config.
6. Registry-scan disagrees with the check (R1-C9, R1-C10, R1-C11, R1-C12, R2-C1): contract. AC13 names slot lists and document sets but not "one parser for each grammar, shared by tool and test"; a second span parser and a second document-set walk were written (R1-C11, R1-C12, R2-C1).
7. Replacement regressions (R6-C1 plugin breaks `?.class`/`?.function`; R6-C2 slot-only flags shared with the AC12 literal check): gate. `answers/H3-fix6-decisions.md` Q1 listed rows for `?.return`, `?.typeof`, `?.in` only, not every keyword that changes Acorn context; no row separated the AC13 slot check from the AC12 literal check. The owner closed both as known issues.
8. Review severity inflation (not a finding class; incident REVIEW SEVERITY SPREAD): voter step. All accepted findings count as BLOCKER by tally while the Validator rated R5-C1, R5-C2, R6-C1 and R6-C2 lower; the tally rule hides the spread.

## Promotion proposals

Catalog rows (class seen in at least 2 tickets):
- C3 add row: "Tool reads another language or format by hand-written scanning (shell, JavaScript, SQL, markdown spans). Required: a decision at the plan gate for a real locked parser, or a closed grammar with a parser as oracle; one row per lexical form (comments, regex, templates, escapes, keywords as member names); step-back after the second sibling correction. (H2-R2-C1, H2-R3-C3, H3-R3-C1, H3-R4-C2, H3-R5-C2)"
- C5 add row: "Two readers of one grammar or document set (check and test helper, slot check and literal check). Required: one shared reader, or rows where the two readers must differ and are asserted to differ. (H3-R1-C11, H3-R1-C12, H3-R2-C1, H3-R6-C2; H2 sibling entry points H2-R2-C2, H2-R5-C3)"
- C7 add row: "Holdout or reader copies lack untracked tool dependencies (locked node_modules, caches). Required: each copy gets the dependency or the tool fails closed with a named code, and the holdout asserts that code is absent. (H2-R1-C3, H3-R5-C1, H3-R5-C2)"
- C3 add row: "Predicate rows need a near-miss control: for each accepted form, the closest rejected form (constant vs function, `other_schema.sql` vs `schema.sql`). (H3-R1-C3, H3-R1-C4, H2-R1-C2)"

Tool-checkable (harness ticket titles):
- "tally.py: print validator severity beside tally severity for every accepted finding and flag spreads of two levels"
- "tally/ledger lint: raise SERIES when two consecutive rounds accept at least three findings of one tag in one file, and notify the orchestrator before the next fix round"
- "contract lint: flag a contract that makes a Python test or tool read .mjs/.js/.sql/.toml text but has no 'parser' decision row"
- "holdout runner: before mutation runs, check each copy against a list of required untracked paths and run one real-tool smoke call per copy"
- "check tool: run each new JavaScript scan helper with `node --check` on its own inputs (optional-member keywords as member names) as a self-test"

Incidents to preflight checks:
- HOLDOUT HARNESS ASSUMPTIONS: holdout preflight verifies required untracked tool dependencies in real_copy and history_copy, and aborts when baseline failures exceed zero before mutations run.
- EMPTY FIRST IMPLEMENT TICKET: dispatch preflight refuses a ticket body below a minimum size or without the contract section headings.
- PREFLIGHT PHASE MISTAKE: dispatch preflight maps role to phase (Codex Reviewer: vote; Claude targets: gate or review) and refuses a mismatch.
- LAUNCHER TITLE VARIABLE REGRESSION: launcher preflight greps launcher scripts for the name CLAUDE_CODE_DISABLE_TERMINAL_TITLE (name only, never values).
- THREE HOST REBOOTS, CODEX LIMIT MID ROUND 3, REVIEWER STALL: already covered by agents.py ensure and the waiter stall watch; add a preflight quota check that estimates one review round at about 45% of a window before dispatch.

PROTECTED CHANGE REQUEST: REVIEW.md tally rule - record the Validator's severity next to the voters' most common severity, and when they differ by two levels or when the input does not occur in the real tree, list the finding as "BLOCKER by tally, validator MAJOR/MINOR" in accepted.md (as H3-known-issues.md already does).
PROTECTED CHANGE REQUEST: lens L4 (registry-drift) - add a probe line: "when a test helper reads a grammar that the checked tool also reads, probe inputs on which the two readers must differ."
PROTECTED CHANGE REQUEST: Validator template - require each correction instruction to name, for a class of three or more siblings, the step-back method (real parser or total boundary) instead of the next variant.
PROTECTED CHANGE REQUEST: holdout tests (h3_holdout_support.py pattern) - generalise `link_tool_parser` into the shared holdout support so every ticket's copies receive declared untracked tool dependencies.
