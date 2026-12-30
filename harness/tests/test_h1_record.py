"""Record real controlled children in synthetic repositories and trust stores."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from h1_support import ROOT, Repo, child_script, launched
from tools.repository import Invalid
from tools.stage_evidence import NODE, PYTHON, file_hash, node_counts, python_counts
from tools.repository import git
from harness.tools.h1.recording import OVERRIDES, clean, record


def fixture(tmp_path, script=None, name='repo'):
    repo=Repo(tmp_path/name, {'README.md':'base'})
    repo.write('tools/check.py',script or child_script());repo.commit()
    return repo


def contents(path):
    return json.loads(path.read_bytes())


def test_R18_R22_R43_record_fields_hash_and_label(tmp_path):
    repo=fixture(tmp_path,name='x'*220)
    code,status,path=record(repo.path/'tools/..',base=repo.base,label='../../synthetic-secret',launch=launched())
    value=contents(path)
    assert (code,status)==(0,'RECORDED') and value['valid']
    assert value['sha']==git(repo.path,'rev-parse','HEAD').decode().strip()
    assert value['counts']['python']==dict(passed=2,failed=0,errors=0,skipped=0,xfailed=0,xpassed=0,deselected=0)
    assert value['counts']['node']=={'pass':4,'fail':0,'cancelled':0}
    assert value['counts']['node']['fail']==0
    assert value['duration_s']>=0 and path.is_relative_to(repo.path/'.scratch/pilot-roadmap/harness/check-records')
    assert file_hash(path.parent/value['log_file'])==value['log_sha256']
    assert (repo.path/value['log']).resolve()==path.parent/value['log_file']
    assert '../../synthetic-secret' not in path.name
    assert clean(repo.path)


def test_R18_R22_output_label_never_opens_external_target(tmp_path,monkeypatch):
    repo=fixture(tmp_path)
    alias=tmp_path/'alias';alias.symlink_to(repo.path,target_is_directory=True)
    opened=[]
    original=Path.open
    def spy(path,*args,**kwargs):
        opened.append(path)
        assert path != tmp_path/'forbidden'
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'open',spy)
    first=record(alias,base=repo.base,label='../../forbidden',launch=launched())
    assert first[0]==0 and tmp_path/'forbidden' not in opened
    second=record(repo.path,base=repo.base,launch=launched())
    assert first[2]==second[2]


@pytest.mark.parametrize('summary', [b'1 passed in 0.01s\n2 failed in 0.01s\n',b'not a summary\n'])
def test_R47_conflicting_or_missing_python_terminal_summary(tmp_path,summary):
    repo=fixture(tmp_path,child_script(python=summary))
    code,status,path=record(repo.path,base=repo.base,launch=launched())
    assert (code,status)==(2,'RECORD_INVALID') and contents(path)['exit_code']==0


def test_R40_deleted_tracked_input_and_R42_invalid_repo(tmp_path):
    repo=fixture(tmp_path);repo.write('README.md',None)
    assert record(repo.path,base=repo.base,launch=launched())==(2,'DIRTY_TREE',None)
    assert not (repo.path/'.scratch').exists()
    with pytest.raises(Invalid):record(tmp_path/'absent',base=repo.base,launch=launched())


def test_R40_R41_R42_R83_R84_dirty_and_output_boundaries(tmp_path):
    repo=fixture(tmp_path)
    root=repo.path/'.scratch/pilot-roadmap/harness/check-records'
    calls=[]
    for name in ('src/untracked.py','.scratch/pilot-roadmap/implementor-old/x','.scratch/pilot-roadmap/implementorX/x'):
        p=repo.write(name,'x')
        assert record(repo.path,base=repo.base,launch=launched(calls))==(2,'DIRTY_TREE',None)
        assert not root.exists()
        p.unlink()
    repo.write('.scratch/pilot-roadmap/implementor/note.log','artifact')
    repo.write('README.md','dirty')
    assert record(repo.path,base=repo.base,launch=launched(calls))==(2,'DIRTY_TREE',None)
    git(repo.path,'add','README.md')
    assert record(repo.path,base=repo.base,launch=launched(calls))==(2,'DIRTY_TREE',None)
    git(repo.path,'reset','-q','HEAD','--','README.md');repo.write('README.md','base')
    assert calls==[]
    repo.write('.scratch/pilot-roadmap/implementor/tracked.log','committed');repo.commit()
    repo.write('.scratch/pilot-roadmap/implementor/tracked.log','modified')
    assert record(repo.path,base=repo.base,launch=launched(calls))==(2,'DIRTY_TREE',None)
    result=subprocess.run([sys.executable,str(ROOT/'harness/tools/check_record.py'),'--help'],cwd=repo.path,capture_output=True)
    assert result.returncode==0 and not root.exists()


def test_R43_R82_failed_child_counts_and_exit(tmp_path):
    repo=fixture(tmp_path,child_script(python=b'2 failed, 2 passed, 3 skipped, 1 xfailed, 1 error in 0.01s\n',code=2))
    code,status,path=record(repo.path,base=repo.base,launch=launched())
    value=contents(path)
    assert (code,status)==(2,'CHECK_FAILED') and value['valid']
    assert value['exit_code']==2 and value['counts']['python']==dict(passed=2,failed=2,errors=1,skipped=3,xfailed=1,xpassed=0,deselected=0)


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


@pytest.mark.parametrize('row,summary', [('R47',b'not a summary\n'),('R87',b'no tests ran in 0.01s\n'),('R87',b'2 passed, 1 deselected in 0.01s\n')])
def test_invalid_full_success(tmp_path,row,summary):
    repo=fixture(tmp_path,child_script(python=summary))
    code,status,path=record(repo.path,base=repo.base,launch=launched())
    assert (code,status)==(2,'RECORD_INVALID') and not contents(path)['valid']
    assert contents(path)['exit_code']==0


def test_R46_R34_guard_failure_not_run_and_unknown_diagnostic(tmp_path):
    script='''import argparse,json,os,sys
p=argparse.ArgumentParser();p.add_argument('--base');p.add_argument('--events-file');a=p.parse_args()
data=b'future guard code: denied\\n';os.write(1,data)
with open(a.events_file,'w') as f:
 for v in [dict(kind='start',stage='guard',offset=0),dict(kind='end',stage='guard',offset=len(data),exit_code=1),dict(kind='finish',offset=len(data),exit_code=1)]:f.write(json.dumps(v)+'\\n')
sys.exit(1)
'''
    repo=fixture(tmp_path,script);code,status,path=record(repo.path,base=repo.base,launch=launched())
    assert (code,status)==(1,'CHECK_FAILED')
    value=contents(path)
    assert value['stages']=={'python':'not_run','node':'not_run'}
    assert value['counts']=={'python':dict.fromkeys(PYTHON),'node':dict.fromkeys(NODE)}
    assert b'future guard code' in (path.parent/value['log_file']).read_bytes()


def test_R48_R92_changed_source_and_R56_trust(tmp_path):
    repo=fixture(tmp_path)
    def mutate(): repo.write('src/new.py','untracked')
    code,status,path=record(repo.path,base=repo.base,launch=launched(after=mutate))
    assert (code,status)==(2,'RECORD_INVALID') and not contents(path)['valid']
    assert contents(path)['exit_code']==0
    (repo.path/'src/new.py').unlink()
    def trust_change():
        p=repo.path/'.git/h1-trust/context.json';p.parent.mkdir();p.write_text('{"schema_version":1,"approvals":[],"revoked":["synthetic"]}')
    assert record(repo.path,base=repo.base,rerun=True,launch=launched(after=trust_change))[0]==2


def test_R49_R89_artifact_corruption(tmp_path):
    repo=fixture(tmp_path);calls=[]
    _,_,path=record(repo.path,base=repo.base,launch=launched(calls));value=contents(path)
    (path.parent/value['log_file']).write_bytes(b'changed')
    with pytest.raises(Invalid): record(repo.path,base=repo.base,launch=launched(calls))
    assert len(calls)==1
    # Explicit reruns create new immutable evidence without rewriting the old log.
    _,_,path=record(repo.path,base=repo.base,rerun=True,launch=launched(calls))
    value=contents(path);value['exit_code']=1;path.write_text(json.dumps(value))
    with pytest.raises(Invalid): record(repo.path,base=repo.base,launch=launched(calls))
    assert len(calls)==2


def test_R35_R49_R89_latest_and_index_consistency(tmp_path):
    repo=fixture(tmp_path);_,_,path=record(repo.path,base=repo.base,launch=launched())
    latest=path.parent/f"{contents(path)['sha'][:12]}.json"
    value=contents(latest);value['schema_version']=999;latest.write_text(json.dumps(value))
    with pytest.raises(Invalid): record(repo.path,base=repo.base,launch=launched())
    _,_,path=record(repo.path,base=repo.base,rerun=True,launch=launched())
    with (path.parent/'index.jsonl').open('ab') as out: out.write(b'{broken')
    with pytest.raises(Invalid): record(repo.path,base=repo.base,launch=launched())


def test_R50_R58_R90_latest_failure_reuse_and_concurrency(tmp_path):
    repo=fixture(tmp_path,child_script(sleep=.1));calls=[]
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:record(repo.path,base=repo.base,launch=launched(calls)),range(2)))
    assert [r[0] for r in results]==[0,0] and len(calls)==1
    # A controlled rerun launcher can fail without changing the executed source SHA.
    def fail(command,**kwargs):
        proc=launched()(command,**kwargs)
        class Failed:
            stdout,pid=proc.stdout,proc.pid
            def wait(self):
                proc.wait()
                frames=Path(command[-1]);data=frames.read_text();frames.write_text(data.replace('"exit_code": 0','"exit_code": 1'))
                return 1
        return Failed()
    failed=record(repo.path,base=repo.base,rerun=True,launch=fail)
    assert failed[:2]==(1,'CHECK_FAILED')
    reused=record(repo.path,base=repo.base,launch=launched(calls))
    assert reused[0]==1 and reused[2]==failed[2] and len(calls)==1


def test_R56_R88_execution_identity_and_distinct_reruns(tmp_path):
    repo=fixture(tmp_path);calls=[]
    first=record(repo.path,base=repo.base,launch=launched(calls))
    second=record(repo.path,base='HEAD',launch=launched(calls))
    assert len(calls)==2 and first[2]!=second[2]
    third=record(repo.path,base='HEAD',rerun=True,launch=launched(calls))
    fourth=record(repo.path,base='HEAD',rerun=True,launch=launched(calls))
    assert len({r[2] for r in (first,second,third,fourth)})==4 and len(calls)==4
    assert record(repo.path,base=repo.base,launch=launched(calls))[2]==first[2]


def test_R85_linked_worktree_uses_main_artifact_root(tmp_path):
    repo=fixture(tmp_path);linked=tmp_path/'linked';git(repo.path,'worktree','add','--detach',str(linked),'HEAD')
    code,_,path=record(linked,base=repo.base,launch=launched())
    assert code==0 and path.is_relative_to(repo.path/'.scratch/pilot-roadmap/harness/check-records')
    assert not (linked/'.scratch').exists()


@pytest.mark.parametrize('row,kind', [('R91','missing'),('R91','permission'),('R51','write')])
def test_launch_and_publication_errors(tmp_path,monkeypatch,row,kind):
    import harness.tools.h1.recording as module
    repo=fixture(tmp_path)
    def denied(*args,**kwargs): raise PermissionError('SYNTHETIC_CANARY')
    if kind=='missing':
        repo.write('tools/check.py',None);repo.commit()
        outcome=record(repo.path,base=repo.base,launch=launched())
    elif kind=='write':
        def bad_write(*args): raise OSError('SYNTHETIC_CANARY')
        monkeypatch.setattr(module,'_atomic',bad_write)
        with pytest.raises(OSError): record(repo.path,base=repo.base,launch=launched())
        assert not list((repo.path/'.scratch/pilot-roadmap/harness/check-records').glob('*.json'))
        return
    else: outcome=record(repo.path,base=repo.base,launch=denied)
    assert outcome[:2]==(2,'RECORD_INVALID')
    value=contents(outcome[2]);assert value['exit_code'] is None and not value['valid']
    assert all(v is None for v in value['counts']['python'].values())
    assert 'SYNTHETIC_CANARY' not in json.dumps(value)


def test_R93_environment_overrides_are_not_forwarded(tmp_path,monkeypatch):
    repo=fixture(tmp_path)
    for key in OVERRIDES:monkeypatch.setenv(key,'SYNTHETIC_ENV_CANARY')
    code,_,path=record(repo.path,base=repo.base,launch=launched())
    assert code==0 and contents(path)['sanitation_policy']=='h1-runner-overrides-v1'
    assert 'SYNTHETIC_ENV_CANARY' not in path.read_text()


def test_R86_bounded_byte_stream_and_R87_nested_output(tmp_path,monkeypatch):
    script=child_script(prefix='한국'.encode()+b'\xff\0\rno newline\n999 failed in 1.00s\nfixture completed [100%]\n')
    script=script.replace("os.write(1,data);offset+=len(data)", "\n    if stage=='python':\n        for _ in range(1600):\n            block=b'x'*65536;os.write(1,block);offset+=len(block)\n        os.write(1,b'\\n');offset+=1\n    os.write(1,data);offset+=len(data)")
    repo=fixture(tmp_path,script)
    with open(os.devnull,'wb') as sink:
        monkeypatch.setattr(sys,'stdout',SimpleNamespace(buffer=sink))
        code,_,path=record(repo.path,base=repo.base,launch=launched())
    value=contents(path);log=path.parent/value['log_file']
    assert code==0 and log.stat().st_size>100*1024*1024
    assert file_hash(log)==value['log_sha256'] and value['counts']['python']['passed']==2


def test_R58_interrupted_recorder_releases_lock(tmp_path):
    repo=fixture(tmp_path,child_script(sleep=1))
    program=f"import sys;sys.path[:0]=[{str(ROOT/'harness/tests')!r},{str(ROOT)!r}];from h1_support import launched;from harness.tools.h1.recording import record;record({str(repo.path)!r},base={repo.base!r},launch=launched())"
    process=subprocess.Popen([sys.executable,'-c',program],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    directory=repo.path/'.scratch/pilot-roadmap/harness/check-records'
    deadline=time.monotonic()+5
    while not directory.exists() and time.monotonic()<deadline:time.sleep(.01)
    process.send_signal(signal.SIGTERM);process.wait(timeout=5)
    assert record(repo.path,base=repo.base,rerun=True,launch=launched())[0]==0


def test_R35_interim_history_never_reused_as_schema_one_evidence(tmp_path):
    repo=fixture(tmp_path)
    sha=git(repo.path,'rev-parse','HEAD').decode().strip()
    history={'recorder':'check_record.py interim-v1','sha':sha,'label':'historical','repo':str(repo.path),
        'branch':'synthetic','command':'uv run --locked python tools/check.py','started_at':'2026-11-16T00:00:00+00:00',
        'duration_s':1.0,'exit_code':0,'counts':{'python':{},'node':{}},'maxfail_1':True,
        'check_py_sha256':'0'*64,'head_still_matches':True,'log':'historical.log','log_sha256':'0'*64}
    directory=repo.path/'.scratch/pilot-roadmap/harness/check-records';directory.mkdir(parents=True)
    raw=json.dumps(history).encode()+b'\n'
    (directory/'index.jsonl').write_bytes(raw)
    (directory/f'{sha[:12]}.json').write_bytes(raw)
    calls=[]
    code,status,path=record(repo.path,base=repo.base,launch=launched(calls))
    assert (code,status)==(0,'RECORDED') and len(calls)==1
    assert contents(path)['schema_version']==1 and contents(path)['counts']['python']['passed']==2
    assert (directory/'index.jsonl').read_bytes().startswith(raw)
    assert record(repo.path,base=repo.base,launch=launched(calls))[0]==0 and len(calls)==1
