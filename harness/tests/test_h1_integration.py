"""Shared-runner order and actual complete pytest execution in isolated fixtures."""

from types import SimpleNamespace

from h1_support import ROOT, Repo, launched
from harness.tools.h1.recording import record


def test_R38_R39_shared_order_static_and_default(monkeypatch,capsys):
    import tools.check as checks
    calls=[]
    monkeypatch.setenv('SMI_CHECK_BASE','controlled-base')
    monkeypatch.setattr(checks,'inspect',lambda *args:(calls.append('guard') or SimpleNamespace(base='controlled-base',head='working',violations=[],exit_code=0)))
    monkeypatch.setattr(checks.Runner,'run',lambda self,stage,command,**kwargs:(calls.append((stage,command)) or 0))
    monkeypatch.setattr(checks.shutil,'which',lambda name:'node')
    monkeypatch.setattr(checks.subprocess,'run',lambda *args,**kwargs:SimpleNamespace(stdout=b'v25.2.1'))
    monkeypatch.setattr(checks,'database_ready',lambda:(calls.append('database') or True))
    assert checks.main(['--static'])==0
    assert [v if isinstance(v,str) else v[0] for v in calls]==['guard','lint','types','imports','docs','client_catalog','node']
    calls.clear()
    assert checks.main([])==0
    assert [v if isinstance(v,str) else v[0] for v in calls]==['guard','lint','types','imports','docs','client_catalog','node','database','python','coverage']
    command=dict(v for v in calls if not isinstance(v,str))['python']
    assert '--maxfail=0' in command and '--continue-on-collection-errors' in command and '--maxfail=1' not in command
    calls.clear()
    monkeypatch.setattr(checks,'inspect',lambda *args:SimpleNamespace(base='controlled-base',head='working',violations=[SimpleNamespace(render=lambda:'future guard diagnostic')],exit_code=1))
    assert checks.main([])==1 and calls==[]
    assert 'future guard diagnostic' in capsys.readouterr().out  # R34: preserve unfamiliar diagnostics.


def test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset(tmp_path,monkeypatch):
    repo=Repo(tmp_path/'repo',{'README.md':'base','.gitignore':'__pycache__/\n.pytest_cache/\n'})
    wrapper=f'''import sys
sys.path.insert(0,{str(ROOT)!r})
from types import SimpleNamespace
import tools.check as c
c.__file__=__file__
c.inspect=lambda *a:SimpleNamespace(base={repo.base!r},head='fixture',violations=[],exit_code=0)
c.database_ready=lambda:True
original=c.Runner.run
def run(self,stage,command,**kwargs):
 if stage=='python':return original(self,stage,command,**kwargs)
 self.event(kind='start',stage=stage)
 if stage=='node':self.write(b'# pass 1\\n# fail 0\\n# duration_ms 1\\n')
 self.event(kind='end',stage=stage,exit_code=0)
 return 0
c.Runner.run=run
sys.exit(c.main())
'''
    repo.write('tools/check.py',wrapper)
    repo.write('tests/client/fixture.test.mjs','')
    repo.write('tests/test_cases.py','def test_first():\n    assert False\ndef test_second():\n    assert False\n')
    repo.write('tests/test_bad.py','def broken(\n')
    repo.commit()
    monkeypatch.setenv('PYTEST_ADDOPTS','-k one_case --maxfail=1')
    code,status,path=record(repo.path,base=repo.base,launch=launched())
    import json
    value=json.loads(path.read_text())
    assert (code,status)==(1,'CHECK_FAILED')
    assert value['counts']['python']['failed']==2 and value['counts']['python']['errors']==1
    assert value['counts']['python']['deselected']==0
    log=(path.parent/value['log_file']).read_text()
    assert 'test_first' in log and 'test_second' in log and 'test_bad.py' in log


def test_R23_R24_R25_development_and_owner_contracts():
    development=(ROOT/'docs/development.md').read_text()
    owner=(ROOT/'tools/AGENTS.md').read_text()
    for text in (development,owner):
        assert 'check_test_integrity.py' in text and 'check_record.py' in text
        assert 'SMI_CHECK_BASE' in text and 'HEAD~1' in text
        assert 'h1-trust/context.json' in text
    for value in ('8 MiB','32 MiB','64','schema_version','xfailed','cancelled','--rerun','Acorn','8.15.0','CHECK_FAILED','DIRTY_TREE','RECORD_INVALID'):
        assert value in development
    assert (ROOT/'tools/CLAUDE.md').is_symlink()
