"""H2 public operations over synthetic Git layouts and controlled boundary ports."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from h1_support import Repo, ROOT
from harness.tools.h1.guard import inspect
from harness.tools.h1.recording import clean
from harness.tools.role_worktrees import Config, Layout, Refused
from harness.tools.role_worktrees import cli, database, execution, model, permissions, projection
from harness.tools.role_worktrees.model import absolute, git, read_json, revision, write_json
from harness.tools.role_worktrees.runtime import reader_environment

P='harness/state/'
WRITER=json.loads((ROOT/'harness/config.json').read_text())['writer_branch']


class Prepared:
    def prepare(self,source,generation,environment):
        environment.mkdir(parents=True)


@pytest.fixture
def fixture(tmp_path):
    repo=Repo(tmp_path/'repo',{'README.md':'public\n','public.txt':'one\n',
        'src/sample.py':'VALUE=1\n', 'tools/check.py':'# public gate\n',
        P+'implementor/private.md':'synthetic private',P+'answers/a.md':'synthetic private',
        P+'dispatch/a.md':'synthetic private',P+'issues/a.md':'synthetic private',
        P+'orchestration-state.md':'synthetic private',P+'ledger.jsonl':'{}\n',
        P+'tickets/H2.md':'spec',P+'contracts/H2.md':'contract',
        'harness/templates/holdout-author.md':'public template','harness/review/REVIEW.md':'public review',
        P+'playbook/validator.jsonl':'{}\n',P+'playbook/implementor.jsonl':'{}\n',
        P+'reviews/current-handoff.md':'neutral',P+'reviews/old/claude-votes.md':'private vote'})
    git(repo.path,'branch',WRITER)
    roles={'transport':'herdr','_note':'fixture'}
    roles.update({r:{'handle':'t'+str(i),'where':r,'agent':'codex'} for i,r in enumerate(('orchestrator','implementor','answerer','validator','review_lead'))})
    role_file=repo.write(P+'roles.json',json.dumps(roles));repo.commit()
    root=tmp_path/'layout';root.mkdir()
    value={'schema_version':1,'repo':str(repo.path),'holdout':str(tmp_path/'reserved-holdout'),
        'roles_file':str(role_file),'roles':{r:{'credential_env':'HARNESS_'+r.upper()+'_DB','label':r} for r in ('implementor','review','validator')},
        'inputs':{r:{'required':[P+'contracts/H2.md',P+'reviews/current-handoff.md'],'optional':[],'external':[]} for r in ('review','validator')}}
    (root/'layout.json').write_text(json.dumps(value))
    context=SimpleNamespace(repo=repo,root=root,value=value,roles=roles,role_file=role_file)
    context.load=lambda:Layout(Config.load(context.root),runtime=Prepared())
    context.sha=lambda:git(repo.path,'rev-parse','HEAD').decode().strip()
    try:yield context
    finally:permissions.modes(tmp_path,True)


def refused(code,call):
    with pytest.raises(Refused) as error:call()
    assert error.value.code==code


def add(f,files):
    for name,value in files.items():f.repo.write(name,value)
    f.repo.commit();return f.sha()


@pytest.mark.parametrize('row', ['R01','R02','R03','R06','R14','R20','R21','R22','R23','R35','R59','R61','R63','R65','R78','R94','R95','R108'])
def test_layout_roundtrip(fixture,row):
    f=fixture
    if row=='R14':
        renamed=f.root.with_name('layout 新作 Café space');f.root.rename(renamed);f.root=renamed
    layout=f.load();a=f.sha();before=git(f.repo.path,'config','--local','--list')
    if row=='R01':add(f,{'public.txt':'advanced default'})
    flags=git(f.repo.path,'ls-files','-v','-z');control_status=git(f.repo.path,'status','--porcelain')
    if row=='R03':
        writer=projection.project(layout.config,'implementor',a)[1]
        reader=projection.project(layout.config,'review',a)[1]
        assert reader<writer
    role={'R20':'implementor','R35':'implementor','R22':'validator'}.get(row,'review')
    if role=='implementor':
        git(f.repo.path,'branch','-f',WRITER,a)
    ready=layout.create(role,a);source=Path(ready['paths']['source'])
    assert ready['role']==role and ready['sha']==a
    assert git(f.repo.path,'ls-files','-v','-z')==flags and git(f.repo.path,'status','--porcelain')==control_status
    if role=='implementor':
        assert git(source,'symbolic-ref','--short','HEAD').strip()==WRITER.encode()
        (source/'writer-new').write_text('writer');assert (source/'writer-new').read_text()=='writer'
        (source/'writer-new').unlink()
    else:
        assert not (source/P/'implementor').exists() and not (source/P/'answers').exists()
        assert (source/P/'contracts/H2.md').read_text()=='contract'
        assert not (source/P/'reviews/old/claude-votes.md').exists()
        assert git(source,'status','--porcelain')==b''
        assert layout.create(role,a)['generation']==ready['generation']
        assert ready['terminal']['where']==('review_lead' if role=='review' else role)
        output=Path(ready['paths']['outputs']);output.mkdir(parents=True);(output/'old-report').write_text('retained')
        b=add(f,{'public.txt':'two\n',P+'answers/new.md':'private'})
        target=a if row=='R06' else b
        refreshed=layout.refresh(role,target)
        assert refreshed['sha']==target and refreshed['generation']!=ready['generation']
        assert (Path(refreshed['paths']['source'])/'public.txt').read_text()==('one\n' if row=='R06' else 'two\n')
        assert (output/'old-report').read_text()=='retained'
    assert git(f.repo.path,'config','--local','--list')==before
    assert layout.remove(role)=={'schema_version':1,'role':role,'present':False}
    assert layout.remove(role)=={'schema_version':1,'role':role,'present':False}
    assert git(f.repo.path,'rev-parse','HEAD').decode().strip()==f.sha()


@pytest.mark.parametrize('row', ['R37','R38','R39','R40','R41','R42','R43','R44','R45','R46','R47','R48','R49','R50','R60','R84'])
def test_actual_identity_read_only(fixture,row):
    role='validator' if row in {f'R{x}' for x in range(44,51)} else 'review'
    layout=fixture.load();state=layout.create(role,fixture.sha());source=Path(state['paths']['source']);file=source/'public.txt'
    index=(int(row[1:])-37)%7 if row not in {'R60','R84'} else 0
    actions=[lambda:file.write_text('changed'),lambda:file.open('a').close(),lambda:file.open('w').close(),
        lambda:(source/'new-file').touch(),lambda:(source/'new-dir').mkdir(),lambda:file.rename(source/'moved'),lambda:file.unlink()]
    with pytest.raises(OSError):actions[index]()
    assert file.read_text()=='one\n' and not (source/'moved').exists()
    output=Path(state['paths']['outputs']);output.mkdir(parents=True);(output/'report').write_text('ok')
    assert layout.status(role)['ready'] and (output/'report').read_text()=='ok'


@pytest.mark.parametrize('row', ['R51','R52','R53','R54','R55','R56','R57','R58','R81','R83','R88','R89','R90','R91','R92','R93','R109','R110','R111'])
def test_projection_inputs(fixture,row):
    f=fixture
    extra={'public [#!] 新作.txt':'literal'}
    private={
        'R51':'private/.Env.local','R52':P+'implementor/x','R53':P+'Answers/x','R54':P+'dispatch/x',
        'R55':P+'ISSUES/x','R56':P+'orchestration-state.md','R57':P+'ledger.jsonl',
        'R58':P+'holdout/x','R91':'public/.env.d/x'}
    if row in private:extra[private[row]]='SYNTHETIC'
    if row=='R88':extra.update({'harness/review/lenses/public.md':'lens','AGENTS.md':'instructions'})
    if row=='R89':extra.update({'docs/links.md':'[readiness](../'+P+'readiness.json)\n',P+'readiness.json':'{}'})
    if row in {'R81','R93'}:extra.update({'docs/issues.txt':'public',P+'implementor-old/public.md':'neutral'})
    if row=='R111':extra[P+'holdout/x']='SYNTHETIC'
    sha=add(f,extra);layout=f.load()
    if row in {'R58','R111'}:
        refused(1,lambda:layout.create('review',sha))
        refused(1,lambda:layout.create('implementor',sha));return
    if row=='R109':
        f.value['inputs']['review']['required'].append('missing.md');(f.root/'layout.json').write_text(json.dumps(f.value))
        refused(1,lambda:f.load().create('review',sha));return
    state=layout.create('review',sha);source=Path(state['paths']['source'])
    assert (source/'public [#!] 新作.txt').read_text()=='literal'
    for entry in private.values():assert not (source/entry).exists()
    assert (source/'harness/templates/holdout-author.md').is_file()
    assert not (source/P/'playbook/implementor.jsonl').exists()
    if row=='R88':assert (source/'harness/review/lenses/public.md').read_text()=='lens'
    if row=='R89':assert (source/P/'readiness.json').read_text()=='{}'
    if row=='R83':
        f.value['inputs']['review']['required'].append(P+'reviews/old/claude-votes.md')
        (f.root/'layout.json').write_text(json.dumps(f.value))
        refused(2,lambda:projection.project(f.load().config,'review',sha))


@pytest.mark.parametrize('row,names,collision',[
 ('R118',['Aster는.txt','Asterの新作.txt','新作Aster.txt'],False),
 ('R119',['aster.txt','asterisk.txt'],False),('R120',['Café.txt','Café.txt'],True),
 ('R121',['Aster.txt','Ａｓｔｅｒ.txt','ガ.txt','ｶﾞ.txt'],False),('R122',['ß.txt','ss.txt'],True),
 ('R123',['한.txt','한은.txt'],False),('R124',[' ','!!!','😀'],False),('R125',['-term.txt','not term.txt','without term.txt'],False)])
def test_literal_unicode_paths(fixture,row,names,collision):
    f=fixture
    # Git tree objects can represent canonically colliding names even on normalizing filesystems.
    oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'literal').strip()
    entries=b''.join(b'100644 blob '+oid+b'\t'+name.encode()+b'\0' for name in names)
    tree=git(f.repo.path,'mktree','-z',data=entries).strip()
    sha=git(f.repo.path,'commit-tree',tree.decode(),'-m','unicode fixture').decode().strip()
    f.value['inputs']['review']['required']=[]
    (f.root/'layout.json').write_text(json.dumps(f.value))
    layout=f.load()
    if collision:refused(2,lambda:projection.project(layout.config,'review',sha));return
    _,visible=projection.project(layout.config,'review',sha)
    assert visible==set(names)
    ready=layout.create('review',sha);source=Path(ready['paths']['source'])
    assert all((source/name).read_bytes()==b'literal' for name in names)
    if row=='R124':
        f.value['inputs']['review']['required']=[''];(f.root/'layout.json').write_text(json.dumps(f.value))
        refused(2,f.load)


@pytest.mark.parametrize('row', ['R04','R07','R09','R11','R12','R25','R102','R104','R105','R106','R107'])
def test_bounded_metadata(fixture,row):
    f=fixture;path=f.root/'layout.json'
    if row in {'R04','R12'}:
        roles=f.roles.copy();roles['_note']='';roles['_note']='x'*(65536-len(json.dumps(roles).encode()))
        data=json.dumps(roles).encode();assert len(data)==65536;f.role_file.write_bytes(data)
        assert f.load().status('review')['present'] is False
        f.role_file.write_bytes(data+b' ');refused(2,f.load)
    elif row in {'R07','R105'}:
        deep=f.root/'bounded.json';deep.write_text('['*16+'0'+']'*16);assert read_json(deep)
        deep.write_text('['*17+'0'+']'*17);refused(2,lambda:read_json(deep))
    elif row in {'R09','R104'}:
        for data in [b'',b'\xef\xbb\xbf{}',b'{"x":NaN}',b'{"x":1,"x":2}',b'{"x":'+b'9'*4301+b'}']:
            path.write_bytes(data);refused(2,f.load)
    elif row=='R102':
        for name in ['SMI_TEST_DATABASE_URL','bad-name','']:
            f.value['roles']['review']['credential_env']=name;path.write_text(json.dumps(f.value));refused(2,f.load)
    elif row=='R106':
        f.role_file.unlink();refused(1,f.load)
        f.role_file.symlink_to(f.repo.path/'README.md');refused(2,f.load)
    elif row=='R107':
        f.value['holdout']=str(f.repo.path/'hidden');path.write_text(json.dumps(f.value));refused(2,f.load)
    else:
        f.value['schema_version']=True;path.write_text(json.dumps(f.value));refused(2,f.load)
    assert not (f.root/'sources').exists()


@pytest.mark.parametrize('row', ['R08','R10','R13','R15','R24','R34','R79','R80','R101','R112'])
def test_cli_and_paths(fixture,row,capsys):
    f=fixture;args=['status','--layout',str(f.root),'--role','review']
    if row=='R08':
        with pytest.raises(SystemExit) as error:cli.main(['status','--lay',str(f.root),'--role','review'])
        assert error.value.code==2
    elif row in {'R10','R15'}:refused(2,lambda:absolute(str(f.repo.path/'..'/'escape')))
    elif row=='R13':
        refused(1,lambda:revision(f.repo.path,'1'*40));refused(2,lambda:revision(f.repo.path,'--bad'))
        refused(2,lambda:revision(f.repo.path,git(f.repo.path,'rev-parse','HEAD^{tree}').decode().strip()))
    elif row=='R34':
        missing=f.root/'absent';assert cli.main(['status','--layout',str(missing),'--role','review'])==0
        assert not missing.exists()
    elif row in {'R79','R80'}:
        path=f.repo.write('unsafe', 'placeholder');path.unlink();path.symlink_to('/outside' if row=='R79' else 'unsafe')
        f.repo.commit();refused(2,lambda:f.load().create('review',f.sha()))
    elif row=='R101':
        assert cli.main(['status','--layout','postgresql://SYNTHETIC','--role','review'])==2
        assert 'SYNTHETIC' not in capsys.readouterr().err
    elif row=='R112':assert cli.main(['create','--layout',str(f.root),'--role','implementor'])==2
    else:assert cli.main(args)==0


@pytest.mark.parametrize('row', ['R36','R62','R64','R66','R71','R72','R82','R87','R96','R97','R98','R99','R113','R115'])
def test_refusal_preserves_owned_state(fixture,row,monkeypatch):
    f=fixture;layout=f.load();sha=f.sha()
    if row=='R36':
        git(f.repo.path,'branch','-f',WRITER,sha)
        git(f.repo.path,'switch',WRITER);refused(1,lambda:layout.create('implementor',sha));return
    if row=='R72':
        f.repo.write('harness/tools/role_worktrees/AGENTS.md','instructions');f.repo.write('harness/tools/role_worktrees/CLAUDE.md','AGENTS.md')
        result=inspect(f.repo.path,sha);assert result.exit_code==1 and {v.rule for v in result.violations}=={'PROTECTED_CHANGE'};return
    if row=='R115':
        monkeypatch.setattr('harness.tools.role_worktrees.layout.enforce',lambda p:(_ for _ in ()).throw(Refused(1,'enforcement_unavailable')))
        refused(1,lambda:layout.create('review',sha));assert layout.state('review') is None;return
    if row in {'R64','R82','R113'}:
        git(f.repo.path,'branch','-f',WRITER,sha)
        state=layout.create('implementor',sha);source=Path(state['paths']['source'])
        (source/'incidental').write_text('preserve')
        refused(1,lambda:layout.remove('implementor'));assert (source/'incidental').read_text()=='preserve';return
    state=layout.create('review',sha);source=Path(state['paths']['source'])
    if row=='R71':assert not clean(source);return
    if row in {'R62','R97'}:
        with layout.admission('review'):refused(1,lambda:layout.remove('review'))
    elif row in {'R98','R99'}:
        write_json(f.root/'leases/review.active.json',{'status':'recovery_required','process_groups':[999999]})
        refused(1,lambda:layout.remove('review'));assert source.exists()
    elif row=='R96':
        (source/'public.txt').chmod(0o644);refused(1,lambda:layout.status('review'))
        refused(1,lambda:layout.refresh('review',sha))
    elif row in {'R66','R87'}:
        class Broken:
            def prepare(self,*a):raise Refused(1,'dependency_setup')
        layout.runtime=Broken();b=add(f,{'public.txt':'new'})
        refused(1,lambda:layout.refresh('review',b))
        assert layout.state('review')['generation']==state['generation'] and (source/'public.txt').read_text()=='one\n'
    else:assert layout.status('review')['sha']==sha


@pytest.mark.parametrize('row', ['R05','R16','R68','R69','R85','R103'])
def test_connection_boundaries(fixture,row):
    config=fixture.load().config
    inherited={config.roles[r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture password=SYNTHETIC' for r in ('implementor','review','validator')}
    inherited.update(PGPASSWORD='SYNTHETIC',SMI_DATABASE_URL='SYNTHETIC',SMI_TEST_DATABASE_URL='SYNTHETIC')
    env,params=database.environment(config,'review',inherited)
    assert env['PGPASSFILE']==os.devnull and 'PGPASSWORD' not in env and 'SMI_DATABASE_URL' not in env
    assert all(config.roles[r]['credential_env'] not in env for r in config.roles)
    assert database.parameters(env['SMI_TEST_DATABASE_URL'])['dbname']=='review'
    if row in {'R05','R16','R103'}:
        for value in ['', 'postgresql://SYNTHETIC', 'host=remote.example port=1 dbname=x user=y', 'service=private']:
            refused(1,lambda:database.parameters(value))
    class Conn:
        def __init__(self,namespace):self.namespace=namespace
        def execute(self,query,args):
            key=(self.namespace,args[0]);result=key not in held
            if 'try_advisory_lock' in query:held.add(key)
            else:result=key in held;held.discard(key)
            return SimpleNamespace(fetchone=lambda:(result,))
        def __enter__(self):return self
        def __exit__(self,*a):pass
    held=set();connections=[Conn(x) for x in range(3)]
    database.distinct(connections,lambda **kw:Conn(1),params)
    held=set();refused(1,lambda:database.distinct([Conn(0),Conn(0),Conn(2)],lambda **kw:Conn(0),params))


@pytest.mark.parametrize('row', ['R67','R70','R100','R114','R116'])
def test_managed_command_ports(fixture,row):
    f=fixture;layout=f.load();state=layout.create('review',f.sha());inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    output=Path(state['paths']['outputs'])/'cache'
    env=reader_environment(state,output)
    assert all(not Path(env[k]).is_relative_to(Path(state['paths']['source'])) for k in ('UV_PROJECT_ENVIRONMENT','PYTHONPYCACHEPREFIX','RUFF_CACHE_DIR'))
    if row=='R116':
        from harness.tools.role_worktrees.acceptance import main
        assert main(['--layout',str(f.root),'--base',f.sha(),'--sha',f.sha()])==1;return
    code=2 if row=='R100' else 0
    result=execution.run(layout,'review',[sys.executable,'-c',f'print("controlled");raise SystemExit({code})'],'controlled',inherited=inherited,pool=pool)
    assert result['origin']=='child' and result['code']==code
    assert (Path(result['output'])/'stdout.log').read_text()=='controlled\n'
    assert layout.status('review')['ready'] and not (f.root/'leases/review.active.json').exists()


@pytest.mark.parametrize('row', ['R17','R18','R19','R26','R27','R28','R29','R30','R31','R32','R33','R73','R74','R75','R76','R77','R86','R117'])
def test_legacy_and_handoff_contracts(fixture,row):
    # Coordinator activation and real full-reader evidence remain acceptance prerequisites.
    from role_worktrees_docs import documentation_errors
    assert documentation_errors((ROOT/'harness/docs/tools.md').read_text())==set()
    assert documentation_errors((ROOT/'harness/tools/role_worktrees/AGENTS.md').read_text(),owner=True)==set()
    if row=='R27':
        f=fixture;f.repo.write('tools/check.py','changed\n')
        assert any(v.rule=='PROTECTED_CHANGE' for v in inspect(f.repo.path,f.sha()).violations)
    if row in {'R18','R26','R33','R117'}:
        assert 'SMI_TEST_DATABASE_URL' in (ROOT/'tests/conftest.py').read_text()
        assert 'timeout-minutes: 30' in (ROOT/'.github/workflows/checks.yml').read_text()


@pytest.mark.parametrize('role',['implementor','review','validator'])
def test_R19_R20_R23_R28_R31_R86_routing_port(fixture,role):
    from harness.tools.role_worktrees.routing import handoff,matches
    f=fixture;layout=f.load();sha=f.sha()
    if role=='implementor':git(f.repo.path,'branch','-f',WRITER,sha)
    status=layout.create(role,sha);route=handoff(status,'dispatch-1')
    assert route['source']==status['paths']['source']
    assert route['terminal']==f.roles['review_lead' if role=='review' else role]
    assert route['database_label']==role and route['activation_required']
    assert route['credential_env']==f.value['roles'][role]['credential_env']
    assert route['inputs']==status['inputs'] and route['lease']==str(f.root/'leases'/(role+'.active.json'))
    result=Path(route['result']);result.parent.mkdir(parents=True)
    old={'role':role,'generation':route['generation'],'dispatch_id':'dispatch-1'}
    result.write_text(json.dumps(old));assert matches(route,old)
    next_route=handoff(status,'dispatch-2')
    assert next_route['result']!=route['result'] and not matches(next_route,old)
    if role!='implementor':
        new=layout.refresh(role,sha);new_route=handoff(new,'dispatch-1')
        assert new_route['generation']!=route['generation'] and new_route['result']!=route['result']
        assert result.is_file() and not matches(new_route,old)
    assert json.loads(f.role_file.read_text())==f.roles


@pytest.mark.parametrize('code',[0,1,2,255,-15])
def test_R24_R100_child_result_origins(fixture,code):
    import signal
    f=fixture;layout=f.load();layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    script=f'raise SystemExit({code})' if code>=0 else 'import os,signal;os.kill(os.getpid(),signal.SIGTERM)'
    value=execution.run(layout,'review',[sys.executable,'-c',script],'child',inherited=inherited,pool=pool)
    assert value['code']==(code if code>=0 else 128+signal.SIGTERM)
    assert value['origin']==('child' if code>=0 else 'signal')
    assert not (f.root/'leases/review.active.json').exists()


def test_R100_R101_no_launch_or_credential_echo(fixture):
    f=fixture;layout=f.load();layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    refused(2,lambda:execution.run(layout,'review',[],'empty',inherited=inherited,pool=pool))
    for token in ['postgresql://SYNTHETIC','password=SYNTHETIC']:
        refused(2,lambda:execution.run(layout,'review',[token],'secret',inherited=inherited,pool=pool))
    value=execution.run(layout,'review',['/nonexistent/H2-executable'],'missing',inherited=inherited,pool=pool)
    assert value['origin']=='launch_failure' and value['code']==1
    assert not (f.root/'leases/review.active.json').exists()
    assert not (f.root/'outputs/review/secret').exists()


@pytest.mark.parametrize('kind',['tracked','untracked','ignored','merge','ancestor','divergent','stash'])
def test_R82_R112_R113_writer_preservation(fixture,kind):
    f=fixture;layout=f.load();a=f.sha();git(f.repo.path,'branch','-f',WRITER,a)
    status=layout.create('implementor',a);source=Path(status['paths']['source'])
    if kind=='tracked':(source/'public.txt').write_text('work')
    elif kind=='untracked':(source/'untracked').write_text('work')
    elif kind=='ignored':
        (source/'.gitignore').write_text('ignored\n');git(source,'add','.gitignore');git(source,'commit','-qm','ignore fixture')
        (source/'ignored').write_text('work')
    elif kind=='merge':
        target=Path(git(source,'rev-parse','--path-format=absolute','--git-path','MERGE_HEAD').decode().strip());target.write_text(a+'\n')
    elif kind=='stash':
        (source/'public.txt').write_text('stashed');git(source,'stash','push','-qm','preserved')
        stash=git(source,'rev-parse','refs/stash');assert layout.remove('implementor')['present'] is False
        assert git(f.repo.path,'rev-parse','refs/stash')==stash;return
    else:
        (source/'writer-only').write_text('committed');git(source,'add','writer-only');git(source,'commit','-qm','writer work')
        b=add(f,{'control-only':'divergent'}) if kind=='divergent' else a
        before=git(source,'rev-parse','HEAD');refused(1,lambda:layout.refresh('implementor',b))
        assert git(source,'rev-parse','HEAD')==before and (source/'writer-only').read_text()=='committed';return
    before=git(source,'rev-parse','HEAD');refused(1,lambda:layout.remove('implementor'))
    refused(1,lambda:layout.refresh('implementor',a));assert source.is_dir() and git(source,'rev-parse','HEAD')==before


@pytest.mark.parametrize('role',['review','validator'])
def test_R51_R58_R90_R93_initial_refresh_exclusion_matrix(fixture,role,monkeypatch):
    f=fixture;private=['.ENV','nested/.Env.local','env/.envrc','env/.env_prod','env/.env.d/inside',
        'private/credentials.json','private/.credentials.json','private/auth.json','private/id_rsa','private/id_ed25519',
        P+'Answers/inside',P+'ISSUES/inside',P+'dispatch/inside',P+'implementor/inside',
        P+'playbook/answerer.jsonl',P+'reviews/interrupted/r1/neutral.md']
    sha=add(f,dict.fromkeys(private,'SYNTHETIC PRIVATE'))
    read=[];original=projection.blob
    def observed(repo,item):read.append(item[1]);return original(repo,item)
    monkeypatch.setattr(projection,'blob',observed)
    layout=f.load();ready=layout.create(role,sha)
    for phase in range(2):
        source=Path(ready['paths']['source']);tree=projection.snapshot(f.repo.path,ready['sha'])
        for path in private:
            assert not (source/path).exists() and not (source/path).is_symlink()
            actual=next(p for p in tree if projection.folded(p)==projection.folded(path))
            assert tree[actual][1] not in read
        assert (source/'public.txt').is_file()
        if phase==0:
            sha=add(f,{'public.txt':'refreshed',P+'answers/fresh':'SYNTHETIC PRIVATE'})
            ready=layout.refresh(role,sha)
    assert not f.value['holdout']==str(source)
    assert not Path(f.value['holdout']).exists()


@pytest.mark.parametrize('names,collision',[
    (['cafe.txt','café.txt','caféine.txt'],False),(['İ.txt','i̇.txt'],True),(['İ.txt','i.txt'],False),
    (['Dir/file','dir/other'],True)])
def test_R120_R122_unicode_controls(fixture,names,collision):
    f=fixture;f.value['inputs']['review']['required']=[];(f.root/'layout.json').write_text(json.dumps(f.value))
    if '/' in names[0]:
        assert projection.folded('Dir')==projection.folded('dir')
        # update-index creates exact tree paths independently of host filename normalization.
    index=f.root/'unicode-index'
    import subprocess
    env=dict(os.environ,GIT_INDEX_FILE=str(index))
    subprocess.run(['git','-C',str(f.repo.path),'read-tree','--empty'],env=env,check=True)
    oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'unchanged').decode().strip()
    data=b''.join(f'100644 {oid}\t{name}\0'.encode() for name in names)
    subprocess.run(['git','-C',str(f.repo.path),'update-index','-z','--index-info'],input=data,env=env,check=True)
    tree=subprocess.run(['git','-C',str(f.repo.path),'write-tree'],env=env,capture_output=True,check=True).stdout.decode().strip()
    sha=git(f.repo.path,'commit-tree',tree,'-m','unicode controls').decode().strip()
    if collision:refused(2,lambda:projection.project(f.load().config,'review',sha))
    else:assert projection.project(f.load().config,'review',sha)[1]==set(names)


@pytest.mark.parametrize('field,value',[
 ('schema_version',0),('schema_version',2),('schema_version',True),('schema_version',1.0),
 ('roles',[]),('holdout','relative'),('holdout',''),('inputs',[]),
])
def test_R09_R11_R25_R107_invalid_shapes(fixture,field,value):
    fixture.value[field]=value;(fixture.root/'layout.json').write_text(json.dumps(fixture.value))
    refused(2,fixture.load);assert not (fixture.root/'sources').exists()


@pytest.mark.parametrize('change',['unknown','transport','entry','handle','label','duplicate','symlink'])
def test_R102_R106_role_metadata(fixture,change):
    f=fixture
    if change=='unknown':f.roles['hunter']={}
    elif change=='transport':f.roles['transport']='unknown'
    elif change=='entry':del f.roles['validator']
    elif change=='handle':f.roles['review_lead']['handle']=''
    elif change=='label':f.value['roles']['review']['label']='x'*65
    elif change=='duplicate':f.value['roles']['review']['credential_env']=f.value['roles']['validator']['credential_env']
    elif change=='symlink':
        outside=f.root/'external';outside.mkdir();(f.root/'outputs').symlink_to(outside,target_is_directory=True)
    f.role_file.write_text(json.dumps(f.roles));(f.root/'layout.json').write_text(json.dumps(f.value))
    refused(2,f.load);assert not (f.root/'sources').exists()


def test_R16_R69_R99_private_helper_failure_and_lease(fixture,monkeypatch,capsys):
    import io
    params=[database.parameters(f'host=localhost port=6543 dbname={r} user=fixture') for r in ('implementor','review','validator')]
    held=set();opened=[]
    class Connection:
        def __init__(self,dbname):self.dbname=dbname;self.keys=set();opened.append(self)
        def execute(self,query,args):
            key=(self.dbname,args[0]);success=key not in held
            if 'try_advisory_lock' in query:
                if success:held.add(key);self.keys.add(key)
            else:success=key in held;held.discard(key);self.keys.discard(key)
            return SimpleNamespace(fetchone=lambda:(success,))
        def close(self):held.difference_update(self.keys)
        def __enter__(self):return self
        def __exit__(self,*args):self.close()
    monkeypatch.setattr(database.psycopg,'connect',lambda **kw:Connection(kw['dbname']))
    def message():
        data=(json.dumps({'params':params,'selected':1,'attempt':'controlled',
            'bindings':[dict(role=r,**fixture.load().config.roles[r]) for r in ('implementor','review','validator')]})+'\nrelease\n').encode()
        monkeypatch.setattr(sys,'stdin',SimpleNamespace(buffer=io.BytesIO(data)))
    message();assert database.helper()==0
    assert json.loads(capsys.readouterr().out)['ready'] is True and not held
    held.add(('review',database.LEASE_KEY));message();assert database.helper()==1
    assert json.loads(capsys.readouterr().out)['ready'] is False and held=={('review',database.LEASE_KEY)}
    def unavailable(**kw):raise database.psycopg.OperationalError('SYNTHETIC SECRET')
    monkeypatch.setattr(database.psycopg,'connect',unavailable)
    message();assert database.helper()==1
    assert 'SYNTHETIC' not in capsys.readouterr().out


def test_R62_R97_run_owns_admission_until_child_stops(fixture):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    f=fixture;layout=f.load();review=layout.create('review',f.sha());validator=layout.create('validator',f.sha())
    entered=threading.Event();release=threading.Event()
    @contextmanager
    def pool(*args):
        entered.set();assert release.wait(10)
        yield SimpleNamespace(pid=999998,poll=lambda:None)
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    with ThreadPoolExecutor(max_workers=1) as executor:
        job=executor.submit(execution.run,layout,'review',[sys.executable,'-c','print("done")'],'owner',inherited=inherited,pool=pool)
        assert entered.wait(10)
        refused(1,lambda:layout.refresh('review',f.sha()))
        refused(1,lambda:layout.remove('review'))
        assert layout.status('validator')['generation']==validator['generation']
        release.set();assert job.result(timeout=10)['code']==0
    assert layout.status('review')['generation']==review['generation']


def test_R05_missing_binding_refuses_before_process(fixture):
    f=fixture;layout=f.load();layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in ('implementor','validator')}
    inherited['SMI_TEST_DATABASE_URL']='host=localhost port=6543 dbname=common user=fixture'
    @contextmanager
    def forbidden(*args):
        pytest.fail('connection/process port must not be reached')
        yield
    refused(1,lambda:execution.run(layout,'review',['not-launched'],'missing',inherited=inherited,pool=forbidden))
    assert not (f.root/'leases/review.active.json').exists()


def test_R67_R114_pinned_python_and_external_cache(fixture):
    import shlex
    f=fixture;sha=add(f,{'src/pinned_fixture.py':'VALUE="reader"\n'})
    layout=f.load();ready=layout.create('review',sha)
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    source=Path(ready['paths']['source'])
    script='import pathlib,sys;sys.path.insert(0,str(pathlib.Path.cwd()/"src"));import pinned_fixture;print(pinned_fixture.__file__)'
    value=execution.run(layout,'review',[sys.executable,'-c',script],'import',inherited=inherited,pool=pool)
    resolved=(Path(value['output'])/'stdout.log').read_text().strip()
    assert Path(resolved)==source/'src/pinned_fixture.py'
    assert not list(source.rglob('__pycache__')) and layout.status('review')['ready']
    env=reader_environment(ready,Path(value['output'])/'space 新作')
    assert shlex.split(env['PYTEST_ADDOPTS'])==['-o','cache_dir='+str(Path(value['output'])/'space 新作/pytest-cache')]


@pytest.mark.parametrize('failure',[None,'overlap','child','counts','stage'])
def test_R70_R116_acceptance_evaluator_uses_full_commands(fixture,failure):
    from h1_support import child_script
    from harness.tools.role_worktrees.acceptance import accept
    from harness.tools.role_worktrees.runtime import managed_environment
    import subprocess
    f=fixture;layout=f.load();sha=f.sha()
    for role in ('review','validator'):layout.create(role,sha)
    calls=[]
    def controlled(layout,role,command,run_id):
        assert command[:6]==['uv','run','--locked','python','tools/check.py','--base']
        assert command[6]==sha and command[7]=='--events-file' and len(command)==9
        calls.append(role)
        directory=Path(layout.state(role)['paths']['outputs'])/'runs'/run_id;directory.mkdir(parents=True)
        script=directory/'controlled.py'
        script.write_text(child_script(python=b'0 passed in 0.01s\n' if failure=='counts' else b'2 passed in 0.01s\n',code=1 if failure=='child' else 0))
        with (directory/'stdout.log').open('wb') as log:
            # Like execution.run, the stand-in child never inherits the outer (possibly managed) runner redirects.
            code=subprocess.run([sys.executable,str(script),'--base',sha,'--events-file',command[-1]],stdout=log,check=False,
                env=managed_environment(os.environ,sys.prefix)).returncode
        if failure=='stage':
            frames=[json.loads(line) for line in (directory/'events.jsonl').read_text().splitlines()]
            frames[1]['exit_code']=1
            (directory/'events.jsonl').write_text(''.join(json.dumps(frame)+'\n' for frame in frames))
        from role_worktrees_support import controlled_receipt
        return {'code':code,'child_id':123,'origin':'child','lock_probe':controlled_receipt(layout.config,role,run_id)}
    value=accept(layout,sha,sha,runner=controlled,witness=lambda *a:None if failure=='overlap' else {'controlled':True})
    assert sorted(calls)==['review','validator']
    assert value['complete']==(failure is None) and value['code']==(0 if failure is None else 1)
    evidence=read_json(Path(value['evidence']))
    assert evidence['candidate_sha']==sha and evidence['base_sha']==sha
    for role in ('review','validator'):
        assert len(evidence['runs'][role]['log_sha256'])==64 and layout.status(role)['sha']==sha


def test_writer_branch_comes_from_the_harness_configuration(fixture,monkeypatch,tmp_path):
    f=fixture;sha=f.sha();settings=tmp_path/'config.json';monkeypatch.setattr(model,'HARNESS_CONFIG',settings)
    settings.write_text(json.dumps({'writer_branch':'synthetic/writer','layout':'~/unused'}))
    refused(1,lambda:f.load().create('implementor',sha))
    git(f.repo.path,'branch','synthetic/writer',sha);layout=f.load()
    source=Path(layout.create('implementor',sha)['paths']['source'])
    assert git(source,'symbolic-ref','HEAD').strip()==b'refs/heads/synthetic/writer'
    assert layout.status('implementor')['sha']==sha
    git(source,'switch','-qc','synthetic/other');refused(1,lambda:layout.status('implementor'))


@pytest.mark.parametrize('value',[None,'',3,['x'],'-x','a..b','a b','a/','a.lock','@{-1}','x\n'])
def test_writer_branch_refuses_a_value_that_is_not_a_branch_name(fixture,monkeypatch,tmp_path,value):
    settings=tmp_path/'config.json';monkeypatch.setattr(model,'HARNESS_CONFIG',settings)
    settings.write_text(json.dumps({} if value is None else {'writer_branch':value}));refused(2,fixture.load)
    settings.unlink();refused(1,fixture.load)


def test_readers_see_the_present_harness_files_and_no_other_state_file(fixture):
    f=fixture
    present=['harness/review/REVIEW.md','harness/RULES.md','harness/review/edge-case-catalog.md','harness/templates/validator-vote.md',P+'roles.json']
    hidden=[P+'REVIEW.md',P+'edge-case-catalog.md',P+'templates/validator-vote.md',P+'replay/a.md',P+'lenses/L1.md']
    sha=add(f,{name:'text' for name in present[1:4]+hidden});visible=projection.project(f.load().config,'validator',sha)[1]
    assert set(present)<=visible and not visible&set(hidden)


@pytest.mark.parametrize('reason',['missing','mismatched','busy'])
def test_R112_writer_branch_preconditions(fixture,reason):
    f=fixture;layout=f.load();sha=f.sha();before=git(f.repo.path,'status','--porcelain')
    if reason=='missing':git(f.repo.path,'branch','-d',WRITER)
    elif reason=='busy':
        git(f.repo.path,'branch','-f',WRITER,sha)
        git(f.repo.path,'switch',WRITER)
    else:assert git(f.repo.path,'rev-parse',WRITER).strip()!=sha.encode()
    refused(1,lambda:layout.create('implementor',sha))
    assert git(f.repo.path,'status','--porcelain')==before and layout.state('implementor') is None


def test_R88_R89_R93_missing_required_and_monitored_conflicts(fixture,monkeypatch):
    f=fixture;layout=f.load();ready=layout.create('review',f.sha())
    sha=add(f,{'docs/required.md':'[missing](../missing-target.txt)\n'})
    refused(1,lambda:layout.refresh('review',sha))
    assert layout.state('review')['generation']==ready['generation']
    f.repo.write('docs/required.md',None)
    f.repo.commit();sha=f.sha()
    monkeypatch.setattr(projection,'monitored',lambda path:path==P+'answers/a.md')
    with pytest.raises(Refused) as error:layout.refresh('review',sha)
    assert error.value.code==1 and error.value.path==P+'answers/a.md'
    assert layout.state('review')['generation']==ready['generation']


@pytest.mark.parametrize('count',[32,64])
def test_R79_R80_link_resolution_is_bounded(fixture,count,monkeypatch):
    f=fixture
    for i in range(count):
        path=f.repo.path/f'link-{i:03}'
        path.symlink_to(f'link-{i+1:03}' if i<count-1 else 'public.txt')
    f.repo.commit();calls=[];original=projection.blob
    def observed(repo,item):calls.append(item);return original(repo,item)
    monkeypatch.setattr(projection,'blob',observed)
    _,visible=projection.project(f.load().config,'review',f.sha())
    assert {f'link-{i:03}' for i in range(count)}<=visible
    assert len(calls)<=count+2


def test_R10_R15_R107_path_boundaries(fixture):
    f=fixture
    refused(1,lambda:absolute(str(f.root/('x'*4097))))
    outside=f.root/'alias';outside.symlink_to(f.repo.path,target_is_directory=True)
    refused(2,lambda:absolute(str(outside/'new')))
    for path in (f.repo.path,f.root,f.root/'outputs/review',f.root.parent):
        value=dict(f.value,holdout=str(path));(f.root/'layout.json').write_text(json.dumps(value))
        refused(2,f.load)
    assert not Path(f.value['holdout']).exists()


def test_R78_R96_state_version_and_dependency_drift(fixture):
    f=fixture;layout=f.load();ready=layout.create('review',f.sha());record=layout.record_path('review')
    state=read_json(record);state['schema_version']=2;write_json(record,state)
    refused(2,lambda:layout.status('review'));refused(2,lambda:layout.remove('review'))
    state['schema_version']=1;write_json(record,state)
    generation=Path(ready['paths']['generation']);generation.chmod(0o755)
    dependencies=generation/'node_modules';dependencies.mkdir();(dependencies/'outside').symlink_to(f.repo.path/'public.txt')
    permissions.modes(generation,False)
    refused(1,lambda:layout.status('review'))


def test_R98_descendant_outlives_command_leader(fixture):
    f=fixture;layout=f.load();ready=layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    marker=Path(ready['paths']['outputs'])/'descendant-finished'
    descendant=f'import time,pathlib;time.sleep(.2);pathlib.Path({str(marker)!r}).write_text("done")'
    script=f'import subprocess,sys;subprocess.Popen([sys.executable,"-c",{descendant!r}])'
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    result=execution.run(layout,'review',[sys.executable,'-c',script],'descendants',inherited=inherited,pool=pool)
    assert result['code']==0 and marker.read_text()=='done'
    assert not execution.group_active(result['child_id'])
    assert not (f.root/'leases/review.active.json').exists()


def test_R99_database_lease_busy_starts_no_child(fixture):
    f=fixture;layout=f.load();layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def held(*args):
        raise Refused(1,'database_unavailable')
        yield
    def forbidden(*args,**kwargs):pytest.fail('held pool must refuse before launch')
    refused(1,lambda:execution.run(layout,'review',['not-launched'],'busy',inherited=inherited,pool=held,launch=forbidden))
    assert not (f.root/'leases/review.active.json').exists()


def test_R96_index_flag_drift_refuses(fixture):
    f=fixture;layout=f.load();ready=layout.create('review',f.sha());source=Path(ready['paths']['source'])
    git(source,'update-index','--assume-unchanged','public.txt')
    refused(1,lambda:layout.status('review'));refused(1,lambda:layout.refresh('review',f.sha()))
    assert layout.state('review')['generation']==ready['generation']


def test_R98_wrapper_interruption_during_database_start_is_sticky(fixture):
    f=fixture;layout=f.load();ready=layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def interrupted(*args):
        raise KeyboardInterrupt
        yield
    with pytest.raises(KeyboardInterrupt):
        execution.run(layout,'review',['not-launched'],'interrupted',inherited=inherited,pool=interrupted)
    owner=read_json(f.root/'leases/review.active.json')
    assert owner['status']=='database_starting' and owner['generation']==ready['generation']
    refused(1,lambda:layout.remove('review'));refused(1,lambda:layout.refresh('review',f.sha()))


def test_R20_R35_writer_run_reports_actual_committed_tip(fixture):
    f=fixture;layout=f.load();sha=f.sha();git(f.repo.path,'branch','-f',WRITER,sha)
    ready=layout.create('implementor',sha);source=Path(ready['paths']['source'])
    (source/'writer-commit').write_text('work');git(source,'add','writer-commit');git(source,'commit','-qm','writer work')
    current=git(source,'rev-parse','HEAD').decode().strip()
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    result=execution.run(layout,'implementor',[sys.executable,'-c','print("writer")'],'writer-run',inherited=inherited,pool=pool)
    assert result['source_sha']==current and result['source_sha']!=sha
    assert layout.status('implementor')['sha']==current


def test_R67_R85_R114_inherited_import_and_runner_redirects_are_removed(fixture):
    from harness.tools.role_worktrees.runtime import OVERRIDES
    f=fixture;layout=f.load();layout.create('review',f.sha())
    inherited={f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}
    inherited.update(dict.fromkeys(OVERRIDES,'SYNTHETIC REDIRECT'))
    @contextmanager
    def pool(*args):yield SimpleNamespace(pid=999998,poll=lambda:None)
    script=f'import os;print(all(k not in os.environ for k in {tuple(k for k in OVERRIDES if k!="PYTEST_ADDOPTS")!r}));print(os.environ.get("UV_NO_ENV_FILE")=="1");print(os.environ["PYTEST_ADDOPTS"].startswith("-o "))'
    value=execution.run(layout,'review',[sys.executable,'-c',script],'sanitation',inherited=inherited,pool=pool)
    assert value['code']==0 and (Path(value['output'])/'stdout.log').read_text()=='True\nTrue\nTrue\n'
