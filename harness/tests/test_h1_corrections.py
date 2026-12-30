"""Accepted H1 correction regressions over isolated Git and runner fixtures."""

import os
import subprocess
import sys

from h1_support import ROOT


def test_h1_fixtures_survive_parent_repository_baseline():
    baseline=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    env=dict(os.environ,SMI_CHECK_BASE=baseline)
    nodes=['harness/tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded',
        'harness/tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset']
    child=subprocess.run([sys.executable,'-m','pytest','-q','--tb=short',*nodes],cwd=ROOT,env=env,capture_output=True,text=True)
    assert child.returncode==0,child.stdout+child.stderr
    assert '2 passed' in child.stdout


import pytest
from h1_support import Repo, child_script, launched
from harness.tools.h1.recording import record
import json


@pytest.mark.parametrize('summary,exit_code,passed,failed', [
    (b'1 passed, 1 warning in 0.01s\n',0,1,0),
    (b'1 failed, 4 passed, 3 warnings in 0.01s\n',1,4,1),
    (b'\x1b[32m2 passed, 2 warnings in 0.01s\x1b[0m\n',0,2,0),
    (b'4 passed, 2 subtests passed, 1 warning in 0.01s\n',0,4,0),
    (b'3 passed, 1 rerun in 0.01s\n',0,3,0),
])
def test_record_warning_summary_preserves_counts(tmp_path,summary,exit_code,passed,failed):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    repo.write('tools/check.py',child_script(python=summary,code=exit_code));repo.commit()
    code,status,path=record(repo.path,base=repo.base,launch=launched())
    value=json.loads(path.read_bytes())
    assert (code,status)==(exit_code,'RECORDED' if exit_code==0 else 'CHECK_FAILED')
    assert value['valid'] is True and value['exit_code']==exit_code
    assert value['counts']['python']==dict(passed=passed,failed=failed,errors=0,skipped=0,xfailed=0,xpassed=0,deselected=0)
    assert value['stages']['python']=='completed'


from harness.tools.h1.common import Violation


@pytest.mark.parametrize('value',list(range(0x7f,0xa0)))
def test_diagnostic_paths_escape_del_and_c1_controls(value):
    path='tests/한국'+chr(value)+'name.py'
    rendered=Violation(path,2,'TEST_CHANGE').render()
    assert chr(value) not in rendered
    assert f'\\u{value:04x}' in rendered and '한국' in rendered
    assert json.JSONDecoder().raw_decode(rendered)[0]==path


from harness.tools.h1.guard import inspect


@pytest.mark.parametrize('depth',[64,65,66])
@pytest.mark.parametrize('kind',['empty','scalar','mixed'])
def test_approval_depth_counts_empty_containers(tmp_path,depth,kind):
    value=0 if kind!='empty' else []
    for i in range(depth if kind!='empty' else depth-1):
        value={'x':value} if kind=='mixed' and i%2 else [value]
    repo=Repo(tmp_path/'repo');repo.approve([],malformed=json.dumps(value).encode())
    result=inspect(repo.path,repo.base)
    assert result.exit_code==(1 if depth==64 else 2)
    assert result.violations[0].rule==('APPROVAL_INVALID' if depth==64 else 'INPUT_INVALID')


from tools.repository import git
from harness.tools.h1.recording import clean


@pytest.mark.parametrize('flag',['--assume-unchanged','--skip-worktree'])
def test_index_flags_cannot_hide_working_test_edits(tmp_path,flag):
    repo=Repo(tmp_path/'repo')
    git(repo.path,'update-index',flag,'tests/test_case.py')
    unchanged=git(repo.path,'ls-files','-v','-z')
    assert inspect(repo.path,repo.base).violations==[]
    repo.write('tests/test_case.py','def test_case():\n    assert x\n')
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'ASSERTION_CHANGE' in {v.rule for v in result.violations}
    assert clean(repo.path) is False
    calls=[]
    assert record(repo.path,base=repo.base,launch=launched(calls))==(2,'DIRTY_TREE',None)
    assert calls==[] and not (repo.path/'.scratch').exists()
    assert git(repo.path,'ls-files','-v','-z')==unchanged


from tools.repository import Invalid


def test_invalid_other_identity_does_not_block_matching_reuse(tmp_path):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    repo.write('tools/check.py',child_script());repo.commit()
    calls=[]
    first=record(repo.path,base=repo.base,launch=launched(calls))
    snapshot=first[2].read_bytes()
    assert record(repo.path,base=repo.base,launch=launched(calls))[:2]==(0,'REUSED')
    def controlled(script):
        def launch(command,**kwargs):
            calls.append(command)
            return subprocess.Popen([sys.executable,'-c',script,*command[5:]],**kwargs)
        return launch
    other=record(repo.path,base='HEAD',launch=controlled(child_script(python=b'not a summary\n')))
    assert other[:2]==(2,'RECORD_INVALID')
    assert record(repo.path,base=repo.base,launch=launched(calls))[:2]==(0,'REUSED')
    assert len(calls)==2 and first[2].read_bytes()==snapshot
    with pytest.raises(Invalid):record(repo.path,base='HEAD',launch=launched(calls))
    failed=record(repo.path,base=repo.base,rerun=True,launch=controlled(child_script(python=b'1 failed in 0.01s\n',code=1)))
    assert failed[:2]==(1,'CHECK_FAILED')
    reused=record(repo.path,base=repo.base,launch=launched(calls))
    assert reused[:2]==(1,'CHECK_FAILED') and reused[2]==failed[2] and len(calls)==3
    assert first[2].read_bytes()==snapshot


import shutil


def test_missing_acorn_reports_install_remediation(tmp_path):
    exported=tmp_path/'exported'
    paths=git(ROOT,'ls-files','-z','harness/tools/h1','harness/tools/check_test_integrity.py','tools/repository.py').split(b'\0')
    for raw in paths:
        if not raw:continue
        source=ROOT/os.fsdecode(raw)
        if source.suffix not in {'.py','.mjs'}:continue
        target=exported/os.fsdecode(raw);target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':'export const value=1;\n'})
    repo.write('tests/case.mjs',"export const value='CANARY_PRIVATE_SOURCE';\n")
    child=subprocess.run([sys.executable,str(exported/'harness/tools/check_test_integrity.py'),'--repo',str(repo.path),'--base',repo.base],capture_output=True,text=True)
    output=child.stdout+child.stderr
    assert child.returncode==2 and 'INPUT_INVALID' in output
    assert 'npm ci --prefix tools --ignore-scripts' in output
    assert 'CANARY_PRIVATE_SOURCE' not in output and 'Traceback' not in output and 'ERR_MODULE_NOT_FOUND' not in output
    for name in ('README.md','docs/user-guide.md','docs/development.md'):
        documentation=(ROOT/name).read_text()
        assert 'npm ci --prefix tools --ignore-scripts' in documentation
        assert 'SMI_CHECK_BASE' in documentation and 'HEAD~1' in documentation


@pytest.mark.parametrize('selection',['middle','empty','deleted','addition','reorder'])
def test_multiple_removed_tests_report_each_base_definition(tmp_path,selection):
    units=[f'def test_{name}():\n    assert {i}\n' for i,name in enumerate(('a','b','c'),1)]
    original='\n'.join(units)
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':original})
    candidate={'middle':units[1],'empty':'','deleted':None,'addition':original+'\ndef test_added():\n    assert True\n','reorder':'\n'.join(reversed(units))}[selection]
    repo.write('tests/test_case.py',candidate)
    result=inspect(repo.path,repo.base)
    actual={(v.line,v.rule) for v in result.violations}
    if selection=='addition':assert result.violations==[]
    elif selection=='reorder':assert 'TEST_CHANGE' in {v.rule for v in result.violations}
    else:
        removed=(0,2) if selection=='middle' else (0,1,2)
        for i in removed:
            assert (1+i*3,'TEST_CHANGE') in actual
            assert (2+i*3,'ASSERTION_CHANGE') in actual
        assert result.violations==sorted(set(result.violations))


@pytest.mark.parametrize('source,path,rule',[
    ('import unittest\nclass TestNew(unittest.TestCase):\n    def test_new(self):\n        self.skipTest("x")\n','tests/new.py','SUPPRESSION_ADDED'),
    ('from pytest import *\ndef test_new():\n    skip("x")\n','tests/new.py','SUPPRESSION_ADDED'),
    ("import {test} from 'node:test'; test('new',async t=>{await t.test('sub',{skip:true},()=>{});});",'tests/new.mjs','SUPPRESSION_ADDED'),
    ("import {test} from 'node:test'; test('new',async t=>{await t.test('sub',{skip:false},()=>{});});",'tests/new.mjs',None),
    ('def test_new():\n    assert "self.skipTest() skip() t.test({skip:true})"\n','tests/new.py',None),
])
def test_added_standard_skip_forms_are_guarded(tmp_path,source,path,rule):
    repo=Repo(tmp_path/'repo');repo.write(path,source)
    result=inspect(repo.path,repo.base)
    if rule:assert result.exit_code==1 and rule in {v.rule for v in result.violations}
    else:assert result.violations==[]


PY_BINDINGS='import os,sys,contextlib,pytest\ndef helper():\n    return 1\ndef test_case():\n    assert helper()==5\nclass TestA:\n    def expected(self):\n        return 5\n    def helper(self):\n        return 1\n    def test_x(self):\n        assert self.expected()==6\n'
JS_BINDINGS="import {test} from 'node:test'; import assert from 'node:assert/strict'; function helper(){return 1;} const cfg={n:1}; test('base',()=>assert.equal(helper()+cfg.n,6));\n"


@pytest.mark.parametrize('path,base,addition,prepend',[
    *[('tests/case.py',PY_BINDINGS,s,False) for s in (
        'del test_case\n','test_case.__test__=False\n','TestA.__test__=False\n',
        'TestA.test_x=lambda self:None\n','TestA.helper=lambda self:5\n',
        'if True:\n    def helper(): return 5\n',
        'if True:\n    class TestA(TestA):\n        def expected(self): return 6\n',
        'if True:\n    test_case=lambda:None\n',
        'try:\n    from os import getcwd as test_case\nexcept ImportError:\n    pass\n',
        'for test_case in [lambda:None]:\n    pass\n',
        'with contextlib.nullcontext(lambda:5) as helper:\n    pass\n',
        '(helper := lambda:5)\n','    def expected(self): return 6\n',
        '    test_x=lambda self:None\n','os._exit(0)\n','sys.exit(0)\n')],
    *[('tests/case.mjs',JS_BINDINGS,s,False) for s in (
        'helper=()=>5;','{helper=()=>5;}','cfg.n=5;',
        'Object.assign(assert,{equal:()=>{}});','process.exit(0);')],
    ('tests/case.mjs',JS_BINDINGS,'process.exit(0);',True),
])
def test_additions_cannot_disable_existing_static_bindings(tmp_path,path,base,addition,prepend):
    repo=Repo(tmp_path/'repo',{path:base})
    repo.write(path,addition+base if prepend else base+addition)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in result.violations}
    repo.approve([path])
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('path,base,addition',[
    ('tests/case.py',PY_BINDINGS,'\ndef test_added():\n    assert True\n'),
    ('tests/case.mjs',JS_BINDINGS,"test('added',()=>assert.ok(true));"),
])
def test_C1_independent_test_addition_control(tmp_path,path,base,addition):
    repo=Repo(tmp_path/'repo',{path:base});repo.write(path,base+addition)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('pattern',[
    'import os\nimport os\n',
    'x=1\nx=2\n',
    'try:\n    import tomllib\nexcept ImportError:\n    tomllib=None\n',
    'import os\nimport os\nx=1\nx=2\ntry:\n    import tomllib\nexcept ImportError:\n    tomllib=None\ndef test_n():\n    assert x==2\n',
])
@pytest.mark.parametrize('existing',[False,True])
def test_new_helper_can_rebind_ordinary_local_names(tmp_path,pattern,existing):
    repo=Repo(tmp_path/'repo')
    path='tests/test_case.py' if existing else 'tests/support/new.py'
    prefix='def test_case():\n    assert x==1\n' if existing else ''
    repo.write(path,prefix+pattern)
    assert inspect(repo.path,repo.base).violations==[]  # R94


@pytest.mark.parametrize('path,source,rule',[
    ('tests/new.py','def test_n(): pass\ndef test_n(): pass\n','TEST_CHANGE'),
    ('tests/new.py','import pytest\npytest=lambda:None\n','TEST_CHANGE'),
    ('tests/new.mjs',"import assert from 'node:assert/strict'; assert.equal=()=>{};",'TEST_CHANGE'),
    ('tests/test_case.py','def test_case():\n    assert x==1\nx=2\n','TEST_CHANGE'),
    ('tests/new.py','import pytest\npytest.skip()\n','SUPPRESSION_ADDED'),
    ('tests/new.py','try:\n    run()\nexcept Exception:\n    pass\n','BROAD_EXCEPT_ADDED'),
])
def test_C10_binding_and_suppression_controls(tmp_path,path,source,rule):
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':'def test_case():\n    assert x==1\nx=1\n'})
    repo.write(path,source)
    assert rule in {v.rule for v in inspect(repo.path,repo.base).violations}  # R95


@pytest.mark.parametrize('kind',['branch','tag','push','pull_request'])
def test_ci_baseline_selection_for_new_branch_push(tmp_path,kind):
    from tools.ci_base import select_base
    assert 'python -m tools.ci_base' in (ROOT/'.github/workflows/checks.yml').read_text()
    repo=Repo(tmp_path/'repo')
    branch=git(repo.path,'symbolic-ref','--short','HEAD').decode().strip()
    remote=tmp_path/'origin.git'
    subprocess.run(['git','clone','--bare','--quiet',str(repo.path),str(remote)],check=True)
    git(repo.path,'remote','add','origin',str(remote))
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');candidate=repo.commit()
    event={'before':'0'*40,'repository':{'default_branch':branch},'ref':'refs/tags/new' if kind=='tag' else 'refs/heads/new'}
    if kind=='push':event['before']=repo.base
    if kind=='pull_request':event['pull_request']={'base':{'sha':repo.base}}
    selected=select_base(repo.path,event,'pull_request' if kind=='pull_request' else 'push')
    assert selected==repo.base and selected!=candidate
    result=inspect(repo.path,selected,candidate)
    assert result.base==repo.base and result.exit_code==1
    assert 'ASSERTION_CHANGE' in {v.rule for v in result.violations}


def test_C3_unavailable_event_history_refuses_actionably(tmp_path):
    from tools.ci_base import select_base, BaselineUnavailable
    repo=Repo(tmp_path/'repo')
    for event,name in [({'before':'f'*40},'push'),({'before':'0'*40},'push'),({},'other')]:
        with pytest.raises(BaselineUnavailable,match='comparison|Comparison'):
            select_base(repo.path,event,name)
    issue=inspect(repo.path,'0'*40).violations[0].render()
    assert 'comparison commit/history' in issue and 'request exact product-owner approval' not in issue


@pytest.mark.parametrize('event_name',['push','pull_request'])
def test_C3_fetches_unavailable_nonzero_event_commit(tmp_path,event_name):
    from tools.ci_base import select_base
    repo=Repo(tmp_path/'repo')
    remote=Repo(tmp_path/'remote',{'tests/test_case.py':'def test_case():\n    assert x==1\n','README.md':'remote-only'})
    git(repo.path,'remote','add','origin',str(remote.path))
    probe=subprocess.run(['git','-C',str(repo.path),'cat-file','-e',remote.base+'^{commit}'],capture_output=True)
    assert probe.returncode!=0
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');candidate=repo.commit()
    event={'before':remote.base} if event_name=='push' else {'pull_request':{'base':{'sha':remote.base}}}
    assert select_base(repo.path,event,event_name)==remote.base
    assert 'ASSERTION_CHANGE' in {v.rule for v in inspect(repo.path,remote.base,candidate).violations}


@pytest.mark.parametrize('kind',['header','standalone','node'])
@pytest.mark.parametrize('change',['inside','outside','shift','retarget'])
def test_C11_whole_region_suppression_policy_R96(tmp_path,kind,change):
    if kind=='node':
        path='tests/case.mjs';marker='// type: ignore'
        before="import {describe,it} from 'node:test';\ndescribe('grp',()=>{ // type: ignore\n it('a',()=>{});\n});\n"
        inside=before.replace(" it('a',()=>{});"," it('a',()=>{}); it('b',()=>{});")
        outside=before+"it('outside',()=>{});\n"
        retarget=before.replace(marker,'')+"describe('other',()=>{ // type: ignore\n it('other-a',()=>{});\n});\n"
    else:
        path='tests/case.py'
        marker='# type: ignore[misc]' if kind=='header' else '# pragma: no cover'
        before=('class TestX(Base):  # type: ignore[misc]\n    def test_a(self): assert True\n' if kind=='header'
            else 'class TestX:\n    def test_a(self): assert True\n    # pragma: no cover\n    def helper(self): return 1\n')
        inside=before+'    def test_b(self): assert True\n'
        outside=before+'def test_outside(): assert True\n'
        retarget=before.replace(marker,'')+'class TestOther: '+marker+'\n    def test_other(self): assert True\n'
    candidate={'inside':inside,'outside':outside,'shift':'\n\n'+before,'retarget':retarget}[change]
    repo=Repo(tmp_path/'repo',{path:before});repo.write(path,candidate)
    result=inspect(repo.path,repo.base)
    if change in {'inside','retarget'}:
        assert result.exit_code==1 and 'SUPPRESSION_ADDED' in {v.rule for v in result.violations}
        repo.approve([path]);assert inspect(repo.path,repo.base).violations==[]
    else:assert result.violations==[]


def test_C3_checkout_fetched_fork_survives_unavailable_origin(tmp_path,monkeypatch):
    from tools import ci_base as ci
    repo=Repo(tmp_path/'repo')
    git(repo.path,'update-ref','refs/remotes/origin/main',repo.base)
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');candidate=repo.commit()
    calls=[]
    def unavailable(*args):
        calls.append(args)
        raise ci.BaselineUnavailable('Comparison origin is unavailable')
    monkeypatch.setattr(ci,'_fetch',unavailable)
    event={'before':'0'*40,'repository':{'default_branch':'main'}}
    assert ci.select_base(repo.path,event,'push')==repo.base
    assert calls==[]
    assert 'ASSERTION_CHANGE' in {v.rule for v in inspect(repo.path,repo.base,candidate).violations}


@pytest.mark.parametrize('declarations',[
    'Base=unittest.TestCase\n',
    'class Base(unittest.TestCase): pass\nAlias=Base\n',
])
def test_C7_unittest_base_aliases_keep_standard_skip_detection(tmp_path,declarations):
    parent='Alias' if 'Alias=' in declarations else 'Base'
    source='import unittest\n'+declarations+f'class TestNew({parent}):\n    def test_new(self):\n        self.skipTest("x")\n'
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'SUPPRESSION_ADDED' in {v.rule for v in result.violations}
