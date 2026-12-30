"""Contract-row guard oracles over isolated source trees, never executed inputs."""

import json
import subprocess
import sys

import pytest

from h1_support import ROOT, Repo
from harness.tools.h1.common import RULES
from harness.tools.h1.git_inputs import protected
from tools.repository import git
from harness.tools.h1.guard import inspect

BASE = 'def test_case():\n    assert x == 1\n'
ADD = 'def test_added():\n    assert True\n'


@pytest.mark.parametrize('row,old,new,rule', [
    *[('R01', "def test_case():\n    assert s == 'Aster'\n", f"def test_case():\n    assert s == '{s}'\n", 'ASSERTION_CHANGE') for s in ('Aster는','Asterの新作','新作Aster')],
    *[('R02', f"def test_case():\n    assert s == '{a}'\n", f"def test_case():\n    assert s == '{b}'\n", 'ASSERTION_CHANGE') for a,b in [('aster','asterisk'),('asterisk','aster')]],
    *[('R03', "def test_case():\n    assert s == 'Café'\n", f"def test_case():\n    assert s == '{s}'\n", 'ASSERTION_CHANGE') for s in ('Cafe\u0301','cafe','caféine')],
    ('R04', "def test_case():\n    assert s == 'Asterガ'\n", "def test_case():\n    assert s == 'Ａｓｔｅｒｶﾞ'\n", 'ASSERTION_CHANGE'),
    *[('R05', f"def test_case():\n    assert s == '{a}'\n", f"def test_case():\n    assert s == '{b}'\n", 'ASSERTION_CHANGE') for a,b in [('ß','ss'),('İ','i')]],
    ('R06', "def test_case():\n    assert s == '한'\n", "def test_case():\n    assert s == '한은'\n", 'ASSERTION_CHANGE'),
    *[('R07', "def test_case():\n    assert s == ''\n", f"def test_case():\n    assert s == '{s}'\n", 'ASSERTION_CHANGE') for s in (' ','!!!','😀')],
    ('R14', "def test_case():\n    GraphScope(text='Aster')\n", "def test_case():\n    derive_scope(question='Aster')\n", 'TEST_CHANGE'),
    ('R26', BASE, 'def test_case():\n    assert x\n', 'ASSERTION_CHANGE'),
    ('R26', BASE, 'def test_case():\n    pass\n', 'ASSERTION_CHANGE'),
    ('R27', 'def test_case():\n    with pytest.raises(ValueError):\n        run()\n', 'def test_case():\n    run()\n', 'EXCEPTION_GUARD_CHANGE'),
    ('R27', '@pytest.mark.parametrize("x",[1,2])\ndef test_case(x):\n    assert x\n', '@pytest.mark.parametrize("x",[1])\ndef test_case(x):\n    assert x\n', 'PARAMETER_CHANGE'),
    ('R27', BASE, '', 'TEST_CHANGE'),
    *[('R28', BASE, BASE+f'\n@pytest.mark.{s}\n'+ADD, 'SUPPRESSION_ADDED') for s in ('skip','skipif(True)','xfail')],
    *[('R29', BASE, BASE.rstrip()+f'  {s}\n', 'SUPPRESSION_ADDED') for s in ('# pragma: no cover','# type: ignore')],
    *[('R30', BASE, BASE+'def test_added():\n    try: run()\n    '+s+': pass\n', 'BROAD_EXCEPT_ADDED') for s in ('except','except Exception','except BaseException','except (ValueError,Exception)')],
    ('R55', 'def helper():\n    return 1\n'+BASE, 'def helper():\n    return 0\n'+BASE, 'TEST_CHANGE'),
    ('R55', 'import pytest\n'+BASE, 'import fake as pytest\n'+BASE, 'TEST_CHANGE'),
    ('R55', BASE, BASE+BASE, 'TEST_CHANGE'),
    *[('R63', BASE, BASE+snippet+'\n', 'SUPPRESSION_ADDED') for snippet in ('pytest.importorskip("x")','raise unittest.SkipTest()', '@unittest.skipUnless(True,"x")\ndef test_added(): pass', 'pytestmark=pytest.mark.skip', 'from pytest import mark as m\n@m.xfail\ndef test_added(): pass', 'pytest.param(1,marks=pytest.mark.xfail)', 'pytest.skip("x",allow_module_level=True)', '@unittest.expectedFailure\ndef test_added(): pass')],
    *[('R64', BASE, BASE.rstrip()+' '+comment+'\n', 'SUPPRESSION_ADDED') for comment in ('#pragma:no cover','# type:ignore[attr-defined]','# other; pragma : no cover')],
    ('R64', 'def test_case():\n    assert x  # type: ignore\n    run()\n', 'def test_case():\n    assert x\n    run()  # type: ignore\n', 'SUPPRESSION_ADDED'),
    *[('R65', BASE, 'import builtins\nE=Exception\nT=(ValueError,E)\n'+BASE+'def test_added():\n    try: run()\n    '+s+': pass\n', 'BROAD_EXCEPT_ADDED') for s in ('except* Exception','except builtins.Exception as e','except ((Exception,ValueError),)','except E','except T')],
    *[('R66', '@pytest.mark.parametrize("x", [1,2],ids=["a","b"])\n'+BASE, '@pytest.mark.parametrize("x", '+values+')\n'+BASE, 'PARAMETER_CHANGE') for values in ('[1,2,3]','[2,1]','range(2)','[v for v in values]','[1,2],ids=["b","a"]')],
    ('R67', BASE+ADD, ADD+BASE, 'TEST_CHANGE'),
])
def test_guard_source_rows(tmp_path, row, old, new, rule):
    repo = Repo(tmp_path/'repo', {'tests/test_case.py':old})
    repo.write('tests/test_case.py',new)
    result = inspect(repo.path,repo.base)
    assert result.exit_code == 1
    assert rule in {v.rule for v in result.violations}


@pytest.mark.parametrize('row,new', [
    ('R08',BASE+"def test_added():\n    assert ['-term','not term','without term']\n"),
    ('R36',BASE+"def test_added():\n    source='pytest.skip() # type: ignore'\n    assert source\n"),
    ('R55','\n# comment\n'+BASE.replace('    ','  ')),
    ('R64','\n\n'+BASE.rstrip()+' # type: ignore\n'),
    ('R67','\n\n'+BASE.replace('x == 1','x==1')),
])
def test_guard_allowed_rows(tmp_path,row,new):
    old = BASE.rstrip()+' # type: ignore\n' if row=='R64' else BASE
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':old});repo.write('tests/test_case.py',new)
    assert inspect(repo.path,repo.base).violations == []


@pytest.mark.parametrize('row,path', [
    *[('R31',p) for p in ('tests/conftest.py','tools/check.py','.github/workflows/checks.yml','AGENTS.md','CLAUDE.md','.claude/settings.json','.codex/config.toml','.cursor/rules/check.mdc','.agents/skills/check/SKILL.md')],
    *[('R52',p) for p in ('harness/state/holdout/test_x.py','harness/review/lenses/L1-spec-intent.md','harness/review/REVIEW.md','harness/review/edge-case-catalog.md','harness/RULES.md','harness/templates/validator-vote.md','harness/config.json','harness/tools/h1/guard.py','harness/tools/check_test_integrity.py','harness/tools/check_record.py','harness/README.md','harness/docs/tools.md')],
    *[('R69',p) for p in ('conftest.py','.claude/settings.json','.github/workflows/a.yml','pytest.ini')],
    *[('R71',p) for p in ('tools/check_docs.py','tools/check_client.mjs','tools/stage_runner.py','tools/stage_evidence.py','tools/repository.py','tools/ci_base.py')],
    *[('R72',p) for p in ('Tests/Conftest.py','.CLAUDE/settings.json','agents.md','.GitHub/workflows/checks.yml')],
])
def test_protected_rows(tmp_path,row,path):
    repo=Repo(tmp_path/'repo', {'README.md':'base'} if path.startswith('Tests/') else None);repo.write(path,'changed\n')
    result=inspect(repo.path,repo.base)
    assert result.exit_code==1 and any(v.path==path and v.rule=='PROTECTED_CHANGE' for v in result.violations)
    assert protected(path)


@pytest.mark.parametrize('row,path', [('R60','tests/fixtures/acquisition-v1.sql'),('R60','tests/support/clock.py'),('R60','tests/client/http-integration.mjs')])
def test_existing_fixture_rows(tmp_path,row,path):
    before='SELECT 1;' if path.endswith('.sql') else 'const x=1;' if path.endswith('.mjs') else 'x=1\n'
    after=before.replace('1','0')
    repo=Repo(tmp_path/'repo',{path:before});repo.write(path,after)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R09_R10_R68_R78_direct_base_and_independent_index(tmp_path,monkeypatch):
    repo=Repo(tmp_path/'repo');repo.write('tests/test_case.py',BASE.replace('== 1',''));repo.commit()
    monkeypatch.setenv('SMI_CHECK_BASE','HEAD')
    assert 'ASSERTION_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.write('tests/test_case.py',BASE)
    # Index still contains the weakened committed value while working is restored.
    assert 'ASSERTION_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    git(repo.path,'checkout','--orphan','other');git(repo.path,'rm','-rf','.')
    repo.write('tests/test_other.py',ADD);other=repo.commit()
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base,other).violations}
    assert inspect(repo.path,other,other).violations==[]  # selected window ignores earlier removals/size.


def test_R11_R13_R32_R33_R53_R54_R59_exact_approval(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/test_case.py','def test_case():\n    assert x\n    assert y\n')
    assert inspect(repo.path,repo.base).exit_code==1
    location=repo.approve(['tests/test_case.py'])
    assert inspect(repo.path,repo.base).exit_code==0
    repo.write('tests/test_case.py','def test_case():\n    assert x\n    assert z\n')
    assert 'ASSERTION_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.write('tools/check.py','pass\n');repo.approve(['tests/test_case.py'])
    assert any(v.path=='tools/check.py' and v.rule=='PROTECTED_CHANGE' for v in inspect(repo.path,repo.base).violations)
    repo.approve(['tests/test_case.py','tools/check.py'],revoked=True)
    assert inspect(repo.path,repo.base).exit_code==1
    repo.approve(['tests/test_case.py'],rules=['ALLOW_ANYTHING'])
    assert 'APPROVAL_INVALID' in {v.rule for v in inspect(repo.path,repo.base).violations}
    location.write_text('{"schema_version":1,"approvals":[{"approved_by":"human"}],"revoked":[]}')
    assert inspect(repo.path,repo.base).exit_code==1


@pytest.mark.parametrize('row,raw,expected', [
    ('R15',b'['*65+b'0'+b']'*65,2),('R17',b'{"schema_version":'+b'9'*4301+b'}',2),
    ('R17',b'{"schema_version":-1,"approvals":[]}',1),('R20',b'',2),('R20',b'{"x":1,"x":2}',2),
    *[('R80',v,1) for v in (b'[]',b'null',b'{"schema_version":true,"approvals":[]}',b'{"schema_version":1.0,"approvals":[]}',b'{"schema_version":"1","approvals":[]}')],
    *[('R80',v,2) for v in (b'{"schema_version":NaN}',b'{"schema_version":1,}',b'\xef\xbb\xbf{}',b'\xff')],
])
def test_approval_input_rows(tmp_path,row,raw,expected):
    repo=Repo(tmp_path/'repo');repo.approve([],malformed=raw)
    assert inspect(repo.path,repo.base).exit_code==expected


@pytest.mark.parametrize('row,value', [('R77',''),('R77','--bad'),('R77','HEAD^{tree}')])
def test_invalid_base_rows(tmp_path,row,value):
    repo=Repo(tmp_path/'repo')
    assert inspect(repo.path,value).exit_code==2


def test_R76_R77_root_fallback_and_head_only(tmp_path,monkeypatch):
    repo=Repo(tmp_path/'repo');monkeypatch.delenv('SMI_CHECK_BASE',raising=False)
    assert inspect(repo.path).exit_code==2
    monkeypatch.setenv('SMI_CHECK_BASE','');assert inspect(repo.path).exit_code==2
    monkeypatch.setenv('SMI_CHECK_BASE',repo.base);assert inspect(repo.path,head='HEAD').exit_code==0


@pytest.mark.parametrize('row,raw,valid', [('R75',b'\0',False),('R75',b'\xff',False),('R75',b'assert (',False),('R75',b'\xef\xbb\xbfassert True\n',True),('R75',b'# coding: latin-1\nassert "caf\xe9"\n',True),('R75',b'',True),('R15',b'('*1000+b'1'+b')'*1000,False)])
def test_source_encoding_rows(tmp_path,row,raw,valid):
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py',raw)
    assert (inspect(repo.path,repo.base).exit_code==0)==valid


def test_R12_R21_limits_and_R19_symlink(tmp_path,monkeypatch):
    import harness.tools.h1.guard as module
    repo=Repo(tmp_path/'repo');repo.write('tests/new.py','x=1\n'*2100000)
    assert inspect(repo.path,repo.base).exit_code==2
    repo.write('tests/new.py','x=1\n');monkeypatch.setattr(module,'TOTAL_LIMIT',1)
    assert inspect(repo.path,repo.base).exit_code==2
    repo.write('tests/new.py',None)
    monkeypatch.setattr(module,'TOTAL_LIMIT',32*1024*1024)
    external=tmp_path/'never-open';external.write_text('sentinel')
    (repo.path/'tests/new.py').symlink_to(external)
    from pathlib import Path
    reads=[]
    original=Path.read_bytes
    def spy(path):
        if path==external: reads.append(path)
        return original(path)
    monkeypatch.setattr(Path,'read_bytes',spy)
    assert inspect(repo.path,repo.base).exit_code==2
    assert reads==[]


@pytest.mark.parametrize('row,path', [('R73','tests/한국 space.py'),('R73','tests/new\n\x1b.py')])
def test_diagnostic_paths_and_R81_duplicates(tmp_path,row,path):
    repo=Repo(tmp_path/'repo',{path:BASE});repo.write(path,'def test_case():\n    assert x  # type: ignore\n')
    result=inspect(repo.path,repo.base)
    assert result.violations==sorted(set(result.violations))
    assert {'ASSERTION_CHANGE','SUPPRESSION_ADDED'} <= {v.rule for v in result.violations}
    issue=next(v for v in result.violations if v.rule=='ASSERTION_CHANGE')
    assert issue.line==2
    rendered=issue.render()
    assert json.JSONDecoder().raw_decode(rendered)[0]==path
    assert '\x1b' not in rendered and '\n' not in rendered


@pytest.mark.parametrize('row,prefix', [('R74','\r\n'),('R74','\r'),('R74','\f'),('R74','s="a\u2028b"\n')])
def test_python_line_positions(tmp_path,row,prefix):
    old=prefix+BASE;repo=Repo(tmp_path/'repo',{'tests/test_case.py':old});repo.write('tests/test_case.py',prefix+'def test_case():\n    pass\n')
    issue=next(v for v in inspect(repo.path,repo.base).violations if v.rule=='ASSERTION_CHANGE')
    assert issue.line==(3 if prefix!='\f' else 2)


@pytest.mark.parametrize('row,statement,rule', [
    ('R37',"test('x',()=>assert.ok(x));",'ASSERTION_CHANGE'),
    ('R37',"test('x',()=>run());",'EXCEPTION_GUARD_CHANGE'),
    *[('R62',s,'SUPPRESSION_ADDED') for s in ("test.skip('y',()=>{});","test.todo('y');","test.only('y',()=>{});","test('y',{skip:'why'},()=>{});","test('y',options,()=>{});","test('y',t=>t.runOnly());")],
])
def test_node_rows(tmp_path,row,statement,rule):
    imports="import {test} from 'node:test'; import assert from 'node:assert/strict';\n"
    old=imports+("test('x',()=>assert.throws(()=>run()));" if statement=="test('x',()=>run());" else "test('x',()=>assert.equal(x,1));")
    new=imports+statement if row=='R37' else old+'\n'+statement
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':old});repo.write('tests/case.mjs',new)
    assert rule in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R16_complete_flags_and_R79_authority_flags(tmp_path):
    repo=Repo(tmp_path/'repo')
    for script,flag in [('check_test_integrity.py','--ba'),('check_record.py','--rep')]:
        result=subprocess.run([sys.executable,str(ROOT/'harness/tools'/script),flag,'x'],capture_output=True)
        assert result.returncode==2 and b'INPUT_INVALID' in result.stderr
    result=subprocess.run([sys.executable,str(ROOT/'harness/tools/check_test_integrity.py'),'--repo',str(repo.path),'--base',repo.base,'--approval-ref','fake'],capture_output=True)
    assert result.returncode==1 and b'APPROVAL_INVALID' in result.stdout


def test_R79_malformed_paths_and_modes(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/test_case.py','pass\n')
    for path in ('../x','/absolute','tests//x','tests/./x','*'):
        manifest={'schema_version':1,'approvals':[{'ticket':'H1','base_sha':repo.base,'paths':[{'path':path,'before_sha256':None,'after_sha256':None,'before_mode':None,'after_mode':None,'rules':list(RULES)}]}]}
        repo.approve([],malformed=manifest)
        assert inspect(repo.path,repo.base).exit_code==1


@pytest.mark.parametrize('row,destination', [('R61','tests/case_check.py'),('R61','tests/case.txt')])
def test_rename_cannot_hide_removal(tmp_path,row,destination):
    repo=Repo(tmp_path/'repo');(repo.path/'tests/test_case.py').rename(repo.path/destination)
    assert any(v.path=='tests/test_case.py' and v.rule=='TEST_CHANGE' for v in inspect(repo.path,repo.base).violations)


def test_R70_pyproject_subtrees_and_gate_config(tmp_path):
    original='[project]\nname="one"\n[tool.pytest.ini_options]\ntestpaths=["tests"]\n[tool.ruff.lint]\nselect=["F"]\n'
    repo=Repo(tmp_path/'repo',{'pyproject.toml':original})
    repo.write('pyproject.toml',original.replace('one','two'))
    assert inspect(repo.path,repo.base).violations==[]
    for new in (original.replace('["tests"]','["subset"]'),original.replace('["F"]','[]')):
        repo.write('pyproject.toml',new)
        assert any(v.rule=='PROTECTED_CHANGE' for v in inspect(repo.path,repo.base).violations)


def test_R55_new_tests_do_not_rebind_assertion_apis(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':'import pytest\n'+BASE})
    repo.write('tests/test_case.py','import pytest\n'+BASE+'pytest.raises = lambda *args: None\n')
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo=Repo(tmp_path/'node',{'tests/case.mjs':"import assert from 'node:assert/strict';\n"})
    repo.write('tests/case.mjs',"import assert from 'node:assert/strict';\nassert.equal=()=>{};\n")
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R55_independent_class_tests_and_comment_region(tmp_path):
    before='class TestOne:\n    def test_case(self):\n        assert True\n'
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':before})
    repo.write('tests/test_case.py',before+'class TestTwo:\n    def test_case(self):\n        assert True\n')
    assert inspect(repo.path,repo.base).violations==[]
    old='def test_a():\n    assert True # type: ignore\ndef test_b():\n    assert True\n'
    repo=Repo(tmp_path/'comments',{'tests/test_case.py':old})
    repo.write('tests/test_case.py',old.replace('True # type: ignore','True',1).replace('def test_b():\n    assert True','def test_b():\n    assert True # type: ignore'))
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R62_R64_commonjs_aliases_and_node_comment_regions(tmp_path):
    old="const {test: check} = require('node:test'); const assert = require('node:assert/strict');\ncheck('a',()=>{assert.ok(true); // type: ignore\n});\ncheck('b',()=>{assert.ok(true);\n});\n"
    repo=Repo(tmp_path/'repo',{'tests/case.cjs':old})
    repo.write('tests/case.cjs',old.replace('true); // type: ignore','true);',1).replace("check('b',()=>{assert.ok(true);", "check('b',()=>{assert.ok(true); // type: ignore"))
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.write('tests/case.cjs',old+"const alias=check; alias.skip('c',()=>{});\n")
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R10_out_of_window_large_deleted_source(tmp_path):
    repo=Repo(tmp_path/'repo',{'tests/old.py':b'#'+b'x'*(9*1024*1024)})
    repo.write('tests/old.py',None)
    selected=repo.commit()
    repo.write('tests/new.py',ADD)
    assert inspect(repo.path,selected).violations==[]


def test_R11_two_protected_paths_exact_subset(tmp_path):
    repo=Repo(tmp_path/'repo',{'tools/check.py':'before','AGENTS.md':'before'})
    repo.write('tools/check.py','after');repo.write('AGENTS.md','after')
    repo.approve(['tools/check.py','AGENTS.md'])
    assert inspect(repo.path,repo.base).violations==[]
    repo.approve(['tools/check.py'])
    assert [(v.path,v.rule) for v in inspect(repo.path,repo.base).violations]==[('AGENTS.md','PROTECTED_CHANGE')]


def test_R14_R36_inspection_never_executes_payload_or_reads_external_paths(tmp_path,monkeypatch):
    from pathlib import Path
    repo=Repo(tmp_path/'repo',{'tests/test_case.py':"def test_case():\n    GraphScope(text='Aster')\n"})
    repo.write('tests/test_case.py',"open('../forbidden').read()\ndef test_case():\n    derive_scope(question='Aster')\n")
    reads, launches=[],[]
    original_read,original_run=Path.read_bytes,subprocess.run
    def read(path):
        reads.append(path)
        assert path != tmp_path/'forbidden'
        return original_read(path)
    def run(command,**kwargs):
        launches.append(command)
        assert command[0]=='git'
        return original_run(command,**kwargs)
    monkeypatch.setattr(Path,'read_bytes',read)
    monkeypatch.setattr(subprocess,'run',run)
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}
    assert launches and tmp_path/'forbidden' not in reads


@pytest.mark.parametrize('missing', ['base_sha','ticket','rules'])
def test_R13_R20_incomplete_manifest_refused(tmp_path,missing):
    repo=Repo(tmp_path/'repo');repo.write('tests/test_case.py','pass\n')
    item={'path':'tests/test_case.py','before_sha256':None,'after_sha256':None,'before_mode':None,'after_mode':None,'rules':list(RULES)}
    approval={'ticket':'H1','base_sha':repo.base,'paths':[item]}
    if missing=='rules':item['rules']='TEST_CHANGE'
    else:del approval[missing]
    repo.approve([],malformed={'schema_version':1,'approvals':[approval]})
    assert any(v.rule=='APPROVAL_INVALID' for v in inspect(repo.path,repo.base).violations)


def test_R54_exact_skip_approval_wrong_rule_path_and_revocation(tmp_path):
    repo=Repo(tmp_path/'repo');repo.write('tests/test_case.py',BASE+'pytest.skip("synthetic")\n')
    repo.approve(['tests/test_case.py'],rules=['SUPPRESSION_ADDED'])
    assert inspect(repo.path,repo.base).violations==[]
    repo.approve(['tests/test_case.py'],rules=['ASSERTION_CHANGE'])
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.approve([],rules=['SUPPRESSION_ADDED'])
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}
    repo.approve(['tests/test_case.py'],rules=['SUPPRESSION_ADDED'],revoked=True)
    assert 'SUPPRESSION_ADDED' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R73_R79_exact_unicode_rename_modes_and_absence(tmp_path):
    old='tests/Café.py';new='tests/Cafe\u0301.py'
    repo=Repo(tmp_path/'repo',{old:BASE})
    # Keep Git's tracked spelling; the alternate spelling can refer to the same
    # filesystem inode on normalization-insensitive macOS volumes.
    repo.write(old,BASE.replace('== 1',''))
    repo.approve([new])
    assert any(v.path==old and v.rule=='ASSERTION_CHANGE' for v in inspect(repo.path,repo.base).violations)
    repo.approve([old])
    assert inspect(repo.path,repo.base).violations==[]
    old,new='tests/test_case.py','tests/renamed.py'
    repo=Repo(tmp_path/'rename')
    repo.write(old,None);repo.write(new,BASE)
    repo.approve([old,new])
    assert inspect(repo.path,repo.base).violations==[]
    repo.write(new,None);repo.approve([old,new])
    assert inspect(repo.path,repo.base).violations==[]


def test_R21_exact_total_limit_does_not_start_check_children(tmp_path,monkeypatch):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    block=b'#'+b'x'*(8*1024*1024-1)
    for i in range(4):repo.write(f'tests/new{i}.py',block)
    repo.write('tests/new4.py',b'\n')
    original=subprocess.run
    calls=[]
    def run(command,**kwargs):
        calls.append(command)
        assert command[0]=='git'
        return original(command,**kwargs)
    monkeypatch.setattr(subprocess,'run',run)
    assert inspect(repo.path,repo.base).exit_code==2 and calls


def test_R55_node_additive_suite_member_and_scoped_names(tmp_path):
    old="import {describe,it} from 'node:test'; describe('suite',()=>{it('case',()=>{});});"
    repo=Repo(tmp_path/'repo',{'tests/case.mjs':old})
    repo.write('tests/case.mjs',old.replace("it('case',()=>{});", "it('case',()=>{});it('new',()=>{});"))
    assert inspect(repo.path,repo.base).violations==[]


def test_R55_node_direct_alias_reassignment_requires_approval(tmp_path):
    old="let check = require('node:assert/strict'); const {test} = require('node:test'); test('case',()=>check.ok(false));\n"
    repo=Repo(tmp_path/'repo',{'tests/case.cjs':old})
    repo.write('tests/case.cjs',old+'check = {ok:()=>{}};\n')
    assert 'TEST_CHANGE' in {v.rule for v in inspect(repo.path,repo.base).violations}


def test_R21_approval_bytes_share_aggregate_budget(tmp_path,monkeypatch):
    import harness.tools.h1.guard as guard
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    context=repo.approve([])
    manifest={'schema_version':1,'approvals':[{'ticket':'H1-test','base_sha':repo.base,'paths':[]}]}
    approval_bytes=context.stat().st_size+len(json.dumps(manifest).encode())
    monkeypatch.setattr(guard,'TOTAL_LIMIT',approval_bytes-1)
    assert inspect(repo.path,repo.base).exit_code==2
    monkeypatch.setattr(guard,'TOTAL_LIMIT',approval_bytes)
    assert inspect(repo.path,repo.base).violations==[]
    repo.write('tests/new.py','x=1\n')
    assert inspect(repo.path,repo.base).exit_code==2
