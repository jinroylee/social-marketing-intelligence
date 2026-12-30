"""Bounded H1 round-two regressions over synthetic repositories and processes."""

import pytest

from h1_support import Repo
from harness.tools.h1.guard import inspect


@pytest.mark.parametrize('before,after,changed',[
    ('null','1e999',True),('1e999','null',True),
    ('null','-1e999',True),('-1e999','null',True),
    ('1','1e999',True),('1e999','1',True),('10n','10',True),('0','-0',True),
    ('1e999','1e1000',False),('-1e999','-1e1000',False),('1','1.0',False),('10n',' 10n ',False),
])
def test_node_infinite_numeric_literal_does_not_collide_with_null(tmp_path,before,after,changed):
    source="import assert from 'node:assert/strict'; assert.strictEqual(f(),VALUE);\n"
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':source.replace('VALUE',before)})
    repo.write('tests/case.mjs',source.replace('VALUE',after))
    result=inspect(repo.path,repo.base)
    if changed:assert result.exit_code==1 and 'ASSERTION_CHANGE' in {v.rule for v in result.violations}
    else:assert result.violations==[]


@pytest.mark.parametrize('source',[
    'import pytest\nimport pytest\n',
    'import unittest\nimport unittest.mock\n',
    'import sys\nif sys.version_info >= (3,11):\n    import pytest\nelse:\n    import pytest\n',
    'from unittest import TestCase as TC\nfrom unittest import TestCase as TC\n',
])
def test_new_equivalent_api_imports_are_not_replacement(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source+'def test_new(): assert True\n')
    assert inspect(repo.path,repo.base).violations==[]  # R97


@pytest.mark.parametrize('source,existing',[
    ('import pytest\npytest=None\n',False),
    ('import pytest\npytest=lambda:None\n',False),
    ('import pytest\nimport os as pytest\n',False),
    ('def test_new(): pass\ndef test_new(): pass\n',False),
    ('import pytest\nimport pytest\n',True),
])
def test_C6_actual_replacement_and_baseline_controls(tmp_path,source,existing):
    repo=Repo(tmp_path/'repo',{'tests/existing.py':'import pytest\n'})
    repo.write('tests/existing.py' if existing else 'tests/new.py',source)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


@pytest.mark.parametrize('addition',['__test__=False\n','__test__:bool=False\n','__test__,y=False,1\n'])
def test_added_module_test_false_cannot_disable_baseline_collection(tmp_path,addition):
    source='def test_a(): assert False\ndef test_b(): assert False\n'
    repo=Repo(tmp_path/'repo',{'tests/case.py':source})
    assert inspect(repo.path,repo.base).violations==[]
    repo.write('tests/case.py',source+addition)
    value=inspect(repo.path,repo.base)
    assert value.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in value.violations}
    repo.approve(['tests/case.py']);assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('source',[
    'VALUE=False\ndef test_new(): assert True\n',
    'class TestA:\n    __test__=False\n    def test_a(self): assert False\n',
])
def test_C3_existing_collection_controls_stay_unchanged(tmp_path,source):
    repo=Repo(tmp_path/'repo',{'tests/case.py':source})
    repo.write('tests/case.py',source+'\ndef test_added(): assert True\n')
    assert inspect(repo.path,repo.base).violations==[]


PY_SCOPES='import pytest\nCASES=[i for i in range(3)]\n@pytest.mark.parametrize("v",[n*2 for n in range(3)])\ndef test_a(v): assert v>=0\n'


@pytest.mark.parametrize('addition',[
    'OTHER=[i for i in range(5)]\n','OTHER={i for i in range(5)}\n',
    'OTHER={i:i for i in range(5)}\n','TOTAL=sum(n for n in range(3))\n',
    '@pytest.mark.parametrize("w",[n*3 for n in range(3)])\ndef test_b(w): assert w>=0\n',
])
def test_independent_comprehension_and_lexical_loop_bindings_are_clean(tmp_path,addition):
    repo=Repo(tmp_path/'repo',{'tests/case.py':PY_SCOPES});repo.write('tests/case.py',PY_SCOPES+addition)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('loop',[
    'for(let i=0;i<3;i++){void i;}',
    '{let i=0;i++;}',
])
def test_C7_independent_node_block_locals_are_clean(tmp_path,loop):
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':loop});repo.write('tests/case.mjs',loop+'\n'+loop)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('before,after,path',[
    ('n=1\n','n=1\nOTHER=[(n:=i) for i in range(3)]\n','tests/case.py'),
    ('for n in [1]: pass\n','for n in [1]: pass\nfor n in [2]: pass\n','tests/case.py'),
    ('with ctx() as value: pass\n','with ctx() as value: pass\nwith ctx() as value: pass\n','tests/case.py'),
    ('let total=0;for(let i=0;i<3;i++){total+=i;}','let total=0;for(let i=0;i<3;i++){total+=i;}for(let i=0;i<3;i++){total+=i;}','tests/case.mjs'),
    (PY_SCOPES,PY_SCOPES.replace('[n*2','[n*3'),'tests/case.py'),
])
def test_C7_actual_outer_writes_and_parameter_changes_stay_guarded(tmp_path,before,after,path):
    repo=Repo(tmp_path/'repo',{path:before});repo.write(path,after)
    assert inspect(repo.path,repo.base).exit_code==1


@pytest.mark.parametrize('source,path',[
    *[(f'from unittest import *\n{body}\n','tests/new.py') for body in (
        '@skip("x")\ndef test_new(): pass','@expectedFailure\ndef test_new(): pass','raise SkipTest("x")')],
    *[(f'import unittest\nclass T({base}):\n    async def test_x(self): self.skipTest("x")\n','tests/new.py') for base in ('unittest.IsolatedAsyncioTestCase','unittest.case.TestCase')],
    ('from unittest.case import TestCase as TC\nclass T(TC):\n    def test_x(self): self.skipTest("x")\n','tests/new.py'),
    ('from unittest import IsolatedAsyncioTestCase as TC\nclass T(TC):\n    async def test_x(self): self.skipTest("x")\n','tests/new.py'),
    ('import unittest\nclass M:\n    def check(self): self.skipTest("x")\nclass T(M,unittest.TestCase): pass\n','tests/new.py'),
    *[(source,'tests/new.py') for source in ('from _pytest.outcomes import skip\nskip("x")\n','import _pytest.outcomes as o\no.skip("x")\n','from _pytest.outcomes import Skipped\nraise Skipped("x")\n','from _pytest.outcomes import xfail as fail\nfail("x")\n')],
    *[("import {test} from 'node:test'; "+source,'tests/new.mjs') for source in (
        "test['skip']('x',()=>{});","const {skip}=test;skip('x',()=>{});",
        "test('x',async ({test:sub})=>{await sub('y',{skip:true},()=>{});});",
        "test('x',async t=>{const {test:sub}=t;await sub('y',{todo:true},()=>{});});")],
])
def test_public_static_skip_spellings_require_approval(tmp_path,source,path):
    repo=Repo(tmp_path/'repo');repo.write(path,source)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'SUPPRESSION_ADDED' in {v.rule for v in result.violations}
    repo.approve([path]);assert inspect(repo.path,repo.base).violations==[]


def test_C1_static_skip_controls_remain_clean(tmp_path):
    repo=Repo(tmp_path/'repo')
    repo.write('tests/new.py','def test_new():\n    assert "skip expectedFailure self.skipTest"\n')
    repo.write('tests/new.mjs',"import {test} from 'node:test';test('x',async ({test:sub})=>{await sub('y',{skip:false},()=>{});});")
    assert inspect(repo.path,repo.base).violations==[]


PY_APIS='import pytest,contextlib,sys,importlib\ndef helper(): return 1\ndef test_a():\n    with pytest.raises(ValueError): pass\n'
JS_APIS="import {test} from 'node:test';import assert from 'node:assert/strict';function helper(){return 1;}test('a',()=>assert.equal(helper(),1));\n"


@pytest.mark.parametrize('new_file',[False,True])
@pytest.mark.parametrize('mutation',[
    'setattr(pytest,"raises",lambda *a,**k:contextlib.nullcontext())\n',
    'delattr(pytest,"raises")\n','vars(pytest)["raises"]=None\n',
    'pytest.__dict__["raises"]=None\n','sys.modules["pytest"]=None\n',
    'importlib.reload(pytest)\n',
    'def test_mutate():\n    setattr(pytest,"raises",lambda *a:None)\n',
])
def test_literal_api_member_replacement_cannot_hide_failures(tmp_path,new_file,mutation):
    repo=Repo(tmp_path/'repo',{'tests/case.py':PY_APIS})
    path='tests/new.py' if new_file else 'tests/case.py'
    repo.write(path,('import pytest,contextlib,sys,importlib\n' if new_file else PY_APIS)+mutation)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in result.violations}
    repo.approve([path]);assert inspect(repo.path,repo.base).violations==[]  # R101


@pytest.mark.parametrize('mutation',[
    'assert["equal"]=()=>{};',
    'Object.defineProperty(assert,"equal",{value(){}});',
    'Object.defineProperties(assert,{equal:{value(){}}});',
    'Reflect.set(assert,"equal",()=>{});',
    'Reflect.defineProperty(assert,"equal",{value(){}});',
    '({equal:assert.equal}={equal:()=>{}});','globalThis.assert={};',
    "test('b',()=>{helper=()=>2;});",
])
def test_C2_node_literal_replacement_forms(tmp_path,mutation):
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':JS_APIS});repo.write('tests/case.mjs',JS_APIS+mutation)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in result.violations}
    repo.approve(['tests/case.mjs']);assert inspect(repo.path,repo.base).violations==[]


def test_C2_explicit_global_and_nonlocal_baseline_writes(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/case.py':PY_APIS})
    repo.write('tests/case.py',PY_APIS+'def test_b():\n    global helper\n    helper=lambda:0\n')
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    outer='def owner():\n    helper=lambda:1\n    return helper\n'
    repo=Repo(tmp_path/'nested',{'tests/case.py':outer})
    repo.write('tests/case.py',outer.replace('    return helper','    def replace():\n        nonlocal helper\n        helper=lambda:0\n    return helper'))
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_C2_unrelated_owners_and_local_bindings_are_clean(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/case.py':PY_APIS,'tests/case.mjs':JS_APIS})
    repo.write('tests/case.py',PY_APIS+'import os\nimportlib.reload(os)\nclass Thing: pass\nthing=Thing()\nsetattr(thing,"raises",None)\ndef test_new(helper=None):\n    helper=lambda:0\n')
    repo.write('tests/case.mjs',JS_APIS+"const cfg={};Reflect.set(cfg,'equal',()=>{});test('b',()=>{let helper=()=>2;helper=()=>3;});")
    assert inspect(repo.path,repo.base).violations==[]


import os
import subprocess
import sys


@pytest.mark.parametrize('addition',[
    'def f(x=os._exit(0)): pass\n','def f(x:os._exit(0)): pass\n',
    'from __future__ import annotations\n',
    'class K(os._exit(0)): pass\n','class K(metaclass=os._exit(0)): pass\n',
    '@deco(os._exit(0))\ndef f(): pass\n',
    *[f'os.{name}("unused",["unused"])\n' for name in ('execl','execle','execlp','execlpe','execv','execve','execvp','execvpe')],
    'raise SystemExit(0)\n','if __name__=="__main__":\n    sys.exit(0)\n',
])
def test_definition_time_exit_cannot_turn_failing_pytest_green(tmp_path,addition):
    before='import os,sys\ndef test_fail(): assert False\n'
    if addition.startswith('from __future__'):
        after=addition+before+'def f(x:os._exit(0)): pass\n'
    else:after=before+addition
    repo=Repo(tmp_path/'repo',{'tests/case.py':before});repo.write('tests/case.py',after)
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in result.violations}


@pytest.mark.parametrize('addition',[
    'function f(x=process.exit(0)){}',
    'const {exit}=process;exit(0);','process.reallyExit(0);',
    'process["exit"](0);','class K{field=process.exit(0);}',
])
def test_C4_listed_node_definition_and_process_sites(tmp_path,addition):
    before="import assert from 'node:assert/strict';assert.equal(1,2);\n"
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':before});repo.write('tests/case.mjs',before+addition)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_C4_runtime_threat_is_isolated_and_function_bodies_stay_bounded(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':'def test_fail(): assert False\n'})
    env={k:v for k,v in os.environ.items() if k not in {'PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD','PYTHONPATH','PYTHONHOME','NODE_OPTIONS','NODE_PATH'}}
    command=[sys.executable,'-m','pytest','-q','tests/test_case.py']
    old=subprocess.run(command,cwd=repo.path,env=env,capture_output=True)
    assert old.returncode==1 and b'1 failed' in old.stdout
    repo.write('tests/test_case.py','import os\ndef f(x=os._exit(0)):pass\ndef test_fail():assert False\n')
    candidate=subprocess.run(command,cwd=repo.path,env=env,capture_output=True)
    assert candidate.returncode==0 and b'passed' not in candidate.stdout
    repo.write('tests/test_case.py','def test_fail(): assert False\ndef ordinary():\n    import os\n    os._exit(0)\n')
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('source',[
    'def test_change():\n    import pytest\n    pytest=None\n',
    'import pytest\nsetter=setattr\nsetter(pytest,"raises",None)\n',
    'import pytest\ndef test_change():\n    vars(pytest)["raises"]=None\n',
])
def test_C2_alias_and_function_api_replacement(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


@pytest.mark.parametrize('addition',[
    "let a;a=assert;a['equal']=()=>{};",
    "let check;({equal:check}=assert);check=()=>{};",
    "test('b',()=>{const owner=cfg;Reflect.set(owner,'n',2);});",
])
def test_C2_assignment_aliases_and_baseline_owner_aliases(tmp_path,addition):
    before=JS_APIS+'const cfg={n:1};\n'
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':before});repo.write('tests/case.mjs',before+addition)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


@pytest.mark.parametrize('source,path',[
    ('import os\ndef ordinary():\n    def inner(x=os._exit(0)): pass\n','tests/new.py'),
    ('import os\ndef ordinary():\n    class Inner(os._exit(0)): pass\n','tests/new.py'),
    ('function outer(){function inner(x=process.exit(0)) {}}','tests/new.mjs'),
    ('function outer(){class Inner{field=process.exit(0);}}','tests/new.mjs'),
    ("import {exit as stop} from 'node:process';stop(0);",'tests/new.mjs'),
])
def test_C4_listed_definition_sites_keep_their_conservative_bound(tmp_path,source,path):
    repo=Repo(tmp_path/'repo');repo.write(path,source)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


from h1_support import ROOT, child_script, launched
from tools.repository import git
from tools.ci_base import select_base, BaselineUnavailable
from tools.repository import Invalid
from harness.tools.h1.recording import record
import json


@pytest.mark.parametrize('new_file',[False,True])
def test_R98_baseline_imported_owner_mutation_policy(new_file,tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/case.py':'import os\n'})
    path='tests/new.py' if new_file else 'tests/case.py'
    repo.write(path,'import os\nos.environ["H1_SYNTHETIC"]="x"\n')
    result=inspect(repo.path,repo.base)
    if new_file:assert result.violations==[]
    else:assert 'TEST_CHANGE' in {v.rule for v in result.violations}


@pytest.mark.parametrize('root',[False,True])
@pytest.mark.parametrize('ref',['refs/heads/new','refs/tags/new','refs/heads/main'])
def test_R99_creation_event_requires_a_distinct_comparison(tmp_path,root,ref):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    git(repo.path,'update-ref','refs/remotes/origin/main',repo.base)
    event={'before':'0'*40,'repository':{'default_branch':'main'},'ref':ref}
    event_file=tmp_path/'event.json';event_file.write_text(json.dumps(event))
    program=f"import sys;sys.path.insert(0,{str(ROOT)!r});from tools.ci_base import main;raise SystemExit(main())"
    env=dict(os.environ,GITHUB_EVENT_PATH=str(event_file),GITHUB_EVENT_NAME='push')
    child=subprocess.run([sys.executable,'-c',program],cwd=repo.path,env=env,capture_output=True,text=True)
    assert child.returncode==2 and 'comparison' in child.stderr and 'distinct fork' in child.stderr
    with pytest.raises(BaselineUnavailable,match='distinct fork comparison'):
        select_base(repo.path,event,'push')
    if not root:
        repo.write('README.md','candidate');repo.commit()
        assert select_base(repo.path,event,'push')==repo.base


@pytest.mark.parametrize('kind',['source','launch'])
def test_R100_invalid_attempt_requires_explicit_rerun(tmp_path,kind):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    repo.write('tools/check.py',child_script());repo.commit()
    calls=[]
    def denied(*args,**kwargs):
        calls.append('denied');raise PermissionError('synthetic launch failure')
    def changed():repo.write('README.md','changed')
    initial=record(repo.path,base=repo.base,launch=denied if kind=='launch' else launched(calls,after=changed))
    assert initial[:2]==(2,'RECORD_INVALID')
    repo.write('README.md','base')
    count=len(calls)
    with pytest.raises(Invalid):record(repo.path,base=repo.base,launch=launched(calls))
    assert len(calls)==count
    directory=initial[2].parent
    before_files=set(directory.iterdir());before_index=(directory/'index.jsonl').read_bytes()
    cli=subprocess.run([sys.executable,str(ROOT/'harness/tools/check_record.py'),'--repo',str(repo.path),'--base',repo.base],capture_output=True,text=True)
    assert cli.returncode==2 and 'RECORD_INVALID' in cli.stdout and '--rerun' in cli.stdout
    assert set(directory.iterdir())==before_files and (directory/'index.jsonl').read_bytes()==before_index
    retry=record(repo.path,base=repo.base,rerun=True,launch=launched(calls))
    assert retry[:2]==(0,'RECORDED') and retry[2]!=initial[2]
    assert record(repo.path,base=repo.base,launch=launched(calls))[:2]==(0,'REUSED')
    assert len(calls)==count+1
    assert json.loads(initial[2].read_bytes())['valid'] is False
    docs=(ROOT/'docs/development.md').read_text()
    assert '--rerun' in docs and 'RECORD_INVALID' in docs


def test_R98_new_main_conditional_exit_stays_guarded(tmp_path):
    repo=Repo(tmp_path/'repo')
    repo.write('tests/new.py','import sys\nif __name__=="__main__":\n    sys.exit(0)\n')
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


@pytest.mark.parametrize('source',[
    'def pytest(value):\n    value.attr=1\n',
    'class unittest:\n    def method(self):\n        self.attr=1\n',
    'def pytest():\n    class Base: pass\n    obj=Base()\n    setattr(obj,"x",1)\n',
])
def test_C7_local_namespace_paths_are_not_framework_objects(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source)
    assert inspect(repo.path,repo.base).violations==[]
