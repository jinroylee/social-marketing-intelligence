# H1 sign-off evidence pack (risk tier: check.py, CI, guard and protected files)
1. Ticket: H1 test-integrity guard + check recorder. Status: closed WITH KNOWN ISSUES (not PASS), 6 rounds (5 + 1 extra you granted).
2. Head `06156b1` (product last changed `faa8d34`); baseline `4403f6c`; 37 files +4544/−58 (26 files +2163/−45 without tests and npm lock).
3. Local evidence at head: full pytest 2220 passed (no early stop), Node 49/49, focused H1 974, lint/docs/catalog clean.
4. Check record `bceafd19de47`: exit 1 only at the guard — 22 PROTECTED_CHANGE + 8 known diagnostics (below). Later stages not run until approval.
5. Protected paths needing your exact approval (22): .github/workflows/checks.yml, .gitignore, tools/AGENTS.md, tools/check.py,
   tools/check_record.py, tools/check_test_integrity.py, tools/package.json, tools/package-lock.json, tools/h1/{AGENTS.md, CLAUDE.md,
   __init__.py, ci.py, common.py, events.py, evidence.py, git_inputs.py, guard.py, js_names.mjs, parser.mjs, python_names.py, recording.py, syntax.py}.
6. Non-protected diagnostics also needing approval: tests/test_repository_checks.py lines 4,5,6,13 TEST_CHANGE and 20–23 ASSERTION_CHANGE
   (the DB-preflight test now monkeypatches check.py instead of a subprocess run; reviewers judged it not weakening, H1-R2-C5).
7. Known issues (not fixed, `reviews/H1-known-issues.md`): R6-C1 MAJOR `process.exit` via ES default spellings of node:process unguarded;
   R6-C2 MINOR docs omit `suite`/default spellings; R6-C3 MINOR string-literal import names resolve as `test`; R6-C4 MINOR U+FFFD on split UTF-8 (display only).
8. CI risk: full pytest took 22m27s locally; checks.yml has `timeout-minutes: 20`. Changing it is a protected edit and must precede the approval manifest.
9. How approval works (docs/development.md "Human approval channel"): Implementor commits `tools/check_approvals.json` (exact paths, hashes, modes, rules);
   you review it and add {approval_commit, manifest_sha256, decision_id} to `<git-common-dir>/h1-trust/context.json` yourself. Agents never write it.
10. After you install it: Implementor runs check_record.py for a green full record; I verify and then start H2.
11. Separate checkpoint items (not needed now): 4 Retrospector PROTECTED CHANGE REQUESTS for lenses L2/L3, the Validator template and REVIEW.md.
