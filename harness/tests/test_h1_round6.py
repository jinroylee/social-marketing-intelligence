"""Final H1 corrections over synthetic repositories and controlled live pipes."""

import hashlib
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time

import pytest

from h1_support import ROOT, Repo
from harness.tools.h1.guard import inspect


DEFAULT_FORMS=[
    ("import T from 'node:test';",'T','.mjs','test'),
    ("import {default as T} from 'node:test';",'T','.mjs','test'),
    ("import * as nt from 'node:test';",'nt.default','.mjs','test'),
    ("import * as nt from 'node:test';const {default:T}=nt;",'T','.mjs','test'),
    ("const {default:T}=require('node:test');",'T','.cjs','test'),
    ("const nt=require('node:test');",'nt.default','.cjs','test'),
    ("import {default as T} from 'node:test';const A=T;",'A','.mjs','test'),
    ("import * as nt from 'node:test';","nt['default']",'.mjs','test'),
    ("import * as nt from 'node:test';",'nt[`default`]','.mjs','test'),
]
SUITE_FORMS=[
    ("import {suite as S} from 'node:test';",'S','.mjs','describe'),
    ("import {suite as describe} from 'node:test';",'describe','.mjs','describe'),
    ("import * as nt from 'node:test';",'nt.suite','.mjs','describe'),
    ("import test from 'node:test';",'test.suite','.mjs','describe'),
    ("import test from 'node:test';const {suite:S}=test;",'S','.mjs','describe'),
    ("const {suite:S}=require('node:test');",'S','.cjs','describe'),
    ("const test=require('node:test');const {suite:S}=test;",'S','.cjs','describe'),
    ("import {suite} from 'node:test';const A=suite;",'A','.mjs','describe'),
    ("import * as nt from 'node:test';",'nt[`suite`]','.mjs','describe'),
]
FORMS=DEFAULT_FORMS+SUITE_FORMS


def refused(repo,rule):
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and rule in {v.rule for v in result.violations}
    repo.approve(sorted({v.path for v in result.violations}))
    assert inspect(repo.path,repo.base).violations==[]
    return result


@pytest.mark.parametrize('form',FORMS)
@pytest.mark.parametrize('call',[".skip('new',()=>{})","('new',{skip:true},()=>{})"])
def test_named_and_namespace_default_test_identity_preserves_integrity(tmp_path,form,call):
    header,target,ext,_=form;repo=Repo(tmp_path/'repo');repo.write('tests/new'+ext,header+target+call+';')
    refused(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('form',FORMS)
def test_C1_default_and_suite_duplicate_titles_share_canonical_identity(tmp_path,form):
    header,target,ext,kind=form
    canonical=("const B=require('node:test')" if kind=='test' else "const {describe:B}=require('node:test')") if ext=='.cjs' else ("import B from 'node:test'" if kind=='test' else "import {describe as B} from 'node:test'")
    source=header+'\n'+canonical+";\nB('d',()=>{});\n"
    repo=Repo(tmp_path/'repo',{'tests/a'+ext:source});repo.write('tests/a'+ext,source+target+"('d',()=>{});\n")
    result=refused(repo,'TEST_CHANGE')
    assert {3,4}<={v.line for v in result.violations if v.rule=='TEST_CHANGE'}


@pytest.mark.parametrize('form',FORMS)
def test_C1_distinct_names_false_options_and_known_titles_remain_clean(tmp_path,form):
    header,target,ext,_=form;repo=Repo(tmp_path/'repo')
    repo.write('tests/new'+ext,header+target+"('first',()=>{});"+target+'(`second ${1}`,{skip:false},()=>{});')
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('form',SUITE_FORMS)
@pytest.mark.parametrize('suppressed',[False,True])
def test_C1_suite_additions_keep_describe_region_policy(tmp_path,form,suppressed):
    header,target,ext,_=form
    child="const child=require('node:test');" if ext=='.cjs' else "import child from 'node:test';"
    comment=' // type: ignore[x]' if suppressed else ''
    source=header+child+'\n'+target+f"('group',()=>{{{comment}\nchild('a',()=>{{}});\n}});"
    repo=Repo(tmp_path/'repo',{'tests/a'+ext:source})
    repo.write('tests/a'+ext,source.replace("\n});","\nchild('b',()=>{});\n});"))
    result=inspect(repo.path,repo.base)
    if suppressed:
        assert result.exit_code==1 and {v.rule for v in result.violations}=={'SUPPRESSION_ADDED'}
        repo.approve(['tests/a'+ext],rules=['SUPPRESSION_ADDED']);assert inspect(repo.path,repo.base).violations==[]
    else:assert result.violations==[]


@pytest.mark.parametrize('body',["t.skip()","t.todo()","t.runOnly()","t.test('s',{skip:true},()=>{})","t.test.skip('s',()=>{})","const {skip}=t;skip()"])
def test_C1_suite_callbacks_keep_context_suppressions(tmp_path,body):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import {suite as S} from 'node:test';S('g',(t)=>{"+body+';});')
    refused(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('call',[
    "T.todo('g',()=>{})","T.only('g',()=>{})","T('g',{todo:'x'},()=>{})","T('g',{only:true},()=>{})",
    "T('g',{['skip']:true},()=>{})","T('g',{...opts},()=>{})","T({skip:true},()=>{})","T(opts,()=>{})","T(undefined,()=>{})",
    "T.describe.skip('g',()=>{})","T.it.skip('g',()=>{})",
])
def test_C1_default_members_keep_known_suppression_forms(tmp_path,call):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import {default as T} from 'node:test';"+call+';');refused(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('call',[
    "S['skip']('g',()=>{})","const {skip:A}=S;A('g',()=>{})","const A=S.skip;A('g',()=>{})",
    "S.describe.skip('g',()=>{})","S.it.skip('g',()=>{})",
])
def test_C1_suite_literal_and_member_aliases_keep_suppressions(tmp_path,call):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import {suite as S} from 'node:test';"+call+';');refused(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('body',["T.before('g',{skip:true},()=>{})","T.mock.fn(unknown)","T.unlisted.describe('g',{skip:true},()=>{})"])
def test_C1_unknown_members_hooks_and_mock_do_not_become_definitions(tmp_path,body):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import {default as T} from 'node:test';"+body+';')
    assert inspect(repo.path,repo.base).violations==[]


STATIC_APIS=[("import test from 'node:test';",'test',False),("import {it as F} from 'node:test';",'F',False),
    ("import {describe as F} from 'node:test';",'F',False),("import {context as F} from 'node:test';",'F',False),
    ("import test from 'node:test';",'t.test',True)]


def source_for_calls(header,target,nested,calls):
    opening="test('outer',(t)=>{\n" if nested else ''
    return header+'\n'+opening+'\n'.join(target+call for call in calls)+('\n});' if nested else '\n')


@pytest.mark.parametrize('api',STATIC_APIS)
@pytest.mark.parametrize('mode',['two','mixed','newfile'])
def test_static_template_test_titles_reject_duplicates(tmp_path,api,mode):
    header,target,nested=api
    basecall="('k',()=>{}); // DUP" if mode=='mixed' else "('k',()=>{});"
    source=source_for_calls(header,target,nested,[basecall])
    repo=Repo(tmp_path/'repo',{'README.md':'base'} if mode=='newfile' else {'tests/a.mjs':source})
    calls=([basecall,"(`k`,()=>{}); // DUP"] if mode=='mixed' else
        ([basecall] if mode=='two' else [])+["(`d`,()=>{}); // DUP","(`d`,()=>{}); // DUP"])
    candidate=source_for_calls(header,target,nested,calls);repo.write('tests/a.mjs',candidate)
    result=refused(repo,'TEST_CHANGE')
    lines={i for i,line in enumerate(candidate.splitlines(),1) if '// DUP' in line}
    assert lines<={v.line for v in result.violations if v.rule=='TEST_CHANGE'}


@pytest.mark.parametrize('api',STATIC_APIS)
def test_C2_distinct_static_names_and_nonstatic_titles_stay_clean(tmp_path,api):
    header,target,nested=api;repo=Repo(tmp_path/'repo',{'README.md':'base'})
    calls=['(`one`,()=>{});','(`two`,()=>{});','(`dynamic ${1}`,()=>{});','(`dynamic ${1}`,()=>{});',"('con'+'cat',()=>{});","('con'+'cat',()=>{});"]
    repo.write('tests/new.mjs',source_for_calls(header,target,nested,calls))
    assert inspect(repo.path,repo.base).violations==[]


def test_C2_subtest_names_remain_scoped_and_unicode_exact(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';test('one',t=>t.test(`d`,()=>{}));test('two',t=>t.test(`d`,()=>{}));test(`caf\u00e9`,()=>{});test(`cafe\u0301`,()=>{});")
    assert inspect(repo.path,repo.base).violations==[]



def test_client_verification_section_describes_parser_installation():
    text=(ROOT/'docs/development.md').read_text()
    section=text.split('## Client and API verification\n',1)[1].split('\n## ',1)[0]
    package=json.loads((ROOT/'tools/package.json').read_text())
    assert 'acorn' in (package.get('dependencies',{})|package.get('devDependencies',{}))
    command='npm ci --prefix tools --ignore-scripts'
    assert command in (ROOT/'.github/workflows/checks.yml').read_text()
    lines=re.search(r'```bash\n(.*?)```',section,re.S)[1].splitlines()
    assert command in lines and lines.index(command)<lines.index('uv run --locked python tools/check.py --static')
    prose=section.split('```',1)[0].lower()
    assert not re.search(r'without[^.]*npm dependencies',prose)
    assert 'locked' in prose and 'tools' in prose and ('parser' in prose or 'acorn' in prose) and 'dependenc' in prose


PAYLOAD=b'\x00\xffprogress-without-newline'
NODE_SUMMARY='ℹ tests 4\nℹ pass 4\nℹ fail 0\nℹ cancelled 0\nℹ duration_ms 1\n'.encode()
PYTHON_SUMMARY=b'2 passed in 0.01s\n'


def producer(ready,release):
    return f"""import os,time
os.write(1,{PAYLOAD!r})
with open({str(ready)!r},'w') as f:f.write(str(os.getpid()))
while not os.path.exists({str(release)!r}):time.sleep(.01)
"""


def live_payload(program,cwd,ready,release,observe):
    """Hold the producer until visibility assertions finish, including on failure."""
    process=subprocess.Popen([sys.executable,'-c',program],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    data=b'';group=None
    try:
        deadline=time.monotonic()+10
        while not ready.exists() and time.monotonic()<deadline:
            assert process.poll() is None, 'wrapper exited before producer readiness'
            time.sleep(.01)
        assert ready.exists(), 'producer did not signal readiness'
        group=os.getpgid(int(ready.read_text()))
        deadline=time.monotonic()+10
        while len(data)<len(PAYLOAD):
            remaining=deadline-time.monotonic()
            assert remaining>0, 'flushed short payload was withheld until child exit'
            readable,_,_=select.select([process.stdout],[],[],remaining)
            assert readable, 'flushed short payload was withheld until child exit'
            chunk=os.read(process.stdout.fileno(),len(PAYLOAD)-len(data))
            assert chunk, 'wrapper closed stdout before producer release'
            data+=chunk
        assert data==PAYLOAD and process.poll() is None and not release.exists()
        observe()
    finally:
        release.touch()
        try:
            tail,errors=process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            for pgid in {process.pid,group}-{None}:
                try:os.killpg(pgid,signal.SIGKILL)
                except ProcessLookupError:pass
            tail,errors=process.communicate(timeout=10)
    assert process.returncode==0, errors.decode(errors='replace')
    return data+tail


def test_runner_forwards_flushed_output_before_child_exit(tmp_path):
    ready,release,frames=tmp_path/'ready',tmp_path/'release',tmp_path/'frames'
    program=f"""import sys
sys.path.insert(0,{str(ROOT)!r})
from tools.stage_runner import Runner
r=Runner({str(frames)!r})
sys.exit(r.finish(r.run('guard',[sys.executable,'-c',{producer(ready,release)!r}],cwd={str(tmp_path)!r})))
"""
    output=live_payload(program,tmp_path,ready,release,lambda:None)
    assert output==PAYLOAD and hashlib.sha256(output).digest()==hashlib.sha256(PAYLOAD).digest()
    assert [json.loads(line) for line in frames.read_text().splitlines()]==[
        dict(offset=0,kind='start',stage='guard'),dict(offset=len(PAYLOAD),kind='end',stage='guard',exit_code=0),dict(offset=len(PAYLOAD),kind='finish',exit_code=0)]


def test_recorder_persists_flushed_output_before_child_exit(tmp_path):
    ready,release,result=tmp_path/'ready',tmp_path/'release',tmp_path/'result'
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    repo.write('tools/check.py',f"""import argparse,sys
sys.path.insert(0,{str(ROOT)!r})
from tools.stage_runner import Runner
p=argparse.ArgumentParser();p.add_argument('--base');p.add_argument('--events-file');a=p.parse_args()
r=Runner(a.events_file)
code=r.run('guard',[sys.executable,'-c',{producer(ready,release)!r}],cwd='.')
if code:sys.exit(r.finish(code))
for stage in ('lint','types','imports','docs','client_catalog','node','database','python','coverage'):
    r.event(kind='start',stage=stage)
    if stage=='node':r.write({NODE_SUMMARY!r})
    if stage=='python':r.write({PYTHON_SUMMARY!r})
    r.event(kind='end',stage=stage,exit_code=0)
sys.exit(r.finish(0))
""");repo.commit()
    program=f"""import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from harness.tools.h1.recording import record
def launch(command,**kwargs):return subprocess.Popen([sys.executable,*command[4:]],**kwargs)
code,status,path=record(Path({str(repo.path)!r}),base={repo.base!r},launch=launch)
Path({str(result)!r}).write_text(json.dumps([code,status,str(path)]))
sys.exit(code)
"""
    directory=repo.path/'.scratch/pilot-roadmap/harness/check-records'
    def observe():
        logs=list(directory.glob('*.log'))
        assert len(logs)==1 and logs[0].read_bytes()==PAYLOAD
    output=live_payload(program,repo.path,ready,release,observe)
    assert output==PAYLOAD+NODE_SUMMARY+PYTHON_SUMMARY
    code,status,path=json.loads(result.read_text());value=json.loads(Path(path).read_bytes())
    assert (code,status,value['valid'])==(0,'RECORDED',True)
    log=(directory/value['log_file']).read_bytes()
    assert log==output and hashlib.sha256(log).hexdigest()==value['log_sha256']
    frames_file=directory/value['frames_file'];frames=[json.loads(line) for line in frames_file.read_text().splitlines()]
    assert hashlib.sha256(frames_file.read_bytes()).hexdigest()==value['frames_sha256']
    assert frames[:2]==[dict(offset=0,kind='start',stage='guard'),dict(offset=len(PAYLOAD),kind='end',stage='guard',exit_code=0)]
    assert frames[-1]==dict(offset=len(output),kind='finish',exit_code=0)
    assert all(a['offset']<=b['offset'] for a,b in zip(frames,frames[1:]))
    assert value['counts']['python']['passed']==2 and value['counts']['node']=={'pass':4,'fail':0,'cancelled':0}
