# C4 vote (claude-1)

Vote: REAL. Severity: MINOR. own_repro: true.

Reasoning
- AC2 (contract line 12) says "Preserve approval requirements for ... added code that rebinds a baseline binding"; N3 clause 3 lists
  binding forms as "retain existing", but the code already refuses non-listed static binding forms (match capture H1-R3-C8, type alias,
  import-as). `except E as NAME` is the one static Python binding form `executed()` (tools/h1/syntax.py:150-170) omits; no ExceptHandler.name
  branch. Clause 6 excludes dynamic/indirect mechanisms, not a plain syntactic binding, so this is not an excluded new mechanism.
- Not a regression: identical result (rc=0, no violation) at round-3 head bfa2fa8 and at the review head, so the hunter's PRE-EXISTING: no
  is not borne out as a regression, but the gap is within the AC2 wording either way.
- Impact is limited: Python unbinds the `as` name when the handler ends, so the baseline name is deleted rather than silently weakened
  (tests using it fail loudly with NameError). Hence MINOR, not MAJOR.

Own reproduction (base: import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1==1; appended text; tools/check_test_integrity.py --repo D --base B at HEAD bf31598 product files = aca807d)
  except ValueError as pytest          -> only "comparison base=... head=working-tree-and-index", rc 0, no violation
  except ValueError as CONFIG          -> same, no violation
  except ValueError as helper          -> same, no violation
  except* ValueError as helper         -> same, no violation
  in-function `except ... as pytest`   -> no violation (correct, local)
  controls: `for pytest in []: pass`   -> TEST_CHANGE (lines 1, 10)
            `import os.path as helper` -> TEST_CHANGE (lines 4, 10)
  round-3 head bfa2fa8, `except ValueError as helper` -> rc=0, no violation (same as now)

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
