# C7 vote (claude-2)

Vote: REAL. Severity: MINOR (edge of closed scope; low practical reach).

Evidence (own reproduction at checked-out HEAD, product files = review head; temp git repo with base test file importing os/sys/pytest, one passing test; candidate appends the snippet; `uv run --locked python tools/check_test_integrity.py --repo <tmp> --base HEAD`):
  d11  def f():\n    g = lambda x=sys.exit(): 1   -> only `comparison ...`, no violation (NOT flagged)
  d10  module-level g = lambda x=sys.exit(): 1   -> "tests/test_case.py":9: TEST_CHANGE (control flagged)
  d1   def f():\n    def inner(x=sys.exit()): pass -> TEST_CHANGE line 10 (control flagged)
  e1   @sys.exit\ndef f(): pass                  -> NOT flagged
  e1c  @sys.exit()\ndef f(): pass                -> TEST_CHANGE line 9 (call form flagged)
  e2   class K(metaclass=sys.exit): pass         -> NOT flagged
  e2c  class K(metaclass=sys.exit()): pass       -> TEST_CHANGE line 9 (call form flagged)
Cause: tools/h1/syntax.py `executed` recognises termination only on ast.Call nodes; bare `@sys.exit` / `metaclass=sys.exit` (which still terminate at definition: sys.exit(f) / sys.exit(name,bases,ns)) are ast.Attribute, and function bodies are not walked, so a lambda default nested in a function is never reached while a nested def's headers are (via the headers() loop).
Requirement: contract clause 5 lists decorators, bases/metaclass expressions and defaults as inspected sites; docs/development.md line 241 says "including the listed sites nested in functions". d11 is inconsistent with d1/d10 on a listed default site; e1/e2 are the same listed sites with the termination name referenced rather than called.
Caveats: lambda is not a def/class header, so d11 sits on the boundary of "ordinary function-body" (exempt per clause 5); e1/e2 could be read as a non-call mechanism excluded by D6/E2. Strongest part is d11 (listed default site, same lexical form flagged at module level and in nested defs); e1/e2 weaker. Fix is either small (flag bare termination names in decorator/metaclass/default sites; walk lambda defaults in function bodies) or a doc clarification that only call expressions count.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
