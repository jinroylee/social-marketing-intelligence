# C7 vote (claude-1)
Vote: PRODUCT DECISION. Severity if resolved as a gap: MINOR. own_repro=true.

Own repro at review head (throwaway git repos, base has `import os/sys/pytest` + passing test; `uv run --locked python tools/check_test_integrity.py --base B --head HEAD --repo R`):
- d11 `def f():\n    g = lambda x=sys.exit(): 1`  -> only `comparison ...`, rc=0 (not flagged)
- e1  `@sys.exit\ndef f(): pass`                  -> rc=0 (not flagged)
- e2  `class K(metaclass=sys.exit): pass`         -> rc=0 (not flagged)
- controls: d1 nested `def inner(x=sys.exit())` rc=1 TEST_CHANGE :11; d10 module `lambda x=sys.exit()` rc=1 :10;
  e3 `@sys.exit()` rc=1; e4 `metaclass=sys.exit()` rc=1; e5 `class K(sys.exit())` rc=1.
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call; the function-nested pass re-walks only def/class headers (`headers()`), not Lambda args.

Why not plain REAL: contract clause 5 / docs/development.md:241 list "decorators, bases/metaclasses, annotations/defaults ... nested in functions" but never name lambdas, and "detect direct sys.exit" is call-shaped; bare `@sys.exit` / `metaclass=sys.exit` is implicit invocation by the language, a new mechanism under D5/D6/E2 (closed scope; no new mechanisms from a new evasion example). Nothing in the spec/constraints settles which reading is intended.
Why not NOT REAL: docs say defaults nested in functions are inspected, and the module-level lambda default is flagged while the same default nested in a function is not (inconsistent with nested def defaults); behaviour is reachable.
Readings: (A) listed sites are syntactic positions: any termination reference/call there counts (lambda defaults, bare decorator, metaclass=) -> code gap, MINOR. (B) listed sites are def/class headers with explicit call expressions only -> code correct, doc should say "call expressions in def/class headers", doc-drift MINOR at most.

{"candidate":"C7","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
