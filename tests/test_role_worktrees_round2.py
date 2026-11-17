"""Accepted H2 round-2 corrections over synthetic repositories and boundary ports."""

import json
from pathlib import Path

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees_round1 import pool
from tools.role_worktrees import Refused, execution
from tools.role_worktrees.model import absolute


def entries(root):
    return {str(p.relative_to(root)):(p.lstat().st_mode,
        p.read_bytes() if p.is_file() and not p.is_symlink() else None)
        for p in [root,*root.rglob('*')]}


PASSWORDS=['host=db user=u password=SYNTHETIC','dbname=x\tpassword=SYNTHETIC',
    'password = SYNTHETIC','a=1&password=SYNTHETIC','x;password=SYNTHETIC',
    '--dsn=password=SYNTHETIC','--conninfo=user=u password=SYNTHETIC',
    'SMI_TEST_DATABASE_URL=host=h password=SYNTHETIC','x password = SYNTHETIC',
    'PGPASSWORD=SYNTHETIC','--password=SYNTHETIC','--db-password=SYNTHETIC','--password',
    'PostgreSQL://u:SYNTHETIC@localhost/db','postgresql+psycopg://u:SYNTHETIC@localhost/db',
    'postgresql+psycopg2://u:SYNTHETIC@localhost/db','postgresql+asyncpg://u:SYNTHETIC@localhost/db']


@pytest.mark.parametrize('token',PASSWORDS)
@pytest.mark.parametrize('boundary',['argv','absolute','required','optional'])
def test_password_assignments_after_other_fields_refuse_before_launch(fixture,token,boundary):
    f=fixture;layout=f.load()
    if boundary in {'required','optional'}:
        f.value['inputs']['review'][boundary]=[token]
        (f.root/'layout.json').write_text(json.dumps(f.value))
    before=entries(f.root)
    call={'argv':lambda:execution.run(layout,'review',[token],'password',inherited={},pool=pool),
        'absolute':lambda:absolute(str(f.root)+'/'+token), 'required':f.load,'optional':f.load}[boundary]
    with pytest.raises(Refused) as error:call()
    assert (error.value.code,error.value.kind)==(2,'invalid_input')
    assert 'SYNTHETIC' not in str(error.value) and entries(f.root)==before


@pytest.mark.parametrize('token',['tests/test_x.py::test[password=1]','public [password=1].md',
    'tests/password_policy.py','--no-password','--verbose'])
def test_C1_ordinary_argument_controls(fixture,token):
    assert absolute(str(fixture.root/token))==fixture.root/token
    with pytest.raises(Refused) as error:
        execution.run(fixture.load(),'review',[token],'ordinary',inherited={},pool=pool)
    assert (error.value.code,error.value.kind)==(1,'absent')
