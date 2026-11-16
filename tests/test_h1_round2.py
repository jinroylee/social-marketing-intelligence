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


@pytest.mark.parametrize('source',[
    'import pytest\nimport pytest\n',
    'import unittest\nimport unittest.mock\n',
    'import sys\nif sys.version_info >= (3,11):\n    import pytest\nelse:\n    import pytest\n',
    'from unittest import TestCase as TC\nfrom unittest import TestCase as TC\n',
])
def test_new_equivalent_api_imports_are_not_replacement(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source+'def test_new(): assert True\n')
    assert inspect(repo.path,repo.base).violations==[]  # R97


@pytest.mark.parametrize('source,existing',[
    ('import pytest\npytest=None\n',False),
    ('import pytest\npytest=lambda:None\n',False),
    ('import pytest\nimport os as pytest\n',False),
    ('def test_new(): pass\ndef test_new(): pass\n',False),
    ('import pytest\nimport pytest\n',True),
])
def test_C6_actual_replacement_and_baseline_controls(tmp_path,source,existing):
    repo=Repo(tmp_path/'repo',{'tests/existing.py':'import pytest\n'})
    repo.write('tests/existing.py' if existing else 'tests/new.py',source)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
