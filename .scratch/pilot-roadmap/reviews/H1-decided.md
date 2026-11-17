# H1 decided findings

| ID | Claim | Decision |
|---|---|---|
| H1-R1-C4 | `tools/check.py`, the recorder and CI export `SMI_CHECK_BASE` into the pytest stage; 23 new H1 tests then fail | ACCEPT (r1) |
| H1-R1-C1 | Additive statements replace, shadow or disable existing tests while the guard exits 0 | ACCEPT (r1) |
| H1-R1-C2 | pytest summary containing warnings (and `rerun`, `subtests passed`) is `unparseable`; a green run can never be a valid r | ACCEPT (r1) |
| H1-R1-C3 | CI passes `github.event.before` as the guard base; first push of a branch (all-zero SHA) or empty value fails with INPUT | ACCEPT (r1) |
| H1-R1-C5 | `git update-index --assume-unchanged` / `--skip-worktree` hide a weakened test from the guard and from the recorder's cl | ACCEPT (r1) |
| H1-R1-C6 | An invalid attempt for a different execution identity at the same SHA blocks default reuse of a valid record | ACCEPT (r1) |
| H1-R1-C7 | Some added skip/suppression forms are not recognised (Python `self.skipTest`, Node subtest `{skip: true}`, `from pytest  | ACCEPT (r1) |
| H1-R1-C8 | Documentation drift: `docs/development.md:48` "bounded failure output", and README / user-guide omit the guard prerequis | ACCEPT (r1) |
| H1-R1-C9 | Docs say diagnostics "escape terminal controls"; DEL and C1 controls (incl. U+009B) are emitted raw | ACCEPT (r1) |
| H1-R1-C10 | Rebinding a module-level name in a brand-new test file is reported TEST_CHANGE | ACCEPT (r1) |
| H1-R1-C11 | Unchanged `# type: ignore` / `# pragma: no cover` comments are re-flagged SUPPRESSION_ADDED when an ordinary test is add | CLOSED r1: intended behaviour (whole-region association; Answerer) |
| H1-R1-C12 | Approval-JSON nesting of 65 arrays ending in an empty array exits 1 APPROVAL_INVALID instead of 2 INPUT_INVALID | ACCEPT (r1) |
| H1-R1-C14 | Only the first removed existing unit is reported as TEST_CHANGE (Q15) | ACCEPT (r1) |
| H1-R1-C13 | Inputs inside the documented 8 MiB limit take minutes / ~5 GB (quadratic comment association; whole-AST dumps) | REJECT (r1) |
| H1-R2-C1 | Skip spellings still unrecognised after the C7 correction | ACCEPT (r2) |
| H1-R2-C2 | Replacing a recognised test/assertion API through static forms other than assignment is not detected | ACCEPT (r2) |
| H1-R2-C3 | Module-level `__test__ = False` added to an existing test file is accepted | ACCEPT (r2) |
| H1-R2-C4 | Process exit/replace at definition time and other zero-exit disablers are not guarded | ACCEPT (r2) |
| H1-R2-C5 | `tests/test_repository_checks.py::test_database_preflight_fails_once_without_credentials_or_test_tracebacks` rewritten t | REJECT (r2) |
| H1-R2-C6 | Re-importing a recognised API name is refused (TEST_CHANGE) even without replacement | ACCEPT (r2) |
| H1-R2-C7 | Comprehension, loop and `with` targets (and JS loop updates) counted as rebinding of baseline names | ACCEPT (r2) |
| H1-R2-C8 | Conditional process exit and writes through an imported module name are flagged in additive code | CLOSED r2: intended (Answerer) |
| H1-R2-C9 | CI refuses pushes with no distinct fork comparison (tag pushes, new branches without own commits, first push of the defa | CLOSED r2: intended (Answerer) |
| H1-R2-C10 | Sparse checkout: every skip-worktree test outside the cone is reported as deleted | REJECT (r2) |
| H1-R2-C11 | Node assertion operand edited from `null` to a literal that overflows to Infinity is invisible | ACCEPT (r2) |
| H1-R2-C12 | One honestly recorded invalid attempt blocks every later default recorder request for the same identity | CLOSED r2: intended (Answerer) |
| H1-R3-C1 | Node name() resolver takes exponential time on a plain member chain | ACCEPT (r3) |
| H1-R3-C2 | Any ctx<hex> identifier treated as a subtest-context API, so ordinary writes are refused | ACCEPT (r3) |
| H1-R3-C3 | Node test options object in argument position 0 is not inspected for skip/todo/only | ACCEPT (r3) |
| H1-R3-C4 | Root pytest.toml and .pytest.toml are not protected gate configuration | ACCEPT (r3) |
| H1-R3-C5 | Assertions with receivers the resolver cannot spell lose ASSERTION_CHANGE/EXCEPTION_GUARD_CHANGE | ACCEPT (r3) |
| H1-R3-C6 | --rerun advice printed for RECORD_INVALID failures that --rerun cannot fix | ACCEPT (r3) |
| H1-R3-C7 | Writes through baseline owners inside new function bodies are refused | CLOSED r3: intended (Answerer) |
| H1-R3-C8 | Python match capture names are not lexical locals, so local writes are refused | ACCEPT (r3) |
| H1-R3-C9 | JS for-of/for-in identifier targets over baseline bindings are accepted | ACCEPT (r3) |
| H1-R3-C10 | Tracked check-records index makes the next default recording DIRTY_TREE | REJECT (r3) |
| H1-R3-C11 | Unanchored test.describe/context regex matches lookalike names | ACCEPT (r3) |
| H1-R3-C12 | Canonical module paths and submodule star imports of known skip APIs are not resolved | ACCEPT (r3) |
| H1-R4-C1 | Node test title that is not a string literal is read as an options object; ordinary new tests refused SUPPRESSION_ADDED | ACCEPT (r4) |
| H1-R4-C2 | Default/`{test}`-import and CommonJS `describe`/`context` no longer recognised as suites; additive tests inside them ref | ACCEPT (r4) |
| H1-R4-C3 | `process.exit` inside an added describe/context callback is not detected for the same spellings (regression of H1-R2-C4) | ACCEPT (r4) |
| H1-R4-C4 | Module-level `except E as NAME` rebinding a baseline name is accepted without TEST_CHANGE | CLOSED r4: out of scope (Answerer) |
| H1-R4-C5 | Suppression-comment marker regex misses coverage.py-honoured spellings (and no-substitution template member names) | ACCEPT (r4), scoped |
| H1-R4-C6 | Generic `TEST_CHANGE` is emitted next to the specific assertion/exception/parameter rule, so a specific-only approval do | CLOSED r4: intended (Answerer) |
| H1-R4-C7 | Termination via lambda default nested in a function, bare `@sys.exit` decorator and `metaclass=sys.exit` not flagged alt | ACCEPT (r4), scoped |
| H1-R4-C8 | Roadmap pages still state the shared check runs pytest with `--maxfail=1` | ACCEPT (r4) |
| H1-R5-C1 | Round-4 exact test-definition set drops `suite` and the ES `default` spellings; skip/todo/only and duplicate-title additions accepted | ACCEPT (r5), suite in scope (R110) — fixed in r6 (product-owner extra round) |
| H1-R5-C2 | Duplicate static Node test names detected only for string-literal titles; zero-substitution template titles not registered | ACCEPT (r5) — fixed in r6 (product-owner extra round) |
| H1-R5-C3 | docs/development.md says CI runs without npm dependencies but CI now runs `npm ci` | ACCEPT (r5) — fixed in r6 (product-owner extra round) |
| H1-R5-C4 | Shared check and recorder read child output with read(65536): output withheld until 64 KiB or child exit | ACCEPT (r5) — fixed in r6 (product-owner extra round) |
| H1-R6-C1 | ES `default` spelling of `node:process` is not normalised; `process.exit` through it is not guarded | ACCEPT (r6) — KNOWN ISSUE, not corrected (MAJOR) |
| H1-R6-C2 | Docs never name the `suite` export / default-export spelling in the closed recognition boundary | ACCEPT (r6) — KNOWN ISSUE, not corrected (MINOR) |
| H1-R6-C3 | String-literal import specifiers resolve as plain `test` | ACCEPT (r6) — KNOWN ISSUE, not corrected (MINOR) |
| H1-R6-C4 | Valid multi-byte character split across pipe reads displayed as U+FFFD on the text-only stdout fallback | ACCEPT (r6) — KNOWN ISSUE, not corrected (MINOR) |
| H1-R6-C5 | `globalThis.suite` write is accepted; `globalThis.describe` is refused | REJECT (r6) |
| H1-R6-C6 | Duplicate static titles not refused across `test`/`it` or `describe`/`context` | CLOSED r6: intended (Answerer, option B) |
