"""Accepted H2 round-1 regressions over controlled repositories and boundary ports."""

from contextlib import contextmanager
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees import add, refused, P
from harness.tools.role_worktrees.model import git
from harness.tools.role_worktrees import execution


def bindings(f):
    return {f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}


@contextmanager
def pool(*args):
    yield SimpleNamespace(pid=999998,poll=lambda:None)


def test_writer_secret_named_tracked_paths(fixture):
    f=fixture
    names=['.env.example','nested/.ENV.local','nested/.envrc','nested/.env.d/file',
        'credentials.json','.credentials.json','nested/auth.json','nested/id_rsa','id_ed25519']
    sha=add(f,dict.fromkeys(names,'SYNTHETIC tracked fixture'))
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    layout=f.load();ready=layout.create('implementor',sha)
    source=Path(ready['paths']['source'])
    assert all((source/name).is_file() for name in names)
    assert layout.status('implementor')['sha']==sha
    assert execution.run(layout,'implementor',[sys.executable,'-c','pass'],'writer',inherited=bindings(f),pool=pool)['code']==0
    newer=add(f,{'public.txt':'newer public'})
    assert layout.refresh('implementor',newer)['sha']==newer
    for role in ('review','validator'):
        reader=Path(layout.create(role,newer)['paths']['source'])
        assert all(not (reader/name).exists() for name in names)
    assert not layout.remove('implementor')['present']


@pytest.mark.parametrize('root',['holdout','harness/holdout'])
def test_C1_historical_holdout_still_refused(fixture,root):
    f=fixture;sha=add(f,{P+root+'/sentinel':'SYNTHETIC'})
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    refused(1,lambda:f.load().create('implementor',sha))


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('kind',['directory','file','chain','directory-chain'])
def test_reader_public_directory_symlink(fixture,role,kind):
    f=fixture
    add(f,{'.agents/skills/x/SKILL.md':'public skill','dir/public.txt':'public payload'})
    links={'directory':{'link':'.agents/skills/x'},'file':{'link':'dir/public.txt'},
           'chain':{'link':'middle','middle':'dir/public.txt'},
           'directory-chain':{'link':'middle','middle':'dir'}}[kind]
    for path,target in links.items():(f.repo.path/path).symlink_to(target)
    f.repo.commit();ready=f.load().create(role,f.sha());source=Path(ready['paths']['source'])
    assert os.readlink(source/'link')==links['link']
    target=source/'link'/('SKILL.md' if kind=='directory' else 'public.txt') if kind in {'directory','directory-chain'} else source/'link'
    assert target.read_text() in {'public skill','public payload'}


@pytest.mark.parametrize('target',['absent','/outside','../outside',P+'answers', 'link'])
def test_C2_unsafe_links_remain_refused(fixture,target):
    from harness.tools.role_worktrees import projection
    f=fixture;(f.repo.path/'link').symlink_to(target);f.repo.commit()
    refused(2,lambda:projection.project(f.load().config,'review',f.sha()))


def test_C2_non_utf8_link_is_input_refusal(fixture):
    from harness.tools.role_worktrees import projection
    f=fixture;oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'\xff').decode().strip()
    git(f.repo.path,'update-index','--add','--cacheinfo','120000',oid,'invalid-link')
    git(f.repo.path,'commit','-qm','raw synthetic symlink')
    refused(2,lambda:projection.project(f.load().config,'review',f.sha()))


def test_default_h2_tests_without_private_handoff(tmp_path):
    import subprocess
    from h1_support import ROOT, Repo
    public=Repo(tmp_path/'public',{'README.md':'public source','.gitignore':'__pycache__/\n.pytest_cache/\n'})
    paths=['harness/tests/test_role_worktrees.py','harness/tests/role_worktrees_support.py','harness/tests/role_worktrees_docs.py','harness/tests/test_role_worktrees_entry.py','harness/tests/h1_support.py',
           'docs/development.md','.github/workflows/checks.yml']
    paths+=git(ROOT,'ls-files','tools','harness/tools').decode().splitlines()
    for name in paths:
        if name.startswith(('tools/','harness/tools/')) and not name.endswith(('.py','.mjs','AGENTS.md')):continue
        if Path(ROOT/name).is_symlink():continue
        public.write(name,(ROOT/name).read_bytes())
    neutral='harness/tests/fixtures/role_worktrees/handoff.md'
    if (ROOT/neutral).exists():public.write(neutral,(ROOT/neutral).read_bytes())
    for conftest in ('tests/conftest.py','harness/tests/conftest.py'):public.write(conftest,f'"""Controlled SMI_TEST_DATABASE_URL interface."""\nimport sys\nsys.path.insert(0,{str(ROOT)!r})\n__import__("harness.tools.h1.common")\n')
    private=public.path/P/'implementor';assert not private.exists()
    result=subprocess.run([sys.executable,'-m','pytest','-q',
        'harness/tests/test_role_worktrees.py::test_legacy_and_handoff_contracts',
        'harness/tests/test_role_worktrees_entry.py','--tb=short'],cwd=public.path,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**os.environ,'PYTEST_ADDOPTS':''},timeout=240)
    assert result.returncode==0,result.stdout.decode(errors='replace')
    assert b'19 passed' in result.stdout and not private.exists()


def test_runtime_npm_config_isolation(tmp_path,monkeypatch):
    import subprocess
    from h1_support import ROOT
    from harness.tools.role_worktrees.runtime import Runtime
    from harness.tools.role_worktrees.permissions import modes
    source=tmp_path/'source';generation=tmp_path/'generation';environment=tmp_path/'environment'
    (source/'tools').mkdir(parents=True);generation.mkdir()
    for name in ('package.json','package-lock.json'):(source/'tools'/name).write_bytes((ROOT/'tools'/name).read_bytes())
    real=subprocess.run;calls=[]
    def run(command,**kwargs):
        if command[0]=='uv':return SimpleNamespace(stdout=b'')
        if command[0]=='npm':
            calls.append(command)
            return real(command,**kwargs)
        return SimpleNamespace(stdout=str(source/'src/smi_ingestion/__init__.py').encode())
    monkeypatch.setattr('harness.tools.role_worktrees.runtime.subprocess.run',run)
    try:
        Runtime().prepare(source,generation,environment)
        command=calls[0]
        user=next(x.split('=',1)[1] for x in command if x.startswith('--userconfig='))
        global_=next(x.split('=',1)[1] for x in command if x.startswith('--globalconfig='))
        assert user!=global_ and Path(user).read_bytes()==Path(global_).read_bytes()==b''
        assert '--ignore-scripts' in command and (generation/'node_modules/acorn/package.json').is_file()
    finally:modes(tmp_path,True)


@pytest.mark.parametrize('stage',['uv','npm'])
def test_C4_dependency_failure_still_refuses(tmp_path,monkeypatch,stage,capsys):
    import subprocess
    from harness.tools.role_worktrees.runtime import Runtime
    from harness.tools.role_worktrees import Refused
    source=tmp_path/'source';generation=tmp_path/'generation'
    (source/'tools').mkdir(parents=True);generation.mkdir()
    for name in ('package.json','package-lock.json'):(source/'tools'/name).write_text('{}')
    def fail(command,**kwargs):
        if command[0]==stage:raise subprocess.CalledProcessError(1,command,stderr=b'SYNTHETIC SECRET')
        return SimpleNamespace(stdout=b'')
    monkeypatch.setattr('harness.tools.role_worktrees.runtime.subprocess.run',fail)
    with pytest.raises(Refused) as error:Runtime().prepare(source,generation,tmp_path/'environment')
    assert error.value.kind=='dependency_setup' and 'SYNTHETIC' not in str(error.value)
    assert capsys.readouterr().out==''


@pytest.mark.parametrize('kind',['case','normalization'])
@pytest.mark.parametrize('site',['holdout-control','holdout-layout','layout-control','input-control'])
def test_layout_rejects_filesystem_alias_overlap(fixture,kind,site):
    import json,unicodedata
    from harness.tools.role_worktrees import Config
    f=fixture
    if kind=='normalization':
        repo=f.repo.path.with_name('Café-repo');f.repo.path.rename(repo);f.repo.path=repo
        root=f.root.with_name('Café-layout');f.root.rename(root);f.root=root
        f.role_file=repo/P/'harness/roles.json'
        f.value['repo']=str(repo);f.value['roles_file']=str(f.role_file)
    (f.root/'layout.json').write_text(json.dumps(f.value))
    assert Config.load(f.root).holdout==Path(f.value['holdout'])
    def alias(path):
        return path.with_name(path.name.swapcase() if kind=='case' else unicodedata.normalize('NFD',path.name))
    other=alias(f.repo.path if site!='holdout-layout' else f.root)
    if not other.exists():
        assert not other.is_symlink();return
    assert other.samefile(f.repo.path if site!='holdout-layout' else f.root)
    if site.startswith('holdout'):
        f.value['holdout']=str(other);(f.root/'layout.json').write_text(json.dumps(f.value))
        refused(2,lambda:Config.load(f.root))
    elif site=='layout-control':
        physical=f.repo.path/'inside-layout';physical.mkdir()
        (physical/'layout.json').write_text(json.dumps(f.value))
        refused(2,lambda:Config.load(other/'inside-layout'))
    else:
        f.value['inputs']['review']['external']=[str(other/'public.txt')]
        (f.root/'layout.json').write_text(json.dumps(f.value))
        refused(2,lambda:Config.load(f.root))


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('kind',['missing','excluded'])
def test_excluded_doc_target_reports_conflict(fixture,role,kind,monkeypatch):
    from harness.tools.role_worktrees import projection,Refused
    f=fixture;layout=f.load();ready=layout.create(role,f.sha())
    target=P+'answers/target.md' if kind=='excluded' else 'missing-public.txt'
    sha=add(f,{'docs/required.md':f'[target](../{target})',P+'answers/target.md':'SYNTHETIC PRIVATE'})
    private=projection.snapshot(f.repo.path,sha)[P+'answers/target.md'][1];original=projection.blob
    def no_private(repo,item):
        assert item[1]!=private
        return original(repo,item)
    monkeypatch.setattr(projection,'blob',no_private)
    with pytest.raises(Refused) as error:layout.refresh(role,sha)
    assert error.value.code==1 and error.value.kind=='missing_document_target'
    assert error.value.path==target and error.value.document=='docs/required.md'
    assert layout.state(role)['generation']==ready['generation']
    assert layout.status(role)['sha']==ready['sha']


def test_C5_ADR_retains_benchmark_provenance_without_private_link():
    import re
    from h1_support import ROOT
    text=(ROOT/'docs/adr/0024-governed-literal-retrieval.md').read_text()
    assert not any('implementor/' in link for link in re.findall(r'\]\(([^)]+)\)',text))
    for value in ('0.362s','0.347s','0.017s','423,348','1,499,136','not a production SLA','S07-r2-benchmark.json'):
        assert value in text
    assert 'private implementation evidence' in text and 'reader projections' in text


@pytest.mark.parametrize('kind',['holdout','harness/holdout','collision','gitlink','permitted-secret'])
def test_writer_refresh_excluded_target_preserves_ready_state(fixture,tmp_path,kind):
    import subprocess
    f=fixture;a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    layout=f.load();ready=layout.create('implementor',a);source=Path(ready['paths']['source'])
    record=layout.record_path('implementor');before=record.read_bytes();entries=git(source,'ls-files','-s','-z')
    env=dict(os.environ,GIT_INDEX_FILE=str(tmp_path/'candidate-index'))
    def command(*args,data=None):return subprocess.run(['git','-C',str(f.repo.path),*args],input=data,env=env,capture_output=True,check=True).stdout
    command('read-tree',a);oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'SYNTHETIC').decode().strip()
    if kind in {'holdout','harness/holdout'}:paths=[P+kind+'/sentinel']
    elif kind=='collision':paths=['Café.txt','Café.txt']
    else:paths=['module' if kind=='gitlink' else '.env.example']
    mode='160000' if kind=='gitlink' else '100644';object_=a if kind=='gitlink' else oid
    command('update-index','-z','--index-info',data=b''.join(f'{mode} {object_}\t{path}\0'.encode() for path in paths))
    tree=command('write-tree').decode().strip();b=git(f.repo.path,'commit-tree',tree,'-p',a,'-m','candidate fixture').decode().strip()
    if kind=='permitted-secret':
        assert layout.refresh('implementor',b)['sha']==b and (source/'.env.example').is_file()
    else:
        refused(1 if kind in {'holdout','harness/holdout'} else 2,lambda:layout.refresh('implementor',b))
        assert git(source,'rev-parse','HEAD').strip()==a.encode()
        assert git(f.repo.path,'rev-parse','integration/pilot-roadmap').strip()==a.encode()
        assert record.read_bytes()==before and git(source,'ls-files','-s','-z')==entries
        assert not any((source/path).exists() for path in paths)
        assert layout.status('implementor')['sha']==a
    assert not layout.remove('implementor')['present']


@pytest.mark.parametrize('role',['implementor','review','validator'])
@pytest.mark.parametrize('initialized',[False,True])
@pytest.mark.parametrize('operation',['run','remove'])
def test_absent_run_and_remove_preserve_uninitialized_layout(fixture,role,initialized,operation):
    f=fixture;layout=f.load()
    if initialized:layout.create('validator' if role!='validator' else 'review',f.sha())
    def snapshot():
        return {str(p.relative_to(f.root)):(p.lstat().st_mode,p.read_bytes() if p.is_file() and not p.is_symlink() else None)
                for p in [f.root,*f.root.rglob('*')]}
    before=snapshot()
    if operation=='run':refused(1,lambda:execution.run(layout,role,['not-launched'],'absent',inherited={},pool=pool))
    else:assert layout.remove(role)['present'] is False
    assert snapshot()==before


@pytest.mark.parametrize('token',['password=SYNTHETIC','PGPASSWORD=SYNTHETIC','DB_PASSWORD=SYNTHETIC',
    'my_password=SYNTHETIC','--password=SYNTHETIC','--db-password=SYNTHETIC','--password',
    'PostgreSQL://u:SYNTHETIC@localhost/db','POSTGRES://u:SYNTHETIC@localhost/db',
    'postgresql+psycopg://u:SYNTHETIC@localhost/db','postgresql+psycopg2://u:SYNTHETIC@localhost/db',
    'postgresql+asyncpg://u:SYNTHETIC@localhost/db'])
def test_credential_token_spellings(fixture,token):
    import json
    from harness.tools.role_worktrees.model import absolute
    f=fixture;layout=f.load()
    refused(2,lambda:execution.run(layout,'review',[token],'credential',inherited={},pool=pool))
    refused(2,lambda:absolute('/safe/'+token))
    f.value['inputs']['review']['required']=[token]
    (f.root/'layout.json').write_text(json.dumps(f.value));refused(2,f.load)
    assert not (f.root/'sources').exists()


@pytest.mark.parametrize('token',['tests/test_x.py::test[password=1]','tests/password_policy.py','--verbose','public [password=1].md'])
def test_C16_safe_argument_policy(fixture,token):
    from harness.tools.role_worktrees import Refused
    from harness.tools.role_worktrees.model import absolute
    with pytest.raises(Refused) as error:execution.run(fixture.load(),'review',[token],'safe',inherited={},pool=pool)
    assert error.value.code==1 and error.value.kind=='absent'
    assert absolute('/safe/'+token)==Path('/safe/'+token)


@pytest.mark.parametrize('identifier',[None,'literal-id','','bad id','x'*65,'line\nbreak'])
def test_cli_explicit_empty_run_id(fixture,monkeypatch,identifier):
    import re
    from harness.tools.role_worktrees import cli
    calls=[]
    def run(layout,role,command,run_id):calls.append(run_id);return {'code':0}
    monkeypatch.setattr(cli,'run',run)
    args=['run','--layout',str(fixture.root),'--role','review']
    if identifier is not None:args+=['--run-id',identifier]
    result=cli.main([*args,'--','controlled'])
    if identifier is None:assert result==0 and re.fullmatch('[0-9a-f]{32}',calls[0])
    elif identifier=='literal-id':assert result==0 and calls==[identifier]
    else:assert result==2 and calls==[]
    assert not (fixture.root/'sources').exists()


@pytest.mark.parametrize('surrogate',['\ud800','\udfff'])
@pytest.mark.parametrize('field',['repo','holdout','roles_file','required','optional','external','handle','where','agent','note'])
def test_metadata_lone_surrogates_exit_two(fixture,surrogate,field,capsys):
    import json
    from harness.tools.role_worktrees import cli,Config
    f=fixture
    if field in {'repo','holdout','roles_file'}:f.value[field]='/synthetic/'+surrogate
    elif field in {'required','optional','external'}:f.value['inputs']['review'][field]=[('/synthetic/' if field=='external' else '')+surrogate]
    elif field=='note':f.roles['_note']=surrogate
    else:f.roles['review_lead'][field]=surrogate
    (f.root/'layout.json').write_text(json.dumps(f.value));f.role_file.write_text(json.dumps(f.roles))
    assert cli.main(['status','--layout',str(f.root),'--role','review'])==2
    refused(2,lambda:Config.load(f.root))
    output=capsys.readouterr();assert 'Traceback' not in output.err+output.out
    assert not (f.root/'sources').exists()


def test_C18_unicode_controls_and_long_path(fixture):
    import json
    from harness.tools.role_worktrees.model import absolute,read_json
    f=fixture;f.roles['_note']='新作 café 😀';f.role_file.write_text(json.dumps(f.roles))
    assert f.load().status('review')['present'] is False
    for surrogate in ('\ud800','\udfff'):
        refused(2,lambda:absolute('/synthetic/'+surrogate))
        path=f.root/'unicode.json';path.write_text(json.dumps({surrogate:'value'}))
        refused(2,lambda:read_json(path))
    refused(1,lambda:absolute(str(f.root/('x'*4097))))


@pytest.mark.parametrize('location',['layout','state','roles'])
@pytest.mark.parametrize('kind',['fifo','directory','symlink','regular'])
def test_metadata_fifo_refused_promptly(fixture,location,kind):
    import subprocess
    from h1_support import ROOT
    f=fixture
    path={'layout':f.root/'layout.json','state':f.root/'state/review.json','roles':f.role_file}[location]
    path.parent.mkdir(parents=True,exist_ok=True)
    path.unlink(missing_ok=True)
    if kind=='fifo':os.mkfifo(path)
    elif kind=='directory':path.mkdir()
    elif kind=='symlink':
        target=f.root/'safe.json';target.write_text('{}');path.symlink_to(target)
    else:path.write_text('{}')
    try:
        value=subprocess.run([sys.executable,str(ROOT/'harness/tools/manage_role_worktrees.py'),'status',
            '--layout',str(f.root),'--role','review'],capture_output=True,timeout=3)
    except subprocess.TimeoutExpired:pytest.fail('metadata open blocked on a special file')
    assert value.returncode==2 and b'Traceback' not in value.stderr
    assert not (f.root/'sources').exists()


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('artifact',['H1-r4/votes/C1-claude-1.md','H2-r0/vote-validator.md',
    'H1/claude-votes.md','H1/validator-vote.md','H1/votes.md','H1/VoTeS/nested/result.md'])
def test_earlier_vote_selection_refused(fixture,role,artifact):
    import json
    f=fixture;vote=P+'reviews/'+artifact;neutral=P+'reviews/neutral/candidate-analysis-neutral.md'
    sha=add(f,{vote:'SYNTHETIC VOTE',neutral:'neutral',P+'harness/templates/voter.md':'public voter template'})
    f.value['inputs'][role]['required'].append(neutral);(f.root/'layout.json').write_text(json.dumps(f.value))
    layout=f.load();ready=layout.create(role,sha);source=Path(ready['paths']['source'])
    assert (source/neutral).read_text()=='neutral' and (source/P/'harness/templates/voter.md').is_file()
    assert not (source/vote).exists()
    f.value['inputs'][role]['required'].append(vote);(f.root/'layout.json').write_text(json.dumps(f.value))
    refused(2,f.load)
    assert layout.state(role)['generation']==ready['generation']


@pytest.mark.parametrize('role',['implementor','review','validator'])
@pytest.mark.parametrize('operation',['absent-status','absent-remove','cli-absent','cli-unconfigured','create','status','refresh','remove'])
def test_lifecycle_response_schema(fixture,role,operation,capsys):
    import json
    from harness.tools.role_worktrees import cli
    f=fixture;layout=f.load();sha=f.sha()
    if operation.startswith('cli-'):
        location=f.root/'unconfigured' if operation=='cli-unconfigured' else f.root
        assert cli.main(['status','--layout',str(location),'--role',role])==0
        result=json.loads(capsys.readouterr().out)
    elif operation.startswith('absent-'):result=getattr(layout,operation.split('-')[1])(role)
    else:
        if role=='implementor':git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
        result=layout.create(role,sha)
        if operation=='status':result=layout.status(role)
        elif operation=='refresh':result=layout.refresh(role,sha)
        elif operation=='remove':result=layout.remove(role)
    assert type(result['schema_version']) is int and result['schema_version']==1 and result['role']==role
    if result.get('present'):
        assert result['sha']==sha and result['read_only']==(role!='implementor') and result['label']==role
        assert Path(result['paths']['source']).is_dir()


@pytest.mark.parametrize('kind',['child','signal','launch'])
def test_C21_execution_response_schema(fixture,kind):
    f=fixture;layout=f.load();layout.create('review',f.sha())
    command={'child':[sys.executable,'-c','raise SystemExit(2)'],
        'signal':[sys.executable,'-c','import os,signal;os.kill(os.getpid(),signal.SIGTERM)'],
        'launch':['/nonexistent/h2-executable']}[kind]
    result=execution.run(layout,'review',command,'schema',inherited=bindings(f),pool=pool)
    assert result['schema_version']==1 and result['origin']=={'launch':'launch_failure'}.get(kind,kind)
    assert result['code']=={'child':2,'signal':143,'launch':1}[kind]


@pytest.mark.parametrize('role,change',[(r,c) for r in ('review','validator') for c in ('required','optional','external')]+
    [(r,c) for r in ('implementor','review','validator') for c in ('label','credential_env')])
def test_explicit_profile_reconfigure(fixture,role,change):
    import json
    from h1_support import ROOT
    from harness.tools.role_worktrees.model import write_json
    f=fixture;external=f.root.parent/'neutral-input.txt';external.write_text('public input')
    old=json.loads((f.root/'layout.json').read_text());new=json.loads(json.dumps(old))
    if change=='label':new['roles'][role]['label']='changed-label'
    elif change=='credential_env':new['roles'][role]['credential_env']='H2_CHANGED_'+role.upper()
    elif change=='external':new['inputs'][role][change]=[str(external)]
    else:new['inputs'][role][change].append(P+'harness/REVIEW.md')
    if role=='implementor':git(f.repo.path,'branch','-f','integration/pilot-roadmap',f.sha())
    layout=f.load();ready=layout.create(role,f.sha());output=Path(ready['paths']['outputs'])/'evidence.md'
    output.parent.mkdir(parents=True);output.write_text('retained')
    (f.root/'layout.json').write_text(json.dumps(new));changed=f.load()
    refused(1,lambda:changed.status(role));refused(1,lambda:changed.refresh(role,f.sha()));refused(1,lambda:changed.remove(role))
    refused(1,lambda:execution.run(changed,role,['not-launched'],'drift',inherited=bindings(f),pool=pool))
    (f.root/'layout.json').write_text(json.dumps(old));restored=f.load()
    with restored.admission(role):refused(1,lambda:restored.remove(role))
    active=f.root/'leases'/(role+'.active.json')
    write_json(active,{'schema_version':1,'role':role,'generation':ready['generation'],'run_id':'controlled',
        'process_groups':[999999],'status':'recovery_required'})
    refused(1,lambda:restored.remove(role));active.unlink()
    assert restored.remove(role)['present'] is False
    (f.root/'layout.json').write_text(json.dumps(new));recreated=f.load().create(role,f.sha())
    assert recreated['generation']!=ready['generation'] and output.read_text()=='retained'
    text=(ROOT/'docs/development.md').read_text()
    assert '### Reconfiguring a managed role' in text
    section=text.split('### Reconfiguring a managed role',1)[1].lower()
    assert section.index('old configuration')<section.index('remove')<section.index('edit')<section.index('create')
    assert 'restore' in section and 'outputs' in section and 'stale' in section


@pytest.mark.parametrize('role',['implementor','review','validator'])
def test_dispatch_and_managed_run_composition(fixture,role):
    import json
    from harness.tools.role_worktrees.routing import handoff,matches
    f=fixture;layout=f.load();sha=f.sha()
    if role=='implementor':git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    ready=layout.create(role,sha);route=handoff(ready,'same-id')
    request=Path(route['request']);request.parent.mkdir(parents=True);request.write_text('public request')
    result=execution.run(layout,role,[sys.executable,'-c','print("executed")'],'same-id',inherited=bindings(f),pool=pool)
    assert result['code']==0 and request.read_text()=='public request'
    assert request.parent==Path(ready['paths']['outputs'])/'dispatches/same-id'
    assert Path(result['output'])==Path(ready['paths']['outputs'])/'runs/same-id'
    assert (Path(result['output'])/'result.json').is_file() and not Path(route['result']).exists()
    refused(1,lambda:execution.run(layout,role,[sys.executable,'-c','pass'],'same-id',inherited=bindings(f),pool=pool))
    completion={'role':role,'generation':ready['generation'],'dispatch_id':'same-id'}
    Path(route['result']).write_text(json.dumps(completion));assert matches(route,completion)
    if role=='implementor':layout.remove(role);new=layout.create(role,sha)
    else:new=layout.refresh(role,sha)
    newer=handoff(new,'same-id');assert newer['result']!=route['result'] and not matches(newer,completion)
    assert request.read_text()=='public request' and Path(route['result']).is_file()
    assert execution.run(layout,role,[sys.executable,'-c','pass'],'same-id',inherited=bindings(f),pool=pool)['code']==0


def test_C9_acceptance_uses_execution_namespace(fixture):
    from harness.tools.role_worktrees.acceptance import accept
    from harness.tools.role_worktrees import Refused
    f=fixture;layout=f.load();sha=f.sha()
    for role in ('review','validator'):layout.create(role,sha)
    def runner(layout,role,command,run_id):
        expected=Path(layout.state(role)['paths']['outputs'])/'runs'/run_id/'events.jsonl'
        assert Path(command[-1])==expected
        raise Refused(1,'controlled_stop')
    value=accept(layout,sha,sha,runner=runner,witness=lambda *a:None)
    assert value['code']==1 and not value['complete']


@pytest.mark.parametrize('mode',['valid','launch','missing','failed','other-attempt','other-binding','cleanup','alias','negative'])
def test_acceptance_retains_lock_probe_attestation(fixture,mode):
    import json
    from h1_support import child_script
    from role_worktrees_support import controlled_receipt
    from harness.tools.role_worktrees.acceptance import accept
    from harness.tools.role_worktrees.model import read_json
    f=fixture;layout=f.load();sha=f.sha()
    for role in ('review','validator'):layout.create(role,sha)
    payload='\n'.join('assert os.environ["PYTEST_ADDOPTS"].startswith("-o ")' if line.startswith('assert all(k not in os.environ') else line for line in child_script(sleep=.1).splitlines())+'\n'
    script=f.root/'state/controlled-check.py';script.write_text(payload)
    launched=[]
    def runner(layout,role,command,run_id):
        @contextmanager
        def proved(config,selected,env,params,*context):
            receipt=controlled_receipt(config,selected,run_id,alias=mode=='alias',negative=mode=='negative')
            if mode=='missing':receipt=None
            elif mode=='failed':receipt['acquisitions']['review']=False
            elif mode=='other-attempt':receipt['attempt']='other-attempt'
            elif mode=='other-binding':receipt['bindings'][0]['label']='other-binding'
            elif mode=='cleanup':receipt['cleanup']['probe_locks_released']=False
            yield SimpleNamespace(pid=999998,poll=lambda:None,lock_probe=receipt)
        def launch(*args,**kwargs):
            import subprocess
            launched.append(role);return subprocess.Popen(*args,**kwargs)
        arguments=['/nonexistent/h2-controlled-executable'] if mode=='launch' else [sys.executable,str(script),'--base',sha,'--events-file',command[-1]]
        return execution.run(layout,role,arguments,run_id,inherited=bindings(f),pool=proved,launch=launch)
    value=accept(layout,sha,sha,runner=runner,witness=lambda *a:{'controlled':True})
    evidence=read_json(Path(value['evidence']))
    assert value['complete']==(mode=='valid') and value['code']==(0 if mode=='valid' else 1)
    if mode in {'alias','negative'}:assert launched==[]
    if mode in {'valid','launch'}:
        assert sorted(launched)==['review','validator']
        for role in ('review','validator'):
            receipt=evidence['runs'][role]['lock_probe']
            assert receipt['attempt']==evidence['run_id'] and receipt['request_role']==role
            assert receipt['acquisitions']==dict.fromkeys(('implementor','review','validator'),True)
            assert receipt['fourth_review'] is False and all(receipt['cleanup'].values())
        assert 'SYNTHETIC' not in json.dumps(evidence) and 'password' not in json.dumps(evidence)


@pytest.mark.parametrize('selected',[1,2])
def test_C12_helper_emits_actual_probe_receipt(fixture,monkeypatch,capsys,selected):
    import io,json
    from role_worktrees_support import ProbeConnections,ROLES
    from harness.tools.role_worktrees import database
    f=fixture;ports=ProbeConnections();config=f.load().config
    params=[dict(host='localhost',port='6543',dbname=r,user='fixture',password='SYNTHETIC') for r in ROLES]
    message={'params':params,'selected':selected,'attempt':'controlled-attempt',
        'bindings':[dict(role=r,**config.roles[r]) for r in ROLES]}
    monkeypatch.setattr(database.psycopg,'connect',ports.connect)
    monkeypatch.setattr(sys,'stdin',SimpleNamespace(buffer=io.BytesIO((json.dumps(message)+'\nrelease\n').encode())))
    assert database.helper()==0
    value=json.loads(capsys.readouterr().out);receipt=value['receipt']
    assert value['ready'] is True and receipt['attempt']=='controlled-attempt' and receipt['request_role']==ROLES[selected]
    assert receipt['acquisitions']==dict.fromkeys(ROLES,True) and receipt['fourth_review'] is False
    assert receipt['cleanup']=={'probe_locks_released':True,'control_connection_closed':True} and not ports.held
    assert 'SYNTHETIC' not in json.dumps(value) and 'password' not in json.dumps(value)


@pytest.mark.parametrize('owner',[False,True])
def test_C10_documentation_contract(owner):
    from h1_support import ROOT
    from role_worktrees_docs import documentation_errors
    path='harness/tools/role_worktrees/AGENTS.md' if owner else 'docs/development.md'
    assert documentation_errors((ROOT/path).read_text(),owner=owner)==set()


def test_C10_documentation_mutation_controls():
    from role_worktrees_docs import documentation_errors,VALID_ROLE_DOC
    assert documentation_errors(VALID_ROLE_DOC)==set()
    assert 'mapping.review' in documentation_errors(VALID_ROLE_DOC.replace('review maps to review_lead.','review uses unassigned.'))
    assert 'review.lease' in documentation_errors(VALID_ROLE_DOC.replace('The review pool shares one database lease.','Review uses no stated policy.'))
    assert documentation_errors(VALID_ROLE_DOC.replace('create','creation'))


def test_C11_template_policy_is_preserved():
    from role_worktrees_docs import documentation_errors,VALID_ROLE_DOC
    assert 'template.unchanged' in documentation_errors(VALID_ROLE_DOC.replace('validator-vote.md remains unchanged','validator-vote.md is replaced'))


@pytest.mark.parametrize('row',['R17','R18','R19','R73','R74','R75','R76','R77','R117'])
@pytest.mark.parametrize('mutation',['commands','mapping','shared-pool'])
def test_C11_documentation_rows_reject_missing_contract(fixture,tmp_path,monkeypatch,row,mutation):
    import re
    import test_role_worktrees as legacy
    from role_worktrees_docs import VALID_ROLE_DOC
    root=tmp_path/'documented'
    files={'docs/development.md':VALID_ROLE_DOC,'harness/tools/role_worktrees/AGENTS.md':VALID_ROLE_DOC,
        'harness/tests/fixtures/role_worktrees/handoff.md':'coordinator rollback validator-vote.md unchanged layout.json',
        'tests/conftest.py':'SMI_TEST_DATABASE_URL','.github/workflows/checks.yml':'timeout-minutes: 30'}
    for name,text in files.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    monkeypatch.setattr(legacy,'ROOT',root)
    legacy.test_legacy_and_handoff_contracts(fixture,row)
    invalid=VALID_ROLE_DOC
    if mutation=='mapping':invalid=invalid.replace('review maps to review_lead.','review uses unassigned.')
    elif mutation=='shared-pool':invalid=invalid.replace('The review pool shares one database lease.','No pool policy is specified.')
    else:invalid=re.sub(r'\b(?:create|refresh|remove|status|run)\b','omitted',invalid)
    (root/'docs/development.md').write_text(invalid)
    with pytest.raises(AssertionError):legacy.test_legacy_and_handoff_contracts(fixture,row)
