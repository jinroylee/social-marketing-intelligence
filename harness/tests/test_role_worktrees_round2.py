"""Accepted H2 round-2 corrections over synthetic repositories and boundary ports."""

import json
from pathlib import Path

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees_round1 import pool
from harness.tools.role_worktrees import Refused, execution
from harness.tools.role_worktrees.model import absolute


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
    from harness.tools.role_worktrees.model import git,worktrees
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
    from harness.tools.role_worktrees.model import git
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


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('operation',['create','refresh'])
def test_non_utf8_git_path_refuses_without_orphan(fixture,role,operation):
    from harness.tools.role_worktrees.model import git,worktrees
    f=fixture;layout=f.load();a=f.sha();old=layout.create(role,a) if operation=='refresh' else None
    oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'public').strip()
    git(f.repo.path,'update-index','-z','--index-info',data=b'100644 '+oid+b' 0\tsrc/caf\xe9.txt\0')
    git(f.repo.path,'commit','-qm','synthetic raw Git name');b=f.sha()
    registered=worktrees(f.repo.path);record=layout.record_path(role);before=record.read_bytes() if old else None
    with pytest.raises(Refused) as error:getattr(layout,operation)(role,b)
    assert (error.value.code,error.value.kind)==(1,'unsupported_git_path')
    assert worktrees(f.repo.path)==registered
    assert (record.read_bytes() if record.exists() else None)==before
    if old:assert layout.status(role)['sha']==a


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('operation',['create','refresh'])
def test_non_utf8_document_refuses_cleanly(fixture,role,operation,capsys):
    from test_role_worktrees import add
    from harness.tools.role_worktrees import cli
    from harness.tools.role_worktrees.model import worktrees
    f=fixture;layout=f.load();a=f.sha();old=layout.create(role,a) if operation=='refresh' else None
    b=add(f,{'docs/unsupported.md':b'caf\xe9 [x](other.md)\n'})
    registered=worktrees(f.repo.path);record=layout.record_path(role);before=record.read_bytes() if old else None
    with pytest.raises(Refused) as error:getattr(layout,operation)(role,b)
    assert (error.value.code,error.value.kind,error.value.document)==(1,'unsupported_document_encoding','docs/unsupported.md')
    assert cli.main([operation,'--layout',str(f.root),'--role',role,'--sha',b])==1
    output=capsys.readouterr();response=json.loads(output.err)
    assert response['status']=='unsupported_document_encoding' and response['document']=='docs/unsupported.md'
    assert 'Traceback' not in output.err+output.out and worktrees(f.repo.path)==registered
    assert (record.read_bytes() if record.exists() else None)==before
    if old:assert layout.status(role)['sha']==a


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('operation',['create','refresh'])
@pytest.mark.parametrize('failure',['partial-checkout','signature'])
def test_C5_preparation_encoding_failure_cleans_registration(fixture,monkeypatch,role,operation,failure):
    from test_role_worktrees import add
    from harness.tools.role_worktrees import layout as lifecycle,projection
    from harness.tools.role_worktrees.model import git,worktrees
    f=fixture;layout=f.load();a=f.sha();old=layout.create(role,a) if operation=='refresh' else None
    b=add(f,{'public.txt':'new public'})
    registered=worktrees(f.repo.path);record=layout.record_path(role);before=record.read_bytes() if old else None
    def partial(config,source,sha,*args):
        git(config.repo,'worktree','add','--no-checkout','--detach',str(source),sha)
        b'\xff'.decode('utf-8')
    def bad_signature(tree,visible):
        return projection.signature({**tree,'src/caf\udce9.txt':('100644','0'*40)},set(visible)|{'src/caf\udce9.txt'})
    with monkeypatch.context() as patch:
        patch.setattr(lifecycle,'materialize' if failure=='partial-checkout' else 'signature',partial if failure=='partial-checkout' else bad_signature)
        with pytest.raises(Refused) as error:getattr(layout,operation)(role,b)
        assert error.value.code==1 and error.value.kind in {'unsupported_git_encoding','unsupported_git_path'}
    assert worktrees(f.repo.path)==registered
    assert (record.read_bytes() if record.exists() else None)==before
    if old:assert layout.status(role)['sha']==a


@pytest.mark.parametrize('role',['review','validator'])
def test_C5_supported_unicode_and_excluded_blob_controls(fixture,role):
    from test_role_worktrees import add,P
    from harness.tools.role_worktrees.projection import signature
    f=fixture;sha=add(f,{'docs/café.md':'[supported](../新作.txt)\n','新作.txt':'café 😀',P+'answers/unsupported.md':b'\xff'})
    layout=f.load();ready=layout.create(role,sha);source=Path(ready['paths']['source'])
    assert (source/'新作.txt').read_text()=='café 😀' and not (source/P/'answers/unsupported.md').exists()
    assert layout.status(role)['ready']
    with pytest.raises(Refused) as error:signature({'caf\udce9.txt':('100644','0'*40)},{'caf\udce9.txt'})
    assert (error.value.code,error.value.kind)==(1,'unsupported_git_path')


@pytest.mark.parametrize('boundary',['layout','holdout','roles_file','external','state-source',
    'state-generation','state-environment','state-outputs','acceptance'])
def test_unsupported_long_paths_follow_revised_exit_contract(fixture,boundary,capsys):
    from harness.tools.role_worktrees import cli,acceptance
    from harness.tools.role_worktrees.model import write_json
    f=fixture;layout=f.load();long=str(f.root/('x'*4097))
    if boundary.startswith('state-'):
        layout.create('review',f.sha());state=layout.state('review')
        state['paths'][boundary.split('-')[1]]=long;write_json(layout.record_path('review'),state)
        call=lambda:layout.state('review')
    elif boundary in {'holdout','roles_file','external'}:
        if boundary=='external':f.value['inputs']['review']['external']=[long]
        else:f.value[boundary]=long
        (f.root/'layout.json').write_text(json.dumps(f.value));call=f.load
    elif boundary=='layout':call=lambda:absolute(long)
    else:call=None
    before=entries(f.root)
    if call:
        with pytest.raises(Refused) as error:call()
        assert (error.value.code,error.value.kind)==(1,'unsupported_path')
    if boundary=='layout':
        assert cli.main(['status','--layout',long,'--role','review'])==1
        assert json.loads(capsys.readouterr().err)['status']=='unsupported_path'
    elif boundary=='acceptance':
        assert acceptance.main(['--layout',long,'--base',f.sha(),'--sha',f.sha()])==1
        response=capsys.readouterr();assert json.loads(response.out)=={'code':1,'status':'acceptance_incomplete','reason':'unsupported_path'}
        assert 'xxxx' not in response.out+response.err
    assert entries(f.root)==before


def test_C6_malformed_and_symlink_paths_remain_input_errors(fixture):
    (fixture.root/'link').symlink_to(fixture.root/'layout.json')
    for value in [str(fixture.root/'..'/'bad'),str(fixture.root/'link'),'relative']:
        with pytest.raises(Refused) as error:absolute(value)
        assert (error.value.code,error.value.kind)==(2,'invalid_input')


VOTE_NAMES=['vote-hunter.md','voter-1.md','votes-L1.md','validator-votes.md','claude-vote.md',
    'votes.json','votes/id-claude-1.md','nested/VOTERS_payload.json','Café/VoTe.audit.md',
    'claude-votes.md','validator-vote.md','vote-validator.md','votes.md']


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('selection',['required','optional'])
@pytest.mark.parametrize('name',VOTE_NAMES)
def test_vote_artifact_grammar_overrides_explicit_selection(fixture,role,selection,name):
    from dataclasses import replace
    from test_role_worktrees import add,P
    from harness.tools.role_worktrees import projection
    from harness.tools.role_worktrees.model import worktrees
    f=fixture;layout=f.load();ready=layout.create(role,f.sha())
    path=P+'reviews/H2/'+name;sha=add(f,{path:'SYNTHETIC private vote'})
    before=entries(f.root);registered=worktrees(f.repo.path)
    f.value['inputs'][role][selection].append(path)
    config=replace(layout.config,inputs=f.value['inputs'])
    with pytest.raises(Refused) as error:projection.project(config,role,sha)
    assert (error.value.code,error.value.kind)==(2,'excluded_selection')
    (f.root/'layout.json').write_text(json.dumps(f.value))
    with pytest.raises(Refused) as error:f.load()
    assert (error.value.code,error.value.kind)==(2,'excluded_selection')
    (f.root/'layout.json').write_bytes(before['layout.json'][1])
    assert entries(f.root)==before and worktrees(f.repo.path)==registered
    assert layout.status(role)['generation']==ready['generation']


@pytest.mark.parametrize('role',['review','validator'])
def test_C7_neutral_and_public_vote_name_controls(fixture,role):
    from test_role_worktrees import add,P
    f=fixture;names=[P+'reviews/H2/candidate.md',
        P+'reviews/H2/devoted.md',P+'reviews/H2/votersguide.md',
        P+'reviews/H2/neutralーvote.md',P+'harness/templates/voter.md',P+'harness/replay/votes.json']
    sha=add(f,dict.fromkeys(names,'neutral fixture'))
    f.value['inputs'][role]['required']+=names
    (f.root/'layout.json').write_text(json.dumps(f.value));layout=f.load()
    source=Path(layout.create(role,sha)['paths']['source'])
    assert all((source/name).is_file() for name in names)


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('boundary',['document','symlink'])
def test_C7_vote_document_and_symlink_boundaries(fixture,role,boundary):
    from test_role_worktrees import add,P
    f=fixture;path=P+'reviews/H2/vote-hunter.md'
    files={path:'SYNTHETIC private vote'}
    if boundary=='document':files['docs/neutral.md']='[vote](../'+path+')\n'
    else:
        (f.repo.path/'public-link').symlink_to(path)
        f.value['inputs'][role]['optional'].append(path)
    sha=add(f,files);before=entries(f.root)
    # Direct projection covers link-policy consumers without mutating configuration files.
    from dataclasses import replace
    from harness.tools.role_worktrees import projection
    layout=f.load();config=replace(layout.config,inputs=f.value['inputs'])
    with pytest.raises(Refused) as error:projection.project(config,role,sha)
    assert (error.value.code,error.value.kind)==((1,'missing_document_target') if boundary=='document' else (2,'excluded_selection'))
    assert entries(f.root)==before


def refused_receipt_run(layout,role,run_id,kind):
    from contextlib import contextmanager
    from types import SimpleNamespace
    from role_worktrees_support import controlled_receipt
    from harness.tools.role_worktrees import Layout
    from harness.tools.role_worktrees.model import read_json
    view=Layout(layout.config,runtime=layout.runtime);validate=view.validate;calls=0;handles=[]
    def check(selected,state):
        nonlocal calls
        calls+=1
        validate(selected,state)
        if kind=='drift' and calls==2:raise Refused(1,'drift')
    view.validate=check
    @contextmanager
    def proved(config,selected,env,params,attempt):
        handle=SimpleNamespace(pid=999998,poll=lambda:0 if kind=='lost' else None,
            lock_probe=controlled_receipt(config,selected,attempt))
        handles.append(handle);yield handle
    child=SimpleNamespace(pid=999997,poll=lambda:None if kind=='lost' else 0,wait=lambda:0)
    with pytest.raises(Refused) as error:
        execution.run(view,role,['controlled'],run_id,inherited=bindings_from_config(layout.config),
            pool=proved,launch=lambda *a,**k:child)
    assert error.value.kind==('database_lease_lost' if kind=='lost' else 'drift')
    assert error.value.receipt==handles[0].lock_probe and handles[0].release_safe is False
    owner=read_json(layout.config.root/'leases'/(role+'.active.json'))
    assert owner['status']=='recovery_required' and owner['process_groups']==[999998,999997]
    output=Path(layout.state(role)['paths']['outputs'])/'runs'/(run_id)
    assert (output/'stdout.log').exists() and not (output/'result.json').exists()
    return error.value


def bindings_from_config(config):
    return {config.roles[r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in config.roles}


@pytest.mark.parametrize('kind',['lost','drift'])
def test_direct_run_refusal_and_acceptance_receipt_contract(fixture,kind):
    from harness.tools.role_worktrees.acceptance import accept
    from harness.tools.role_worktrees.model import read_json
    layout=fixture.load();sha=fixture.sha()
    for role in ('review','validator'):layout.create(role,sha)
    observed={}
    def runner(view,role,command,attempt):
        error=refused_receipt_run(view,role,attempt,kind)
        observed[role]=error.receipt
        raise error
    result=accept(layout,sha,sha,runner=runner,witness=lambda *a:None)
    evidence=read_json(Path(result['evidence']))
    assert result['code']==1 and evidence['complete'] is False
    for role in ('review','validator'):
        assert evidence['runs'][role]['lock_probe']==observed[role]
        assert observed[role]['attempt']==evidence['run_id']
        assert evidence['runs'][role]['code']==1 and evidence['runs'][role]['origin']=='tool'


@pytest.mark.parametrize('kind',['child','signal','launch'])
def test_C8_persisted_receipt_controls(fixture,kind):
    import sys
    from contextlib import contextmanager
    from types import SimpleNamespace
    from role_worktrees_support import controlled_receipt
    from test_role_worktrees_round1 import bindings
    f=fixture;layout=f.load();ready=layout.create('review',f.sha())
    @contextmanager
    def proved(config,role,env,params,attempt):
        yield SimpleNamespace(pid=999998,poll=lambda:None,lock_probe=controlled_receipt(config,role,attempt))
    command={'child':[sys.executable,'-c','pass'],
        'signal':[sys.executable,'-c','import os,signal;os.kill(os.getpid(),signal.SIGTERM)'],
        'launch':['/nonexistent/h2-executable']}[kind]
    result=execution.run(layout,'review',command,'receipt',inherited=bindings(f),pool=proved)
    assert result['origin']==('launch_failure' if kind=='launch' else kind)
    assert result['lock_probe']['attempt']=='receipt'
    assert json.loads((Path(ready['paths']['outputs'])/'runs/receipt/result.json').read_text())==result
    assert not (f.root/'leases/review.active.json').exists()


@pytest.mark.parametrize('name',['docs/development.md','harness/tools/role_worktrees/AGENTS.md'])
def test_C8_documented_direct_run_receipt_boundary(name):
    from h1_support import ROOT
    text=(ROOT/name).read_text()
    paragraphs=[p for p in text.split('\n\n') if 'lock_probe' in p]
    assert len(paragraphs)==1
    paragraph=paragraphs[0].lower()
    assert all(word in paragraph for word in ('direct','result.json','normal','signal','launch','refused','recovery','acceptance'))
    assert 'each managed execution retains' not in paragraph
