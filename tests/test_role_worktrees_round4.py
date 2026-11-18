"""Accepted round-4 boundary and lifecycle regressions over synthetic resources."""

import json
import os
from pathlib import Path

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees import add
from tools.role_worktrees import Refused
from tools.role_worktrees.model import git,worktrees


def snapshot(root):
    return {str(p.relative_to(root)):(p.lstat().st_mode,p.read_bytes() if not p.is_symlink() and p.is_file() else None)
        for p in [root,*root.rglob('*')]}


@pytest.mark.parametrize('prefix',['X','日本','비밀','é','e\u0301','١','Ａ'])
@pytest.mark.parametrize('hyphens',['','-','--'])
@pytest.mark.parametrize('key',['password','PGPASSWORD'])
def test_unicode_attached_password_assignments_refused(fixture,prefix,hyphens,key,capsys):
    from tools.role_worktrees import cli,execution
    from tools.role_worktrees.model import absolute,credential_token
    f=fixture;token=prefix+hyphens+key+'=x';before=snapshot(f.root)
    assert credential_token(token)
    for call in (lambda:execution.run(f.load(),'review',['cmd',token],'screen'),lambda:absolute(str(f.root)+'/'+token)):
        with pytest.raises(Refused) as error:call()
        assert (error.value.code,error.value.kind)==(2,'invalid_input')
    assert cli.main(['run','--layout',str(f.root),'--role','review','--','cmd',token])==2
    response=capsys.readouterr();assert token not in response.err+response.out
    assert snapshot(f.root)==before
    for field in ('required','optional'):
        f.value['inputs']['review']=json.loads(before['layout.json'][1])['inputs']['review']
        f.value['inputs']['review'][field]=[token];(f.root/'layout.json').write_text(json.dumps(f.value))
        with pytest.raises(Refused) as error:f.load()
        assert (error.value.code,error.value.kind)==(2,'invalid_input')


@pytest.mark.parametrize('prefix',['X','日本','비밀','é','e\u0301','١','Ａ'])
def test_C1_bracket_and_word_controls(fixture,prefix):
    from tools.role_worktrees.model import credential_token
    assert not credential_token(f'tests/test_x.py::test[{prefix}-password=1]')
    assert not credential_token('tests/test_x.py::test[user=1,password=2]')
    assert not credential_token('tests/test_x.py::test[case password=1]')
    assert not credential_token('--no-password') and not credential_token('password_policy.py')
