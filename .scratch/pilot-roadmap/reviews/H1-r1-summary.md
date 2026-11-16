# H1 implementation summary

The approved contract contains AC1–AC12, Q01–Q21, N1–N9 and R01–R93. Its update was committed before code.

`tools/check_test_integrity.py` and `tools/h1/` inspect direct Git base/index/working or committed-head comparisons using Python AST/tokenize and locked Acorn 8.15.0. The policy covers existing tests/fixtures, suppression APIs/comments, broad exception handlers and protected gate/agent/harness paths. Approval uses immutable manifest objects and the fixed external human context; whole-file digests, exact paths, base, modes and rules are checked.

`tools/check.py` runs the guard before all shared stages, including static checks, and runs pytest with collection-error continuation and no early-stop limit. `tools/check_record.py` streams raw bytes and framed stage evidence, checks clean committed inputs, sanitizes the named runner overrides, stores separate immutable attempts and validates latest matching evidence under locks. CI installs the locked parser and supplies a comparison base. Development/owner docs and the package instruction/symlink describe these interfaces.

Three ordinary test modules and synthetic Git/process support cover the retained rows. The existing database-preflight test uses the approved deterministic connection-failure seam and retains its status/message/no-credentials/no-traceback assertions. Ruff, documentation, client catalog and 49 Node tests passed; 186 focused tests passed after direct alias reassignment, combined approval/source budget and interim-history transition regressions. The initial full pytest run passed 1429 tests; the final committed-input run passed 1432 tests in 986.09s. Standalone and static shared checks against whole-ticket baseline 4403f6c both returned 1 with pending protected and preflight-test integrity diagnostics. The dispatched interim recorder result is recorded in the implementor report.

Human protected-change approval and a subsequent valid green full record remain pending. No real trust store was written and no bootstrap bypass was added.
