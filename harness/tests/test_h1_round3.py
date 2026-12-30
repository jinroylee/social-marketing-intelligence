"""Closed-scope H1 round-three regressions over isolated Git repositories."""

import json
import os
import signal
import subprocess
import sys

import pytest

from h1_support import ROOT, Repo, child_script, launched
from tools.repository import Invalid
from harness.tools.h1.guard import inspect
from harness.tools.h1.recording import record


def bounded(command, *, data=None, cwd=None):
    child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, cwd=cwd, start_new_session=True)
    try:
        out, err = child.communicate(data, timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()
        pytest.fail('isolated inspection did not finish within 10 seconds')
    return child.returncode, out, err


def refused(repo, rule, *, approve=True):
    result = inspect(repo.path, repo.base)
    assert result.exit_code == 1 and rule in {v.rule for v in result.violations}
    if approve:
        paths = sorted({v.path for v in result.violations})
        repo.approve(paths)
        assert inspect(repo.path, repo.base).violations == []
    return result


@pytest.mark.parametrize('member,call', [('.b',False),("['b']",False),('.b',True)])
def test_node_long_member_chain_inspection_finishes(tmp_path, member, call):
    source = 'const x = a' + member * 30 + ('();' if call else ';')
    repo = Repo(tmp_path/'repo', {'README.md':'base'})
    repo.write('tests/chain.mjs', source)
    code, out, _ = bounded([sys.executable, str(ROOT/'harness/tools/check_test_integrity.py'),
        '--repo', str(repo.path), '--base', repo.base])
    assert code == 0 and b'CHANGE:' not in out
    code, out, _ = bounded(['node', str(ROOT/'harness/tools/h1/parser.mjs'), '.mjs'], data=source.encode())
    assert code == 0
    units = json.loads(out)['units']
    assert len(units) == 1 and units[0][0].count('"type":"MemberExpression"') == 30


@pytest.mark.parametrize('api', ['test','describe','it','sub'])
@pytest.mark.parametrize('options', ['{skip:true}','{todo:true}','{only:true}','{...opts}','opts'])
def test_unnamed_node_test_options_require_approval(tmp_path, api, options):
    source = "import {test,describe,it} from 'node:test';\n"
    source += (f"test('outer', async (t)=>{{await t.test({options},()=>{{}});}});"
        if api == 'sub' else f'{api}({options},()=>{{}});')
    repo = Repo(tmp_path/'repo'); repo.write('tests/new.mjs', source)
    refused(repo, 'SUPPRESSION_ADDED')


@pytest.mark.parametrize('args', ['()=>{}','{skip:false,todo:false,only:false},()=>{}',"'named', {skip:false},()=>{}"])
def test_C3_ordinary_unnamed_callbacks_and_false_options(tmp_path, args):
    repo=Repo(tmp_path/'repo'); repo.write('tests/new.mjs', "import test from 'node:test';test("+args+');')
    assert inspect(repo.path,repo.base).violations == []


@pytest.mark.parametrize('name',['pytest.toml','.pytest.toml','PYTEST.TOML','.PYTEST.TOML'])
@pytest.mark.parametrize('change',['add','edit','delete','rename'])
def test_pytest_toml_gate_config_requires_approval(tmp_path,name,change):
    files={'tests/test_a.py':'def test_a(): assert True\n'}
    if change!='add':files[name]='[pytest]\n'
    repo=Repo(tmp_path/'repo',files)
    if change in {'delete','rename'}:repo.write(name,None)
    else:repo.write(name,'[pytest]\naddopts=["--ignore=tests"]\n')
    if change=='rename':repo.write('renamed-'+name,'[pytest]\n')
    refused(repo,'PROTECTED_CHANGE')


def test_pytest_toml_discovery_cannot_hide_failing_file(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/test_fail.py':'def test_fail(): assert False\n',
        'tests/test_pass.py':'def test_pass(): assert True\n'})
    command=[sys.executable,'-m','pytest','-q']
    assert subprocess.run(command,cwd=repo.path,capture_output=True).returncode==1
    repo.write('.pytest.toml','[pytest]\naddopts=["--ignore=tests/test_fail.py"]\n')
    assert subprocess.run(command,cwd=repo.path,capture_output=True).returncode==0
    refused(repo,'PROTECTED_CHANGE')


@pytest.mark.parametrize('name',['ctx1','ctxface','ctxfeed'])
@pytest.mark.parametrize('existing',[False,True])
@pytest.mark.parametrize('operation',['CTX.n=1;','delete CTX.n;','CTX.n++;',
    'Object.assign(CTX,{n:1});',"Object.defineProperty(CTX,'n',{value:1});",'let alias=CTX;alias=2;'])
def test_ordinary_ctx_names_are_not_test_contexts(tmp_path,name,existing,operation):
    repo=Repo(tmp_path/'repo',{'tests/helper.mjs':'export const baseline=1;\n'})
    path='tests/helper.mjs' if existing else 'tests/new.mjs'
    source=('export const baseline=1;\n' if existing else '')+f'const {name}={{n:0}};'+operation.replace('CTX',name)
    repo.write(path,source)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('body,rule',[('t.n=1','TEST_CHANGE'),("t.skip('x')",'SUPPRESSION_ADDED')])
def test_C2_recognized_contexts_keep_their_identity(tmp_path,body,rule):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';test('new',(t)=>{"+body+';});')
    refused(repo,rule)


@pytest.mark.parametrize('source,changed,path,rule,line',[
    ('def test_a():\n    m.method().assert_called_once_with(1)\n','def test_a():\n    pass\n','tests/a.py','ASSERTION_CHANGE',2),
    ('def test_a():\n    self.cases()[0].assertEqual(1,1)\n','def test_a():\n    pass\n','tests/a.py','ASSERTION_CHANGE',2),
    ('def test_a():\n    (self or self).assertEqual(1,1)\n','def test_a():\n    pass\n','tests/a.py','ASSERTION_CHANGE',2),
    ('import pytest\ndef test_a():\n    with (lambda:pytest)().raises(ValueError): pass\n','import pytest\ndef test_a():\n    pass\n','tests/a.py','EXCEPTION_GUARD_CHANGE',3),
    *[("function check(){const assert=require('assert');\nassert."+member+";}\n",
        "function check(){const assert=require('assert');\nwork();}\n",'tests/a.cjs',rule,2)
      for member,rule in [('equal(f(),1)','ASSERTION_CHANGE'),('throws(()=>f())','EXCEPTION_GUARD_CHANGE'),('rejects(()=>f())','EXCEPTION_GUARD_CHANGE')]],
    ("function check(assert){assert.equal(f(),1);}","function check(assert){work();}",'tests/a.cjs','ASSERTION_CHANGE',1),
    ("async function check(){const {default:assert}=await import('node:assert/strict');\nassert.equal(f(),1);}",
     "async function check(){const {default:assert}=await import('node:assert/strict');\nwork();}",'tests/a.mjs','ASSERTION_CHANGE',2),
])
@pytest.mark.parametrize("edit", ["remove", "change"])
def test_existing_expectation_rules_survive_nonmodule_receivers(tmp_path,source,changed,path,rule,line,edit):
    if edit == "change":
        changed = source.replace("(1,1)","(1,2)").replace("_with(1)","_with(2)").replace("ValueError","TypeError").replace("f(),1","f(),2").replace("()=>f()","()=>g()")
    repo=Repo(tmp_path/'repo',{path:source})
    assert inspect(repo.path,repo.base).violations==[]
    repo.write(path,changed)
    result=refused(repo,rule,approve=False)
    assert any(v.rule==rule and v.line==line for v in result.violations)
    assert 'TEST_CHANGE' in {v.rule for v in result.violations}
    repo.approve([path],rules=['TEST_CHANGE'])
    assert rule in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.approve([path]);assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('rerun',[False,True])
def test_rerun_rejects_torn_index_before_launch(tmp_path,rerun):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    repo.write('tools/check.py',child_script());repo.commit()
    calls=[];first=record(repo.path,base=repo.base,launch=launched(calls))
    directory=first[2].parent;index=directory/'index.jsonl'
    index.write_bytes(index.read_bytes()[:-5])
    snapshot={p.name:p.read_bytes() for p in directory.iterdir() if not p.name.endswith('.lock')}
    with pytest.raises(Invalid):record(repo.path,base=repo.base,rerun=rerun,launch=launched(calls))
    assert len(calls)==1
    assert snapshot=={p.name:p.read_bytes() for p in directory.iterdir() if not p.name.endswith('.lock')}
    command=[sys.executable,str(ROOT/'harness/tools/check_record.py'),'--repo',str(repo.path),'--base',repo.base]
    if rerun:command.append('--rerun')
    child=subprocess.run(command,capture_output=True,text=True)
    assert child.returncode==2 and 'RECORD_INVALID' in child.stdout and '--rerun' not in child.stdout
    assert snapshot=={p.name:p.read_bytes() for p in directory.iterdir() if not p.name.endswith('.lock')}


@pytest.mark.parametrize('kind',['base','trust'])
def test_rerun_advice_does_not_promise_to_repair_invalid_inputs(tmp_path,kind):
    repo=Repo(tmp_path/'repo')
    if kind=='trust':
        path=repo.path/'.git/h1-trust/context.json';path.parent.mkdir();path.write_text('{')
    child=subprocess.run([sys.executable,str(ROOT/'harness/tools/check_record.py'),'--repo',str(repo.path),
        '--base','nosuchrev' if kind=='base' else repo.base],capture_output=True,text=True)
    assert child.returncode==2 and 'RECORD_INVALID' in child.stdout and '--rerun' not in child.stdout


@pytest.mark.parametrize('pattern,subject,write',[
    ('{"k":data}','{"k":object()}','data.attr=1'),
    ('[*data]','[1]','data[0]=1'),
    ('{**data}','{"k":1}','data["x"]=1'),
])
def test_match_capture_owner_is_function_local(tmp_path,pattern,subject,write):
    source='data={"a":1}\n'
    repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    repo.write('tests/a.py',source+f'def test_new():\n    match {subject}:\n        case {pattern}:\n            {write}\n')
    assert inspect(repo.path,repo.base).violations==[]
    assert (repo.path/'tests/a.py').read_text().startswith(source)


@pytest.mark.parametrize('site',['module','global'])
def test_match_capture_owner_controls_keep_baseline_mutations(tmp_path,site):
    source='data={"a":1}\n';repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    body='match {"k":object()}:\n    case {"k":data}:\n        data.attr=1\n'
    if site=='global':body='def test_new():\n    global data\n'+''.join('    '+line+'\n' for line in body.splitlines())
    repo.write('tests/a.py',source+body);refused(repo,'TEST_CHANGE')


@pytest.mark.parametrize('addition',[
    'for(helper of [()=>2]);','for(counter in {a:1});',
    'for([helper] of [[()=>2]]);','for({x:counter} of [{x:1}]);',
])
def test_node_for_in_of_cannot_rebind_baseline(tmp_path,addition):
    source='let counter=0;function helper(){return 1;}\n'
    repo=Repo(tmp_path/'repo',{'tests/a.mjs':source});repo.write('tests/a.mjs',source+addition)
    refused(repo,'TEST_CHANGE')


@pytest.mark.parametrize('addition',['for(let helper of []);','for(const counter in {});','for(let [helper] of []);'])
def test_node_for_in_of_independent_lexical_names_remain_clean(tmp_path,addition):
    source='let counter=0;function helper(){return 1;}\n'
    repo=Repo(tmp_path/'repo',{'tests/a.mjs':source});repo.write('tests/a.mjs',source+addition)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('target',['mytest.describe','latest.context','contest.describe','holder.run'])
def test_describe_suffix_helper_is_not_additive_suite(tmp_path,target):
    owner,member=target.split('.')
    source=f'const {owner}={{{member}(n,f){{f();}}}};\n{target}("x",()=>{{\nsetup();\n}});'
    repo=Repo(tmp_path/'repo',{'tests/a.mjs':source})
    repo.write('tests/a.mjs',source.replace('setup();','setup();tearDownEarly();'))
    refused(repo,'TEST_CHANGE')


@pytest.mark.parametrize('prefix,call',[("import {describe as suite,test as it} from 'node:test';",'suite'),
    ("import * as nt from 'node:test';",'nt.describe')])
def test_describe_real_suite_additions_stay_clean(tmp_path,prefix,call):
    source=prefix+f'{call}("suite",()=>{{}});'
    repo=Repo(tmp_path/'repo',{'tests/a.mjs':source})
    repo.write('tests/a.mjs',source.replace('()=>{}','()=>{'+('it' if call=='suite' else 'nt.test')+'("new",()=>{});}'))
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('source',[
    'from unittest.async_case import IsolatedAsyncioTestCase\nclass T(IsolatedAsyncioTestCase):\n    async def test_a(self): self.skipTest("x")\n',
    'from unittest.async_case import IsolatedAsyncioTestCase as TC\nclass T(TC):\n    async def test_a(self): self.skipTest("x")\n',
    'import unittest.async_case as a\nclass T(a.IsolatedAsyncioTestCase):\n    async def test_a(self): self.skipTest("x")\n',
    'import unittest.async_case\nclass T(unittest.async_case.IsolatedAsyncioTestCase):\n    async def test_a(self): self.skipTest("x")\n',
    *['from _pytest.outcomes import *\n'+body+'\n' for body in ['skip("x")','raise Skipped("x")','xfail("x")']],
    *['from unittest.case import *\n'+body+'\n' for body in ['@skip("x")\ndef test_a(): pass',
        '@skipIf(True,"x")\ndef test_a(): pass','@skipUnless(False,"x")\ndef test_a(): pass',
        '@expectedFailure\ndef test_a(): pass','raise SkipTest("x")',
        'class T(TestCase):\n    def test_a(self): self.skipTest("x")']],
])
def test_known_python_api_canonical_modules_require_approval(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source);refused(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('capture,subject',[('data','object()'),('[*data]','[1]'),('{**data}','{"x":1}')])
@pytest.mark.parametrize('site',['module','global'])
def test_match_capture_owner_rebinding_is_a_write(tmp_path,capture,subject,site):
    source='data={"a":1}\n';repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    body=f'match {subject}:\n    case {capture}: pass\n'
    if site=='global':body='def test_new():\n    global data\n'+''.join('    '+line+'\n' for line in body.splitlines())
    repo.write('tests/a.py',source+body);refused(repo,'TEST_CHANGE')


@pytest.mark.parametrize('body,path,baseline,rule',[
    *[(body,'tests/a.py','import os\nCONFIG={"a":1}\ndef helper(): pass\n','TEST_CHANGE') for body in
        ['os.environ["A"]="1"','CONFIG["b"]=2','del CONFIG["a"]','setattr(helper,"x",1)','helper.calls=1']],
    ('cfg.a=1','tests/a.mjs',"import test from 'node:test';const cfg={a:0};\n",'TEST_CHANGE'),
    ('CONFIG={}\nCONFIG["b"]=2','tests/a.py','CONFIG={"a":1}\n',None),
    ('CONFIG.update(b=1)','tests/a.py','CONFIG={"a":1}\n',None),
    ('NEW={}\nNEW["b"]=2','tests/a.py','CONFIG={"a":1}\n',None),
    ('const cfg={};cfg.a=1','tests/a.mjs',"import test from 'node:test';const cfg={a:0};\n",None),
])
def test_R102_listed_baseline_owner_writes_in_added_bodies(tmp_path,body,path,baseline,rule):
    repo=Repo(tmp_path/'repo',{path:baseline})
    addition=('def test_new():\n'+''.join('    '+line+'\n' for line in body.splitlines())
        if path.endswith('.py') else "test('new',()=>{"+body+';});')
    repo.write(path,baseline+addition)
    if rule:refused(repo,rule)
    else:assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('source',[
    'VALUE="from _pytest.outcomes import *; skip()"\n',
    'from unknown_external import *\ndef test_new(): skip("x")\n',
    'def ordinary(skip): skip("x")\n',
])
def test_C12_unrelated_names_and_unknown_exports_stay_clean(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',source)
    assert inspect(repo.path,repo.base).violations==[]
