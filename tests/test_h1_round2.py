"""Bounded H1 round-two regressions over synthetic repositories and processes."""

import pytest

from h1_support import Repo
from tools.h1.guard import inspect


@pytest.mark.parametrize('before,after,changed',[
    ('null','1e999',True),('1e999','null',True),
    ('null','-1e999',True),('-1e999','null',True),
    ('1','1e999',True),('1e999','1',True),('10n','10',True),('0','-0',True),
    ('1e999','1e1000',False),('-1e999','-1e1000',False),('1','1.0',False),('10n',' 10n ',False),
])
def test_node_infinite_numeric_literal_does_not_collide_with_null(tmp_path,before,after,changed):
    source="import assert from 'node:assert/strict'; assert.strictEqual(f(),VALUE);\n"
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':source.replace('VALUE',before)})
    repo.write('tests/case.mjs',source.replace('VALUE',after))
    result=inspect(repo.path,repo.base)
    if changed:assert result.exit_code==1 and 'ASSERTION_CHANGE' in {v.rule for v in result.violations}
    else:assert result.violations==[]
