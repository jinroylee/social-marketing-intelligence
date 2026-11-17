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


@pytest.mark.parametrize('code',[0,1,2,255,-15])
def test_child_and_signal_results_include_status(fixture,code):
    import sys
    from test_role_worktrees_round1 import bindings
    f=fixture;layout=f.load();ready=layout.create('review',f.sha())
    program='import os,signal;os.kill(os.getpid(),signal.SIGTERM)' if code<0 else f'raise SystemExit({code})'
    result=execution.run(layout,'review',[sys.executable,'-c',program],'status',inherited=bindings(f),pool=pool)
    expected={'schema_version':1,'origin':'signal' if code<0 else 'child',
        'status':'signal' if code<0 else 'child','code':143 if code<0 else code,'signal':15 if code<0 else None}
    assert {key:result.get(key) for key in expected}==expected
    assert json.loads((Path(ready['paths']['outputs'])/'runs/status/result.json').read_text())==result
    assert not (f.root/'leases/review.active.json').exists()


def test_C2_launch_failure_and_refusal_status_controls(fixture):
    from test_role_worktrees_round1 import bindings
    layout=fixture.load();ready=layout.create('review',fixture.sha())
    result=execution.run(layout,'review',['/nonexistent/h2-executable'],'launch',inherited=bindings(fixture),pool=pool)
    assert (result['origin'],result['status'],result['code'])==('launch_failure','launch_failure',1)
    assert json.loads((Path(ready['paths']['outputs'])/'runs/launch/result.json').read_text())==result
    with pytest.raises(Refused) as absent:execution.run(layout,'validator',['unused'],'absent')
    assert (absent.value.code,absent.value.kind)==(1,'absent')
    with pytest.raises(Refused) as invalid:execution.run(layout,'review',[],'invalid')
    assert (invalid.value.code,invalid.value.kind)==(2,'invalid_input')


@pytest.mark.parametrize('operation',['create','refresh'])
@pytest.mark.parametrize('kind',['absolute','relative','chain','directory-chain'])
@pytest.mark.parametrize('descendant',[False,True])
def test_writer_holdout_links_refuse_before_checkout(fixture,operation,kind,descendant):
    import os
    from tools.role_worktrees.model import git,worktrees
    f=fixture;layout=f.load();a=f.sha()
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation=='refresh' else None
    source=Path(old['paths']['source']) if old else f.root/'sources/implementor/placeholder/tree'
    holdout=Path(f.value['holdout']);target=holdout/'nested/item' if descendant else holdout
    link=f.repo.path/'nested/link';link.parent.mkdir()
    raw=str(target) if kind=='absolute' else os.path.relpath(target,source/'nested')
    if kind in {'chain','directory-chain'}:
        (f.repo.path/'middle').symlink_to(holdout if kind=='directory-chain' else target)
        raw='../middle'+('/nested/item' if descendant and kind=='directory-chain' else '')
    link.symlink_to(raw);f.repo.commit();b=f.sha()
    if not old:git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    registered=worktrees(f.repo.path);record=layout.record_path('implementor')
    before=record.read_bytes() if old else None
    with pytest.raises(Refused) as error:getattr(layout,operation)('implementor',b)
    assert (error.value.code,error.value.kind)==(1,'excluded_revision')
    assert worktrees(f.repo.path)==registered and not holdout.exists()
    assert (record.read_bytes() if record.exists() else None)==before
    if old:
        assert layout.status('implementor')['sha']==a
        assert not (source/'nested').exists()
    else:assert not list((f.root/'sources/implementor').iterdir())


def test_C3_writer_public_links_and_status_validation(fixture):
    from test_role_worktrees import P
    from tools.role_worktrees.model import git
    f=fixture
    (f.repo.path/'public-link').symlink_to('public.txt')
    (f.repo.path/'unrelated-outside-link').symlink_to('/synthetic/public/outside')
    a=f.repo.commit();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    layout=f.load();ready=layout.create('implementor',a);source=Path(ready['paths']['source'])
    assert (source/'public-link').read_text()=='one\n'
    (source/'forbidden').symlink_to(f.value['holdout']);git(source,'add','forbidden');git(source,'commit','-qm','synthetic holdout link')
    with pytest.raises(Refused) as error:layout.status('implementor')
    assert (error.value.code,error.value.kind)==(1,'excluded_revision')
    assert P+'holdout' not in git(source,'ls-files').decode()


@pytest.mark.parametrize('role',['implementor','review','validator'])
@pytest.mark.parametrize('initialized',[False,True])
def test_absent_refresh_preserves_layout_entries_and_modes(fixture,role,initialized):
    layout=fixture.load()
    if initialized:layout.create('validator' if role!='validator' else 'review',fixture.sha())
    before=entries(fixture.root)
    with pytest.raises(Refused) as error:layout.refresh(role,fixture.sha())
    assert (error.value.code,error.value.kind)==(1,'absent')
    assert entries(fixture.root)==before
