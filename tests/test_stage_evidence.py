"""The stage evidence reads the terminal summaries of pytest and of the Node test runner."""

import pytest

from tools.stage_evidence import node_counts, python_counts


@pytest.mark.parametrize('row,text,expected', [
    ('R45','5 skipped in 0.01s',dict(passed=0,failed=0,errors=0,skipped=5,xfailed=0,xpassed=0,deselected=0)),
    ('R45','4 xfailed in 0.01s',dict(passed=0,failed=0,errors=0,skipped=0,xfailed=4,xpassed=0,deselected=0)),
    ('R87','\x1b[32m1 passed, 2 xpassed in 0.01s\x1b[0m',None),
])
def test_python_summary_cases(row,text,expected):
    if expected is not None:
        assert python_counts(text)==expected
    else:
        from tools.stage_evidence import ANSI
        assert python_counts(ANSI.sub('',text))['xpassed']==2



@pytest.mark.parametrize('row,prefix', [('R45','#'),('R45','ℹ')])
def test_node_summary_styles(row,prefix):
    text=f'fake nested summary\n{prefix} pass 4\n{prefix} fail 0\n{prefix} cancelled 0\n{prefix} duration_ms 1\n'
    assert node_counts(text)=={'pass':4,'fail':0,'cancelled':0}
