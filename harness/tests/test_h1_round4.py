"""Finite H1 round-four regressions over synthetic sources and Git history."""

import ast
import re

import pytest

from h1_support import ROOT, Repo
from harness.tools.h1.guard import inspect


STYLES = [
    ("import test from 'node:test';",'test.KIND','test','.mjs'),
    ("import {test} from 'node:test';",'test.KIND','test','.mjs'),
    ("const test=require('node:test');",'test.KIND','test','.cjs'),
    ("const nt=require('node:test');",'nt.KIND','nt.test','.cjs'),
    ("const {KIND,it}=require('node:test');",'KIND','it','.cjs'),
    ("const {KIND:S,it:T}=require('node:test');",'S','T','.cjs'),
    ("const {KIND:S,it:T}=require('node:test');",'S','T','.js'),
    ("const test=require('node:test');const {KIND:S,it:T}=test;",'S','T','.cjs'),
    ("import test from 'node:test';const {KIND:S,it:T}=test;",'S','T','.mjs'),
    ("import {KIND as S,it as T} from 'node:test';",'S','T','.mjs'),
    ("import * as nt from 'node:test';",'nt.KIND','nt.test','.mjs'),
]


def require_rule(repo, rule):
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and rule in {v.rule for v in result.violations}
    repo.approve(sorted({v.path for v in result.violations}))
    assert inspect(repo.path,repo.base).violations==[]
    return result


@pytest.mark.parametrize('style',STYLES)
@pytest.mark.parametrize('kind',['describe','context'])
@pytest.mark.parametrize('suppressed',[False,True])
def test_supported_node_suite_import_forms_allow_inner_additions(tmp_path,style,kind,suppressed):
    header,suite,test,ext=(x.replace('KIND',kind) for x in style)
    comment=' // type: ignore[x]' if suppressed else ''
    source=header+f'\n{suite}("group",()=>{{{comment}\n{test}("a",()=>{{}});\n}});\n'
    repo=Repo(tmp_path/'repo',{'tests/a'+ext:source})
    repo.write('tests/a'+ext,source.replace('\n});',f'\n{test}("b",()=>{{}});\n}});'))
    result=inspect(repo.path,repo.base)
    if suppressed:
        assert result.exit_code==1 and {v.rule for v in result.violations}=={'SUPPRESSION_ADDED'}
        repo.approve(['tests/a'+ext],rules=['SUPPRESSION_ADDED'])
        assert inspect(repo.path,repo.base).violations==[]
    else:assert result.violations==[]


@pytest.mark.parametrize('style',STYLES)
@pytest.mark.parametrize('kind',['describe','context'])
@pytest.mark.parametrize('exit_call',['process.exit(0)','process.reallyExit(0)','stop(0)'])
def test_supported_suite_callbacks_reject_collection_termination(tmp_path,style,kind,exit_call):
    header,suite,test,ext=(x.replace('KIND',kind) for x in style)
    source=header+f'\nconst {{exit:stop}}=process;\n{suite}("group",()=>{{}});\n'
    repo=Repo(tmp_path/'repo',{'tests/a'+ext:source})
    repo.write('tests/a'+ext,source+f'{suite}("new",()=>{{{exit_call};}});')
    require_rule(repo,'TEST_CHANGE')


def test_C3_ordinary_test_body_exit_remains_outside_collection_sites(tmp_path):
    repo=Repo(tmp_path/'repo')
    repo.write('tests/new.mjs',"import test from 'node:test';test('new',()=>{process.exit(0);});")
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('marker',['type: ignore','pragma: no cover','type:\u00a0ignore'])
@pytest.mark.parametrize('path,source',[('tests/new.py','value=1 # 注MARKER\n'),('tests/new.mjs','const value=1; // 注MARKER\n')])
def test_suppression_marker_embedded_after_cjk_comment_text(tmp_path,marker,path,source):
    repo=Repo(tmp_path/'repo');repo.write(path,source.replace('MARKER',marker));require_rule(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('source,rule',[
    ("import test from 'node:test';test[`skip`]('new',()=>{});",'SUPPRESSION_ADDED'),
    ("import test from 'node:test';test('new',(t)=>{t[`skip`]();});",'SUPPRESSION_ADDED'),
    ("import test from 'node:test';const {[`skip`]:omit}=test;omit('new',()=>{});",'SUPPRESSION_ADDED'),
    ('process[`exit`](0);','TEST_CHANGE'),
    ('const {[`exit`]:stop}=process;stop(0);','TEST_CHANGE'),
    ("import assert from 'node:assert/strict';assert[`equal`]=()=>{};",'TEST_CHANGE'),
    ("import test from 'node:test';test['describe']('new',()=>{process[`exit`](0);});",'TEST_CHANGE'),
])
def test_no_substitution_template_members_keep_existing_rules(tmp_path,source,rule):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',source);require_rule(repo,rule)


@pytest.mark.parametrize('marker',['type: ignored','pragma: no coverage','PRAGMA: NO COVER','pragma no cover','type: IGNORE'])
def test_C5_marker_vocabulary_controls(tmp_path,marker):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py','value=1 # 注'+marker+'\n')
    repo.write('tests/new.mjs','const value=1; // 注'+marker+'\n')
    assert inspect(repo.path,repo.base).violations==[]


def test_C5_quoted_and_substituted_member_controls(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py','value="# 注type: ignore"\n')
    repo.write('tests/new.mjs',"import test from 'node:test';const value='// 注pragma: no cover';test[`sk${part}ip`]('x',()=>{});process['ex'+'it'](0);")
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('definition',[
    'lambda x=sys.exit():1','lambda *,x=sys.exit():1',
    'lambda x=stop():1','lambda *,x=stop():1',
    'lambda x=os._exit(0):1','lambda x=os.execv("true",["true"]):1',
])
def test_nested_lambda_default_termination_requires_approval(tmp_path,definition):
    source='import sys\nimport os\nfrom sys import exit as stop\n'
    repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    repo.write('tests/a.py',source+'def helper():\n    value='+definition+'\n')
    result=require_rule(repo,'TEST_CHANGE')
    assert any(v.line==5 and v.rule=='TEST_CHANGE' for v in result.violations)


@pytest.mark.parametrize('addition,refused',[
    ('def outer():\n    def inner(x=sys.exit()): pass\n',True),
    ('value=lambda x=sys.exit():1\n',True),
    ('def outer():\n    value=lambda:sys.exit()\n',False),
    ('value=lambda:sys.exit()\n',False),
    ('@sys.exit\ndef helper(): pass\n',False),
    ('class K(metaclass=sys.exit): pass\n',False),
    ('@sys.exit()\ndef helper(): pass\n',True),
    ('class K(metaclass=sys.exit()): pass\n',True),
])
def test_C7_explicit_default_and_implicit_dispatch_boundaries(tmp_path,addition,refused):
    source='import sys\n';repo=Repo(tmp_path/'repo',{'tests/a.py':source});repo.write('tests/a.py',source+addition)
    result=inspect(repo.path,repo.base)
    if refused:assert result.exit_code==1 and 'TEST_CHANGE' in {v.rule for v in result.violations}
    else:assert result.violations==[]


@pytest.mark.parametrize('path',['implementation-roadmap/gap-analysis.md','implementation-roadmap/source/gap-analysis.md.tmpl'])
def test_roadmap_current_check_description_matches_full_run(path):
    flags={node.value for node in ast.walk(ast.parse((ROOT/'tools/check.py').read_text())) if isinstance(node,ast.Constant) and isinstance(node.value,str)}
    assert '--maxfail=0' in flags and '--continue-on-collection-errors' in flags
    text=(ROOT/path).read_text()
    current=[line for line in text.splitlines() if re.search(r'\bruns pytest with\b',line)]
    assert len(current)==2
    assert all('--maxfail=1' not in line and '--maxfail=0' in line and '--continue-on-collection-errors' in line for line in current)
    assert '51 passed / 1 failed' in text and 'stopped at the first failure' in text


TITLE_STYLES=[("import test from 'node:test';",'test','.mjs'),
    ("import {test as run} from 'node:test';",'run','.mjs'),
    ("import * as nt from 'node:test';",'nt.test','.mjs'),
    ("const test=require('node:test');",'test','.cjs')]


@pytest.mark.parametrize('style',TITLE_STYLES)
@pytest.mark.parametrize('addition',[
    'T(`extra ${1}`,()=>{});','T(`plain`,()=>{});',"T('extra'+'case',()=>{});",
    "const title='name';T(title,()=>{});","const title='name';const alias=title;T(alias,()=>{});",
    "for(const title of ['a','b'])T(title,()=>{});",
    "['a','b'].forEach(title=>T(title,()=>{}));",
    "['a','b'].forEach(function(title){T(title,()=>{});});",
    'function callback(){};T(callback);','const callback=()=>{};T(callback);',
    'T(`plain`,{skip:false},()=>{});',
    'const callback=function(){};T(callback);',
    'function callback(){};T("named",callback);',
    "const title=`name ${1}`;const alias=title+' suffix';T(alias,()=>{});",
    "T('outer',(t)=>{const title='inner';t.test(title,()=>{});});",
    "T('outer',async(t)=>{await t.test(`sub ${1}`,()=>{});});",
])
def test_node_template_titles_do_not_become_options(tmp_path,style,addition):
    header,test,ext=style;repo=Repo(tmp_path/'repo');repo.write('tests/new'+ext,header+addition.replace('T(',test+'('))
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('first',['opts','c.name','makeTitle()','String(x)','1','tag`title`','value?"a":"b"'])
def test_C1_unresolved_first_arguments_keep_unknown_options_refusal(tmp_path,first):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';test("+first+',()=>{});')
    require_rule(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('body',[
    'const title="name";title="other";test(title,()=>{});',
    'const first=()=>{};const callback=first;test(callback);',
    "for(let title of ['a'])test(title,()=>{});",
    "const names=['a'];for(const title of names)test(title,()=>{});",
    "['a'].forEach(title=>{title={};test(title,()=>{});});",
    'const title="outer";function f(title){test(title,()=>{});}',
    'const a=b;const b=a;test(a,()=>{});',
    'const title="name";[title]=["new"];test(title,()=>{});',
    "for(const title of [, 'x'])test(title,()=>{});",
    "['a',...others].forEach(title=>test(title,()=>{}));",
    "for(const c of [{name:'a'}])test(c.name,()=>{});",
])
def test_C1_binding_limits_keep_unknown_options_refusal(tmp_path,body):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';"+body);require_rule(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('options',['{skip:true}','unknown','{...unknown}'])
def test_C1_known_titles_do_not_clear_true_or_unknown_options(tmp_path,options):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';test(`title`,"+options+',()=>{});');require_rule(repo,'SUPPRESSION_ADDED')


@pytest.mark.parametrize('source',[
    "import {mock} from 'node:test';const obj={};mock.method(obj,'m');mock.getter(obj,'n');",
    "import * as nt from 'node:test';const obj={};nt.mock.method(obj,'m');nt.mock.getter(obj,'n');",
    "const {mock}=require('node:test');const obj={};mock.method(obj,'m');mock.getter(obj,'n');",
    "import {mock} from 'node:test';function impl(){};mock.fn(impl);mock.fn(()=>1);mock.timers.enable({});",
])
def test_C1_mock_apis_are_not_test_definition_overloads(tmp_path,source):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',source)
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('keyword',['except','except*'])
def test_R104_exception_target_detection_is_not_added(tmp_path,keyword):
    source='def helper(): pass\n';repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    repo.write('tests/a.py',source+f'try:\n    raise ValueError\n{keyword} ValueError as helper:\n    pass\n')
    assert inspect(repo.path,repo.base).violations==[]


@pytest.mark.parametrize('keyword',['except','except*'])
def test_R104_independent_broad_handler_rule_remains(tmp_path,keyword):
    source='def helper(): pass\n';repo=Repo(tmp_path/'repo',{'tests/a.py':source})
    repo.write('tests/a.py',source+f'try:\n    work()\n{keyword} Exception as helper:\n    pass\n')
    require_rule(repo,'BROAD_EXCEPT_ADDED')


@pytest.mark.parametrize('source,changed,specific',[
    ('def test_a(): assert value==1\n','def test_a(): assert value==2\n','ASSERTION_CHANGE'),
    ('import pytest\ndef test_a():\n    with pytest.raises(ValueError): work()\n',
     'import pytest\ndef test_a():\n    with pytest.raises(TypeError): work()\n','EXCEPTION_GUARD_CHANGE'),
    ('import pytest\n@pytest.mark.parametrize("x",[1,2])\ndef test_a(x): pass\n',
     'import pytest\n@pytest.mark.parametrize("x",[1])\ndef test_a(x): pass\n','PARAMETER_CHANGE'),
])
def test_R106_layered_rules_require_both_exact_approvals(tmp_path,source,changed,specific):
    repo=Repo(tmp_path/'repo',{'tests/a.py':source});repo.write('tests/a.py',changed)
    assert {v.rule for v in inspect(repo.path,repo.base).violations}=={'TEST_CHANGE',specific}
    for covered,remaining in [(specific,'TEST_CHANGE'),('TEST_CHANGE',specific)]:
        repo.approve(['tests/a.py'],rules=[covered]);result=inspect(repo.path,repo.base)
        assert result.exit_code==1 and {v.rule for v in result.violations}=={remaining}
    repo.approve(['tests/a.py'],rules=['TEST_CHANGE',specific])
    assert inspect(repo.path,repo.base).violations==[]



def test_C1_redefined_function_does_not_inherit_callback_fact(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.cjs',"const test=require('node:test');function callback(){};function callback(){};test(callback);")
    require_rule(repo,'SUPPRESSION_ADDED')


def test_C1_title_classification_keeps_independent_expression_guards(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.mjs',"import test from 'node:test';test(`title ${process.exit(0)}`,()=>{});")
    require_rule(repo,'TEST_CHANGE')


@pytest.mark.parametrize('style',TITLE_STYLES)
def test_C1_named_iteration_callback_parameter_has_its_own_fact(tmp_path,style):
    header,test,ext=style;repo=Repo(tmp_path/'repo')
    repo.write('tests/new'+ext,header+"['a'].forEach(function title(title){"+test+'(title,()=>{});});')
    assert inspect(repo.path,repo.base).violations==[]
