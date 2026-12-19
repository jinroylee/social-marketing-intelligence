Vote: REAL
Severity: BLOCKER
own_repro: true

At review HEAD `a98f08d3d0256daf459d4b1b8ad897703528531b`, `tests/test_discovery_damage.py:67` assumes depth 10,000 must fail decoding, and lines 102–103 require whole-document unreadability. `pyproject.toml:5` supports Python >=3.12; the prepared interpreter is 3.14.9.
S16-Q7 and AC14 require each damaged field unreadable with other fields preserved; E24/E98 do not require this decoder failure. The owner follows that field-level rule when decoding succeeds, but the new committed test rejects it.
The input is real: the committed test itself constructs it and belongs to the documented all-collectable pytest check path (`docs/development.md`). The test is newly added in the supplied product range. REVIEW.md rates a failing check BLOCKER.

Independent DB reproduction (reservation granted by lead; released after completion):
`PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C1-claude-1/pytest-tmp tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable`
Run ID `review-20261220004848-83474`; exit 1. Literal output:
```text
E         Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', "assert {'timezone': ...nce': 50, ...} == {'state': 'un...e_unreadable'}\n  \n  Left contains 5 more items:\n  {'daily_allow")
tests/test_discovery_damage.py:113: AssertionError
FAILED tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
1 failed, 1 warning in 12.31s
```
Independent no-DB probe: prepared environment `bin/python -B voter-probes/C1-claude-1/depth_probe.py`; literal first two output lines: `Python 3.14.9` / `timezone whole_unreadable=False field_unreadable=True other_fields_preserved=True`. All five fields have the same three booleans; complete outputs are in `voter-probes/C1-claude-1/{pytest,depth_probe}.log`.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true,"evidence":"Managed run review-20261220004848-83474 on review HEAD fails the committed damage test in five whole-document expectations on supported Python 3.14.9; independent owner probe preserves every intact sibling."}
