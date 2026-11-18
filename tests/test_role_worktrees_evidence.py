"""H2-A6: managed-run evidence frames match the log for the documented uv-launched check."""

import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from h1_support import ROOT
from test_role_worktrees import add, fixture as fixture
from test_role_worktrees_round1 import bindings, pool
from tools.h1.evidence import load_frames, outcomes
from tools.role_worktrees import Config, Layout, execution
from tools.role_worktrees.runtime import managed_environment

# uv's own freshness keys for this project shape: ctime of pyproject.toml and of the src directory.
FRESHNESS=('pyproject.toml','src')
INSTALL_KEYS='install-keys.json'


def freshness(source):
    return {name:os.stat(Path(source)/name).st_ctime_ns for name in FRESHNESS}


class FreshnessRecorded:
    """Controlled dependency port that records uv's freshness keys the way an install does.

    A finishing step returned by prepare records them again, as a real re-sync would.
    """

    def prepare(self,source,generation,environment):
        environment.mkdir(parents=True)
        def record():(environment/INSTALL_KEYS).write_text(json.dumps(freshness(source)))
        record()
        return record


# Stands in for `uv run --locked python tools/check.py ...`: uv writes its own selection warning and
# reinstall messages to the child's output before tools/check.py's runner starts counting bytes.
UV_STAND_IN='''
import json, os, sys
project = os.environ['UV_PROJECT_ENVIRONMENT']
if os.environ.get('VIRTUAL_ENV') not in (None, project):
    sys.stderr.write('warning: `VIRTUAL_ENV=%s` does not match the project environment path `%s` and will be '
        'ignored; use `--active` to target the active environment instead\\n' % (os.environ['VIRTUAL_ENV'], project))
keys = os.path.join(project, 'install-keys.json')
current = {name: os.stat(name).st_ctime_ns for name in ('pyproject.toml', 'src')}
with open(keys) as stream:
    stale = json.load(stream) != current
if stale:
    sys.stderr.write('   Building sample @ file://%s\\n      Built sample @ file://%s\\n'
        'Uninstalled 1 package in 1ms\\nInstalled 1 package in 2ms\\n' % (os.getcwd(), os.getcwd()))
    with open(keys, 'w') as stream:
        json.dump(current, stream)
sys.stderr.flush()
sys.path.insert(0, sys.argv[1])
from tools.h1.events import Runner
runner = Runner(sys.argv[sys.argv.index('--events-file') + 1])
runner.run('guard', [sys.executable, '-c', 'print("comparison base=%s head=working-tree-and-index")' % sys.argv[sys.argv.index('--base') + 1]], cwd='.')
sys.exit(runner.finish(0))
'''

FOREIGN_VIRTUAL_ENV='/control-checkout/.venv'


@pytest.fixture
def reader(fixture,tmp_path):
    f=fixture
    add(f,{'pyproject.toml':'[project]\nname = "sample"\nversion = "0"\n'})
    layout=Layout(Config.load(f.root),runtime=FreshnessRecorded())
    layout.create('review',f.sha())
    stand_in=tmp_path/'uv-stand-in.py';stand_in.write_text(UV_STAND_IN)
    def check(run_id,inherited):
        events=Path(layout.state('review')['paths']['outputs'])/'runs'/run_id/'events.jsonl'
        command=[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
            '--base','b'*40,'--events-file',str(events)]
        result=execution.run(layout,'review',command,run_id,inherited=inherited,pool=pool)
        assert (result['status'],result['code'])==('child',0)
        output=Path(result['output'])
        return output,load_frames(output/'events.jsonl'),result['code']
    return SimpleNamespace(f=f,layout=layout,check=check)


def assert_framed(output,frames,code):
    """The runner's frames account for every log byte (tools/h1 validation is unchanged)."""
    outcomes(output/'stdout.log',frames,code)
    assert (output/'stdout.log').read_bytes().startswith(b'comparison base=')


def test_A6_first_reader_run_after_freeze_has_framed_evidence(reader):
    assert_framed(*reader.check('first',bindings(reader.f)))


def test_A6_foreign_virtual_env_is_not_inherited(reader):
    reader.check('warm-up',bindings(reader.f))
    assert_framed(*reader.check('foreign',{**bindings(reader.f),'VIRTUAL_ENV':FOREIGN_VIRTUAL_ENV}))


def test_A6_documented_invocation_environment_is_not_inherited(reader,monkeypatch):
    """Acceptance runs inherit the caller's process environment, as under `uv run` in the control checkout."""
    reader.check('warm-up',bindings(reader.f))
    for name,value in bindings(reader.f).items():monkeypatch.setenv(name,value)
    monkeypatch.setenv('VIRTUAL_ENV',FOREIGN_VIRTUAL_ENV)
    assert_framed(*reader.check('caller',None))


@pytest.mark.parametrize('name',['VIRTUAL_ENV','CONDA_PREFIX','UV_PROJECT','UV_WORKING_DIRECTORY','UV_PYTHON','UV_PROJECT_ENVIRONMENT'])
def test_A6_managed_environment_drops_environment_selection(name):
    assert name not in managed_environment({name:'/caller/selection','PATH':'/bin'})


def test_A6_runtime_resyncs_after_the_source_is_frozen(tmp_path,monkeypatch):
    from tools.role_worktrees.runtime import Runtime
    source=tmp_path/'source';generation=tmp_path/'generation';environment=tmp_path/'environment'
    (source/'tools').mkdir(parents=True);generation.mkdir()
    for name in ('package.json','package-lock.json'):(source/'tools'/name).write_text('{}')
    calls=[]
    def run(command,**kwargs):
        calls.append((command,kwargs))
        return SimpleNamespace(stdout=str(source/'src/smi_ingestion/__init__.py').encode())
    monkeypatch.setattr('tools.role_worktrees.runtime.subprocess.run',run)
    monkeypatch.setenv('VIRTUAL_ENV',FOREIGN_VIRTUAL_ENV)
    finish=Runtime().prepare(source,generation,environment)
    sync,=[call for call in calls if call[0][0]=='uv']
    assert 'VIRTUAL_ENV' not in sync[1]['env']
    assert callable(finish)
    calls.clear();finish()
    assert calls==[sync]
