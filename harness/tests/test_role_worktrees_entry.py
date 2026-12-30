"""Run H2 units through the unchanged shared-check/recorder environment boundary."""

import json

from h1_support import ROOT, Repo, launched
from harness.tools.h1.recording import record


def test_R26_R71_R116_shared_and_recorded_h2_collection(tmp_path, monkeypatch):
    repo=Repo(tmp_path/'entry',{'README.md':'synthetic shared entry\n',
        '.gitignore':'__pycache__/\n.pytest_cache/\n'})
    for name in ('harness/tests/test_role_worktrees.py','harness/tests/role_worktrees_support.py','harness/tests/role_worktrees_docs.py','harness/tests/h1_support.py','docs/development.md','harness/tools/role_worktrees/AGENTS.md',
                 'tests/conftest.py','.github/workflows/checks.yml',
                 'harness/tests/fixtures/role_worktrees/handoff.md'):
        if name!='tests/conftest.py':repo.write(name,(ROOT/name).read_bytes())
    # Preserve a readable fixture contract without collecting application database fixtures.
    reference=(ROOT/'tests/conftest.py').read_text()
    for conftest in ('tests/conftest.py','harness/tests/conftest.py'):repo.write(conftest, f'"""Controlled entry: SMI_TEST_DATABASE_URL remains the selected interface."""\nimport sys\nsys.path.insert(0,{str(ROOT)!r})\n__import__("harness.tools.h1.common")\n')
    assert 'SMI_TEST_DATABASE_URL' in reference
    repo.write('tests/client/controlled.test.mjs','')
    wrapper=f'''import sys
sys.path.insert(0,{str(ROOT)!r})
from types import SimpleNamespace
import tools.check as checker
checker.__file__=__file__
checker.inspect=lambda *a:SimpleNamespace(base={repo.base!r},head='controlled',violations=[],exit_code=0)
checker.database_ready=lambda:True
original=checker.Runner.run
def run(self,stage,command,**kwargs):
 if stage=='python':return original(self,stage,command,**kwargs)
 self.event(kind='start',stage=stage)
 if stage=='node':self.write(b'# pass 1\\n# fail 0\\n# cancelled 0\\n# duration_ms 1\\n')
 self.event(kind='end',stage=stage,exit_code=0)
 return 0
checker.Runner.run=run
raise SystemExit(checker.main())
'''
    repo.write('tools/check.py',wrapper);repo.commit()
    monkeypatch.setenv('PYTEST_ADDOPTS','--maxfail=1 -k nonexistent')
    code,status,path=record(repo.path,base=repo.base,label='controlled-H2',launch=launched())
    value=json.loads(path.read_text())
    assert (code,status)==(0,'RECORDED')
    assert value['counts']['python']['passed']>=125
    assert value['counts']['python']['deselected']==0
    assert value['counts']['python']['failed']==0 and value['counts']['python']['errors']==0
    assert value['valid'] is True
