# C1 — claude-2
Vote: **REAL**. Severity: **BLOCKER**. own_repro=true.

At review HEAD `a98f08d3d0256daf459d4b1b8ad897703528531b`, `tests/test_discovery_damage.py:67,102–103` requires the whole document unreadable for each depth-10,000 field. `pyproject.toml:5` supports Python >=3.12. AC14 and S16-Q7 require damaged fields unreadable with unaffected fields preserved; neither requires decoder refusal at that depth.
My independent no-DB probe `voter-probes/C1-claude-2/depth_probe.py`, executed with the prepared review Python using `-B`, printed:
```text
Python 3.14.9
timezone: whole=False field=True siblings=True
daily_at: whole=False field=True siblings=True
lookback_days: whole=False field=True siblings=True
daily_allowance: whole=False field=True siblings=True
keywords: whole=False field=True siblings=True
```
After the lead granted exclusive DB reservation, I ran:
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/voter-probes/C1-claude-2/pytest-tmp tests/test_discovery_damage.py::test_e24_e98_every_document_field_and_every_damaged_form_reads_only_that_field_unreadable
```
Literal output (full captured output: `voter-probes/C1-claude-2/pytest.log`; managed run `review-20261220004922-84164`, exit 1):
```text
E         Left contains 5 more items, first extra item: ('timezone', '[[[[[[[[[[[[[[[[[[[[[[[[', 'whole', 'AssertionError', "assert {'timezone': ...nce': 50, ...} == {'state': 'un...e_unreadable'}\n  \n  Left contains 5 more items:\n  {'daily_allow")
tests/test_discovery_damage.py:113: AssertionError
1 failed, 1 warning in 12.42s
```
The committed test itself produces this input on the documented pytest path, so it is real under REVIEW.md; the supported check-path failure meets its BLOCKER rule. The file is absent at baseline `b1220cd7`, confirmed with `git show` (exit 128).
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
