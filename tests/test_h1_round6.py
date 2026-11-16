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
from tools.h1.guard import inspect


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


def test_source(header,target,nested,calls):
    opening="test('outer',(t)=>{\n" if nested else ''
    return header+'\n'+opening+'\n'.join(target+call for call in calls)+('\n});' if nested else '\n')


@pytest.mark.parametrize('api',STATIC_APIS)
@pytest.mark.parametrize('mode',['two','mixed','newfile'])
def test_static_template_test_titles_reject_duplicates(tmp_path,api,mode):
    header,target,nested=api
    basecall="('k',()=>{}); // DUP" if mode=='mixed' else "('k',()=>{});"
    source=test_source(header,target,nested,[basecall])
    repo=Repo(tmp_path/'repo',{'README.md':'base'} if mode=='newfile' else {'tests/a.mjs':source})
    calls=([basecall,"(`k`,()=>{}); // DUP"] if mode=='mixed' else
        ([basecall] if mode=='two' else [])+["(`d`,()=>{}); // DUP","(`d`,()=>{}); // DUP"])
    candidate=test_source(header,target,nested,calls);repo.write('tests/a.mjs',candidate)
    result=refused(repo,'TEST_CHANGE')
    lines={i for i,line in enumerate(candidate.splitlines(),1) if '// DUP' in line}
    assert lines<={v.line for v in result.violations if v.rule=='TEST_CHANGE'}


@pytest.mark.parametrize('api',STATIC_APIS)
def test_C2_distinct_static_names_and_nonstatic_titles_stay_clean(tmp_path,api):
    header,target,nested=api;repo=Repo(tmp_path/'repo',{'README.md':'base'})
    calls=['(`one`,()=>{});','(`two`,()=>{});','(`dynamic ${1}`,()=>{});','(`dynamic ${1}`,()=>{});',"('con'+'cat',()=>{});","('con'+'cat',()=>{});"]
    repo.write('tests/new.mjs',test_source(header,target,nested,calls))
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
