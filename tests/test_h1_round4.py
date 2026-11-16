"""Finite H1 round-four regressions over synthetic sources and Git history."""

import ast
import re

import pytest

from h1_support import ROOT, Repo
from tools.h1.guard import inspect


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
    ("import {KIND:S,it:T} from 'node:test';",'S','T','.mjs'),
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
