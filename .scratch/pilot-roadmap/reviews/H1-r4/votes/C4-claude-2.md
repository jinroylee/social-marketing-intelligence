# C4 vote (claude-2)
Vote: REAL. Severity: MINOR. own_repro=true.

Evidence (review head, product files at bf31598 == aca807d; isolated git repo, base `import pytest / CONFIG={"a":1} / def helper() / def test_a(): assert 1 == 1`; run `python tools/check_test_integrity.py --repo D --base base2` with the block appended to tests/test_x.py):
- `try: raise ValueError / except ValueError as pytest: pass`  -> only "comparison base=... head=working-tree-and-index", no violation
- `except ValueError as CONFIG` -> same, no violation
- `except* ValueError as helper` -> same, no violation
- controls: `for pytest in []: pass` -> TEST_CHANGE (lines 1,5); `with open("x") as helper: pass` -> TEST_CHANGE (3,5); `import os.path as helper` -> TEST_CHANGE (3,5)
- `except ValueError as newname` (absent name) -> clean, as expected.

Reasoning: AC2 / N3 say "added code that rebinds a baseline binding" requires approval, stated generally (no form list). Closed-scope clause 3 says "retain existing ... rules" and lists forms, but it is not an exclusion: clause 6's excluded list (eval/exec, computed names, getattr, interprocedural, hooks, abort/kill) names no static binding statement. `except ... as NAME` is an ordinary static Python binding statement, handled by the same walker as every other (def/class/import/walrus/loop/with/match) and it genuinely rebinds the name (and unbinds it at handler end). The omission is an inconsistency in `executed()` (tools/h1/syntax.py ~150-170: no ExceptHandler.name branch), not a new dynamic mechanism, so D5/D6 do not exclude it. Reachability is real but evasion value is low (name is deleted at handler exit), hence MINOR. Alternative reading (clause 3 list is exhaustive, so except-as is out of scope) would make it NOT REAL; I judge AC2's general wording controls.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
