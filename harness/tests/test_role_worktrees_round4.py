"""Accepted round-4 boundary and lifecycle regressions over synthetic resources."""

import json
import os
from pathlib import Path

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees import add
from harness.tools.role_worktrees import Refused
from harness.tools.role_worktrees.model import git,worktrees


def snapshot(root):
    return {str(p.relative_to(root)):(p.lstat().st_mode,p.read_bytes() if not p.is_symlink() and p.is_file() else None)
        for p in [root,*root.rglob('*')]}


@pytest.mark.parametrize('prefix',['X','日本','비밀','é','e\u0301','١','Ａ'])
@pytest.mark.parametrize('hyphens',['','-','--'])
@pytest.mark.parametrize('key',['password','PGPASSWORD'])
def test_unicode_attached_password_assignments_refused(fixture,prefix,hyphens,key,capsys):
    from harness.tools.role_worktrees import cli,execution
    from harness.tools.role_worktrees.model import absolute,credential_token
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
    from harness.tools.role_worktrees.model import credential_token
    assert not credential_token(f'tests/test_x.py::test[{prefix}-password=1]')
    assert not credential_token('tests/test_x.py::test[user=1,password=2]')
    assert not credential_token('tests/test_x.py::test[case password=1]')
    assert not credential_token('--no-password') and not credential_token('password_policy.py')


@pytest.mark.parametrize('operation',['create','refresh','status'])
@pytest.mark.parametrize('kind',['blocked','loop','long','missing','public','case-alias'])
def test_unrelated_writer_link_metadata_errors_preserve_lifecycle(fixture,monkeypatch,operation,kind):
    import errno
    f=fixture;layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation!='create' else None
    host=f.root.parent/'host';host.mkdir()
    if kind=='blocked':
        blocked=host/'blocked';blocked.mkdir();blocked.chmod(0);raw=str(blocked/'inner/x')
    elif kind=='loop':
        (host/'loop').symlink_to('loop');raw=str(host/'loop/x')
    elif kind=='long':raw='x'*(os.pathconf(host,'PC_NAME_MAX')+1)
    elif kind=='missing':raw=str(host/'missing/x')
    else:raw='public.txt'
    source=Path(old['paths']['source']) if old else None
    repo=source if operation=='status' else f.repo.path
    (repo/'outside-link').symlink_to(raw);git(repo,'add','.');git(repo,'commit','-qm','synthetic outside link')
    b=git(repo,'rev-parse','HEAD').decode().strip()
    if operation=='create':git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    original=Path.samefile
    def samefile(path,other):
        if path==f.root:raise OSError(errno.EACCES,'synthetic alias metadata')
        return original(path,other)
    if kind=='case-alias':monkeypatch.setattr(Path,'samefile',samefile)
    try:
        ready=layout.status('implementor') if operation=='status' else getattr(layout,operation)('implementor',b)
        assert ready['ready'] and os.fsencode(os.readlink(Path(ready['paths']['source'])/'outside-link'))==os.fsencode(raw)
        assert layout.status('implementor')['sha']==b
    finally:
        if kind=='blocked':blocked.chmod(0o755)


@pytest.mark.parametrize('operation',['create','refresh'])
def test_C2_nul_link_blob_has_fixed_refusal(fixture,operation):
    f=fixture;layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation=='refresh' else None
    oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'outside\0target').decode().strip()
    git(f.repo.path,'update-index','--add','--cacheinfo','120000',oid,'nul-link');git(f.repo.path,'commit','-qm','synthetic NUL link');b=f.sha()
    if not old:git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    registered=worktrees(f.repo.path);record=layout.record_path('implementor');before=record.read_bytes() if old else None
    with pytest.raises(Refused) as error:getattr(layout,operation)('implementor',b)
    assert (error.value.code,error.value.kind)==(2,'unsafe_link')
    assert worktrees(f.repo.path)==registered and (record.read_bytes() if record.exists() else None)==before


@pytest.mark.parametrize('operation',['create','refresh','status'])
@pytest.mark.parametrize('kind',['absolute','relative','tracked-chain'])
@pytest.mark.parametrize('descendant',[False,True])
def test_writer_host_alias_dotdot_holdout_refused(fixture,operation,kind,descendant):
    f=fixture;base=f.root.parent;holdout=Path(f.value['holdout'])
    (base/'sub/deep').mkdir(parents=True);(base/'host-alias').symlink_to(base/'sub/deep')
    layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation!='create' else None
    source=Path(old['paths']['source']) if old else f.root/'sources/implementor/placeholder/tree'
    repo=source if operation=='status' else f.repo.path
    (repo/'nested').mkdir()
    suffix='/../../'+holdout.name+('/nested/item' if descendant else '')
    if kind=='relative':raw=os.path.relpath(base,source/'nested')+'/host-alias'+suffix
    elif kind=='tracked-chain':
        (repo/'middle').symlink_to(base/'host-alias');raw='../middle'+suffix
    else:raw=str(base/'host-alias')+suffix
    (repo/'nested/link').symlink_to(raw);git(repo,'add','.');git(repo,'commit','-qm','synthetic host traversal');b=git(repo,'rev-parse','HEAD').decode().strip()
    if operation=='create':git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    registered=worktrees(f.repo.path);record=layout.record_path('implementor');before=record.read_bytes() if old else None
    with pytest.raises(Refused) as error:
        layout.status('implementor') if operation=='status' else getattr(layout,operation)('implementor',b)
    assert (error.value.code,error.value.kind)==(1,'excluded_revision')
    assert worktrees(f.repo.path)==registered and (record.read_bytes() if record.exists() else None)==before
    assert not holdout.exists()
    if operation=='refresh':assert layout.status('implementor')['sha']==a


@pytest.mark.parametrize('availability',['missing','unreadable','long','valid'])
@pytest.mark.parametrize('bad',['empty','credential','nul','create-missing','refresh-missing','malformed','short','option','run-id'])
def test_invalid_operation_arguments_precede_layout_load(fixture,monkeypatch,capsys,availability,bad):
    from harness.tools.role_worktrees import cli
    f=fixture;location=str(f.root/'missing') if availability=='missing' else str(f.root)
    if availability=='long':location=str(f.root/('x'*4097))
    operation='refresh' if bad=='refresh-missing' else 'create' if bad in {'create-missing','malformed','short','option'} else 'run'
    args=[operation,'--layout',location,'--role','review']
    if bad in {'malformed','short','option'}:args+=['--sha='+{'malformed':'HEAD','short':'a'*39,'option':'--bad'}[bad]]
    if bad=='run-id':args+=['--run-id','invalid id']
    if operation=='run':args+=['--']+({'empty':[],'credential':['cmd','日本password=x'],'nul':['cmd','a\0b']}.get(bad,['cmd']))
    before=snapshot(f.root);access=[];original_absolute=cli.absolute;original_load=cli.Config.load
    def absolute(value):access.append('filesystem');return original_absolute(value)
    def load(value):
        access.append('layout')
        if availability=='unreadable':raise Refused(1,'unavailable')
        return original_load(value)
    monkeypatch.setattr(cli,'absolute',absolute);monkeypatch.setattr(cli.Config,'load',load)
    assert cli.main(args)==2
    response=capsys.readouterr();assert '日本password=x' not in response.err+response.out and 'Traceback' not in response.err
    assert access==[] and snapshot(f.root)==before


def test_C3_resource_checks_after_valid_syntax(fixture,capsys):
    from harness.tools.role_worktrees import cli
    f=fixture;before=snapshot(f.root)
    for args,code in [(['create','--layout',str(f.root/'missing'),'--role','review','--sha',f.sha()],1),
        (['create','--layout',str(f.root),'--role','review','--sha','0'*40],1)]:
        assert cli.main(args)==code
    blob=git(f.repo.path,'hash-object','-w','--stdin',data=b'public').decode().strip()
    assert cli.main(['create','--layout',str(f.root),'--role','review','--sha',blob])==2
    assert cli.main(['status','--layout',str(f.root/'missing'),'--role','review'])==0
    assert snapshot(f.root)==before
    capsys.readouterr()


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('fail',[False,True])
def test_status_during_reader_refresh_has_transient_semantics(fixture,monkeypatch,role,fail):
    from harness.tools.role_worktrees import layout as lifecycle
    f=fixture;layout=f.load();a=f.sha();old=layout.create(role,a)
    other='validator' if role=='review' else 'review';layout.create(other,a)
    b=add(f,{'public.txt':'next'});observed=[]
    def observe(phase):
        before=snapshot(f.root)
        for view in (layout,f.load()):
            try:value=view.status(role);observed.append((phase,value.get('ready')))
            except Refused as error:observed.append((phase,error.kind))
        assert f.load().status(other)['sha']==a and snapshot(f.root)==before
    original_prepare=layout.runtime.prepare
    def prepare(*args):
        observe('prepare');original_prepare(*args)
        if fail:raise Refused(1,'dependency_setup')
    layout.runtime.prepare=prepare
    original_write=lifecycle.write_json
    def write(path,value):
        original_write(path,value)
        if path==layout.record_path(role) and value['sha']==b:observe('publication')
    monkeypatch.setattr(lifecycle,'write_json',write)
    original_remove=layout._remove_source
    def remove(state):observe('cleanup');return original_remove(state)
    layout._remove_source=remove
    if fail:
        with pytest.raises(Refused) as error:layout.refresh(role,b)
        assert error.value.kind=='dependency_setup'
        assert layout.status(role)['generation']==old['generation']
    else:assert layout.refresh(role,b)['sha']==b
    assert observed and all(result=='busy' for _,result in observed)
    assert {phase for phase,_ in observed}==({'prepare'} if fail else {'prepare','publication','cleanup'})


def test_C5_status_holds_a_coherent_readiness_lock(fixture):
    layout=fixture.load();layout.create('review',fixture.sha());original=layout.validate;observed=[]
    def validate(role,state):
        try:
            with fixture.load().admission(role):observed.append('unprotected')
        except Refused as error:observed.append(error.kind)
        original(role,state)
    layout.validate=validate
    assert layout.status('review')['ready'] and observed==['busy']


def test_C5_status_preserves_absence_and_stale_ownership(fixture):
    from harness.tools.role_worktrees.model import write_json
    layout=fixture.load();before=snapshot(fixture.root)
    assert not layout.status('review')['present'] and snapshot(fixture.root)==before
    layout.create('review',fixture.sha());owner=fixture.root/'leases/review.active.json'
    write_json(owner,{'schema_version':1,'status':'recovery_required','process_groups':[]});before=snapshot(fixture.root)
    with pytest.raises(Refused) as error:layout.status('review')
    assert error.value.kind=='active_or_stale' and snapshot(fixture.root)==before


def test_C5_status_during_stable_managed_run(fixture,monkeypatch):
    from types import SimpleNamespace
    from harness.tools.role_worktrees import execution
    from test_role_worktrees_round1 import bindings,pool
    layout=fixture.load();ready=layout.create('review',fixture.sha());observed=[]
    def poll():observed.append(fixture.load().status('review')['generation']);return 0
    child=SimpleNamespace(pid=999997,poll=poll,wait=lambda:0)
    monkeypatch.setattr(execution,'group_active',lambda group:False)
    result=execution.run(layout,'review',['controlled'],'stable',inherited=bindings(fixture),pool=pool,launch=lambda *a,**k:child)
    assert result['code']==0 and observed==[ready['generation']]


@pytest.mark.parametrize('error_name',['EACCES','ENAMETOOLONG'])
@pytest.mark.parametrize('partial',[False,True])
@pytest.mark.parametrize('consumer',['direct','acceptance'])
def test_output_mkdir_refusal_retains_observed_receipt(fixture,monkeypatch,error_name,partial,consumer):
    import errno
    from contextlib import contextmanager
    from types import SimpleNamespace
    from role_worktrees_support import controlled_receipt
    from test_role_worktrees_round1 import bindings
    from harness.tools.role_worktrees import execution,acceptance
    f=fixture;layout=f.load();sha=f.sha();layout.create('review',sha)
    if consumer=='acceptance':layout.create('validator',sha)
    original=Path.mkdir;receipts={};handles=[]
    @contextmanager
    def pool(config,role,env,params,attempt):
        receipt=controlled_receipt(config,role,attempt);receipts[role]=receipt
        handle=SimpleNamespace(pid=999998,poll=lambda:None,lock_probe=receipt);handles.append(handle);yield handle
    def mkdir(path,*args,**kwargs):
        if path.parent.name=='runs':
            if partial:original(path.parent,parents=True,exist_ok=True)
            raise OSError(getattr(errno,error_name),'synthetic')
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'mkdir',mkdir)
    def runner(view,role,command,attempt):
        return execution.run(view,role,['controlled'],attempt,inherited=bindings(f),pool=pool,
            launch=lambda *a,**k:pytest.fail('child launched after output failure'))
    kind='unsupported_path' if error_name=='ENAMETOOLONG' else 'unavailable'
    if consumer=='direct':
        with pytest.raises(Refused) as error:runner(layout,'review',[],'receipt')
        assert (error.value.code,error.value.kind)==(1,kind) and error.value.receipt==receipts['review']
    else:
        result=acceptance.accept(layout,sha,sha,runner=runner,witness=lambda *a:None)
        evidence=json.loads(Path(result['evidence']).read_text())
        assert result['code']==1 and not result['complete']
        for role in ('review','validator'):
            assert evidence['runs'][role]['lock_probe']==receipts[role]
            assert receipts[role]['attempt']==evidence['run_id'] and evidence['runs'][role]['status']==kind
    assert all(handle.release_safe is True for handle in handles)
    for role in receipts:
        assert not (f.root/'leases'/(role+'.active.json')).exists()
        output=Path(layout.state(role)['paths']['outputs'])
        assert not output.exists() and layout.status(role)['ready']


@pytest.mark.parametrize('site',['owner-write','stdout-open'])
def test_C6_sibling_prechild_refusals_keep_receipts(fixture,monkeypatch,site):
    import errno
    from contextlib import contextmanager
    from types import SimpleNamespace
    from role_worktrees_support import controlled_receipt
    from test_role_worktrees_round1 import bindings
    from harness.tools.role_worktrees import execution
    f=fixture;layout=f.load();layout.create('review',f.sha());observed=[]
    @contextmanager
    def pool(config,role,env,params,attempt):
        receipt=controlled_receipt(config,role,attempt);observed.append(receipt)
        yield SimpleNamespace(pid=999998,poll=lambda:None,lock_probe=receipt)
    original_write=execution.write_json;original_open=Path.open
    def write(path,value):
        if site=='owner-write' and value.get('status')=='starting':raise OSError(errno.EACCES,'synthetic')
        return original_write(path,value)
    def opened(path,*args,**kwargs):
        if site=='stdout-open' and path.name=='stdout.log':raise OSError(errno.EACCES,'synthetic')
        return original_open(path,*args,**kwargs)
    monkeypatch.setattr(execution,'write_json',write);monkeypatch.setattr(Path,'open',opened)
    with pytest.raises(Refused) as error:
        execution.run(layout,'review',['controlled'],'sibling',inherited=bindings(f),pool=pool,
            launch=lambda *a,**k:pytest.fail('child started after pre-child refusal'))
    assert error.value.receipt==observed[0] and (error.value.code,error.value.kind)==(1,'unavailable')
    assert (f.root/'leases/review.active.json').exists()


def test_C6_before_observation_receipt_remains_absent(fixture):
    from contextlib import contextmanager
    from test_role_worktrees_round1 import bindings
    from harness.tools.role_worktrees import execution
    layout=fixture.load();layout.create('review',fixture.sha())
    @contextmanager
    def pool(*args):
        raise Refused(1,'unavailable')
        yield
    with pytest.raises(Refused) as error:execution.run(layout,'review',['controlled'],'unobserved',inherited=bindings(fixture),pool=pool)
    assert error.value.receipt is None and not (fixture.root/'leases/review.active.json').exists()
